from typing import Any, TypedDict

import requests
from fastapi import FastAPI, HTTPException, Query
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field


UPSTREAM_API = "http://127.0.0.1:8000"
app = FastAPI(title="Tool Gateway", version="1.0.0")


SQL_RETRIEVAL_TOOL_DECLARATION: dict[str, Any] = {
    "name": "sql_retrieval_tool",
    "description": "Retrieves ranked SQL/HQL chunks and metadata relevant to a natural language query.",
    "input_state": {
        "type": "object",
        "required": ["query"],
        "properties": {
            "query": {
                "type": "string",
                "description": "Natural language query for retrieval.",
            }
        },
    },
    "output_state": {
        "type": "object",
        "required": ["query", "total_hits", "results"],
        "properties": {
            "query": {"type": "string"},
            "total_hits": {"type": "integer"},
            "results": {"type": "array"},
        },
    },
}


class _MCPToolCallState(TypedDict, total=False):
    tool_name: str
    query: str
    available_tools: list[str]
    upstream_response: dict[str, Any]
    data: dict[str, Any]


def _node_load_tools(_: _MCPToolCallState) -> _MCPToolCallState:
    tool_names = [tool.get("name") for tool in _get_upstream_tools() if isinstance(tool, dict)]
    return {"available_tools": [name for name in tool_names if isinstance(name, str)]}


def _node_validate_tool(state: _MCPToolCallState) -> _MCPToolCallState:
    tool_name = state["tool_name"]
    if tool_name not in state["available_tools"]:
        raise HTTPException(status_code=404, detail=f"Tool not available upstream: {tool_name}")
    return {}


def _node_execute_tool(state: _MCPToolCallState) -> _MCPToolCallState:
    upstream_response = _execute_upstream_tool(
        tool_name=state["tool_name"],
        arguments={"query": state["query"]},
    )
    return {"upstream_response": upstream_response}


def _node_normalize_response(state: _MCPToolCallState) -> _MCPToolCallState:
    payload = state.get("upstream_response", {})
    if payload.get("status") != "success":
        raise HTTPException(status_code=502, detail="Upstream tool execution returned non-success status")
    return {"data": payload.get("data", {})}


def _build_tool_execution_graph():
    graph = StateGraph(_MCPToolCallState)
    graph.add_node("load_tools", _node_load_tools)
    graph.add_node("validate_tool", _node_validate_tool)
    graph.add_node("execute_tool", _node_execute_tool)
    graph.add_node("normalize_response", _node_normalize_response)
    graph.add_edge(START, "load_tools")
    graph.add_edge("load_tools", "validate_tool")
    graph.add_edge("validate_tool", "execute_tool")
    graph.add_edge("execute_tool", "normalize_response")
    graph.add_edge("normalize_response", END)
    return graph.compile()


TOOL_EXECUTION_GRAPH = _build_tool_execution_graph()


class MCPJSONRPCRequest(BaseModel):
    jsonrpc: str = Field(default="2.0")
    id: Any | None = None
    method: str
    params: dict[str, Any] = Field(default_factory=dict)


def _rpc_success(request_id: Any | None, result: dict[str, Any]) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": result,
    }


def _rpc_error(request_id: Any | None, code: int, message: str, data: Any | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {
            "code": code,
            "message": message,
        },
    }
    if data is not None:
        payload["error"]["data"] = data
    return payload


def _mcp_tools_list_result() -> dict[str, Any]:
    return {
        "tools": [SQL_RETRIEVAL_TOOL_DECLARATION],
    }


def _mcp_tools_call_result(params: dict[str, Any]) -> dict[str, Any]:
    tool_name = params.get("name")
    arguments = params.get("arguments", {})

    if tool_name != "sql_retrieval_tool":
        raise ValueError(f"Unknown tool: {tool_name}")
    if not isinstance(arguments, dict):
        raise ValueError("'arguments' must be an object")

    query = str(arguments.get("query", "")).strip()
    if not query:
        raise ValueError("Missing required argument: query")

    final_state = TOOL_EXECUTION_GRAPH.invoke(
        {
            "tool_name": tool_name,
            "query": query,
        }
    )
    data = final_state.get("data", {})
    return {
        "isError": False,
        "structuredContent": data,
        "content": [
            {
                "type": "text",
                "text": f"{tool_name} executed successfully",
            }
        ],
    }


def _get_upstream_tools() -> list[dict[str, Any]]:
    try:
        response = requests.get(f"{UPSTREAM_API}/tools", timeout=30)
        response.raise_for_status()
        payload = response.json()
        return payload.get("data", [])
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch tools from upstream: {exc}") from exc


def _execute_upstream_tool(tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    request_body = {
        "name": tool_name,
        "arguments": arguments,
    }

    try:
        response = requests.post(
            f"{UPSTREAM_API}/tools/execute",
            json=request_body,
            timeout=300,
        )
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Tool execution failed via upstream API: {exc}") from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/tools")
def list_tools() -> dict[str, Any]:
    tools = _get_upstream_tools()
    return {"status": "success", "count": len(tools), "tools": tools}


@app.get("/mcp/tools")
def list_mcp_tools() -> dict[str, Any]:
    return {
        "status": "success",
        "count": 1,
        "tools": [SQL_RETRIEVAL_TOOL_DECLARATION],
    }


@app.post("/mcp")
@app.post("/mcp/rpc")
def mcp_jsonrpc(request: MCPJSONRPCRequest) -> dict[str, Any]:
    if request.jsonrpc != "2.0":
        return _rpc_error(request.id, -32600, "Invalid Request", "jsonrpc must be '2.0'")

    try:
        if request.method == "tools/list":
            return _rpc_success(request.id, _mcp_tools_list_result())

        if request.method == "tools/call":
            result = _mcp_tools_call_result(request.params)
            return _rpc_success(request.id, result)

        return _rpc_error(request.id, -32601, f"Method not found: {request.method}")
    except ValueError as exc:
        return _rpc_error(request.id, -32602, "Invalid params", str(exc))
    except HTTPException as exc:
        return _rpc_error(request.id, -32000, "Tool execution failed", exc.detail)
    except Exception as exc:
        return _rpc_error(request.id, -32603, "Internal error", str(exc))


@app.get("/tools/sql_retrieval_tool")
def run_sql_retrieval_tool(
    query: str = Query(..., min_length=1, description="Natural language query for sql_retrieval_tool"),
) -> dict[str, Any]:
    final_state = TOOL_EXECUTION_GRAPH.invoke(
        {
            "tool_name": "sql_retrieval_tool",
            "query": query.strip(),
        }
    )
    return {
        "status": "success",
        "tool": "sql_retrieval_tool",
        "data": final_state.get("data", {}),
    }
