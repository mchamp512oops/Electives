# Electives

A lightweight Python web app for collecting elective preferences.

## Features
- Two sections:
  - **Pre and Paraclinical** (green block)
  - **Clinical** (yellow block)
- Three drop-down selections per section.
- Saves every submission into:
  - `data/submissions.json` (raw data)
  - `data/elective_submissions.xlsx` (Excel file, generated at runtime and not committed)

## Run locally
```bash
python app.py
```

Open `http://127.0.0.1:5000`.

## Deploy

### Option 1: Directly on a Linux VM/server (systemd)
1. Copy this repo to the server (for example `/opt/electives`).
2. Create a service file at `/etc/systemd/system/electives.service`:

```ini
[Unit]
Description=Electives selection app
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/electives
Environment=HOST=0.0.0.0
Environment=PORT=5000
ExecStart=/usr/bin/python3 /opt/electives/app.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

3. Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable electives
sudo systemctl start electives
sudo systemctl status electives
```

App will be available on port `5000`.

### Option 2: Docker
Build image:

```bash
docker build -t electives-app .
```

Run container:

```bash
docker run -d --name electives -p 5000:5000 electives-app
```

Open `http://<server-ip>:5000`.

### Reverse proxy (recommended)
Put Nginx in front and proxy to `127.0.0.1:5000`, then add TLS with Let's Encrypt.

## Configuration
- `HOST` (default `0.0.0.0`)
- `PORT` (default `5000`)

Example:

```bash
HOST=0.0.0.0 PORT=8080 python app.py
```

## Elective options
Edit `data/electives.json` to update electives shown in the form.


## Git/PR note
`data/elective_submissions.xlsx` is generated automatically when the app runs. It is intentionally excluded from git to avoid binary-file PR issues on some platforms.
