#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
#  HWD AI 日报 · 一键部署脚本
#  用法：bash setup.sh [--skip-test]
# ─────────────────────────────────────────────────────────────
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV="$PROJECT_DIR/.venv"
LAUNCH_DIR="$HOME/Library/LaunchAgents"
MCP_DIR="$PROJECT_DIR/mcp/sensors"
ENV_FILE="$PROJECT_DIR/.env"
SKIP_TEST="${1:-}"

# ── 颜色 ──────────────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'
info()    { echo -e "${CYAN}▶ $*${NC}"; }
success() { echo -e "${GREEN}✓ $*${NC}"; }
warn()    { echo -e "${YELLOW}⚠ $*${NC}"; }
die()     { echo -e "${RED}✗ $*${NC}" >&2; exit 1; }

echo -e "${BOLD}"
echo "╔══════════════════════════════════════════╗"
echo "║      HWD AI 日报 · 一键部署              ║"
echo "╚══════════════════════════════════════════╝"
echo -e "${NC}"

# ── 1. 系统依赖检查 ──────────────────────────────────────────
info "检查系统依赖"
command -v python3 >/dev/null || die "需要 Python 3.11+，请先安装：https://python.org"
command -v node    >/dev/null || die "需要 Node.js 18+，请先安装：https://nodejs.org"
PY_VER=$(python3 -c 'import sys; print(sys.version_info[:2] >= (3,11))')
[[ "$PY_VER" == "True" ]] || die "Python 版本需 >= 3.11（当前：$(python3 --version)）"
success "Python $(python3 --version | cut -d' ' -f2)，Node $(node --version)"

# ── 2. .env 配置 ──────────────────────────────────────────────
info "检查 .env 配置"
if [[ ! -f "$ENV_FILE" ]]; then
    cp "$PROJECT_DIR/config.env" "$ENV_FILE"
    warn ".env 已从模板创建，请填写以下必填项后重新运行脚本："
    echo ""
    echo -e "  ${YELLOW}SENSORS_API_KEY${NC}  → 神策 API Token"
    echo -e "  ${YELLOW}GEMINI_API_KEY${NC}   → https://aistudio.google.com/app/apikey（免费）"
    echo -e "  ${YELLOW}DINGTALK_WEBHOOK${NC} → 钉钉机器人 Webhook URL"
    echo -e "  ${YELLOW}INTERNAL_IP${NC}      → 本机内网 IP（$(ipconfig getifaddr en0 2>/dev/null || echo '请手动填写')）"
    echo ""
    echo -e "  编辑：${CYAN}vi $ENV_FILE${NC}"
    exit 1
fi

# 校验必填项
set -a; source "$ENV_FILE"; set +a
[[ -n "${SENSORS_API_KEY:-}" ]] || die "SENSORS_API_KEY 未填写，请编辑 $ENV_FILE"
[[ -n "${GEMINI_API_KEY:-}"  ]] || die "GEMINI_API_KEY 未填写，请编辑 $ENV_FILE"
success ".env 配置完整"

# 自动填充 INTERNAL_IP（如果还是默认值）
CURRENT_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || echo "127.0.0.1")
if grep -q "INTERNAL_IP=192.168.1.100" "$ENV_FILE" 2>/dev/null || grep -q "INTERNAL_IP=$" "$ENV_FILE" 2>/dev/null; then
    sed -i '' "s|INTERNAL_IP=.*|INTERNAL_IP=${CURRENT_IP}|" "$ENV_FILE"
    warn "INTERNAL_IP 已自动设为 ${CURRENT_IP}，如不正确请手动修改 .env"
fi
set -a; source "$ENV_FILE"; set +a

# ── 3. 创建目录 ───────────────────────────────────────────────
info "创建项目目录"
mkdir -p "$PROJECT_DIR/reports" "$PROJECT_DIR/logs" "$MCP_DIR"
success "目录就绪"

# ── 4. 神策 MCP Server ────────────────────────────────────────
info "配置神策 MCP Server"

# 优先使用项目内 mcp/sensors；其次使用 ~/.config/opencode 下已有安装
SYSTEM_MCP_DIST="$HOME/.config/opencode/SensorsMCPServer/dist/index.js"

if [[ -f "$MCP_DIR/dist/index.js" ]]; then
    success "使用项目内 MCP Server：$MCP_DIR/dist/index.js"
    MCP_PATH="$MCP_DIR/dist/index.js"

elif [[ -f "$SYSTEM_MCP_DIST" ]]; then
    warn "未找到项目内 MCP，将使用系统路径：$SYSTEM_MCP_DIST"
    warn "建议把 MCP Server 纳入项目管理（见下方说明）"
    MCP_PATH="$SYSTEM_MCP_DIST"

elif [[ -f "$MCP_DIR/package.json" ]]; then
    info "  构建项目内 MCP Server..."
    (cd "$MCP_DIR" && npm install --silent && npm run build --silent)
    MCP_PATH="$MCP_DIR/dist/index.js"
    success "MCP Server 构建完成"

else
    echo ""
    warn "未找到神策 MCP Server，请选择安装方式："
    echo ""
    echo -e "  ${BOLD}方式 A（推荐）：把 MCP 源码放入项目${NC}"
    echo "    将 SensorsMCPServer 源码复制到："
    echo "    $MCP_DIR/"
    echo "    再重新运行 setup.sh"
    echo ""
    echo -e "  ${BOLD}方式 B：指定已有路径${NC}"
    echo "    在 .env 中添加："
    echo "    SENSORS_MCP_PATH=/your/path/to/SensorsMCPServer/dist/index.js"
    echo "    再重新运行 setup.sh"
    echo ""

    if [[ -n "${SENSORS_MCP_PATH:-}" && -f "$SENSORS_MCP_PATH" ]]; then
        MCP_PATH="$SENSORS_MCP_PATH"
        success "使用 .env 中指定的 MCP 路径：$MCP_PATH"
    else
        die "请先配置 MCP Server 后重新运行"
    fi
fi

# 将最终路径写回 .env（幂等）
if grep -q '^SENSORS_MCP_PATH=' "$ENV_FILE" 2>/dev/null; then
    sed -i '' "s|^SENSORS_MCP_PATH=.*|SENSORS_MCP_PATH=${MCP_PATH}|" "$ENV_FILE"
else
    echo "SENSORS_MCP_PATH=${MCP_PATH}" >> "$ENV_FILE"
fi
success "MCP 路径：$MCP_PATH"

# ── 5. Python 虚拟环境 ────────────────────────────────────────
info "安装 Python 依赖"
if [[ ! -f "$VENV/bin/python3" ]]; then
    python3 -m venv "$VENV"
fi
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r "$PROJECT_DIR/requirements.txt"
success "Python 依赖安装完成"

# ── 6. 生成 LaunchAgent plist（动态路径）─────────────────────
info "注册 LaunchAgent"
mkdir -p "$LAUNCH_DIR"

generate_plist() {
    local label="$1" program="$2" args="$3"
    local run_at_load="$4" keep_alive="$5"
    local log_prefix="$PROJECT_DIR/logs/${label##*.}"

    cat > "$LAUNCH_DIR/${label}.plist" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>${label}</string>

    <key>ProgramArguments</key>
    <array>
        <string>${program}</string>
        ${args}
    </array>

    <key>WorkingDirectory</key>
    <string>${PROJECT_DIR}</string>

    <key>EnvironmentVariables</key>
    <dict>
        <key>GOOGLE_API_KEY</key>
        <string>${GEMINI_API_KEY}</string>
    </dict>

    <key>RunAtLoad</key>
    <${run_at_load}/>
    <key>KeepAlive</key>
    <${keep_alive}/>

    <key>StandardOutPath</key>
    <string>${log_prefix}.log</string>
    <key>StandardErrorPath</key>
    <string>${log_prefix}.err</string>
</dict>
</plist>
EOF
}

generate_plist \
    "com.drama.ai-daily-report" \
    "$VENV/bin/python3" \
    "<string>$PROJECT_DIR/scheduler.py</string>
        <string>daily_report</string>" \
    "false" "false"

# 在 daily-report plist 中插入定时配置
python3 - << PYEOF
import re, pathlib
p = pathlib.Path("$LAUNCH_DIR/com.drama.ai-daily-report.plist")
content = p.read_text()
schedule = """
    <key>StartCalendarInterval</key>
    <dict>
        <key>Hour</key>
        <integer>9</integer>
        <key>Minute</key>
        <integer>30</integer>
    </dict>
"""
content = content.replace("<key>RunAtLoad</key>", schedule + "    <key>RunAtLoad</key>")
p.write_text(content)
PYEOF

generate_plist \
    "com.drama.ai-http-server" \
    "$VENV/bin/python3" \
    "<string>$PROJECT_DIR/http_server.py</string>" \
    "true" "true"

for label in com.drama.ai-daily-report com.drama.ai-http-server; do
    launchctl unload "$LAUNCH_DIR/${label}.plist" 2>/dev/null || true
    launchctl load   "$LAUNCH_DIR/${label}.plist"
done
success "LaunchAgent 注册完成（定时 09:30 / HTTP 服务开机自启）"

# ── 7. 防休眠 ─────────────────────────────────────────────────
info "配置防休眠"
sudo pmset -a sleep 0 displaysleep 10 2>/dev/null \
    && success "已关闭系统休眠" \
    || warn "跳过（请手动：系统设置 → 节能 → 防止进入睡眠）"

# ── 8. 烟雾测试 ───────────────────────────────────────────────
if [[ "$SKIP_TEST" != "--skip-test" ]]; then
    info "运行烟雾测试（生成昨日报告）..."
    export $(grep -v '^#' "$ENV_FILE" | xargs)
    export GOOGLE_API_KEY="$GEMINI_API_KEY"
    "$VENV/bin/python3" "$PROJECT_DIR/scheduler.py" daily_report \
        && success "测试报告生成成功" \
        || warn "测试未通过，请查看日志：$PROJECT_DIR/logs/"
fi

# ── 完成 ──────────────────────────────────────────────────────
HTTP_PORT="${HTTP_PORT:-8888}"
INTERNAL_IP="${INTERNAL_IP:-127.0.0.1}"
echo ""
echo -e "${GREEN}${BOLD}"
echo "╔══════════════════════════════════════════╗"
echo "║           ✅ 部署完成                    ║"
echo "╚══════════════════════════════════════════╝"
echo -e "${NC}"
echo -e "  定时任务    每天 ${BOLD}09:30${NC} 自动执行"
echo -e "  报告地址    ${CYAN}http://${INTERNAL_IP}:${HTTP_PORT}/${NC}"
echo -e "  MCP Server  ${MCP_PATH}"
echo -e "  日志路径    ${PROJECT_DIR}/logs/"
echo ""
echo -e "  ${BOLD}常用命令：${NC}"
echo -e "  手动触发    ${CYAN}cd $PROJECT_DIR && bash run.sh${NC}"
echo -e "  查看日志    ${CYAN}tail -f $PROJECT_DIR/logs/ai-daily-report.log${NC}"
echo -e "  任务状态    ${CYAN}launchctl list | grep drama${NC}"
echo -e "  卸载任务    ${CYAN}bash $PROJECT_DIR/uninstall.sh${NC}"
echo ""
