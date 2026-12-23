"""Run against the local stack after docker compose up --wait."""
import base64
import json
import os
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1]


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def get(port, path, auth=False):
    request = Request(f"http://127.0.0.1:{port}{path}")
    if auth:
        password = os.getenv("GRAFANA_PASSWORD")
        if not password:
            password = next(line.split("=", 1)[1] for line in
                            (root / ".env").read_text().splitlines()
                            if line.startswith("GRAFANA_PASSWORD="))
        token = base64.b64encode(f"admin:{password}".encode()).decode()
        request.add_header("Authorization", "Basic " + token)
    with urlopen(request, timeout=12) as result:
        return json.load(result)


def query(expr):
    data = get(9090, "/api/v1/query?" + urlencode({"query": expr}))
    require(data["status"] == "success", expr)
    return data["data"]["result"]


def main():
    for path, expected in [("health", 200), ("empty", 204), ("error", 503)]:
        try:
            with urlopen("http://127.0.0.1:18080/" + path, timeout=5) as result:
                status = result.status
        except HTTPError as exc:
            status = exc.code
            exc.close()
        require(status == expected, (path, status))
    require(get(18081, "/health")["ok"], "Inbox unavailable")
    require(isinstance(get(9093, "/api/v2/alerts"), list), "Alertmanager unavailable")
    require(get(3000, "/api/health")["database"] == "ok", "Grafana database")
    for attempt in range(40):
        try:
            dashboard = get(3000, "/api/dashboards/uid/syntheticwatch", True)["dashboard"]
            require(len(dashboard["panels"]) == 14, "Expected 14 panels")
            ds = get(3000, "/api/datasources/uid/lab-prom/health", True)
            require(ds["status"].upper() == "OK", ds)
            good = query('probe_success{job=~"blackbox_http|blackbox_post|blackbox_tcp"} == 1')
            require(len(good) >= 4, "Waiting for GET, POST and TCP probes")
            require(query("instance:availability_percent5m"), "Waiting for recording rules")
            require(get(9090, "/api/v1/alertmanagers")["data"]["activeAlertmanagers"],
                    "Waiting for Alertmanager discovery")
            break
        except (OSError, RuntimeError) as exc:
            if attempt == 39:
                raise
            print(exc)
            time.sleep(3)
    for panel in dashboard["panels"]:
        query(panel["targets"][0]["expr"])
    print("PASS: demo, inbox, Alertmanager, local probes, Grafana and 14 queries")
    for row in query("probe_success"):
        print(row["metric"]["job"], row["metric"]["instance"], row["value"][1])
    print("Review DNS, ICMP and external TLS separately. A missing sample is not a pass.")


if __name__ == "__main__":
    main()
