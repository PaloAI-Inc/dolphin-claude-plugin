#!/usr/bin/env bash
set -euo pipefail

# One-command Sealed Benchmark v4 evaluation pipeline for frozen Dolphin v3.0 candidate.
# Usage:
#   ./run_dolphin_v4_pipeline.sh <orca_worktree_path> <dolphin_skill_md_path> [port]

WORKTREE="${1:?Pass Orca worktree path}"
SKILL_MD="${2:?Pass Dolphin SKILL.md path}"
PORT="${3:-18775}"

V4_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_PY="${WORKTREE}/.venv/bin/python"
if [[ ! -x "$VENV_PY" ]]; then
  echo "ERROR: Missing Django virtualenv python at $VENV_PY" >&2
  exit 1
fi

echo "=== [1/9] Verifying Sealed v4 SHA-256 Lock & 96 Deterministic Oracles ==="
python3 "$V4_DIR/verify_oracles.py"
python3 - "$V4_DIR/LOCK.json" "$V4_DIR" << 'PY'
import hashlib, json, sys
from pathlib import Path
lock = json.loads(Path(sys.argv[1]).read_text())
root = Path(sys.argv[2])
bad = []
for rel, exp in lock["v4_sealed_sha256"].items():
    p = root / rel
    h = hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING"
    if h != exp:
        bad.append((rel, exp, h))
assert not bad, f"LOCK VIOLATION: {bad}"
print(f"LOCK OK: {len(lock['v4_sealed_sha256'])} sealed v4 files verified byte-for-byte.")
PY

echo "=== [2/9] Booting Sealed v4 Local MCP Server on port $PORT ==="
"$VENV_PY" "$V4_DIR/bench_v4_mcp_server.py" \
  --worktree "$WORKTREE" \
  --port "$PORT" \
  --db-path "$V4_DIR/bench_v4_dolphin.sqlite3" \
  --manifest-out "$V4_DIR/server_manifest.json" \
  > "$V4_DIR/mcp_server.log" 2>&1 &
MCP_PID=$!
trap 'kill "$MCP_PID" 2>/dev/null || true' EXIT

for _ in $(seq 1 40); do
  if curl -sf "http://127.0.0.1:${PORT}/health" > /dev/null; then
    echo "MCP HEALTH: $(curl -sf "http://127.0.0.1:${PORT}/health")"
    break
  fi
  sleep 0.5
done
curl -sf "http://127.0.0.1:${PORT}/health" > /dev/null

echo "=== [3/9] Running All Missing Arms (Raw/JS Remaining + Pristine First-Shot Dolphin v3.0) across N=24 + V4-OPS1..2 ==="
python3 -u "$V4_DIR/run_v4.py" \
  --arms raw_opus janestreet dolphin \
  --dolphin-skill "$SKILL_MD" \
  --manifest "$V4_DIR/server_manifest.json" \
  --out-dir "$V4_DIR/results" \
  --ops --ops-seeds s1 s2 s3 \
  --merge-into-existing --skip-existing \
  --workers 3

echo "=== [4/9] Running Arm-Agnostic Evaluator + Dual-Provider AB/BA + Strong 3-Way Blinding ==="
python3 -u "$V4_DIR/eval_v4.py" \
  --results-dir "$V4_DIR/results" \
  --arms raw_opus janestreet dolphin \
  --out "$V4_DIR/results/v4_scorecard_full.json"

echo "=== [5/9] Running Independent TRUE Non-Cumulative JSONL Cost Audit ==="
python3 "$V4_DIR/../audit_v4_jsonl_cost.py" \
  --results-dir "$V4_DIR/results" \
  --arms raw_opus janestreet dolphin \
  --out "$V4_DIR/results/v4_true_jsonl_cost.json"

echo "=== [6/9] Rendering Unblinded Post-Freeze Markdown Report & Chart Summary JSON ==="
python3 "$V4_DIR/render_v4_report.py" \
  --scorecard "$V4_DIR/results/v4_scorecard_full.json" \
  --out "$V4_DIR/results/v4_report.md" \
  --unblinded
python3 "$V4_DIR/../write_v4_chart_summary.py" \
  --scorecard "$V4_DIR/results/v4_scorecard_full.json" \
  --out "$V4_DIR/../v4_chart_summary.json"

echo "=== [7/9] Running Automated Victory Contract Gate Checker (Zone 2 + Zone 3) ==="
python3 "$V4_DIR/check_gates_v4.py" \
  --v3-scorecard "$V4_DIR/../frozen_v3_run/results/v3_3seed_scorecard.json" \
  --v4-scorecard "$V4_DIR/results/v4_scorecard_full.json" \
  --lock "$V4_DIR/LOCK.json" \
  --json-out "$V4_DIR/results/v4_gates_verdict.json" || true

echo "=== [8/9] Building Master Final Verifier Verdict Report ==="
ORCA_SHA="$(git -C "$WORKTREE" rev-parse HEAD)"
python3 "$V4_DIR/build_final_verdict.py" \
  --rc-label "v3.0-rc3" \
  --orca-sha "$ORCA_SHA" \
  --v3-scorecard "$V4_DIR/../frozen_v3_run/results/v3_3seed_scorecard.json" \
  --v4-scorecard "$V4_DIR/results/v4_scorecard_full.json" \
  --lock "$V4_DIR/LOCK.json" \
  --g11-clean \
  --out "$V4_DIR/../final_verifier_verdict.md"

echo "=== [9/9] Formatting Zero-Manual-Copy Board Verdict ==="
python3 "$V4_DIR/../format_board_verdict.py" \
  --v4-scorecard "$V4_DIR/results/v4_scorecard_full.json" \
  --v4-jsonl "$V4_DIR/results/v4_true_jsonl_cost.json" \
  --gates-json "$V4_DIR/results/v4_gates_verdict.json" \
  --lock "$V4_DIR/LOCK.json" \
  --orca-sha "$ORCA_SHA" \
  --verdict-md "$V4_DIR/../final_verifier_verdict.md" \
  --chart-json "$V4_DIR/../v4_chart_summary.json" \
  > "$V4_DIR/results/board_verdict_post.txt"
echo "PIPELINE_COMPLETE"
