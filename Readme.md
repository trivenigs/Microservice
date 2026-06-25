# Docker Container-to-Cloud Container Communication Demo

This project demonstrates real Docker container communication across a network.

A local client container runs on a laptop and communicates with a cloud server container running on a VPS. The cloud container replies individually to each client and stores every transaction with timestamp in JSON format.

## Demo Architecture

```text
Browser
  |
  | Button click
  v
Local Client WebApp Container
  |
  | HTTP request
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

Example response:

```text
Hello to server1, from the cloud container
```

The cloud server also stores transaction history:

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

# 1. Repository Structure

```text
docker-client-webapp-demo/
├── app.py
├── requirements.txt
├── Dockerfile
└── README.md
```

Important: the Dockerfile must be named exactly:

```text
Dockerfile
```

Not:

```text
Dockerfile.txt
```

---

# 2. Requirements

## On VPS / Cloud Server

Required:

```text
Docker installed
cloudflared installed
cloud server container image already built
```

## On Team Member Laptop

Required:

```text
Docker Desktop installed and running
Project folder cloned/downloaded
Internet connection
```

---

# 3. Cloud/VPS Setup

The VPS is controlled by the demo host.

SSH into the VPS.

## Step 1: Check cloud server container

```bash
docker ps -a
```

If the container exists but is stopped:

```bash
docker start cloud-container
```

Check running containers:

```bash
docker ps
```

---

## Step 2: Test cloud container locally on VPS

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

Test transaction endpoint:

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

Old transactions may also appear if previous demo data exists.

---

## Step 3: Start Cloudflare tunnel

Run this on the VPS:

```bash
cloudflared tunnel --url http://localhost:5000
```

Cloudflare will generate a temporary URL like:

```text
https://example-random-name.trycloudflare.com
```

Keep this terminal running during the demo.

This URL is temporary. If the tunnel is stopped, the URL stops working.

---

# 4. Local Client Setup on Team Member Laptop

Each team member only needs to run the client webapp container.

They do not need VPS access.

They do not need cloudflared.

They only need:

```text
Docker Desktop
This project folder
Cloudflare tunnel URL
Demo token
```

---

## Step 1: Open Docker Desktop

Start Docker Desktop and wait until it is fully running.

Verify using PowerShell:

```powershell
docker version
```

Both `Client` and `Server` details should appear.

---

## Step 2: Open the project folder

Example:

```powershell
cd C:\Users\acer\projects\docker-client-webapp-demo
```

Check files:

```powershell
ls
```

Expected files:

```text
app.py
requirements.txt
Dockerfile
README.md
```

---

## Step 3: Build the client image

```powershell
docker build -t docker-client-webapp .
```

This creates the local Docker image.

---

## Step 4: Run the client container

Replace this value:

```text
https://NEW-TUNNEL-URL.trycloudflare.com
```

with the current Cloudflare tunnel URL given by the demo host.

### Client 1

```powershell
docker run -d `
  --name client-server1 `
  -p 8080:8080 `
  -e CLOUD_URL="https://NEW-TUNNEL-URL.trycloudflare.com" `
  -e DEMO_TOKEN="secret-sauce" `
  -e CLIENT_ID="server1" `
  docker-client-webapp
```

Open in browser:

```text
http://localhost:8080
```

Click:

```text
Connect to Cloud Container
```

Expected response:

```text
Hello to server1, from the cloud container
```

---

# 5. Running on Multiple Laptops

Each laptop can use the same local port:

```text
8080
```

Because every laptop has its own localhost.

Only change the `CLIENT_ID`.

## Team Member 2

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

Expected response:

```text
Hello to server2, from the cloud container
```

---

## Team Member 3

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

## Team Member 4

```powershell
docker run -d `
  --name client-server4 `
  -p 8080:8080 `
  -e CLOUD_URL="https://NEW-TUNNEL-URL.trycloudflare.com" `
  -e DEMO_TOKEN="secret-sauce" `
  -e CLIENT_ID="server4" `
  docker-client-webapp
```

---

# 6. Running Multiple Clients on the Same Laptop

If multiple client containers are running on the same laptop, use different host ports.

Example:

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

# 7. View Transaction History

Transaction history can be viewed from the webapp using the:

```text
View Transactions
```

button.

It can also be tested manually from PowerShell:

```powershell
Invoke-RestMethod `
  -Uri "https://NEW-TUNNEL-URL.trycloudflare.com/transactions" `
  -Headers @{
    "X-Demo-Token" = "secret-sauce"
  }
```

---

# 8. Important Notes

## Cloudflare URL changes every time

Cloudflare Quick Tunnel gives a temporary URL.

If the tunnel is restarted, a new URL is generated.

When a new URL is generated, old local client containers must be removed and recreated with the new `CLOUD_URL`.

---

## Token must match

The same token must be used in:

```text
Cloud server container
Local client container
Manual API tests
```

Current demo token:

```text
secret-sauce
```

If the token is wrong, `/hello` and `/transactions` will fail.

---

## Existing containers do not automatically update environment variables

If the tunnel URL or token changes, do this:

```powershell
docker stop client-server1
docker rm client-server1
```

Then run the container again with the new environment variables.

---

# 9. Troubleshooting

## Problem: Docker API error on Windows

Example error:

```text
failed to connect to the docker API
```

Fix:

```text
Start Docker Desktop and wait until it is fully running.
```

Then verify:

```powershell
docker version
```

---

## Problem: Dockerfile not found

Error:

```text
failed to read dockerfile: open Dockerfile: no such file or directory
```

Fix:

Check if the file is saved as:

```text
Dockerfile.txt
```

Rename it:

```powershell
Rename-Item Dockerfile.txt Dockerfile
```

Then build again:

```powershell
docker build -t docker-client-webapp .
```

---

## Problem: Container name already exists

Error:

```text
container name is already in use
```

Fix:

```powershell
docker stop client-server1
docker rm client-server1
```

Then run the container again.

---

## Problem: Port 8080 already in use

Use another port:

```powershell
-p 8081:8080
```

Then open:

```text
http://localhost:8081
```

---

## Problem: Cloudflare gives 502 error

This usually means Cloudflare cannot reach the VPS container.

On VPS, check:

```bash
docker ps
curl http://localhost:5000
```

Restart tunnel correctly:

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

## Problem: Transactions not showing

Check the token:

```text
X-Demo-Token must match DEMO_TOKEN
```

Check from PowerShell:

```powershell
Invoke-RestMethod `
  -Uri "https://NEW-TUNNEL-URL.trycloudflare.com/transactions" `
  -Headers @{
    "X-Demo-Token" = "secret-sauce"
  }
```

---

# 10. Useful Docker Commands

Check running containers:

```powershell
docker ps
```

Check all containers:

```powershell
docker ps -a
```

View logs:

```powershell
docker logs client-server1
```

Stop container:

```powershell
docker stop client-server1
```

Remove container:

```powershell
docker rm client-server1
```

Remove image:

```powershell
docker rmi docker-client-webapp
```

---

# 11. Demo Explanation

Use this explanation during presentation:

```text
This demo shows Docker container-to-container communication over a real network.

The client container runs on a local laptop. The cloud server container runs on a VPS.

When the user clicks the Connect button, the browser sends a request to the local client webapp container. The local client container then sends an HTTP request to the cloud container through a temporary Cloudflare tunnel.

The cloud container replies individually based on the client ID, such as server1, server2, or server3. It also stores each transaction with timestamp in a JSON file.

This proves that Docker containers running on different machines can communicate with each other over the internet.
```

---

# 12. Cleanup After Demo

On each team member laptop:

```powershell
docker stop client-server1
docker rm client-server1
```

Use the correct container name for each laptop.

On VPS:

Stop the Cloudflare tunnel:

```text
CTRL + C
```

After stopping the tunnel, the public URL becomes invalid.

Optional: stop cloud container:

```bash
docker stop cloud-container
```

Optional: clear transaction history:

```bash
echo "[]" > data/transactions.json
```
