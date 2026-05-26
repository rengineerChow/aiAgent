#!/bin/bash
set -e

PROJECT_DIR="$HOME/project/aiAgent"
AGENT_DIR="$HOME/Library/LaunchAgents"
VENV="$PROJECT_DIR/.venv"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  HWD AI Agent 部署脚本"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

if [ ! -f "$PROJECT_DIR/config.env" ]; then
    echo "❌ 未找到 config.env，请先复制并填写："
    echo "   cp $PROJECT_DIR/config.env $PROJECT_DIR/.env"
    exit 1
fi

if [ ! -f "$PROJECT_DIR/.env" ]; then
    echo "⚠️  未找到 .env，自动从 config.env 复制，请记得填写真实值"
    cp "$PROJECT_DIR/config.env" "$PROJECT_DIR/.env"
fi

echo ""
echo "▶ 创建目录"
mkdir -p "$PROJECT_DIR/reports" "$PROJECT_DIR/logs"

echo "▶ 创建 Python 虚拟环境"
python3 -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r "$PROJECT_DIR/requirements.txt"
echo "  已安装依赖: $(cat $PROJECT_DIR/requirements.txt)"

echo "▶ 安装 LaunchAgent"
cp "$PROJECT_DIR/launchagents/com.drama.ai-daily-report.plist" "$AGENT_DIR/"
cp "$PROJECT_DIR/launchagents/com.drama.ai-http-server.plist"  "$AGENT_DIR/"

launchctl unload "$AGENT_DIR/com.drama.ai-http-server.plist"  2>/dev/null || true
launchctl unload "$AGENT_DIR/com.drama.ai-daily-report.plist" 2>/dev/null || true

launchctl load "$AGENT_DIR/com.drama.ai-http-server.plist"
launchctl load "$AGENT_DIR/com.drama.ai-daily-report.plist"

echo ""
echo "▶ 防止系统休眠（需要密码）"
sudo pmset -a sleep 0 displaysleep 10 2>/dev/null || echo "  跳过（手动设置：系统设置 → 节能 → 关闭休眠）"

echo ""
echo "▶ 立即测试运行"
source "$PROJECT_DIR/.env" 2>/dev/null || true
export $(grep -v '^#' "$PROJECT_DIR/.env" | xargs) 2>/dev/null || true
"$VENV/bin/python3" "$PROJECT_DIR/scheduler.py" daily_report

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
INTERNAL_IP=$(grep INTERNAL_IP "$PROJECT_DIR/.env" | cut -d= -f2)
HTTP_PORT=$(grep HTTP_PORT "$PROJECT_DIR/.env" | cut -d= -f2)
echo "✅ 部署完成！"
echo ""
echo "  定时任务：每天 09:30 自动执行"
echo "  报告地址：http://${INTERNAL_IP:-127.0.0.1}:${HTTP_PORT:-8888}/"
echo "  日志路径：$PROJECT_DIR/logs/"
echo ""
echo "  常用命令："
echo "    手动触发：cd $PROJECT_DIR && .venv/bin/python3 scheduler.py daily_report"
echo "    查看日志：tail -f $PROJECT_DIR/logs/agent.log"
echo "    查看任务：launchctl list | grep drama"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
