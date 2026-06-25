# Docker Container-to-Container Communication Demo

This project demonstrates Docker containers communicating over a real network.

A **cloud server container** runs on a VPS, and one or more **client webapp containers** run on laptops.
When a user clicks the **Connect to Cloud Container** button, the local client container sends a request to the cloud container. The cloud container replies individually and stores each transaction with a timestamp in JSON format.

---

## 1. Demo Architecture

```text
Browser
  |
  | Button click
  v
Local Client WebApp Container
  |
  | HTTP POST request
  v
Cloudflare Temporary Tunnel
  |
  v
VPS Cloud Server Container
  |
  | Personalized reply
  v
Local Client WebApp Container
```

Example:

```text
server1 sends:
"Hi to the cloud container from server1"

Cloud replies:
"Hello to server1, from the cloud container"
```

The cloud server stores transactions like:

```json
{
  "timestamp": "2026-06-25T10:30:00Z",
  "client_id": "server1",
  "message_received": "Hi to the cloud container from server1",
  "reply_sent": "Hello to server1, from the cloud container",
  "client_ip": "xxx.xxx.xxx.xxx"
}
```

---

## 2. Repository Structure

Recommended structure:

```text
docker-container-network-demo/
├── cloud-server/
│   ├── server.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── data/
│       └── .gitkeep
│
├── client-webapp/
│   ├── app.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── .gitignore
└── README.md
```

Important:

```text
Dockerfile
```

must be named exactly `Dockerfile`.

Not:

```text
Dockerfile.txt
```

---

# 3. Prerequisites

## On VPS / Cloud Server

Required:

```text
Docker installed
cloudflared installed
Internet access
SSH access to VPS
```

## On Client Laptop

Required:

```text
Docker Desktop installed and running
Internet access
This repository cloned/downloaded
```

---

# 4. Cloud Server Container Setup

These steps must be performed on the VPS.

Go to the cloud server folder:

```bash
cd docker-container-network-demo/cloud-server
```

---

## 4.1 Create `server.py`

Create this file:

```bash
nano server.py
```

Paste:

```python
from flask import Flask, request, jsonify
from datetime import datetime, timezone
import json
import os
import threading

app = Flask(__name__)

LOG_FILE = "/data/transactions.json"
DEMO_TOKEN = os.environ.get("DEMO_TOKEN", "change-this-token")
lock = threading.Lock()


def current_timestamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_log_file():
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", encoding="utf-8") as file:
            json.dump([], file, indent=4)


def read_transactions():
    ensure_log_file()

    try:
        with open(LOG_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    except json.JSONDecodeError:
        return []


def write_transactions(transactions):
    with open(LOG_FILE, "w", encoding="utf-8") as file:
        json.dump(transactions, file, indent=4)


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "running",
        "container": "cloud-container",
        "message": "Cloud container is ready"
    })


@app.route("/hello", methods=["POST"])
def hello():
    token = request.headers.get("X-Demo-Token")

    if token != DEMO_TOKEN:
        return jsonify({
            "status": "blocked",
            "message": "Invalid or missing demo token"
        }), 401

    data = request.get_json(silent=True) or {}

    client_id = data.get("client_id", "unknown-client")
    message = data.get("message", "No message received")

    reply = f"Hello to {client_id}, from the cloud container"

    transaction = {
        "timestamp": current_timestamp(),
        "client_id": client_id,
        "message_received": message,
        "reply_sent": reply,
        "client_ip": request.headers.get("CF-Connecting-IP", request.remote_addr)
    }

    with lock:
        transactions = read_transactions()
        transactions.append(transaction)
        write_transactions(transactions)

    print(f"[{transaction['timestamp']}] {client_id} said: {message}")

    return jsonify({
        "status": "success",
        "reply": reply,
        "transaction": transaction
    })


@app.route("/transactions", methods=["GET"])
def transactions():
    token = request.headers.get("X-Demo-Token")

    if token != DEMO_TOKEN:
        return jsonify({
            "status": "blocked",
            "message": "Invalid or missing demo token"
        }), 401

    with lock:
        all_transactions = read_transactions()

    return jsonify({
        "total_transactions": len(all_transactions),
        "transactions": all_transactions
    })


if __name__ == "__main__":
    ensure_log_file()
    app.run(host="0.0.0.0", port=5000)
```

---

## 4.2 Create `requirements.txt`

```bash
nano requirements.txt
```

Paste:

```text
flask
```

---

## 4.3 Create Cloud Server `Dockerfile`

```bash
nano Dockerfile
```

Paste:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY server.py .

EXPOSE 5000

CMD ["python", "server.py"]
```

---

## 4.4 Create data folder

```bash
mkdir -p data
```

Optional:

```bash
touch data/.gitkeep
```

---

## 4.5 Build Cloud Server Image

```bash
docker build -t cloud-message-server .
```

---

## 4.6 Run Cloud Server Container

Use a demo token. The same token must be used by the client container.

Example token:

```text
secret-sauce
```

Run:

```bash
docker run -d \
  --name cloud-container \
  -p 127.0.0.1:5000:5000 \
  -v $(pwd)/data:/data \
  -e DEMO_TOKEN="secret-sauce" \
  cloud-message-server
```

Important:

```bash
-p 127.0.0.1:5000:5000
```

means the cloud container is exposed only to the VPS local machine.
It is not directly exposed to the public internet.

---

## 4.7 Test Cloud Container on VPS

```bash
curl http://localhost:5000
```

Expected response:

```json
{
  "container": "cloud-container",
  "message": "Cloud container is ready",
  "status": "running"
}
```

Test transactions:

```bash
curl http://localhost:5000/transactions \
  -H "X-Demo-Token: secret-sauce"
```

Expected response:

```json
{
  "total_transactions": 0,
  "transactions": []
}
```

Old transactions may appear if the demo was already used.

---

# 5. Start Temporary Cloudflare Tunnel

Run this on the VPS:

```bash
cloudflared tunnel --url http://localhost:5000
```

Correct format:

```text
http://localhost:5000
```

Wrong format:

```text
http:localhost:5000
```

Cloudflare will generate a temporary URL like:

```text
https://random-demo-url.trycloudflare.com
```

Keep this terminal running during the demo.

This URL is temporary. If the tunnel is stopped, the URL becomes invalid.

---

# 6. Client WebApp Container Setup

These steps must be performed on each laptop that will run a client container.

Go to the client folder:

```powershell
cd docker-container-network-demo\client-webapp
```

---

## 6.1 Create `app.py`

Create:

```powershell
notepad app.py
```

Paste:

```python
from flask import Flask, jsonify, render_template_string
import os
import socket
import time
import requests

app = Flask(__name__)

CLOUD_URL = os.environ.get("CLOUD_URL", "").rstrip("/")
DEMO_TOKEN = os.environ.get("DEMO_TOKEN", "")
CLIENT_ID = os.environ.get("CLIENT_ID", socket.gethostname())

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Docker Cloud Communication Demo</title>
    <style>
        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: #0f172a;
            color: #e5e7eb;
            display: flex;
            justify-content: center;
            align-items: center;
            min-height: 100vh;
        }

        .card {
            width: 760px;
            background: #111827;
            border: 1px solid #334155;
            border-radius: 18px;
            padding: 30px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.35);
        }

        h1 {
            margin-top: 0;
            color: #ffffff;
            font-size: 28px;
        }

        .info {
            background: #020617;
            border: 1px solid #1e293b;
            padding: 15px;
            border-radius: 12px;
            margin-bottom: 20px;
            line-height: 1.7;
        }

        button {
            background: #2563eb;
            color: white;
            border: none;
            padding: 14px 22px;
            border-radius: 10px;
            font-size: 16px;
            cursor: pointer;
            margin-right: 10px;
        }

        button:hover {
            background: #1d4ed8;
        }

        .secondary {
            background: #475569;
        }

        .secondary:hover {
            background: #334155;
        }

        .status {
            margin-top: 20px;
            padding: 16px;
            background: #020617;
            border-radius: 12px;
            border: 1px solid #1e293b;
            min-height: 150px;
            white-space: pre-wrap;
            overflow-x: auto;
        }

        .timer {
            margin-top: 20px;
            font-size: 18px;
            color: #38bdf8;
        }

        .success {
            color: #22c55e;
        }

        .error {
            color: #ef4444;
        }
    </style>
</head>
<body>
    <div class="card">
        <h1>Docker Container Network Demo</h1>

        <div class="info">
            <strong>Local Client Container ID:</strong> {{ client_id }} <br>
            <strong>Cloud Target:</strong> Configured through CLOUD_URL <br>
            <strong>Flow:</strong> Local Docker Container → Cloudflare Tunnel → VPS Docker Container
        </div>

        <button onclick="connectToCloud()">Connect to Cloud Container</button>
        <button class="secondary" onclick="getTransactions()">View Transactions</button>

        <div class="timer" id="timer">No connection yet</div>

        <div class="status" id="output">Press the button to start communication.</div>
    </div>

    <script>
        let lastConnectionTime = null;

        function updateTimer() {
            const timer = document.getElementById("timer");

            if (!lastConnectionTime) {
                timer.innerText = "No connection yet";
                return;
            }

            const now = new Date();
            const seconds = Math.floor((now - lastConnectionTime) / 1000);
            timer.innerText = seconds + " seconds since last connection";
        }

        setInterval(updateTimer, 1000);

        async function connectToCloud() {
            const output = document.getElementById("output");
            output.innerHTML = "Connecting to cloud container...";

            try {
                const response = await fetch("/connect", {
                    method: "POST"
                });

                const data = await response.json();
                lastConnectionTime = new Date();

                output.innerHTML =
                    "<span class='success'>Connection Successful</span>\\n\\n" +
                    JSON.stringify(data, null, 2);
            } catch (error) {
                output.innerHTML =
                    "<span class='error'>Connection Failed</span>\\n\\n" +
                    error;
            }
        }

        async function getTransactions() {
            const output = document.getElementById("output");
            output.innerHTML = "Fetching transaction history...";

            try {
                const response = await fetch("/transactions");
                const data = await response.json();

                output.innerHTML =
                    "<span class='success'>Transaction History</span>\\n\\n" +
                    JSON.stringify(data, null, 2);
            } catch (error) {
                output.innerHTML =
                    "<span class='error'>Failed to fetch transactions</span>\\n\\n" +
                    error;
            }
        }
    </script>
</body>
</html>
"""


@app.route("/", methods=["GET"])
def home():
    return render_template_string(HTML_PAGE, client_id=CLIENT_ID)


@app.route("/connect", methods=["POST"])
def connect():
    if not CLOUD_URL:
        return jsonify({
            "status": "error",
            "message": "CLOUD_URL is not configured"
        }), 500

    payload = {
        "client_id": CLIENT_ID,
        "message": f"Hi to the cloud container from {CLIENT_ID}"
    }

    headers = {
        "Content-Type": "application/json",
        "X-Demo-Token": DEMO_TOKEN
    }

    start_time = time.time()

    try:
        cloud_response = requests.post(
            f"{CLOUD_URL}/hello",
            json=payload,
            headers=headers,
            timeout=10
        )

        round_trip_ms = round((time.time() - start_time) * 1000, 2)

        try:
            cloud_response_body = cloud_response.json()
        except Exception:
            cloud_response_body = cloud_response.text

        return jsonify({
            "local_client_container": CLIENT_ID,
            "message_sent_to_cloud": payload["message"],
            "cloud_http_status": cloud_response.status_code,
            "round_trip_time_ms": round_trip_ms,
            "cloud_response": cloud_response_body
        })

    except Exception as error:
        return jsonify({
            "status": "error",
            "local_client_container": CLIENT_ID,
            "message": "Failed to communicate with cloud container",
            "error": str(error)
        }), 500


@app.route("/transactions", methods=["GET"])
def transactions():
    if not CLOUD_URL:
        return jsonify({
            "status": "error",
            "message": "CLOUD_URL is not configured"
        }), 500

    headers = {
        "X-Demo-Token": DEMO_TOKEN
    }

    try:
        cloud_response = requests.get(
            f"{CLOUD_URL}/transactions",
            headers=headers,
            timeout=10
        )

        try:
            return jsonify(cloud_response.json())
        except Exception:
            return jsonify({
                "status": "error",
                "message": "Cloud response was not JSON",
                "cloud_http_status": cloud_response.status_code,
                "cloud_response": cloud_response.text
            })

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": "Failed to fetch transactions from cloud container",
            "error": str(error)
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
```

---

## 6.2 Create Client `requirements.txt`

```powershell
notepad requirements.txt
```

Paste:

```text
flask
requests
```

---

## 6.3 Create Client `Dockerfile`

```powershell
notepad Dockerfile
```

Paste:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

EXPOSE 8080

CMD ["python", "app.py"]
```

---

## 6.4 Build Client Image

```powershell
docker build -t docker-client-webapp .
```

---

# 7. Run Client Container

Replace:

```text
https://NEW-TUNNEL-URL.trycloudflare.com
```

with the Cloudflare tunnel URL generated from the VPS.

Example:

```text
https://random-demo-url.trycloudflare.com
```

---

## Client 1

```powershell
docker run -d `
  --name client-server1 `
  -p 8080:8080 `
  -e CLOUD_URL="https://NEW-TUNNEL-URL.trycloudflare.com" `
  -e DEMO_TOKEN="secret-sauce" `
  -e CLIENT_ID="server1" `
  docker-client-webapp
```

Open:

```text
http://localhost:8080
```

Click:

```text
Connect to Cloud Container
```

Expected reply:

```text
Hello to server1, from the cloud container
```

---

## Client 2

```powershell
docker run -d `
  --name client-server2 `
  -p 8080:8080 `
  -e CLOUD_URL="https://NEW-TUNNEL-URL.trycloudflare.com" `
  -e DEMO_TOKEN="secret-sauce" `
  -e CLIENT_ID="server2" `
  docker-client-webapp
```

Open:

```text
http://localhost:8080
```

Expected reply:

```text
Hello to server2, from the cloud container
```

---

## Client 3

```powershell
docker run -d `
  --name client-server3 `
  -p 8080:8080 `
  -e CLOUD_URL="https://NEW-TUNNEL-URL.trycloudflare.com" `
  -e DEMO_TOKEN="secret-sauce" `
  -e CLIENT_ID="server3" `
  docker-client-webapp
```

---

# 8. Multiple Client Containers on Same Laptop

If running multiple clients on one laptop, use different host ports.

```powershell
docker run -d `
  --name client-server1 `
  -p 8080:8080 `
  -e CLOUD_URL="https://NEW-TUNNEL-URL.trycloudflare.com" `
  -e DEMO_TOKEN="secret-sauce" `
  -e CLIENT_ID="server1" `
  docker-client-webapp
```

```powershell
docker run -d `
  --name client-server2 `
  -p 8081:8080 `
  -e CLOUD_URL="https://NEW-TUNNEL-URL.trycloudflare.com" `
  -e DEMO_TOKEN="secret-sauce" `
  -e CLIENT_ID="server2" `
  docker-client-webapp
```

Open:

```text
http://localhost:8080
http://localhost:8081
```

---

# 9. View Transactions

Use the webapp button:

```text
View Transactions
```

Or test manually from PowerShell:

```powershell
Invoke-RestMethod `
  -Uri "https://NEW-TUNNEL-URL.trycloudflare.com/transactions" `
  -Headers @{
    "X-Demo-Token" = "secret-sauce"
  }
```

Or from VPS:

```bash
cat cloud-server/data/transactions.json
```

---

# 10. Clear Transaction History

On VPS, from the project root or cloud-server folder:

```bash
echo "[]" > cloud-server/data/transactions.json
```

If already inside `cloud-server`:

```bash
echo "[]" > data/transactions.json
```

---

# 11. Restarting the Demo Tomorrow

## On VPS

Start cloud container:

```bash
docker start cloud-container
```

Test:

```bash
curl http://localhost:5000
```

Start Cloudflare tunnel:

```bash
cloudflared tunnel --url http://localhost:5000
```

Copy the new Cloudflare URL.

---

## On Client Laptop

Stop and remove old client container:

```powershell
docker stop client-server1
docker rm client-server1
```

Run again with the new Cloudflare URL:

```powershell
docker run -d `
  --name client-server1 `
  -p 8080:8080 `
  -e CLOUD_URL="https://NEW-TUNNEL-URL.trycloudflare.com" `
  -e DEMO_TOKEN="secret-sauce" `
  -e CLIENT_ID="server1" `
  docker-client-webapp
```

Open:

```text
http://localhost:8080
```

---

# 12. Important Notes

## Same Token Everywhere

The same token must be used in:

```text
Cloud container
Client container
Manual API tests
```

Example:

```text
secret-sauce
```

If token is different, `/hello` and `/transactions` will fail.

---

## Cloudflare URL Changes

Cloudflare Quick Tunnel generates a temporary URL.

If the tunnel is restarted, a new URL is created.

When URL changes, recreate client containers with the new `CLOUD_URL`.

---

## Do Not Expose VPS Public IP

For safer demo:

```bash
-p 127.0.0.1:5000:5000
```

This exposes the cloud container only to VPS localhost.

Cloudflare tunnel forwards traffic to localhost.

---

# 13. Troubleshooting

## Docker Desktop not running

Error example:

```text
failed to connect to the docker API
```

Fix:

```text
Start Docker Desktop and wait until it is running.
```

Check:

```powershell
docker version
```

---

## Dockerfile saved as Dockerfile.txt

Fix:

```powershell
Rename-Item Dockerfile.txt Dockerfile
```

---

## Container name already exists

Fix:

```powershell
docker stop client-server1
docker rm client-server1
```

Then run again.

---

## Port 8080 already used

Use another host port:

```powershell
-p 8081:8080
```

Open:

```text
http://localhost:8081
```

---

## Cloudflare gives 502

Check cloud container on VPS:

```bash
docker ps
curl http://localhost:5000
```

Restart tunnel:

```bash
cloudflared tunnel --url http://localhost:5000
```

Make sure the URL format is correct:

```text
http://localhost:5000
```

Not:

```text
http:localhost:5000
```

---

## Transactions not showing

Check token:

```text
X-Demo-Token must match DEMO_TOKEN
```

Test:

```powershell
Invoke-RestMethod `
  -Uri "https://NEW-TUNNEL-URL.trycloudflare.com/transactions" `
  -Headers @{
    "X-Demo-Token" = "secret-sauce"
  }
```

---

# 14. Useful Commands

## Cloud Server

```bash
docker ps
docker ps -a
docker logs cloud-container
docker stop cloud-container
docker start cloud-container
docker rm cloud-container
```

## Client Laptop

```powershell
docker ps
docker ps -a
docker logs client-server1
docker stop client-server1
docker rm client-server1
```

---

# 15. Cleanup After Demo

## On Client Laptop

```powershell
docker stop client-server1
docker rm client-server1
```

Use the correct client container name.

## On VPS

Stop Cloudflare tunnel:

```text
CTRL + C
```

Optional: stop cloud container:

```bash
docker stop cloud-container
```

Optional: clear transactions:

```bash
echo "[]" > cloud-server/data/transactions.json
```

---

# 16. Presentation Explanation

Use this explanation:

```text
This project demonstrates Docker container-to-container communication over a real network.

The client container runs on a local laptop. The cloud server container runs on a VPS.

When the user clicks the Connect button, the browser sends a request to the local client webapp container. Then the local client container sends an HTTP request to the cloud container through a temporary Cloudflare tunnel.

The cloud container replies individually based on the client ID, such as server1 or server2. It also stores each transaction with timestamp in a JSON file.

This proves that Docker containers running on different machines can communicate with each other over the internet.
```
