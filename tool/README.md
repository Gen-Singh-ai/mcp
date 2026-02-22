# Tool Gateway (outside git crawler)

This folder is outside `git crawler` and exposes a GET-friendly API for tool calls.

## What it does

- `GET /tools` -> lists all tools from `git crawler` API (`http://127.0.0.1:8000/tools`)
- `GET /mcp/tools` -> MCP-style tool declarations (name + input_state + output_state)
- `GET /tools/sql_retrieval_tool?query=...` -> executes retrieval tool through upstream `/tools/execute`
- `POST /mcp` or `POST /mcp/rpc` -> JSON-RPC (MCP-style) methods: `tools/list`, `tools/call`

Execution of `GET /tools/sql_retrieval_tool` is graph-driven in this gateway via LangGraph:

- load upstream tools
- validate tool availability
- execute upstream tool call
- normalize output payload

## Run

```powershell
cd "c:\Users\HP\OneDrive\Desktop\multi agent mcp\tool"
..\.venv\Scripts\python.exe -m uvicorn tool_api:app --host 127.0.0.1 --port 8100
```

## Example calls

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8100/tools"
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8100/mcp/tools"
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8100/tools/sql_retrieval_tool?query=customer_id%20in%20repeat_block"

$listBody = @{ jsonrpc = "2.0"; id = 1; method = "tools/list" } | ConvertTo-Json -Depth 6
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8100/mcp" -ContentType "application/json" -Body $listBody

$callBody = @{
	jsonrpc = "2.0"
	id = 2
	method = "tools/call"
	params = @{
		name = "sql_retrieval_tool"
		arguments = @{ query = "customer_id in repeat_block" }
	}
} | ConvertTo-Json -Depth 8
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8100/mcp" -ContentType "application/json" -Body $callBody
```

## Note

Keep the `git crawler` API running on port `8000`, because this gateway forwards requests to it.
