import os
import re
from datetime import date, timedelta
from pathlib import Path

REPORTS_DIR = Path(__file__).parent.parent / "reports"
INTERNAL_IP = os.environ.get("INTERNAL_IP", "127.0.0.1")
HTTP_PORT = int(os.environ.get("HTTP_PORT", "8888"))


def _fmt(n: float) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.2f}M"
    if n >= 10_000:
        return f"{n / 1_000:.1f}K"
    if n >= 1_000:
        return f"{n / 1_000:.2f}K"
    return str(int(n))


def _pct(n: float, d: float, decimal: int = 1) -> str:
    return f"{round(n / d * 100, decimal)}%" if d else "—"


def _badge(curr: float, ref: float, good: str = "up") -> str:
    if not ref:
        return '<span class="badge neutral">—</span>'
    delta = (curr - ref) / ref * 100
    positive = delta > 0
    is_good = (good == "up" and positive) or (good == "down" and not positive)
    abs_d = abs(delta)
    if abs_d < 0.5:
        return f'<span class="badge neutral">≈ {delta:+.1f}%</span>'
    if is_good:
        arrow = "▲" if positive else "▼"
        return f'<span class="badge green">{arrow} {abs_d:.1f}%</span>'
    if abs_d < 5:
        arrow = "▲" if positive else "▼"
        return f'<span class="badge yellow">{arrow} {abs_d:.1f}%</span>'
    if abs_d < 10:
        arrow = "▲" if positive else "▼"
        return f'<span class="badge orange">{arrow} {abs_d:.1f}%</span>'
    arrow = "▲" if positive else "▼"
    return f'<span class="badge red">{arrow} {abs_d:.1f}%</span>'


def _parse_one(resp: dict) -> dict:
    if not resp or resp.get("code") != "SUCCESS":
        return {}
    data = resp.get("data", {})
    cols = list(data.get("metadata_columns", {}).keys())
    rows = data.get("detail_rows", [])
    if not rows:
        return {}
    row = rows[0]
    return {cols[i]: float(row[i] or 0) for i in range(len(cols)) if cols[i] != "date"}


def _parse_week_avg(resp: dict) -> dict:
    if not resp or resp.get("code") != "SUCCESS":
        return {}
    data = resp.get("data", {})
    cols = list(data.get("metadata_columns", {}).keys())
    rows = data.get("detail_rows", [])
    if not rows:
        return {}
    non_date = [(i, c) for i, c in enumerate(cols) if c != "date"]
    sums = {c: 0.0 for _, c in non_date}
    count = 0
    for row in rows:
        if row:
            count += 1
            for i, c in non_date:
                sums[c] += float(row[i] or 0)
    if not count:
        return {}
    return {c: round(sums[c] / count, 1) for c in sums}


def _g(d: dict, *keys: str) -> float:
    for k in keys:
        v = d.get(k, 0)
        if v:
            return float(v)
    return 0.0


def save_html_report(
    report_date: str,
    ai_analysis: str,
    today_sensor_response: dict,
    prev_sensor_response: dict,
    week_sensor_response: dict,
) -> dict:
    try:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)

        t = _parse_one(today_sensor_response)
        p = _parse_one(prev_sensor_response)
        w = _parse_week_avg(week_sensor_response)

        dau = _g(t, "DAU", "活跃用户")
        dau_p = _g(p, "DAU", "活跃用户")
        dau_w = _g(w, "DAU", "活跃用户")

        new_u = _g(t, "新增用户")
        new_u_p = _g(p, "新增用户")
        new_u_w = _g(w, "新增用户")

        launch_u = _g(t, "启动用户")
        launch_u_p = _g(p, "启动用户")
        launch_u_w = _g(w, "启动用户")

        launch_n = _g(t, "启动次数")
        launch_n_p = _g(p, "启动次数")
        launch_n_w = _g(w, "启动次数")

        play_n = _g(t, "播放次数")
        play_n_p = _g(p, "播放次数")
        play_n_w = _g(w, "播放次数")

        play_u = _g(t, "播放用户")
        play_u_p = _g(p, "播放用户")
        play_u_w = _g(w, "播放用户")

        vip_play_n = _g(t, "会员集播放次数")
        vip_play_n_p = _g(p, "会员集播放次数")
        vip_play_n_w = _g(w, "会员集播放次数")

        vip_play_u = _g(t, "会员集播放用户")
        vip_play_u_p = _g(p, "会员集播放用户")
        vip_play_u_w = _g(w, "会员集播放用户")

        pay_u = _g(t, "付费用户", "充值支付用户")
        pay_u_p = _g(p, "付费用户", "充值支付用户")
        pay_u_w = _g(w, "付费用户", "充值支付用户")

        pay_n = _g(t, "付费次数", "充值支付次数")
        pay_n_p = _g(p, "付费次数", "充值支付次数")
        pay_n_w = _g(w, "付费次数", "充值支付次数")

        pay_show_u = _g(t, "充值弹窗曝光用户")
        pay_show_u_p = _g(p, "充值弹窗曝光用户")
        pay_show_u_w = _g(w, "充值弹窗曝光用户")

        pay_new_n = _g(t, "付费成功次数_新口径")
        pay_new_n_p = _g(p, "付费成功次数_新口径")
        pay_new_n_w = _g(w, "付费成功次数_新口径")

        pay_new_u = _g(t, "付费成功用户_新口径")
        pay_new_u_p = _g(p, "付费成功用户_新口径")
        pay_new_u_w = _g(w, "付费成功用户_新口径")

        sub_u = _g(t, "订阅用户", "开通会员用户")
        sub_u_p = _g(p, "订阅用户", "开通会员用户")
        sub_u_w = _g(w, "订阅用户", "开通会员用户")

        sub_n = _g(t, "订阅次数", "开通会员次数")
        sub_n_p = _g(p, "订阅次数", "开通会员次数")
        sub_n_w = _g(w, "订阅次数", "开通会员次数")

        ad_show = _g(t, "广告展示次数", "广告展示")
        ad_show_p = _g(p, "广告展示次数", "广告展示")
        ad_show_w = _g(w, "广告展示次数", "广告展示")

        ad_show_u = _g(t, "广告展示用户")
        ad_show_u_p = _g(p, "广告展示用户")
        ad_show_u_w = _g(w, "广告展示用户")

        ad_click = _g(t, "广告内点击次数", "广告点击")
        ad_click_p = _g(p, "广告内点击次数", "广告点击")
        ad_click_w = _g(w, "广告内点击次数", "广告点击")

        ad_close = _g(t, "广告关闭次数")
        ad_close_p = _g(p, "广告关闭次数")
        ad_close_w = _g(w, "广告关闭次数")

        ad_load_ok = _g(t, "广告加载成功")
        ad_load_ok_p = _g(p, "广告加载成功")
        ad_load_ok_w = _g(w, "广告加载成功")

        ad_load_fail = _g(t, "广告加载失败")
        ad_load_fail_p = _g(p, "广告加载失败")
        ad_load_fail_w = _g(w, "广告加载失败")

        avg_launch = round(launch_n / launch_u, 1) if launch_u else 0
        avg_launch_p = round(launch_n_p / launch_u_p, 1) if launch_u_p else 0
        avg_launch_w = round(launch_n_w / launch_u_w, 1) if launch_u_w else 0

        avg_play = round(play_n / play_u, 1) if play_u else 0
        avg_play_p = round(play_n_p / play_u_p, 1) if play_u_p else 0
        avg_play_w = round(play_n_w / play_u_w, 1) if play_u_w else 0

        pay_rate = round(pay_u / dau * 100, 2) if dau else 0
        pay_rate_p = round(pay_u_p / dau_p * 100, 2) if dau_p else 0
        pay_rate_w = round(pay_u_w / dau_w * 100, 2) if dau_w else 0

        play_pene = round(play_u / dau * 100, 1) if dau else 0
        play_pene_p = round(play_u_p / dau_p * 100, 1) if dau_p else 0
        play_pene_w = round(play_u_w / dau_w * 100, 1) if dau_w else 0

        ad_ctr = round(ad_click / ad_show * 100, 1) if ad_show else 0
        ad_ctr_p = round(ad_click_p / ad_show_p * 100, 1) if ad_show_p else 0
        ad_ctr_w = round(ad_click_w / ad_show_w * 100, 1) if ad_show_w else 0

        ad_load_total = ad_load_ok + ad_load_fail
        ad_load_rate = (
            round(ad_load_ok / ad_load_total * 100, 1) if ad_load_total else 0
        )
        ad_load_total_p = ad_load_ok_p + ad_load_fail_p
        ad_load_rate_p = (
            round(ad_load_ok_p / ad_load_total_p * 100, 1) if ad_load_total_p else 0
        )
        ad_load_total_w = ad_load_ok_w + ad_load_fail_w
        ad_load_rate_w = (
            round(ad_load_ok_w / ad_load_total_w * 100, 1) if ad_load_total_w else 0
        )

        pay_cvr = round(pay_new_u / pay_show_u * 100, 2) if pay_show_u else 0
        pay_cvr_p = round(pay_new_u_p / pay_show_u_p * 100, 2) if pay_show_u_p else 0
        pay_cvr_w = round(pay_new_u_w / pay_show_u_w * 100, 2) if pay_show_u_w else 0

        md_to_html = re.sub(r"\*\*(.*?)\*\*", r"<strong>\1</strong>", ai_analysis)
        md_to_html = re.sub(r"#{1,3} (.*?)\n", r"<h4>\1</h4>", md_to_html)
        md_to_html = re.sub(r"\n", "<br>", md_to_html)

        alerts = ""
        if sub_u_p and (sub_u - sub_u_p) / sub_u_p < -0.10:
            v = abs(round((sub_u - sub_u_p) / sub_u_p * 100, 1))
            alerts += (
                f'<div class="alert">⚠️ 订阅用户环比下降 {v}%，请排查订阅链路</div>'
            )
        if pay_u_p and (pay_u - pay_u_p) / pay_u_p < -0.08:
            v = abs(round((pay_u - pay_u_p) / pay_u_p * 100, 1))
            alerts += (
                f'<div class="alert">⚠️ 付费用户环比下降 {v}%，请排查付费转化漏斗</div>'
            )

        def row3(label, today_val, prev_val, week_val, fmt_fn=_fmt, good="up"):
            b1 = _badge(
                today_val if isinstance(today_val, float) else 0,
                prev_val if isinstance(prev_val, float) else 0,
                good,
            )
            b2 = _badge(
                today_val if isinstance(today_val, float) else 0,
                week_val if isinstance(week_val, float) else 0,
                good,
            )
            tv = fmt_fn(today_val) if callable(fmt_fn) else str(today_val)
            pv = fmt_fn(prev_val) if callable(fmt_fn) else str(prev_val)
            wv = fmt_fn(week_val) if callable(fmt_fn) else str(week_val)
            return f"<tr><td>{label}</td><td>{tv}</td><td>{b1}</td><td>{pv}</td><td>{wv}</td><td>{b2}</td></tr>"

        def pct_fmt(v):
            return f"{v}%"

        def ratio_fmt(v):
            return str(v)

        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>HWD 日报 {report_date}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:-apple-system,'PingFang SC',sans-serif;background:#f0f2f5;color:#1f2937;font-size:14px}}
.header{{background:linear-gradient(135deg,#0f2744 0%,#0ea5e9 100%);color:#fff;padding:24px 32px}}
.header h1{{font-size:22px;font-weight:700;letter-spacing:.02em}}
.header p{{margin-top:5px;opacity:.75;font-size:13px}}
.container{{max-width:1200px;margin:20px auto;padding:0 16px}}
.ai-card{{background:#fff;border-radius:10px;padding:20px 24px;box-shadow:0 1px 3px rgba(0,0,0,.07);margin-bottom:20px;border-left:4px solid #0ea5e9;line-height:1.85;font-size:14px}}
.ai-card h4{{font-size:14px;font-weight:700;margin:12px 0 4px;color:#1f2937}}
.ai-card .ai-label{{font-size:11px;color:#0ea5e9;font-weight:700;margin-bottom:8px;text-transform:uppercase;letter-spacing:.06em}}
.kpi-grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:20px}}
@media(max-width:900px){{.kpi-grid{{grid-template-columns:repeat(2,1fr)}}}}
.kpi{{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.07)}}
.kpi .dim{{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;margin-bottom:4px}}
.kpi.pay .dim{{color:#8b5cf6}}.kpi.launch .dim{{color:#0ea5e9}}
.kpi.play .dim{{color:#10b981}}.kpi.ad .dim{{color:#f59e0b}}
.kpi .val{{font-size:26px;font-weight:700;color:#111827;line-height:1.2}}
.kpi .sub{{font-size:12px;color:#6b7280;margin-top:5px;display:flex;gap:8px;flex-wrap:wrap;align-items:center}}
.section-title{{font-size:15px;font-weight:700;margin:20px 0 10px;color:#374151;display:flex;align-items:center;gap:8px}}
.section-title .dot{{width:4px;height:18px;border-radius:2px}}
.dot.pay{{background:#8b5cf6}}.dot.launch{{background:#0ea5e9}}
.dot.play{{background:#10b981}}.dot.ad{{background:#f59e0b}}
.dot.summary{{background:#64748b}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.07);margin-bottom:20px;font-size:13px}}
thead th{{background:#f8fafc;font-size:12px;color:#6b7280;font-weight:600;padding:10px 14px;text-align:left;border-bottom:1px solid #e5e7eb;white-space:nowrap}}
thead th.group{{background:#f1f5f9;font-size:11px;text-align:center;color:#94a3b8;letter-spacing:.04em}}
td{{padding:10px 14px;border-bottom:1px solid #f3f4f6;color:#374151}}
tr:last-child td{{border-bottom:none}}
tr:hover td{{background:#fafafa}}
td:first-child{{font-weight:500;color:#1f2937}}
.badge{{display:inline-block;padding:2px 7px;border-radius:20px;font-size:11px;font-weight:600;white-space:nowrap}}
.badge.green{{background:#dcfce7;color:#16a34a}}
.badge.yellow{{background:#fef9c3;color:#ca8a04}}
.badge.orange{{background:#ffedd5;color:#ea580c}}
.badge.red{{background:#fee2e2;color:#dc2626}}
.badge.neutral{{background:#f3f4f6;color:#9ca3af}}
.alert{{background:#fff7ed;border:1px solid #fed7aa;border-radius:8px;padding:12px 16px;margin-bottom:14px;font-size:13px;color:#9a3412}}
.footer{{text-align:center;font-size:11px;color:#9ca3af;padding:20px}}
</style>
</head>
<body>
<div class="header">
  <h1>📊 HWD 短剧 · 核心指标日报</h1>
  <p>统计日期：{
            report_date
        } &nbsp;·&nbsp; 数据来源：神策分析全量采样 &nbsp;·&nbsp; 对比维度：前日 / 近7日均值</p>
</div>
<div class="container">

{alerts}

<div class="section-title">🤖 AI 分析</div>
<div class="ai-card">
  <div class="ai-label">Gemini AI</div>
  {md_to_html}
</div>

<div class="section-title">核心 KPI</div>
<div class="kpi-grid">
  <div class="kpi launch">
    <div class="dim">启动</div>
    <div class="val">{_fmt(dau)}</div>
    <div class="sub"><span>DAU</span>{_badge(dau, dau_p)}<span>vs前日</span>{
            _badge(dau, dau_w)
        }<span>vs7日均</span></div>
  </div>
  <div class="kpi play">
    <div class="dim">播放</div>
    <div class="val">{_fmt(play_n)}</div>
    <div class="sub"><span>总播放次数</span>{
            _badge(play_n, play_n_p)
        }<span>vs前日</span>{_badge(play_n, play_n_w)}<span>vs7日均</span></div>
  </div>
  <div class="kpi pay">
    <div class="dim">付费</div>
    <div class="val">{_fmt(pay_u)}</div>
    <div class="sub"><span>付费用户</span>{_badge(pay_u, pay_u_p)}<span>vs前日</span>{
            _badge(pay_u, pay_u_w)
        }<span>vs7日均</span></div>
  </div>
  <div class="kpi ad">
    <div class="dim">广告</div>
    <div class="val">{_fmt(ad_show)}</div>
    <div class="sub"><span>广告展示</span>{
            _badge(ad_show, ad_show_p)
        }<span>vs前日</span>{_badge(ad_show, ad_show_w)}<span>vs7日均</span></div>
  </div>
</div>

<div class="section-title"><span class="dot summary"></span>总表 · 7日对比</div>
<table>
  <thead>
    <tr>
      <th rowspan="2">指标</th>
      <th rowspan="2">昨日</th>
      <th class="group" colspan="2">vs 前日</th>
      <th rowspan="2">近7日均值</th>
      <th class="group" colspan="2">vs 7日均</th>
    </tr>
    <tr>
      <th class="group">差值</th><th class="group">幅度</th>
      <th class="group">差值</th><th class="group">幅度</th>
    </tr>
  </thead>
  {
            _summary_rows(
                ("DAU 活跃用户", dau, dau_p, dau_w, _fmt, "up"),
                ("新增用户", new_u, new_u_p, new_u_w, _fmt, "up"),
                ("启动次数", launch_n, launch_n_p, launch_n_w, _fmt, "up"),
                ("播放次数", play_n, play_n_p, play_n_w, _fmt, "up"),
                ("播放用户", play_u, play_u_p, play_u_w, _fmt, "up"),
                ("播放渗透率", play_pene, play_pene_p, play_pene_w, pct_fmt, "up"),
                ("付费用户", pay_u, pay_u_p, pay_u_w, _fmt, "up"),
                ("付费率", pay_rate, pay_rate_p, pay_rate_w, pct_fmt, "up"),
                ("订阅用户", sub_u, sub_u_p, sub_u_w, _fmt, "up"),
                ("广告展示", ad_show, ad_show_p, ad_show_w, _fmt, "up"),
                ("广告CTR", ad_ctr, ad_ctr_p, ad_ctr_w, pct_fmt, "up"),
            )
        }
</table>

<div class="section-title"><span class="dot launch"></span>启动维度</div>
<table>
  <thead><tr><th>指标</th><th>昨日</th><th>vs前日</th><th>前日</th><th>近7日均值</th><th>vs7日均</th></tr></thead>
  {row3("DAU 活跃用户", dau, dau_p, dau_w)}
  {row3("新增用户", new_u, new_u_p, new_u_w)}
  {row3("启动用户", launch_u, launch_u_p, launch_u_w)}
  {row3("启动次数", launch_n, launch_n_p, launch_n_w)}
  {row3("人均启动次数", avg_launch, avg_launch_p, avg_launch_w, ratio_fmt)}
</table>

<div class="section-title"><span class="dot play"></span>播放维度</div>
<table>
  <thead><tr><th>指标</th><th>昨日</th><th>vs前日</th><th>前日</th><th>近7日均值</th><th>vs7日均</th></tr></thead>
  {row3("总播放次数", play_n, play_n_p, play_n_w)}
  {row3("播放用户", play_u, play_u_p, play_u_w)}
  {row3("播放渗透率(DAU)", play_pene, play_pene_p, play_pene_w, pct_fmt)}
  {row3("人均播放次数", avg_play, avg_play_p, avg_play_w, ratio_fmt)}
  {row3("会员集播放次数", vip_play_n, vip_play_n_p, vip_play_n_w)}
  {row3("会员集播放用户", vip_play_u, vip_play_u_p, vip_play_u_w)}
</table>

<div class="section-title"><span class="dot pay"></span>付费维度</div>
<table>
  <thead><tr><th>指标</th><th>昨日</th><th>vs前日</th><th>前日</th><th>近7日均值</th><th>vs7日均</th></tr></thead>
  {row3("充值弹窗曝光用户", pay_show_u, pay_show_u_p, pay_show_u_w)}
  {row3("付费用户(充值)", pay_u, pay_u_p, pay_u_w)}
  {row3("付费次数(充值)", pay_n, pay_n_p, pay_n_w)}
  {row3("付费成功用户_新口径", pay_new_u, pay_new_u_p, pay_new_u_w)}
  {row3("付费成功次数_新口径", pay_new_n, pay_new_n_p, pay_new_n_w)}
  {row3("弹窗→付费转化率", pay_cvr, pay_cvr_p, pay_cvr_w, pct_fmt)}
  {row3("付费率(DAU)", pay_rate, pay_rate_p, pay_rate_w, pct_fmt)}
  {row3("订阅用户", sub_u, sub_u_p, sub_u_w)}
  {row3("订阅次数", sub_n, sub_n_p, sub_n_w)}
</table>

<div class="section-title"><span class="dot ad"></span>广告维度</div>
<table>
  <thead><tr><th>指标</th><th>昨日</th><th>vs前日</th><th>前日</th><th>近7日均值</th><th>vs7日均</th></tr></thead>
  {row3("广告展示次数", ad_show, ad_show_p, ad_show_w)}
  {row3("广告展示用户", ad_show_u, ad_show_u_p, ad_show_u_w)}
  {row3("广告内点击次数", ad_click, ad_click_p, ad_click_w)}
  {row3("广告CTR", ad_ctr, ad_ctr_p, ad_ctr_w, pct_fmt)}
  {row3("广告关闭次数", ad_close, ad_close_p, ad_close_w, _fmt, "down")}
  {row3("广告加载成功次数", ad_load_ok, ad_load_ok_p, ad_load_ok_w)}
  {row3("广告加载成功率", ad_load_rate, ad_load_rate_p, ad_load_rate_w, pct_fmt)}
</table>

</div>
<div class="footer">数据由神策分析自动采集 &nbsp;·&nbsp; AI 分析由 Gemini 生成 &nbsp;·&nbsp; {
            report_date
        } 09:30</div>
</body>
</html>"""

        html_path = REPORTS_DIR / f"{report_date}.html"
        html_path.write_text(html, encoding="utf-8")
        url = f"http://{INTERNAL_IP}:{HTTP_PORT}/{report_date}.html"
        return {"success": True, "url": url, "path": str(html_path)}

    except Exception as e:
        return {"success": False, "error": str(e)}


def _summary_rows(*rows):
    parts = []
    for label, today_v, prev_v, week_v, fmt_fn, good in rows:
        tv = fmt_fn(today_v) if callable(fmt_fn) else str(today_v)
        pv = fmt_fn(prev_v) if callable(fmt_fn) else str(prev_v)
        wv = fmt_fn(week_v) if callable(fmt_fn) else str(week_v)
        d1 = round(today_v - prev_v, 1) if prev_v else 0
        d2 = round(today_v - week_v, 1) if week_v else 0
        d1_str = f"+{_fmt(d1)}" if d1 > 0 else (_fmt(d1) if d1 < 0 else "—")
        d2_str = f"+{_fmt(d2)}" if d2 > 0 else (_fmt(d2) if d2 < 0 else "—")
        b1 = _badge(today_v, prev_v, good)
        b2 = _badge(today_v, week_v, good)
        parts.append(
            f"<tr><td>{label}</td><td>{tv}</td>"
            f"<td style='color:#6b7280'>{d1_str}</td><td>{b1}</td>"
            f"<td>{wv}</td>"
            f"<td style='color:#6b7280'>{d2_str}</td><td>{b2}</td></tr>"
        )
    return "\n  ".join(parts)


def cleanup_old_reports(keep_days: int = 30) -> dict:
    cutoff = date.today() - timedelta(days=keep_days)
    removed = []
    for f in REPORTS_DIR.glob("*.html"):
        try:
            fdate = date.fromisoformat(f.stem)
            if fdate < cutoff:
                f.unlink()
                removed.append(f.name)
        except ValueError:
            pass
    return {"removed": removed}
