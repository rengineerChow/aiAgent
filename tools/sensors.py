import json
import os
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any

SENSORS_API_URL = os.environ.get("SENSORS_API_URL", "https://shence.ddramas.com")
SENSORS_PROJECT = os.environ.get("SENSORS_PROJECT", "HWD")
SENSORS_API_KEY = os.environ.get("SENSORS_API_KEY", "")

_SEGMENTATION_PATH = "/api/v3/analytics/v1/model/segmentation/report"


def _post(path: str, payload: dict) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{SENSORS_API_URL}{path}",
        data=data,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "sensorsdata-project": SENSORS_PROJECT,
            "api-key": SENSORS_API_KEY,
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))


def query_metrics(
    event_names: list[str],
    aggregators: list[str],
    from_date: str,
    to_date: str,
    metric_names: list[str] | None = None,
) -> dict[str, Any]:
    """
    查询神策事件分析指标。

    Args:
        event_names:   事件名列表，如 ["vactive", "appLaunch"]
        aggregators:   聚合方式列表，与 event_names 一一对应，
                       可选值: "unique"（去重人数）/ "general"（总次数）
        from_date:     开始日期 YYYY-MM-DD
        to_date:       结束日期 YYYY-MM-DD
        metric_names:  指标自定义名称列表（可选，默认用事件名）

    Returns:
        dict，key 为指标名称，value 为数值
    """
    if len(event_names) != len(aggregators):
        return {"error": "event_names 与 aggregators 长度不一致"}

    names = metric_names or event_names
    measures = [
        {"event_name": e, "aggregator": a, "name": n}
        for e, a, n in zip(event_names, aggregators, names)
    ]

    payload = {
        "from_date": from_date,
        "to_date": to_date,
        "unit": "DAY",
        "rollup": True,
        "sampling_factor": 64,
        "measures": measures,
    }

    try:
        resp = _post(_SEGMENTATION_PATH, payload)
        if resp.get("code") != "SUCCESS":
            return {"error": resp.get("message", "查询失败")}

        cols = list(resp["data"]["metadata_columns"].keys())
        row = resp["data"]["detail_rows"][0] if resp["data"]["detail_rows"] else []
        result = {}
        for i, col in enumerate(cols):
            if col != "date" and i < len(row):
                result[col] = row[i] or 0
        return result
    except Exception as e:
        return {"error": str(e)}


def query_metrics_batch(queries: list[dict]) -> dict[str, Any]:
    """
    并发批量查询多组指标，合并结果返回。

    Args:
        queries: 列表，每项格式同 query_metrics 参数 dict:
                 {"event_names": [...], "aggregators": [...],
                  "from_date": "...", "to_date": "...", "metric_names": [...]}

    Returns:
        合并后的 dict，所有指标 key-value
    """
    merged = {}
    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {executor.submit(query_metrics, **q): q for q in queries}
        for future in as_completed(futures):
            result = future.result()
            merged.update(result)
    return merged
