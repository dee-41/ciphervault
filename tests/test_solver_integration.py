"""
Integration test for the CipherVault solver.

This test is intentionally NOT a unit test — it exercises the full
stack end-to-end: a real (test) Flask app, a real SQLite database,
real HTTP requests via `requests`, and the actual solver script,
exactly the way a player's script would run against a live instance.

It's meant to be run in CI (or manually) as the single source of
truth that answers: "is this challenge actually solvable as designed?"

Two ways this test can talk to the app under test:
  1. RECOMMENDED (CI-friendly): point it at an already-running
     instance via the CIPHERVAULT_TEST_URL environment variable
     (e.g. a docker-compose service started in a CI step first).
  2. FALLBACK (local/manual): if that variable isn't set, this test
     spins up the Flask app itself in a background thread on a
     free local port, using the real app factory — no mocking.
"""

import os
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOLVER_PATH = PROJECT_ROOT / "solver" / "solve.py"


def _find_free_port() -> int:
    """Ask the OS for an unused local port."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_for_server(url: str, timeout: float = 15.0) -> bool:
    """Poll /healthz until the server responds or we give up."""
    import requests

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            response = requests.get(f"{url}/healthz", timeout=2)
            if response.status_code == 200:
                return True
        except requests.exceptions.RequestException:
            pass
        time.sleep(0.5)
    return False


@pytest.fixture(scope="module")
def app_base_url():
    """
    Yields a base URL for a running CipherVault instance.

    Uses CIPHERVAULT_TEST_URL if provided (CI-style: app already
    started via docker-compose in a prior step). Otherwise, starts
    the app in-process on a free port using the real app factory,
    against a fresh temporary SQLite database, and seeds the demo
    user + flag note before yielding.
    """
    external_url = os.environ.get("CIPHERVAULT_TEST_URL")
    if external_url:
        assert _wait_for_server(external_url), (
            f"Server at {external_url} did not become healthy in time."
        )
        yield external_url.rstrip("/")
        return

    # --- Fallback: spin up the app ourselves ---
    sys.path.insert(0, str(PROJECT_ROOT))

    import tempfile

    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)
    os.environ["DATABASE_PATH"] = db_path
    os.environ.setdefault("SECRET_KEY", "test-secret-key")
    os.environ.setdefault("AES_KEY", "CipherVaultKey16")

    from app import create_app, db as db_module
    from app.models import User
    from app.crypto import flag_store
    from werkzeug.security import generate_password_hash

    app = create_app()

    with app.app_context():
        db_module.create_all()

        if not User.query.filter_by(username="employee").first():
            db_module.session.add(User(
                username="employee",
                password_hash=generate_password_hash("password123"),
                role="employee",
            ))
            db_module.session.commit()

        # Seed a known flag note so we have ground truth to compare
        # the solver's recovered output against.
        test_flag = "MERIDIAN{test_flag_for_ci_integration}"
        if not flag_store.get_flag_note_by_name("main"):
            employee = User.query.filter_by(username="employee").first()
            flag_store.create_flag_note(
                owner_id=employee.id,
                title="Compliance Incident Report",
                flag_plaintext=test_flag,
                flag_name="main",
            )

    port = _find_free_port()

    def run_app():
        app.run(host="127.0.0.1", port=port, use_reloader=False)

    thread = threading.Thread(target=run_app, daemon=True)
    thread.start()

    base_url = f"http://127.0.0.1:{port}"
    assert _wait_for_server(base_url), "In-process test server did not start in time."

    yield base_url

    os.remove(db_path)


@pytest.fixture(scope="module")
def expected_flag(app_base_url):
    """
    The ground-truth flag the solver should recover.

    If we spun up the app ourselves, we know the exact flag we
    seeded above. If we're pointed at an external instance via
    CIPHERVAULT_TEST_URL, we read it from CIPHERVAULT_TEST_FLAG
    (set by whatever CI step seeded that instance) since we have
    no direct DB access to it.
    """
    if os.environ.get("CIPHERVAULT_TEST_URL"):
        flag = os.environ.get("CIPHERVAULT_TEST_FLAG")
        assert flag, (
            "CIPHERVAULT_TEST_URL was set but CIPHERVAULT_TEST_FLAG was not — "
            "the test has no ground truth to compare against."
        )
        return flag

    return "MERIDIAN{test_flag_for_ci_integration}"


def test_solver_recovers_correct_flag(app_base_url, expected_flag):
    """
    Runs the actual solver script as a subprocess (exactly as a
    player would invoke it) against a live instance, and asserts
    the printed recovered flag matches the known ground truth.
    """
    assert SOLVER_PATH.exists(), f"Solver script not found at {SOLVER_PATH}"

    start_time = time.time()

    result = subprocess.run(
        [sys.executable, str(SOLVER_PATH), "--url", app_base_url],
        capture_output=True,
        text=True,
        timeout=120,  # matches the "under two minutes" requirement
    )

    elapsed = time.time() - start_time

    assert result.returncode == 0, (
        f"Solver exited with error code {result.returncode}.\n"
        f"stdout:\n{result.stdout}\n"
        f"stderr:\n{result.stderr}"
    )

    output = result.stdout
    assert "RECOVERED FLAG:" in output, (
        f"Solver did not print a recovered flag.\nOutput:\n{output}"
    )

    recovered_line = next(
        line for line in output.splitlines() if line.startswith("RECOVERED FLAG:")
    )
    recovered_flag = recovered_line.replace("RECOVERED FLAG:", "").strip()

    assert recovered_flag == expected_flag, (
        f"Recovered flag does not match expected flag.\n"
        f"Expected: {expected_flag}\n"
        f"Recovered: {recovered_flag}"
    )

    assert elapsed < 120, f"Solver took {elapsed:.1f}s — exceeds the 2-minute budget."

    print(f"[test] Solver recovered correct flag in {elapsed:.1f}s")