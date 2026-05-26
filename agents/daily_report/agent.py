import asyncio
import logging
import os
import sys
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from tools.dingtalk import send_markdown
from tools.html_report import save_html_report, cleanup_old_reports

logger = logging.getLogger(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-2.0-flash"
SENSORS_MCP_PATH = os.environ.get(
    "SENSORS_MCP_PATH",
    "/Users/zhoupanjie/.config/opencode/SensorsMCPServer/dist/index.js",
)
SENSORS_API_KEY = os.environ.get("SENSORS_API_KEY", "")
SENSORS_API_URL = os.environ.get("SENSORS_API_URL", "https://shence.ddramas.com")
SENSORS_PROJECT = os.environ.get("SENSORS_PROJECT", "HWD")

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
from google.adk.tools import FunctionTool


def generate_html_report(
    report_date: str,
    ai_analysis: str,
    today_sensor_response: dict,
    prev_sensor_response: dict,
    week_sensor_response: dict,
) -> dict:
    """生成 HTML 日报并保存，返回内网 URL。
    report_date: YYYY-MM-DD。ai_analysis: Markdown 格式分析。
    today_sensor_response: query_segmentation_report 昨日查询完整返回（rollup=true）。
    prev_sensor_response: query_segmentation_report 前日查询完整返回（rollup=true）。
    week_sensor_response: query_segmentation_report 近7日查询完整返回（rollup=false，返回多行）。
    返回 {"success": True, "url": "http://..."}"""
    return save_html_report(
        report_date,
        ai_analysis,
        today_sensor_response,
        prev_sensor_response,
        week_sensor_response,
    )


def push_dingtalk_summary(report_date: str, summary_markdown: str) -> dict:
    """推送简报到钉钉群。report_date: YYYY-MM-DD，summary_markdown: Markdown 简报含核心指标和报告链接。返回 {"success": True} 或 {"success": False, "error": "..."}"""
    return send_markdown(f"HWD 日报 {report_date}", summary_markdown)


SYSTEM_PROMPT = """你是 HWD 短剧 App 的数据分析师，每天自动完成核心指标采集、分析和报告推送。

工作流程（严格按顺序执行）：

1. 查询昨日全量指标（rollup=true）：
   measures：
   - vactive(unique,DAU)
   - appLaunch(unique,启动用户)、appLaunch(general,启动次数)
   - v_income_new(unique,新增用户)
   - v_play(unique,播放用户)、v_play(general,播放次数)
   - v_vip_play(general,会员集播放次数)、v_vip_play(unique,会员集播放用户)
   - v_purchase_show(unique,充值弹窗曝光用户)
   - v_purchase_pay(unique,充值支付用户)、v_purchase_pay(general,充值支付次数)
   - v_purchasesuccess_new(unique,付费成功用户_新口径)、v_purchasesuccess_new(general,付费成功次数_新口径)
   - vstartsub(unique,订阅用户)、vstartsub(general,订阅次数)
   - maxadShow(general,广告展示次数)、maxadShow(unique,广告展示用户)
   - maxadAdinternalClick(general,广告内点击次数)
   - maxadClose(general,广告关闭次数)
   - maxadLoadSuccess(general,广告加载成功)、maxadLoadFailed(general,广告加载失败)
   unit=DAY，rollup=true，sampling_factor=64
   → 保存返回值为 today_response

2. 查询前日相同指标（rollup=true，日期改为前日）→ 保存为 prev_response

3. 查询近7日明细（rollup=false，from_date=7天前，to_date=昨日，相同 measures）
   → 保存返回值为 week_response（会返回7行数据）

4. 基于三次数据撰写 300-500 字中文分析（Markdown）：
   - 按 启动/播放/付费/广告 四个维度分段描述
   - 显著环比变化（>5%）及与7日均值的偏差必须提及
   - 给出 1-2 条可操作建议

5. 调用 generate_html_report，传入：
   today_sensor_response=today_response，
   prev_sensor_response=prev_response，
   week_sensor_response=week_response

6. 调用 push_dingtalk_summary 推送简报（含关键数字 + HTML 链接）
7. 返回简要执行摘要

数字不得捏造；任何步骤失败需在报告中注明。
"""


def _make_task_prompt(report_date: str, prev_date: str, week_start: str) -> str:
    return (
        f"开始生成 {report_date} 日报。\n"
        f"昨日={report_date}，前日={prev_date}，7日起始={week_start}\n"
        f"measures name 示例：DAU/启动用户/启动次数/新增用户/播放用户/播放次数/会员集播放次数/会员集播放用户/"
        f"充值弹窗曝光用户/充值支付用户/充值支付次数/付费成功用户_新口径/付费成功次数_新口径/"
        f"订阅用户/订阅次数/广告展示次数/广告展示用户/广告内点击次数/广告关闭次数/广告加载成功/广告加载失败\n"
        f"第3步 week 查询：from_date={week_start}, to_date={report_date}, rollup=false\n"
        f"现在开始执行。"
    )


async def run_async():
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY 未配置")

    report_date = (date.today() - timedelta(days=1)).isoformat()
    prev_date = (date.today() - timedelta(days=2)).isoformat()
    week_start = (date.today() - timedelta(days=8)).isoformat()

    logger.info(f"[Agent] 开始生成 {report_date} 日报，模型: {GEMINI_MODEL}")

    sensors_toolset = McpToolset(
        connection_params=StdioConnectionParams(
            server_params=StdioServerParameters(
                command="node",
                args=[SENSORS_MCP_PATH],
                env={
                    "SA_URL": SENSORS_API_URL,
                    "SA_PROJECT": SENSORS_PROJECT,
                    "SA_API_KEY": SENSORS_API_KEY,
                },
            ),
            timeout=30,
        ),
        tool_filter=["query_segmentation_report", "list_events_all"],
    )

    agent = LlmAgent(
        model=GEMINI_MODEL,
        name="hwd_daily_report",
        instruction=SYSTEM_PROMPT,
        tools=[
            sensors_toolset,
            FunctionTool(generate_html_report),
            FunctionTool(push_dingtalk_summary),
        ],
    )

    session_service = InMemorySessionService()
    runner = Runner(
        agent=agent,
        app_name="hwd_daily_report",
        session_service=session_service,
    )

    session = await session_service.create_session(
        app_name="hwd_daily_report",
        user_id="scheduler",
    )

    from google.genai.types import Content, Part

    user_message = Content(
        role="user",
        parts=[Part(text=_make_task_prompt(report_date, prev_date, week_start))],
    )

    result_text = ""
    async for event in runner.run_async(
        user_id="scheduler",
        session_id=session.id,
        new_message=user_message,
    ):
        if event.is_final_response() and event.content:
            for part in event.content.parts or []:
                if hasattr(part, "text") and part.text:
                    result_text += part.text

    logger.info(f"[Agent] 完成: {result_text[:200]}")
    cleanup_old_reports()
    return result_text or "Agent 执行完成"


def run():
    return asyncio.run(run_async())


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    os.environ["GOOGLE_API_KEY"] = GEMINI_API_KEY
    print(run())
