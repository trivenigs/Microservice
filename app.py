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
            width: 700px;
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
            min-height: 100px;
            white-space: pre-wrap;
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
            <strong>Cloud Target:</strong> Configured through environment variable <br>
            <strong>Flow:</strong> Local Docker Container → Cloud Tunnel → VPS Docker Container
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

        return jsonify({
            "local_client_container": CLIENT_ID,
            "message_sent_to_cloud": payload["message"],
            "cloud_http_status": cloud_response.status_code,
            "round_trip_time_ms": round_trip_ms,
            "cloud_response": cloud_response.json()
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

        return jsonify(cloud_response.json())

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": "Failed to fetch transactions from cloud container",
            "error": str(error)
        }), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)