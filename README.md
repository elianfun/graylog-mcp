# Graylog MCP Server

透過 Claude Desktop 以自然語言查詢 Graylog syslog 的 MCP 整合。

## 環境資訊

| 項目 | 值 |
|------|----|
| Graylog URL | http://192.168.222.77:9000 |
| Graylog 版本 | 7.0.1 |
| Python 版本 | 3.14.2 |
| Python 路徑 | `C:\Users\inno\AppData\Local\Python\pythoncore-3.14-64\python.exe` |

## 檔案結構

```
C:\Users\inno\Documents\graylog-mcp\
├── server.py     # MCP server 主程式
├── .env          # API Token 設定（勿外洩）
└── README.md     # 本文件
```

## 認證設定

認證資訊存放於 `.env`，server 啟動時自動載入：

```env
GRAYLOG_URL=http://192.168.222.77:9000
GRAYLOG_TOKEN=<your_api_token>
```

> 若需更換 token：Graylog Web UI → 右上角帳號 → Edit Profile → API Tokens

## Claude Desktop 設定

設定檔位置：`C:\Users\inno\AppData\Roaming\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "graylog": {
      "command": "C:\\Users\\inno\\AppData\\Local\\Python\\pythoncore-3.14-64\\python.exe",
      "args": [
        "C:\\Users\\inno\\Documents\\graylog-mcp\\server.py"
      ]
    }
  }
}
```

修改設定後需**完全關閉 Claude Desktop 再重新啟動**才會生效。

## 可用工具（MCP Tools）

| 工具名稱 | 功能說明 |
|---------|---------|
| `test_connection` | 測試 Graylog API 連線是否正常 |
| `get_system_status` | 取得 Graylog 系統版本、主機名稱、啟動時間 |
| `get_cluster_status` | 取得 Cluster 節點角色與健康狀態 |
| `get_streams` | 列出所有 Stream 及啟用狀態 |
| `get_inputs` | 列出所有 Input 來源與狀態 |
| `get_system_metrics` | JVM 記憶體使用量與訊息吞吐量 |
| `get_interface_events` | 網路設備介面 Down/Up 事件（Cisco/Juniper） |
| `get_errors_and_warnings` | Error/Critical/Alert 等級訊息（level 0–4） |
| `get_device_logs` | 查詢特定設備的所有 log（hostname 或 IP） |
| `get_storm_control_events` | Storm Control 廣播風暴相關事件 |
| `search_logs` | 以 Graylog/Lucene 語法自訂搜尋 |

## Claude Desktop 問法範例

```
Graylog 現在狀態正常嗎？
最近 1 小時有哪些介面斷線？
列出最近的 Error 和 Warning
192.168.56.16 這台設備最近有什麼 log？
有沒有 Storm Control 告警？
搜尋包含 OSPF 的 log（過去 6 小時）
列出所有 stream
```

## 時間範圍參數說明

`range_seconds` 參數對照表：

| 說明 | 秒數 |
|------|------|
| 15 分鐘 | 900 |
| 1 小時 | 3600 |
| 6 小時 | 21600 |
| 24 小時 | 86400 |
| 7 天 | 604800 |

## 安裝套件

```bash
pip install mcp requests
```

## 連線測試（手動驗證）

```bash
cd C:\Users\inno\Documents\graylog-mcp
python -c "from server import test_connection; print(test_connection())"
```

## Syslog Level 對照

| Level | 數值 | 說明 |
|-------|------|------|
| EMERG | 0 | 系統無法使用 |
| ALERT | 1 | 需立即處理 |
| CRIT | 2 | 嚴重狀況 |
| ERROR | 3 | 錯誤 |
| WARN | 4 | 警告 |
| NOTICE | 5 | 一般但重要 |
| INFO | 6 | 資訊 |
| DEBUG | 7 | 除錯 |
