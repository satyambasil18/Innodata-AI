#!/usr/bin/env bash
# Official Harbor validation (needs Docker). Writes logs to evidence/harbor/.
# For every task: nop agent must score 0.0, oracle agent must score 1.0.
set -euo pipefail
pip install "harbor==0.25.*" >/dev/null
mkdir -p evidence/harbor
for t in tasks/*/; do
  n=$(basename "$t")
  harbor run -p "$t" -a nop    -k 1 -o "evidence/harbor/$n-nop"    --no-delete -y
  harbor run -p "$t" -a oracle -k 1 -o "evidence/harbor/$n-oracle" --no-delete -y
done
echo "done - check reward in evidence/harbor/*/**/verifier/reward.txt"
