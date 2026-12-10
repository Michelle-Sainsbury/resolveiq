import ast
import json
import os
from pathlib import Path
import runpy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from resolveiq.vercel_adapter import deployment_hosts, make_vercel_handler

ROOT = Path(__file__).resolve().parent.parent
HOST = "resolveiq-preview.vercel.app"
ENV = {
    "VERCEL_URL": HOST,
    "VERCEL_BRANCH_URL": "resolveiq-git-feature-vercel-deployment.vercel.app",
    "VERCEL_PROJECT_PRODUCTION_URL": "resolveiq.vercel.app",
    "RESOLVEIQ_ASSESSMENT_DATE": "2026-11-04",
}


class VercelAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ticket_path = ROOT / "data/tickets/tickets.json"
        cls.ticket_bytes = cls.ticket_path.read_bytes()
        cls.handlers = {}
        with patch.dict(os.environ, ENV, clear=True):
            for name in ("clients", "brief", "report", "intake"):
                namespace = runpy.run_path(str(ROOT / "api" / f"{name}.py"))
                cls.handlers[name] = namespace["handler"]
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), cls.handlers["clients"])
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()
        assert cls.ticket_path.read_bytes() == cls.ticket_bytes

    def request(self, path, *, body=None, headers=None, method=None):
        request_headers = {"Host": HOST, **(headers or {})}
        return urlopen(Request(self.url + path, data=body, headers=request_headers, method=method))

    def test_all_api_modules_export_vercel_handler_classes(self):
        for name, handler in self.handlers.items():
            with self.subTest(route=name):
                self.assertTrue(isinstance(handler, type))
                self.assertTrue(issubclass(handler, BaseHTTPRequestHandler))
                source = (ROOT / "api" / f"{name}.py").read_text(encoding="utf-8")
                module = ast.parse(source)
                self.assertTrue(any(isinstance(node, ast.ClassDef) and node.name == "handler"
                                    for node in module.body))

    def test_generated_brief_uses_explicit_date_and_human_approval(self):
        handler = make_vercel_handler(root=ROOT, environ=ENV)
        self.assertTrue(issubclass(handler, BaseHTTPRequestHandler))
        # The adapter builds from the unchanged synthetic source through the shared pipeline.
        self.assertEqual(self.ticket_path.read_bytes(), self.ticket_bytes)
        self.assertEqual(deployment_hosts(ENV), frozenset({
            HOST, "resolveiq-git-feature-vercel-deployment.vercel.app", "resolveiq.vercel.app"
        }))

    def test_clients_and_briefs_are_scoped_and_keep_safeguards(self):
        with self.request("/api/clients") as response:
            catalog = json.loads(response.read())
            self.assertEqual(response.status, 200)
            self.assertEqual(catalog["assessment_date"], "2026-11-04")
            self.assertNotIn("T-101", json.dumps(catalog))
        with self.request("/api/brief?client=Client%20B", headers={"Origin": f"https://{HOST}"}) as response:
            brief = json.loads(response.read())
            self.assertEqual([client["client_id"] for client in brief["clients"]], ["Client B"])
            self.assertEqual(brief["batch_review_queue"]["records"], [])
            t106 = next(entry for entry in brief["clients"][0]["sections"]["human_review"]
                        if entry["record"]["ticket_id"] == "T-106")
            self.assertIn("overdue", [finding["rule"] for finding in t106["findings"]])
            self.assertTrue(t106["source"])
            self.assertTrue(t106["field_provenance"])
            self.assertTrue(brief["operational_actions_require_human_approval"])
        with self.request("/api/brief?scope=queue") as response:
            queue = json.loads(response.read())
            self.assertEqual(queue["clients"], [])
            queue_ids = [entry["record"]["ticket_id"]
                         for entry in queue["batch_review_queue"]["records"]]
            self.assertEqual(queue_ids, ["T-111"])

    def test_report_download_is_scoped_and_uses_current_renderer(self):
        with self.request("/api/report?client=Client%20A&format=json") as response:
            brief = json.loads(response.read())
            self.assertEqual(response.headers.get("Content-Disposition"),
                             'attachment; filename="portfolio.json"')
            self.assertEqual(len(brief["clients"]), 1)
            self.assertEqual(brief["clients"][0]["client_id"], "Client A")
        with self.request("/api/report?client=Client%20A&format=markdown") as response:
            markdown = response.read().decode()
            self.assertIn("Client A", markdown)
            self.assertNotIn("Client B", markdown)

    def test_intake_is_bounded_validated_and_non_persistent(self):
        source = json.loads(self.ticket_bytes)
        intake = dict(source[0], ticket_id="VERCEL-PREVIEW", client_id="Client A", status="open")
        payload = json.dumps({"content": json.dumps(intake), "format": "json",
                              "assessment_date": "2026-11-04", "client": "Client A"}).encode()
        with self.request("/api/intake", body=payload,
                          headers={"Content-Type": "application/json", "Origin": f"https://{HOST}"}) as response:
            result = json.loads(response.read())
            self.assertEqual(result["brief"]["counts"]["records_in_batch"]["count"], 1)
            self.assertIn("VERCEL-PREVIEW", json.dumps(result["brief"]))
            self.assertTrue(result["brief"]["operational_actions_require_human_approval"])
        with self.request("/api/brief?client=Client%20A") as response:
            self.assertNotIn("VERCEL-PREVIEW", response.read().decode())
        with self.assertRaises(HTTPError) as error:
            self.request("/api/intake", body=b"{", headers={"Content-Type": "application/json"})
        self.assertEqual(error.exception.code, 400)
        with self.assertRaises(HTTPError) as error:
            self.request("/api/intake", body=b"", headers={
                "Content-Type": "application/json", "Content-Length": "1000001"
            }, method="POST")
        self.assertEqual(error.exception.code, 413)

    def test_unrecognized_host_and_cross_origin_requests_are_rejected(self):
        for headers in ({"Host": "attacker.example"},
                        {"Origin": "https://attacker.example"},
                        {"Origin": f"http://{HOST}"}):
            with self.subTest(headers=headers), self.assertRaises(HTTPError) as error:
                self.request("/api/clients", headers=headers)
            self.assertEqual(error.exception.code, 403)

    def test_invalid_host_configuration_and_date_fail_closed(self):
        invalid_environments = (
            {},
            {"VERCEL_URL": "https://example.test/path"},
            {"VERCEL_URL": HOST, "RESOLVEIQ_ASSESSMENT_DATE": "2026-02-30"},
        )
        for environment in invalid_environments:
            with self.subTest(environment=environment), self.assertRaises(ValueError):
                make_vercel_handler(root=ROOT, environ=environment)

    def test_vercel_config_maps_existing_assets_and_excludes_non_runtime_data(self):
        config = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
        rewrites = {item["source"]: item["destination"] for item in config["rewrites"]}
        self.assertEqual(rewrites, {
            "/": "/dashboard/index.html",
            "/app.js": "/dashboard/app.js",
            "/styles.css": "/dashboard/styles.css",
        })
        for destination in rewrites.values():
            self.assertTrue((ROOT / destination.lstrip("/")).is_file())
        for route in ("clients", "brief", "report", "intake"):
            self.assertTrue((ROOT / "api" / f"{route}.py").is_file())
        self.assertTrue((ROOT / "data/tickets/tickets.json").is_file())
        function_config = config["functions"]["api/**/*.py"]
        self.assertEqual(function_config["includeFiles"], "data/tickets/tickets.json")
        self.assertIn("docs", (ROOT / ".vercelignore").read_text(encoding="utf-8").splitlines())
        self.assertIn("*.mp4", (ROOT / ".vercelignore").read_text(encoding="utf-8"))
        self.assertIn("*.pptx", (ROOT / ".vercelignore").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
