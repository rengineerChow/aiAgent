import json
import os
import urllib.request

DINGTALK_WEBHOOK = os.environ.get("DINGTALK_WEBHOOK", "")


def send_markdown(title: str, content: str) -> dict:
    """
    向钉钉群发送 Markdown 消息。

    Args:
        title:   消息标题（钉钉通知栏显示）
        content: Markdown 正文，支持标题/表格/加粗/链接

    Returns:
        {"success": True} 或 {"success": False, "error": "..."}
    """
    if not DINGTALK_WEBHOOK:
        return {"success": False, "error": "DINGTALK_WEBHOOK 未配置"}

    payload = {
        "msgtype": "markdown",
        "markdown": {"title": title, "text": content},
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        DINGTALK_WEBHOOK,
        data=data,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            result = json.loads(resp.read())
            if result.get("errcode") == 0:
                return {"success": True}
            return {"success": False, "error": result.get("errmsg", str(result))}
    except Exception as e:
        return {"success": False, "error": str(e)}
