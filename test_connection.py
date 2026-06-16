import requests
from requests.auth import HTTPBasicAuth

GRAYLOG_URL = "http://192.168.222.77:9000"
GRAYLOG_TOKEN = "1lduuqmqq7iiqaj3fe54j6ib2v9al1d4t4b2vcgv9lakidse4sf7"
auth = HTTPBasicAuth(GRAYLOG_TOKEN, "token")
headers = {"Accept": "application/json", "X-Requested-By": "MCP-Graylog"}

print("=== 測試連線 ===")
resp = requests.get(f"{GRAYLOG_URL}/api/system", auth=auth, headers=headers, timeout=15)
print(f"HTTP 狀態碼: {resp.status_code}")
d = resp.json()
print(f"版本: {d.get('version', 'N/A')}")
print(f"主機: {d.get('hostname', 'N/A')}")
print(f"狀態: {d.get('lb_status', 'N/A')}")
print()

print("=== 最近 10 筆資料 ===")
resp2 = requests.get(
    f"{GRAYLOG_URL}/api/search/universal/relative",
    params={"query": "*", "range": 3600, "limit": 10, "fields": "timestamp,source,message"},
    auth=auth, headers=headers, timeout=15
)
print(f"HTTP 狀態碼: {resp2.status_code}")
data = resp2.json()
msgs = data.get("messages", [])
print(f"總筆數: {data.get('total_results', 'N/A')}，顯示: {len(msgs)} 筆")
print("-" * 80)
for m in msgs:
    msg = m.get("message", {})
    ts = msg.get("timestamp", "")[:19].replace("T", " ")
    src = msg.get("source", "unknown")
    text = msg.get("message", "")
    print(f"[{ts}] {src:<22} {text[:80]}")
