# CipherVault 🔐

A beginner-friendly cybersecurity Capture The Flag (CTF) challenge built for university security workshops and introductory CTF events.

CipherVault teaches players how a subtle cryptographic implementation flaw — **IV (Initialization Vector) reuse in AES-CBC mode** — can be exploited to leak information from encrypted data, even without breaking AES itself.

---

## Table of Contents

- [Story](#story)
- [Features](#features)
- [Folder Structure](#folder-structure)
- [Installation](#installation)
- [Running Locally](#running-locally)
- [Running with Docker](#running-with-docker)
- [Default Credentials](#default-credentials)
- [Challenge Overview](#challenge-overview)
- [Deployment Instructions](#deployment-instructions)
- [Reset Instructions](#reset-instructions)
- [Troubleshooting](#troubleshooting)
- [License](#license)
- [Credits](#credits)

---

## Story

You've just joined the security team at **VaultCorp**, a startup that stores encrypted user notes. The engineering team insists their AES-128-CBC encryption is "unbreakable." Your job as a new penetration tester is to prove otherwise.

Somewhere in VaultCorp's audit tooling lies a diagnostic utility left behind by a rushed engineer. Players must explore the dashboard, inspect encrypted notes, and use the audit page to find a way to recover a secret hidden in another user's encrypted vault — without ever cracking AES itself.

---

## Features

- Flask web application with session-based authentication
- User dashboard and encrypted notes system
- AES-128-CBC encryption for stored notes
- **Intentional vulnerability:** fixed/reused IV across encryptions (the core teaching point of this challenge)
- Audit page featuring an "Engineering Diagnostic Utility" (the exploit surface)
- Debug page for players to inspect application internals
- Tickets page for narrative/support flavor
- Stub admin page (returns 401 — a red herring / rabbit hole)
- SQLite database for persistence
- Docker & Docker Compose support for one-command deployment
- `/health` endpoint for uptime and deployment checks
- Reference solver script (`solver/solve.py`) that automates the intended solve path
- Integration test suite
- Official writeup and progressive hints for organizers
- Lightweight rate limiting on the audit comparison endpoint to prevent brute-force abuse
- Polished, responsive Bootstrap-based UI

---

## Folder Structure

```
ciphervault/
├── app/
│   ├── __init__.py
│   ├── routes/
│   │   ├── auth.py
│   │   ├── dashboard.py
│   │   ├── notes.py
│   │   ├── audit.py
│   │   ├── debug.py
│   │   ├── tickets.py
│   │   └── admin.py
│   ├── models/
│   │   └── db.py
│   ├── crypto/
│   │   └── aes_utils.py
│   ├── static/
│   │   ├── css/
│   │   └── js/
│   └── templates/
│       ├── base.html
│       ├── dashboard.html
│       ├── notes.html
│       ├── audit.html
│       ├── debug.html
│       ├── tickets.html
│       └── admin.html
├── solver/
│   └── solve.py
├── tests/
│   └── test_integration.py
├── deploy/
│   ├── reset_challenge.sh
│   └── monitor_abuse.md
├── docs/
│   ├── writeup.md
│   └── hints.md
├── challenge.json
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── config.py
├── wsgi.py
└── README.md
```

---

## Installation

### Prerequisites

- Python 3.10+
- pip
- (Optional) Docker & Docker Compose for containerized deployment

### Clone the repository

```bash
git clone https://github.com/<your-org>/ciphervault.git
cd ciphervault
```

### Install dependencies

```bash
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

---

## Running Locally

1. Initialize the database (first run only):

   ```bash
   python init_db.py
   ```

2. Start the Flask application:

   ```bash
   flask run --host=0.0.0.0 --port=5000
   ```

3. Open your browser to:

   ```
   http://localhost:5000
   ```

---

## Running with Docker

The easiest way to deploy CipherVault for an event.

1. Build and start the container:

   ```bash
   docker compose up --build -d
   ```

2. Verify it's healthy:

   ```bash
   curl http://localhost:5000/health
   ```

3. Stop the container:

   ```bash
   docker compose down
   ```

---

## Default Credentials

CipherVault ships with a seeded demo account for players to log in and explore the dashboard:

| Username | Password   |
|----------|------------|
| `player` | `player123`|

> ⚠️ These credentials are intentionally simple — this challenge is not about credential guessing. The real objective lies in exploiting the audit page's diagnostic utility.

---

## Challenge Overview

- **Category:** Cryptography
- **Core concept:** AES-CBC IV reuse
- **Objective:** Recover a flag hidden inside another user's encrypted note using the audit page's comparison tool, without brute-forcing AES-128 itself.
- **Intended difficulty:** Beginner / Easy-Medium

Full technical details, the exploit path, and step-by-step solving instructions are provided separately for organizers in:

- `docs/writeup.md` — full official solution
- `docs/hints.md` — progressive hints to release to players
- `solver/solve.py` — automated reference solver

> These files are intended for **organizers only**. Do not publish `docs/writeup.md` or `solver/solve.py` to players before or during the event.

---

## Deployment Instructions

For hosting at a live event:

1. Deploy using Docker (see [Running with Docker](#running-with-docker)) on your event infrastructure (VM, cloud instance, or internal network).
2. Ensure the container's port `5000` is reachable by players, either directly or behind a reverse proxy (e.g., nginx) with TLS termination.
3. Confirm the `/health` endpoint returns `200 OK` before opening the challenge to players.
4. Set the challenge flag/environment variables as described in `challenge.json`.
5. Monitor traffic on `/audit/compare` during the event — see `deploy/monitor_abuse.md` for expected behavior and abuse indicators.
6. Keep `deploy/reset_challenge.sh` accessible to organizers in case the environment needs to be reset mid-event (e.g., a player corrupts shared state).

---

## Reset Instructions

If the challenge environment needs to be restored to a clean state (e.g., between event sessions):

```bash
bash deploy/reset_challenge.sh
```

This script will:
1. Stop running containers
2. Remove the existing SQLite database
3. Recreate a fresh database with seed data
4. Restart the Docker containers
5. Verify the `/health` endpoint responds successfully

See `deploy/monitor_abuse.md` for organizer guidance on when a reset is appropriate.

---

## Troubleshooting

**The app won't start locally**
- Confirm you're using Python 3.10+: `python3 --version`
- Ensure your virtual environment is activated before installing dependencies.

**`/health` returns an error or times out**
- Check container logs: `docker compose logs -f`
- Confirm port 5000 isn't already in use by another process.

**Database errors after pulling updates**
- Run the reset script: `bash deploy/reset_challenge.sh`

**Players report the audit page is unresponsive**
- This may be expected rate limiting behavior. See `deploy/monitor_abuse.md` for expected vs. suspicious request patterns.

**Docker build fails**
- Ensure Docker and Docker Compose are up to date.
- Try a clean rebuild: `docker compose build --no-cache`



## License

This project is released under the [MIT License](LICENSE). You are free to use, modify, and redistribute it for educational and non-commercial event purposes, with attribution.

---

## Credits

- **Challenge Author:** _Your Name / Team Name_
- Built for: _University Name_ Cybersecurity Club / CTF Event
- Inspired by classic AES-CBC IV reuse vulnerabilities studied in applied cryptography coursework
- Thanks to all playtesters who helped balance the difficulty of this challenge

---

*Happy hacking, and good luck breaking the vault — without ever breaking AES.* 🔓