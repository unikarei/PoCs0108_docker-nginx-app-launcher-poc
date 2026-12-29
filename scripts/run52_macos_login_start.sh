#!/usr/bin/env bash
# Start the existing stack after Docker Desktop becomes ready at macOS login.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$HOME/.docker/bin"
cd "$ROOT"
echo "[$(date)] Login startup begins."
test -x "$ROOT/.venv/bin/python" || { echo '[ERROR] Run run10 and run11 first.'; exit 1; }
command -v docker >/dev/null || { echo '[ERROR] Docker CLI is missing.'; exit 1; }
/usr/bin/open -g -a Docker

# Bound each Docker probe as well as the overall wait.
ready=0
for ((attempt=1; attempt<=40; attempt++)); do
  if "$ROOT/.venv/bin/python" - <<'PY'
import subprocess
import sys
try:
    result = subprocess.run(['docker', 'info'], stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, timeout=10)
    sys.exit(result.returncode)
except subprocess.TimeoutExpired:
    sys.exit(1)
PY
  then
    ready=1
    break
  fi
  sleep 5
done
if ((ready == 0)); then
  echo '[ERROR] Docker did not become ready within 10 minutes.'
  exit 1
fi
/bin/bash "$ROOT/scripts/run50_start_all.sh" --no-build
/bin/bash "$ROOT/scripts/run42_manager_check.sh"
/bin/bash "$ROOT/scripts/run40_nginx_check.sh"
echo "[$(date)] Login startup completed."
