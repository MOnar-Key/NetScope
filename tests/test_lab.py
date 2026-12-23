import json
from pathlib import Path
import runpy
import threading
import unittest
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
from time import monotonic
import yaml

ROOT = Path(__file__).resolve().parents[1]


def config(path):
    return yaml.safe_load((ROOT / path).read_text())


class Lab(unittest.TestCase):
    def request(self, method, path, status, body=None, inbox=False):
        source, name = ("alertmanager/inbox.py", "Inbox") if inbox else ("demo/server.py", "Handler")
        handler = runpy.run_path(str(ROOT / source))[name]
        with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
            threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
            client = HTTPConnection(*server.server_address, timeout=7)
            try:
                client.request(method, path, body)
                response = client.getresponse()
                self.assertEqual(response.status, status)
                return response.read()
            finally:
                client.close()
                server.shutdown()

    def test_health(self):
        self.request("GET", "/health", 200)

    def test_empty(self):
        self.assertEqual(self.request("GET", "/empty", 204), b"")

    def test_error(self):
        self.request("GET", "/error", 503)

    def test_slow(self):
        start = monotonic()
        self.request("GET", "/slow", 200)
        self.assertGreaterEqual(monotonic() - start, 3)

    def test_missing(self):
        self.request("GET", "/missing", 404)

    def test_echo(self):
        self.request("POST", "/echo", 200, "{}")

    def test_missing_post(self):
        self.request("POST", "/bad", 404)

    def test_bad_event(self):
        self.request("POST", "/alerts", 400, "invalid", True)

    def test_notification(self):
        for status in ("firing", "resolved"):
            self.request("POST", "/alerts", 200, json.dumps(dict(status=status, alerts=[])), True)

    def test_modules(self):
        jobs = config("prometheus/prometheus.yml")["scrape_configs"]
        modules = {j["params"]["module"][0] for j in jobs if "params" in j}
        self.assertEqual(modules, set(config("blackbox/blackbox.yml")["modules"]))

    def test_dashboard(self):
        uid = config("grafana/provisioning/datasources/datasource.yml")["datasources"][0]["uid"]
        panels = json.loads((ROOT / "grafana/dashboards/synthetic-monitoring.json").read_text())["panels"]
        self.assertEqual(len({p["id"] for p in panels}), 14)
        self.assertTrue(all(p["datasource"]["uid"] == uid for p in panels))

    def test_services(self):
        services = config("docker-compose.yml")["services"]
        self.assertEqual(len(services), 6)
        for service in services.values():
            self.assertIn("healthcheck", service)
            for mount in service["volumes"]:
                if mount.startswith("./"):
                    self.assertTrue((ROOT / mount.split(":")[0]).exists(), mount)


if __name__ == "__main__":
    unittest.main()
