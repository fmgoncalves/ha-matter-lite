#!/usr/bin/env bash
# Runs the pinned image the way the app does and connects with Home Assistant's own Matter client.
# Needs Docker, sudo (for the chown) and the matter-python-client package. Meant for CI, not for a small Pi.
set -euo pipefail
cd "$(dirname "$0")/.."
image=$(python3 -c 'import json; p=json.load(open("rs_matter_server/upstream.json")); print("ghcr.io/%s:%s@%s" % (p["repo"], p["version"], p["index_digest"]))')
max_mb=${MAX_MB:-50}
name=ha-matter-lite-smoke
data=$(mktemp -d)
cleanup() {
  docker logs "$name" 2>&1 | tail -40 || true
  docker rm -f "$name" >/dev/null 2>&1 || true
  docker network rm "$name" >/dev/null 2>&1 || true
  sudo rm -rf "$data"
}
trap cleanup EXIT

sudo chown 65532:65532 "$data"
sudo chmod 700 "$data"
docker network create --ipv6 --subnet fd00:6d6c::/64 "$name" >/dev/null
# LISTEN_ADDRESS differs from the app on purpose: loopback inside a bridged container cannot be reached from here.
start() {
  docker run -d --name "$name" --network "$name" --memory 128m -p 127.0.0.1:5580:5580 -v "$data:/config" \
    -e STORAGE_PATH=/config -e LISTEN_ADDRESS=0.0.0.0:5580 -e DISABLE_BLUETOOTH=true -e LOG_LEVEL=info "$image" >/dev/null
  for _ in $(seq 20); do curl -fsS -m 3 http://127.0.0.1:5580/health && echo && return; sleep 1; done
  echo "server did not become healthy"; return 1
}

start
first=$(python3 scripts/smoke_client.py)
docker stop -t 15 "$name" >/dev/null && docker rm "$name" >/dev/null
start
second=$(python3 scripts/smoke_client.py)
echo "$first / $second"
[ "$first" = "$second" ] || { echo "the fabric changed after a restart: storage is not kept"; exit 1; }

pid=$(docker inspect -f '{{.State.Pid}}' "$name")
rss=$(awk '/VmRSS/ {print int($2/1024)}' "/proc/$pid/status")
echo "memory: ${rss} MB (limit ${max_mb})"
[ "$rss" -gt 0 ] && [ "$rss" -le "$max_mb" ]
