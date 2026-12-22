"""練習用の MCP サーバー（stdio）。こもれび珈琲のメニューを答える道具を2つ持つ。

ライブラリは使わず、MCP の決まり（JSON-RPC 2.0 を1行ずつ標準入出力でやりとりする）だけで書いている。
Claude Code に登録すると、Claude が get_menu・get_price を呼べるようになる。
"""

import json
import sys

MENU = {"blend": 480, "latte": 550, "sandwich": 620, "sakura_latte": 600}
VERSIONS = ["2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
TOOLS = [
    {
        "name": "get_menu",
        "description": "こもれび珈琲のメニューと値段（円・税抜き）の一覧を返す",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "get_price",
        "description": "メニューの名前（英語のID。例：latte）から、値段（円・税抜き）を返す",
        "inputSchema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "メニューのID"}},
            "required": ["name"],
        },
    },
]


def text(value, error=False):
    return {"content": [{"type": "text", "text": value}], "isError": error}


def call_tool(name, args):
    if name == "get_menu":
        return text(json.dumps(MENU, ensure_ascii=False))
    if name == "get_price":
        item = args.get("name", "")
        if item not in MENU:
            return text(f"メニューにありません：{item}", error=True)
        return text(f"{item} は {MENU[item]} 円（税抜き）")
    raise KeyError(name)


def handle(message):
    method, params = message.get("method"), message.get("params") or {}
    if method == "initialize":
        asked = params.get("protocolVersion")
        return {
            "protocolVersion": asked if asked in VERSIONS else VERSIONS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "komorebi-menu", "version": "1.0.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        return call_tool(params.get("name"), params.get("arguments") or {})
    raise LookupError(method)


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        message = json.loads(line)
        if "id" not in message:
            continue  # 通知（notifications/initialized など）には返事をしない
        reply = {"jsonrpc": "2.0", "id": message["id"]}
        try:
            reply["result"] = handle(message)
        except LookupError:
            reply["error"] = {"code": -32601, "message": f"Method not found: {message.get('method')}"}
        except KeyError as e:
            reply["error"] = {"code": -32602, "message": f"Unknown tool: {e.args[0]}"}
        print(json.dumps(reply, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
