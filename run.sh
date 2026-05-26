#!/usr/bin/env bash
set -euo pipefail
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export $(grep -v '^#' "$PROJECT_DIR/.env" | xargs)
export GOOGLE_API_KEY="$GEMINI_API_KEY"
echo "▶ 手动触发日报生成..."
"$PROJECT_DIR/.venv/bin/python3" "$PROJECT_DIR/scheduler.py" daily_report
