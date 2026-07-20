# Monitoring & Abuse Guide — CipherVault

This document is for **organizers running a live CipherVault event**. It explains what normal player and solver traffic looks like, how to spot abuse, and what to do about it.

> Audience: event staff / CTF organizers. Not intended for players.

---

## 1. Expected Request Rates

CipherVault is a small, self-contained Flask app intended for classroom-scale events (roughly 10–150 concurrent players). Typical traffic patterns:

| Endpoint | Typical rate per player | Notes |
|---|---|---|
| `/login`, `/logout` | A handful of requests per session | Occasional retries on typos |
| `/dashboard` | Low, mostly page loads | |
| `/notes` | Low to moderate | Players reading/creating notes |
| `/audit/compare` | **Bursty** | This is the core exploit endpoint — expect repeated calls while a player is actively working the challenge |
| `/debug` | Low | Mostly a handful of exploratory loads |
| `/health` | Very low, periodic | Used by monitoring/orchestration, not players |

`/audit/compare` is the endpoint most likely to see high traffic, since solving the challenge requires submitting multiple comparison requests to recover the flag via the IV-reuse exploit. This is **expected and by design** — the built-in rate limiter is tuned to allow legitimate solving while blocking abusive automation.

---

## 2. Expected Solver Behaviour

The reference solver (`solver/solve.py`) automates the intended solve path. When run against a fresh environment, it typically:

- Logs in using the seeded demo credentials
- Makes a small, bounded number of requests to `/audit/compare` (well under the rate limit threshold)
- Completes in well under a minute

If you (as an organizer) run the solver as a smoke test after deployment or after a reset, you should see it succeed without triggering rate limiting. If it does get rate-limited, treat that as a deployment bug — see [Troubleshooting](#5-troubleshooting) below.

---

## 3. Suspicious Activity

Watch for these patterns, which suggest a player (or bot) is attempting to brute-force or hammer the challenge rather than solve it as intended:

- **Very high-frequency requests** to `/audit/compare` from a single IP far exceeding what manual play or the reference solver would produce
- **Repeated rate-limit errors (HTTP 429)** from the same source in a short window
- **Automated-looking user agents** or missing browser headers on requests to `/audit/compare`
- **Login attempts against many different usernames** (credential stuffing) — note this challenge does not depend on guessing credentials, so this behavior is out of scope and likely unrelated to genuine solving
- **Requests to `/admin`** — this route intentionally returns 401 and is a red herring; occasional curiosity is normal, but sustained automated probing is worth noting

A few extra requests from a player experimenting is completely normal and not cause for concern. Look for sustained, high-volume, automated patterns rather than isolated bursts.

---

## 4. Logging Recommendations

For a smoother event, organizers should:

- **Enable Flask/Gunicorn access logs** and retain them for the duration of the event (`docker compose logs -f > event.log` or equivalent).
- **Log timestamps, source IP, endpoint, and response status** at minimum. This is usually available by default in the container's stdout logs.
- If deploying behind a **reverse proxy** (recommended — see README), enable proxy access logs as well (e.g., nginx `access_log`), since these capture traffic even if the app container restarts.
- Periodically `grep` logs for `429` (rate-limited) responses to spot participants who may need a nudge toward the intended solve path rather than brute forcing.
- Avoid logging full request bodies if they may contain sensitive comparison data — logging method, path, status, and timing is sufficient for abuse monitoring.

---

## 5. Troubleshooting

**A legitimate player says they're being rate-limited on `/audit/compare`**
- This is expected if they are sending a very high volume of requests in a short time (e.g., an automated retry loop in their own script). Ask them to slow down and follow the intended manual/scripted solve path described in the hints.
- If a single player is rate-limited during completely normal manual play, this may indicate the rate limit threshold is set too aggressively for your event size — consider adjusting it before the next session (see the rate limiting configuration in the audit route).

**The reference solver gets rate-limited**
- This suggests the rate limit window/threshold is misconfigured relative to the solver's request pattern. Re-check the rate limiting values in the audit route and re-test with `solver/solve.py` after adjusting.

**Multiple players report the challenge is "down" or unresponsive**
- Check `/health` first: `curl http://localhost:5000/health`
- Check container logs: `docker compose logs -f`
- If the database appears corrupted or in a bad state (e.g., due to concurrent write issues), run the reset script: `bash deploy/reset_challenge.sh`

**You suspect one participant is actively abusing the endpoint**
- Identify their source IP from logs.
- Consider a temporary IP-level block at your reverse proxy or firewall if disruption to other players is occurring.
- Document the incident per your event's code of conduct process.

---

## 6. Reset Procedure

If the environment needs to be restored to a clean state during or between sessions:

```bash
bash deploy/reset_challenge.sh
```

This stops containers, wipes and recreates the database, restarts the containers, and verifies `/health`. See the script's inline comments and the main README for full details.

Use this if:
- The database has become corrupted or inconsistent
- You are moving between separate event sessions and want a clean slate for the next group
- A reset is requested as part of incident handling following suspicious activity

---

*This document is intended for internal organizer use and should not be shared with players before or during the event.*