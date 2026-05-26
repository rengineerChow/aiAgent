#!/usr/bin/env bash
set -euo pipefail
LAUNCH_DIR="$HOME/Library/LaunchAgents"
for label in com.drama.ai-daily-report com.drama.ai-http-server; do
    launchctl unload "$LAUNCH_DIR/${label}.plist" 2>/dev/null || true
    rm -f "$LAUNCH_DIR/${label}.plist"
    echo "✓ 已卸载 ${label}"
done
echo "完成。日志和报告文件保留在项目目录中。"
