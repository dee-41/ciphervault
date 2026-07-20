#!/usr/bin/env bash
#
# reset_challenge.sh
#
# CipherVault - Organizer Reset Script
#
# Purpose:
#   Restores the CipherVault CTF environment to a clean, freshly-seeded
#   state. Useful between event sessions, or if a player corrupts shared
#   application state (e.g. the SQLite database).
#
# What this script does:
#   1. Stops any running CipherVault containers
#   2. Removes the existing SQLite database file
#   3. Recreates a fresh database with seed data
#   4. Starts the Docker containers again
#   5. Checks the /health endpoint to confirm the app is up
#
# Usage:
#   bash deploy/reset_challenge.sh
#
# Run this script from anywhere; it locates the project root automatically.

set -euo pipefail  # Exit immediately on error, unset variable, or failed pipe

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# Resolve the project root directory (one level up from this script's folder,
# since this script lives in deploy/).
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

# Path to the SQLite database file used by the Flask app.
DB_PATH="${PROJECT_ROOT}/instance/ciphervault.db"

# Health check URL and how many times/how long to retry it.
HEALTH_URL="http://localhost:5000/health"
HEALTH_MAX_RETRIES=10
HEALTH_RETRY_DELAY_SECONDS=2

# ---------------------------------------------------------------------------
# Helper functions for friendly, colored output
# ---------------------------------------------------------------------------

info()    { echo -e "\033[1;34m[INFO]\033[0m  $1"; }
success() { echo -e "\033[1;32m[OK]\033[0m    $1"; }
warn()    { echo -e "\033[1;33m[WARN]\033[0m  $1"; }
error()   { echo -e "\033[1;31m[ERROR]\033[0m $1"; }

# ---------------------------------------------------------------------------
# Step 1: Stop running containers
# ---------------------------------------------------------------------------

info "Stopping any running CipherVault containers..."
cd "${PROJECT_ROOT}"

if docker compose down; then
    success "Containers stopped."
else
    warn "docker compose down reported an issue (containers may not have been running)."
fi

# ---------------------------------------------------------------------------
# Step 2: Remove the existing SQLite database
# ---------------------------------------------------------------------------

info "Removing existing database at ${DB_PATH}..."

if [ -f "${DB_PATH}" ]; then
    rm -f "${DB_PATH}"
    success "Old database removed."
else
    warn "No existing database file found at ${DB_PATH} (skipping removal)."
fi

# ---------------------------------------------------------------------------
# Step 3: Recreate the database with fresh seed data
# ---------------------------------------------------------------------------

info "Recreating a fresh database with seed data..."

# init_db.py is expected to create tables and seed the demo player account
# and any starting notes required for the challenge.
if python3 "${PROJECT_ROOT}/init_db.py"; then
    success "Fresh database created."
else
    error "Failed to recreate the database. Aborting reset."
    exit 1
fi

# ---------------------------------------------------------------------------
# Step 4: Start Docker containers
# ---------------------------------------------------------------------------

info "Starting Docker containers..."

if docker compose up --build -d; then
    success "Containers started."
else
    error "Failed to start containers. Aborting reset."
    exit 1
fi

# ---------------------------------------------------------------------------
# Step 5: Check the /health endpoint
# ---------------------------------------------------------------------------

info "Waiting for the application to become healthy..."

healthy=false
for attempt in $(seq 1 "${HEALTH_MAX_RETRIES}"); do
    if curl --silent --fail "${HEALTH_URL}" > /dev/null; then
        healthy=true
        break
    fi
    warn "Health check attempt ${attempt}/${HEALTH_MAX_RETRIES} failed. Retrying in ${HEALTH_RETRY_DELAY_SECONDS}s..."
    sleep "${HEALTH_RETRY_DELAY_SECONDS}"
done

# ---------------------------------------------------------------------------
# Final result
# ---------------------------------------------------------------------------

echo ""
if [ "${healthy}" = true ]; then
    success "CipherVault reset complete and healthy at ${HEALTH_URL}"
    exit 0
else
    error "CipherVault containers are running, but the health check did not pass."
    error "Check container logs with: docker compose logs -f"
    exit 1
fi