#!/usr/bin/env bash
# M13 on API models (docs/prereg/m13_amendment1_api_20261128.md). Keys from .env (gitignored, chmod 600):
#   ANTHROPIC_API_KEY=...   GEMINI_API_KEY=...
#   nohup ./src/run_colab_m13_api.sh claude >> logs/m13_claude.log 2>&1 &
#   nohup ./src/run_colab_m13_api.sh gemini >> logs/m13_gemini.log 2>&1 &
# Resumable (skips finished windows). No GPU: runs alongside the GPU queue.
set -u
cd "$(dirname "$0")/.."
[ -r .env ] && { set -a; . ./.env; set +a; }
case "${1:-}" in
  claude) M=claude-opus-4-5-20251101 ;;
  gemini) M=gemini-3.1-flash-lite ;;
  gpt54) M=gpt-5.4-2026-03-05 ;;   # amendment 2 (docs/prereg/m13_amendment2_openai_20261129.md); OPENAI_API_KEY in .env
  gpt41) M=gpt-4.1-2025-04-14 ;;
  *) echo "usage: $0 claude|gemini|gpt54|gpt41" >&2; exit 1 ;;
esac
echo "=== $(date -u +%FT%TZ) M13 $M"
python -I src/m13_most_copied.py run --model "$M"
python -I src/m13_most_copied.py summary > /dev/null
N=$(wc -l < "results/m13_most_copied_${M}.jsonl")
if [ "$N" -ge 104 ]; then echo "=== $(date -u +%FT%TZ) M13 $M done"; else echo "=== $(date -u +%FT%TZ) M13 $M stopped, incomplete ($N/104 windows): rerun to resume"; fi
