#!/usr/bin/env python3
import os
import re
import requests
from pathlib import Path
from requests.auth import HTTPBasicAuth
from mcp.server.fastmcp import FastMCP

# 載入同目錄下的 .env
_env_file = Path(__file__).parent / ".env"
if _env_file.exists():
    for line in _env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())

GRAYLOG_URL = os.environ.get("GRAYLOG_URL", "http://192.168.222.77:9000")
GRAYLOG_TOKEN = os.environ.get("GRAYLOG_TOKEN", "")

mcp = FastMCP("graylog")

# syslog severity: priority % 8
_SEVERITY = {0: "EMERG", 1: "ALERT", 2: "CRIT ", 3: "ERROR",
             4: "WARN ", 5: "NOTCE", 6: "INFO ", 7: "DEBUG"}

_SYSLOG_PRI = re.compile(r"^<(\d+)>")


def _extract_level(raw_message: str) -> str:
    """從 syslog raw message 的 <N> 前綴解析嚴重等級。"""
    m = _SYSLOG_PRI.match(raw_message)
    if m:
        severity = int(m.group(1)) % 8
        return _SEVERITY.get(severity, "?    ")
    return "     "


def _req(path: str, params: dict | None = None) -> dict:
    url = f"{GRAYLOG_URL}/api{path}"
    auth = HTTPBasicAuth(GRAYLOG_TOKEN, "token")
    headers = {"Accept": "application/json", "X-Requested-By": "MCP-Graylog"}
    resp = requests.get(url, params=params, auth=auth, headers=headers, timeout=15)
    resp.raise_for_status()
    return resp.json()


def _search(query: str, range_seconds: int, limit: int) -> list[dict]:
    # 注意：Graylog v7 的 /search/universal/relative 不支援 sort/order 參數
    data = _req("/search/universal/relative", {
        "query": query,
        "range": range_seconds,
        "limit": limit,
        "fields": "timestamp,source,message",
    })
    return data.get("messages", [])


def _format_messages(messages: list[dict], title: str, total: int | None = None) -> str:
    count_str = f"共 {total} 筆" if total is not None else f"共 {len(messages)} 筆"
    if not messages:
        return f"{title}\n（查無資料）"
    lines = [f"{title}  （{count_str}，顯示 {len(messages)} 筆）", "─" * 72]
    for m in messages:
        msg = m.get("message", {})
        ts = msg.get("timestamp", "")[:19].replace("T", " ")
        src = msg.get("source", "unknown")
        text = msg.get("message", "")
        lvl = _extract_level(text)
        lines.append(f"[{ts}] [{lvl}] {src:<22} {text}")
    return "\n".join(lines)


def _search_fmt(query: str, range_seconds: int, limit: int, title: str) -> str:
    try:
        data = _req("/search/universal/relative", {
            "query": query,
            "range": range_seconds,
            "limit": limit,
            "fields": "timestamp,source,message",
        })
        msgs = data.get("messages", [])
        total = data.get("total_results")
        return _format_messages(msgs, title, total)
    except Exception as e:
        return f"{title}\n❌ 查詢失敗：{e}"


# ── Tools ─────────────────────────────────────────────────────────────────────

@mcp.tool()
def test_connection() -> str:
    """測試 Graylog API 連線是否正常。"""
    try:
        d = _req("/system")
        return (
            f"✅ 連線成功\n"
            f"Graylog：{GRAYLOG_URL}\n"
            f"版本：{d.get('version', 'N/A')}\n"
            f"主機：{d.get('hostname', 'N/A')}\n"
            f"狀態：{d.get('lb_status', 'N/A')}"
        )
    except Exception as e:
        return f"❌ 連線失敗：{e}"


@mcp.tool()
def get_system_status() -> str:
    """取得 Graylog 系統狀態、版本與啟動時間。"""
    try:
        d = _req("/system")
        return (
            f"版本：{d.get('version', 'N/A')}\n"
            f"主機：{d.get('hostname', 'N/A')}\n"
            f"狀態：{d.get('lb_status', 'N/A')}\n"
            f"時區：{d.get('timezone', 'N/A')}\n"
            f"啟動：{d.get('started_at', 'N/A')}"
        )
    except Exception as e:
        return f"❌ 錯誤：{e}"


@mcp.tool()
def get_cluster_status() -> str:
    """取得 Graylog cluster 節點健康狀態。"""
    try:
        data = _req("/cluster")
        lines = [f"節點數：{len(data)}"]
        for node_id, info in data.items():
            role = "Master" if info.get("is_master") else "Secondary"
            lines += [
                f"\n  Node：{node_id[:20]}...",
                f"  角色：{role}",
                f"  Transport：{info.get('transport_address', 'N/A')}",
                f"  Last seen：{info.get('last_seen', 'N/A')}",
            ]
        return "\n".join(lines)
    except Exception as e:
        return f"❌ 錯誤：{e}"


@mcp.tool()
def get_streams() -> str:
    """列出所有 Graylog stream 及其啟用狀態。"""
    try:
        data = _req("/streams")
        streams = data.get("streams", [])
        if not streams:
            return "尚未設定任何 stream。"
        lines = [f"Stream 總數：{data.get('total', len(streams))}"]
        for s in streams:
            status = "停用" if s.get("disabled") else "啟用"
            lines.append(f"\n  [{status}] {s.get('title', 'N/A')}  (ID: {s.get('id', 'N/A')})")
            if s.get("description"):
                lines.append(f"         {s['description']}")
        return "\n".join(lines)
    except Exception as e:
        return f"❌ 錯誤：{e}"


@mcp.tool()
def get_inputs() -> str:
    """列出所有 Graylog input 來源與狀態。"""
    try:
        data = _req("/system/inputs")
        inputs = data.get("inputs", [])
        if not inputs:
            return "尚未設定任何 input。"
        lines = [f"Input 總數：{data.get('total', len(inputs))}"]
        for inp in inputs:
            lines.append(
                f"\n  [{inp.get('state', 'N/A')}] {inp.get('title', 'N/A')}"
                f"  type={inp.get('type', 'N/A')}"
            )
        return "\n".join(lines)
    except Exception as e:
        return f"❌ 錯誤：{e}"


@mcp.tool()
def get_system_metrics() -> str:
    """取得 Graylog JVM 記憶體使用量與訊息吞吐量。"""
    lines = []
    try:
        jvm = _req("/system/jvm")
        heap = jvm.get("memory", {}).get("heap", {})
        used = heap.get("used_bytes", 0) // 1024 // 1024
        maxm = heap.get("max_bytes", 0) // 1024 // 1024
        lines.append(f"JVM Heap：{used} MB / {maxm} MB")
    except Exception as e:
        lines.append(f"JVM 資訊無法取得：{e}")
    try:
        tp = _req("/system/throughput")
        lines.append(f"吞吐量：{tp.get('throughput', 'N/A')} 訊息/秒")
    except Exception as e:
        lines.append(f"吞吐量無法取得：{e}")
    return "\n".join(lines)


@mcp.tool()
def search_logs(query: str, range_seconds: int = 3600, limit: int = 50) -> str:
    """
    以 Graylog/Lucene 語法搜尋日誌。

    Args:
        query: 查詢語法，例如 "source:sw01"、"message:OSPF"、"*"
        range_seconds: 往前搜尋幾秒（預設 3600 = 1 小時）
        limit: 最多回傳幾筆（預設 50）
    """
    return _search_fmt(query, range_seconds, limit, f"查詢：{query}")


@mcp.tool()
def get_interface_events(range_seconds: int = 3600, limit: int = 100) -> str:
    """
    查詢網路設備介面 Down/Up 事件（適用 Juniper / Cisco syslog）。

    Args:
        range_seconds: 往前搜尋幾秒（預設 3600 = 1 小時）
        limit: 最多回傳幾筆（預設 100）
    """
    q = (
        'message:("ifOperStatus down" OR "ifOperStatus up" '
        'OR "LINK_DOWN" OR "LINK_UP" '
        'OR "changed state to down" OR "changed state to up" '
        'OR "line protocol on Interface" '
        'OR "SNMP_TRAP_LINK")'
    )
    return _search_fmt(q, range_seconds, limit, "介面 Down/Up 事件")


@mcp.tool()
def get_errors_and_warnings(range_seconds: int = 3600, limit: int = 100) -> str:
    """
    查詢錯誤與警告訊息（FAILURE、ERROR、ALARM、DOWN、fan 故障等）。

    Args:
        range_seconds: 往前搜尋幾秒（預設 3600 = 1 小時）
        limit: 最多回傳幾筆（預設 100）
    """
    q = (
        'message:(FAILURE OR "NOT spinning" OR alarm OR ALARM '
        'OR "hardware error" OR "hardware failure" '
        'OR "memory error" OR "disk error" '
        'OR "temperature" OR "power" '
        'OR "CHASSIS_" OR "chassism")'
    )
    return _search_fmt(q, range_seconds, limit, "Error / Warning 訊息")


@mcp.tool()
def get_device_logs(device: str, range_seconds: int = 3600, limit: int = 100) -> str:
    """
    查詢特定網路設備的所有 syslog（以主機名稱或 IP 搜尋）。

    Args:
        device: 設備名稱或 IP，支援部分比對，例如 "sw01"、"192.168.1"
        range_seconds: 往前搜尋幾秒（預設 3600 = 1 小時）
        limit: 最多回傳幾筆（預設 100）
    """
    # source 儲存 IP，hostname 在 message 內容裡，兩者都搜
    q = f'source:"{device}" OR source:{device}* OR message:{device}*'
    return _search_fmt(q, range_seconds, limit, f"設備 [{device}] 的 Log")


@mcp.tool()
def get_storm_control_events(range_seconds: int = 86400, limit: int = 100) -> str:
    """
    查詢 Storm Control 相關事件（廣播風暴、流量限制等）。

    Args:
        range_seconds: 往前搜尋幾秒（預設 86400 = 24 小時）
        limit: 最多回傳幾筆（預設 100）
    """
    q = (
        'message:("storm control" OR "storm-control" OR "STORM_CONTROL" '
        'OR "broadcast storm" OR "multicast storm" OR "STORMCTRL" '
        'OR "L2ALD_ST_CTL" OR "traffic storm")'
    )
    return _search_fmt(q, range_seconds, limit, "Storm Control 事件")


if __name__ == "__main__":
    mcp.run()
