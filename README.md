# NetScope

**Synthetic monitoring for web applications** &nbsp; · &nbsp; Linux / WSL 2 &nbsp; · &nbsp; Docker Compose

When a website stops responding, how do you tell whether the site is down or the monitoring system has lost contact? NetScope lets you investigate both possibilities on a laptop. It sends scheduled requests, measures the responses and forwards alerts to a local inbox.

[Quick start](#quick-start) · [Live demo](#live-demo) · [Dashboard](#read-the-dashboard) · [Alerts](#alert-rules) · [File guide](#project-files) · [Troubleshooting](#troubleshooting)

| Running services | Successful checks | Dashboard panels | Alert rules | Unit tests |
|:---:|:---:|:---:|:---:|:---:|
| **6 / 6** | **7 / 7** | **14** | **6** | **12 / 12** |

*Snapshot of a local test run. The counts describe this lab and its checks.*

![Grafana with seven green probe cards, five-minute availability between 90.5% and 100%, and two duration graphs](docs/images/grafana-dashboard.jpg)

**What the dashboard reveals** &nbsp; All seven checks are green. Look at the health endpoint in the bottom right of both top panels. It is **UP** now, but only **95.2%** of its recent checks passed. The dashboard preserves that recent failure history even after the service recovers.

> **First visit?** Follow [Quick start](#quick-start) to run the lab. If it is already running, go straight to the [five-minute outage demo](#live-demo).

## What this project demonstrates

| Skill | Practical example |
|---|---|
| Linux and Docker | Run six connected services, check container health and inspect logs. |
| Networking | Test DNS resolution, TCP connectivity, HTTP responses, HTTPS certificates and local ICMP. |
| Monitoring | Use Prometheus queries to separate an application failure from a data collection failure. |
| Incident response | Reproduce an outage, inspect the alert and confirm recovery after a manual restart. |
| Python and automation | Serve predictable HTTP responses, receive webhook notifications and run automated tests. |

<details>
<summary><strong>View the local test results and what they prove</strong></summary>


| Check | Observed result |
|---|---|
| Python unit tests | 12 of 12 passed |
| Docker Compose | All 6 containers reported healthy |
| Blackbox Exporter | All 7 scheduled checks returned success in the recorded run |
| Grafana | Dashboard loaded with 14 panels and all 14 queries executed |
| Prometheus | All 6 alert rules loaded and were inactive at the time of inspection |

These results describe one local run. They do not establish long-term uptime. The [live demo](#live-demo) explains how to verify alert delivery and recovery on your own machine.

</details>

## How it works

```mermaid
flowchart TD
    P[Prometheus] -->|Requests a check| B[Blackbox Exporter]
    B -->|GET, POST and TCP| D[Python demo app]
    B -->|DNS lookup| N[Docker DNS]
    B -->|HTTPS and TLS| E[example.com]
    B -->|ICMP| L[Local loopback]
    B -->|Returns results| P
    G[Grafana] -->|Queries stored results| P
    P -->|Sends firing alerts| A[Alertmanager]
    A -->|Forwards notifications| I[Local inbox]
```

A **probe** is one test request. A **scrape** is how Prometheus collects the result. A **target** is the address being checked.

For example, Prometheus asks Blackbox Exporter to check `http://demo:8080/health`. The exporter sends a request and reports the status code, duration and success value. Prometheus stores the result and evaluates the alert rules. Grafana reads those results to draw the dashboard.

Most checks run every **15 seconds**. The external HTTPS check runs every **60 seconds**. Prometheus evaluates rules every **15 seconds** and retains local metrics for **15 days**.

## Quick start

### 1. Prepare the environment

Use Ubuntu or Ubuntu on WSL 2 with Python 3.12, Python venv support, curl and a running Docker Engine or Docker Desktop with WSL integration. Use Docker Compose v2 with support for `up --wait`. Internet access is needed for the first download and the external HTTPS check.

On GitHub, select **Code → Download ZIP** and extract the folder, or clone the repository using the URL under **Code**. Open a terminal in the folder containing `docker-compose.yml`. If your project is already in `~/NetScope`, run `cd ~/NetScope`.

```bash
docker info
docker compose version
python3 --version
ls docker-compose.yml requirements.txt
```

If Docker cannot connect to its engine, start Docker before continuing.

### 2. Create the local password

Run this once from the project folder. It creates a private `.env` file with a random Grafana password and preserves an existing file.

```bash
(umask 077; test -e .env || python3 -c 'import secrets; print("GRAFANA_PASSWORD=" + secrets.token_hex(24))' > .env)
```

Keep `.env` private. Never include it in a commit, screenshot or support message.

### 3. Install the test dependency and run the unit tests

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

Expect **12 tests** and a final **OK**. The test server deliberately returns 400, 404 and 503 for some requests. Those responses are expected when the matching test ends in `ok`.

### 4. Validate and start the services

```bash
docker compose config --quiet
docker compose run --rm --no-deps --entrypoint /bin/promtool prometheus check config /etc/prometheus/prometheus.yml
docker compose up -d --wait --wait-timeout 240
docker compose ps
```

The first command is silent on success. The second checks the Prometheus configuration and rules. Wait for all six services to show **healthy**. If a command fails, check [Troubleshooting](#troubleshooting) before continuing.

### 5. Check the running system

```bash
python tests/smoke.py
```

Look for the PASS line, then inspect the seven printed probe results. Each should end in `1` in a healthy run. The script checks the main local services and queries. Review DNS, ICMP and external HTTPS individually even when the script prints PASS.

## Open the services

These addresses work on the computer running Docker. A visitor viewing this README on GitHub must start the lab locally first.

| Service | Open in your browser | What to look for |
|---|---|---|
| Demo application | [Health endpoint](http://localhost:18080/health) | `demo status 200` |
| Blackbox Exporter | [Probe results](http://localhost:9115/) | Details of recent checks |
| Prometheus | [Query](http://localhost:9090/query) · [Targets](http://localhost:9090/targets) · [Alerts](http://localhost:9090/alerts) | Metrics, collection status and alert states |
| Grafana | [Dashboard](http://localhost:3000/d/syntheticwatch/syntheticwatch) | 14 monitoring panels |
| Alertmanager | [Alert groups](http://localhost:9093/) | Active alerts and their labels |
| Local inbox | [Notification history](http://localhost:18081/) | JSON notifications. An empty list is normal before the first message. |

Sign in to Grafana as **admin**. Open the local `.env` file privately and copy the value after `GRAFANA_PASSWORD=`. The dashboard is listed under **Dashboards → Monitoring → SyntheticWatch**. NetScope is the project name. The dashboard keeps its original title and identifier.

**Why are there two application addresses?** Your browser uses `localhost:18080`. Containers on the Compose network use the service name and internal port, `demo:8080`. Both lead to the same application.

## Live demo

Allow about five minutes. Use the included demo application only. Keep Grafana, Prometheus Alerts and the local inbox open.

### 1. Record a healthy baseline

**Open the Query tab and start in the first expression box.** “No data queried yet” means the box is waiting for an expression. Select **Table** for current values or **Graph** to see when a value changed.

In [Prometheus Query](http://localhost:9090/query), paste each expression separately and select **Execute → Table**.

```promql
count(probe_success)
```

```promql
sum(probe_success)
```

The first query counts the available checks. The second counts successful checks. Expect **7 and 7**. A result of 6 and 6 means one expected result is missing.

### 2. Stop only the demo application

```bash
docker compose stop demo
```

After one or two check intervals, compare these two queries.

| Query | Expected during the outage | Interpretation |
|---|---|---|
| `up{job="blackbox_http"}` | 1 | Prometheus can still collect results from the exporter. |
| `probe_success{job="blackbox_http"}` | 0 | The exporter could not complete the application check. |

The two GET checks, POST check and TCP check should fail. The ICMP check targets the exporter's own loopback, so it can stay green. The external website is independent of the demo. DNS behavior depends on whether Docker still resolves the stopped service.

### 3. Follow the alert

*Before the outage, the green “INACTIVE (6)” label shows that all six rules are idle. The expanded rule checks whether `probe_success == 0` stays true for one minute.*

Open **Prometheus → Alerts → EndpointDown**. The alert enters **Pending** when the failure is detected. After one continuous minute of failure it can enter **Firing**. Allow roughly 90–120 seconds for collection, evaluation and delivery.

Check Alertmanager for the affected instance. Refresh the local inbox and look for `"status": "firing"` with the same instance. If the failure ends too quickly, the alert may never fire.

### 4. Restore service and verify recovery

Always restart the demo, even if no notification arrived.

```bash
docker compose start demo
docker compose ps
```

Wait 30–60 seconds and run `python tests/smoke.py` again. Confirm the probes return to 1, the alert becomes inactive and the inbox receives a matching `resolved` event. The restart is manual. NetScope monitors recovery.

## Read the dashboard

Select **Last 15 minutes** and a **15-second refresh** for the demo. Hover over a graph to see the target and timestamp.

| Panels | What they tell you |
|---|---|
| Probe status · Scrape health | Whether the target passed and whether Prometheus collected a result |
| Availability over 5 minutes, 24 hours and 7 days | Percentage of observed checks that succeeded in each window |
| Probe duration · P95 duration over 5 minutes | Latest timing trend and the approximate duration at or below which 95% of observed checks finished |
| HTTP response · Certificate days left | HTTP status codes and time remaining on the monitored TLS certificate chain |
| Firing alerts · Failed checks over 5 minutes | Current incidents and recent unsuccessful checks |
| DNS lookup duration · DNS query duration · TCP connection probe duration | Time spent resolving names and completing DNS or TCP probes |

**Why can a green target show 90% availability?** If 18 of the last 20 checks passed, availability is 90%. The latest check can already be successful. As earlier failures leave the five-minute window, the number rises. Missing samples are excluded. A new installation has only the history collected since startup.

### Identify the seven checks

| Dashboard label | Question it answers |
|---|---|
| `http://demo:8080/health` | Can the application answer a GET request with HTTP 200? |
| `http://demo:8080/empty` | Does the check accept HTTP 204, a successful response with no body? |
| `http://demo:8080/echo` | Can the application accept an HTTP POST request? |
| `demo:8080` | Can the exporter open a TCP connection to the application port? |
| `127.0.0.11:53` | Can Docker DNS answer a lookup for the service name `demo`? |
| `127.0.0.1` | Can the exporter ping its own loopback address? This check stays local. |
| `https://example.com` | Can the exporter reach the external site over HTTPS and validate TLS? |

### Useful queries

| Paste into Prometheus | Question it answers |
|---|---|
| `probe_success == 0` | Which checks are failing now? |
| `up == 0` | Which results could Prometheus not collect? |
| `probe_http_status_code` | Which HTTP response did each target return? |
| `probe_duration_seconds * 1000` | How long did each probe take in milliseconds? |
| `100 * avg_over_time(probe_success[5m])` | What percentage of recent checks succeeded? |
| `instance:tls_days_left` | How many days remain before certificate expiry? |
| `ALERTS{alertstate="firing"}` | Which alerts are firing? |

## Alert rules

| Rule | Condition | Continuous duration |
|---|---|---|
| EndpointDown | A probe fails | 1 minute |
| ScrapeFailed | Prometheus fails to collect metrics | 1 minute |
| EndpointSlowResponse | A probe takes over 2 seconds | 5 minutes |
| HTTPStatusNotOK | A positive HTTP status falls outside 200–299 | 2 minutes |
| SSLCertExpiringSoon | At least 7 but fewer than 30 days remain | 1 hour |
| SSLCertExpiringCritical | Fewer than 7 days remain | 1 hour |

### Try a slow response or an HTTP error

```bash
curl -i http://localhost:18080/health
curl -i http://localhost:18080/empty
curl -i -X POST http://localhost:18080/echo
time curl -i http://localhost:18080/slow
curl -i http://localhost:18080/error
```

Expect 200, 204, 200, a delayed 200 after about three seconds, and 503. A single curl request does not create a Prometheus alert.

To test a sustained failure, add **one** of the following URLs as a new list item beside the existing health target in the `blackbox_http` job in `prometheus/prometheus.yml`. Match the indentation of the existing target.

- `http://demo:8080/slow` exercises the slow-response rule.
- `http://demo:8080/error` can trigger both EndpointDown and HTTPStatusNotOK.

Validate the edit and restart Prometheus only if validation succeeds.

```bash
docker compose exec -T prometheus /bin/promtool check config /etc/prometheus/prometheus.yml &&
  docker compose restart prometheus
```

Remove the added target after the experiment and repeat the same validation and restart.

## Troubleshooting

| Symptom | First action |
|---|---|
| Missing requirements file or YAML module | Run commands from the project root, activate the virtual environment and install the requirements again. |
| Compose reports a schema error | Run `docker compose config --quiet`. Check that timeout, retries and interval are inside each health check. |
| A container is unhealthy | Run `docker compose ps -a` and `docker compose logs --tail=60 SERVICE`. Replace SERVICE with the affected service name. |
| Grafana login fails | Check the initial password. Grafana saves it when its database is created. Editing the environment file later does not reset an existing account. |
| Graphs are empty | Allow two minutes, check the time range and inspect Prometheus Targets. Compare `up` with `probe_success`. |
| DNS, ICMP or TLS fails | Check Docker DNS, permission for ICMP and outbound HTTPS access respectively. Keep certificate verification enabled. |
| No notification arrives | Verify the alert reached Firing, then run `docker compose logs --tail=60 alertmanager inbox`. |
| A port is already in use | Check the host ports in the service links above. If you change one, update the matching smoke-test address too. |

## Project files

Start with the change you want to make. Each filename below opens the corresponding file in this repository.

| I want to… | Start here |
|---|---|
| Monitor another approved URL | [Prometheus targets](prometheus/prometheus.yml) |
| Change the way a request is sent | [Blackbox modules](blackbox/blackbox.yml) |
| Change how long a failure must last | [Alert rules](prometheus/rules/synthetic.yml) |
| Change where notifications go | [Alertmanager receivers](alertmanager/alertmanager.yml) |
| Change the dashboard name or add a graph | [Dashboard JSON](grafana/dashboards/synthetic-monitoring.json) |
| Publish a different host port | [Compose services](docker-compose.yml) |

### Root folder · start and protect the lab

| File | What it does |
|---|---|
| [docker-compose.yml](docker-compose.yml) | Starts the six containers. Defines which ports open on the laptop, which folders each container reads and which health checks must pass before dependent services start. |
| [requirements.txt](requirements.txt) | Pins PyYAML so the Python tests can read configuration files. |
| [.gitignore](.gitignore) | Tells Git to ignore local secrets, the virtual environment, Python caches and private receiver credentials. |
| `.env` | Holds the initial Grafana password. You create this locally during setup. Keep it out of Git. |
| `.venv/` | Holds the project's local Python interpreter and packages. Recreate it on each machine. |
| [README.md](README.md) | Explains how to run the lab and interpret the results. |
| [LICENSE](LICENSE) | Preserves the original MIT terms and copyright notice. |

### Application and monitoring · produce a result

| Folder and file | What happens there |
|---|---|
| [demo/server.py](demo/server.py) | Runs the Python web server. Routes such as `/health`, `/slow` and `/error` let you compare a normal response, a delay and a failure. |
| [blackbox/blackbox.yml](blackbox/blackbox.yml) | Defines reusable check types called modules. For example, `http_2xx` sends a GET request and accepts successful HTTP responses. |
| [prometheus/prometheus.yml](prometheus/prometheus.yml) | Pairs each address with a module and schedule. The relabeling rules pass the target to Blackbox and preserve its name in the results. |
| [prometheus/rules/synthetic.yml](prometheus/rules/synthetic.yml) | Evaluates six alerts and saves three calculated values for availability, P95 duration and certificate lifetime. |

### Grafana · turn stored results into panels

| Folder and file | What happens there |
|---|---|
| [grafana/provisioning/datasources/datasource.yml](grafana/provisioning/datasources/datasource.yml) | Connects Grafana to Prometheus at `http://prometheus:9090`. The panels use the connection ID `lab-prom`. |
| [grafana/provisioning/dashboards/dashboards.yml](grafana/provisioning/dashboards/dashboards.yml) | Tells Grafana where to look for dashboard files and places them in the Monitoring folder. |
| [grafana/dashboards/synthetic-monitoring.json](grafana/dashboards/synthetic-monitoring.json) | Stores the dashboard title, 14 panels, queries, units, colors and refresh interval. |

### Alerts and tests · deliver and verify the result

| Folder and file | What happens there |
|---|---|
| [alertmanager/alertmanager.yml](alertmanager/alertmanager.yml) | Groups related alerts and sends firing and resolved messages to the local inbox. |
| [alertmanager/inbox.py](alertmanager/inbox.py) | Accepts messages at `/alerts` and displays recent notifications at `/`. |
| [tests/test_lab.py](tests/test_lab.py) | Runs 12 local tests for HTTP behavior, notification handling and configuration. Run it before starting Docker. |
| [tests/smoke.py](tests/smoke.py) | Checks the running services, dashboard and queries. Run it after Docker starts. |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | Gives GitHub Actions the commands to test the project on a push, pull request or manual run. |
| [docs/images/](docs/images/) | Stores the Grafana dashboard screenshot as `grafana-dashboard.jpg`. |

**Trace one failure through the files.** The demo server returns 503 for `/error`. If that path is added to the HTTP job, Blackbox reports a failed probe. The rule file decides when to fire. Alertmanager chooses the receiver, and the inbox shows the message. Grafana reads the same stored measurements to show when the failure began.

[Back to top](#netscope)

## Shutdown and limitations

Use `docker compose down` to stop and remove the containers while retaining named volumes. Run `docker compose up -d --wait` to start again. Avoid `down -v` if you need the saved metrics and Grafana database.

- The inbox keeps the newest 100 notification groups in memory. Restarting it clears that history.
- Local webhook delivery is the default. External email, Telegram and Slack integrations require separate credentials and setup.
- Services bind to localhost. This single-host lab cannot report a complete outage of its own host independently.
- Only monitor systems you own or have permission to test. Keep passwords and receiver credentials outside Git.

## Credits and license

NetScope adapts [MU5A/synthetic-monitoring-blackbox](https://github.com/MU5A/synthetic-monitoring-blackbox). The lab adds a controlled Python target, a local notification inbox, repeatable failure exercises and automated checks.

Released under the [MIT License](LICENSE). The original copyright notice is preserved.
