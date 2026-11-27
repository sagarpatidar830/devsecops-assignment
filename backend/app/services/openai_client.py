"""OpenAI LLM client using httpx (no extra SDK dependency)."""
import json
import logging
import httpx
from app.config import get_settings
from app.services.llm import LLMClient, detect_injection

logger = logging.getLogger(__name__)

_TYPE_MAP = {
    "int": "integer",
    "float": "number",
    "str": "string",
}


def _to_openai_tools(tools: list[dict]) -> list[dict]:
    """Convert internal TOOLS_SCHEMA to OpenAI function-calling tool definitions."""
    out = []
    for t in tools:
        props = {
            k: {"type": _TYPE_MAP.get(v, "string")}
            for k, v in t.get("parameters", {}).items()
        }
        out.append({
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": {
                    "type": "object",
                    "properties": props,
                    "required": list(props.keys()),
                },
            },
        })
    return out


def _to_openai_messages(messages: list[dict]) -> list[dict]:
    """Convert internal message list (including tool_result) to OpenAI chat format."""
    out = []
    for m in messages:
        role = m.get("role")
        content = m.get("content", "")
        if role == "tool_result":
            out.append({
                "role": "system",
                "content": f"Tool execution result (use this to answer the customer or call the next tool):\n{content}",
            })
        elif role in ("system", "user", "assistant"):
            out.append({"role": role, "content": content})
    return out


class OpenAILLM(LLMClient):
    """OpenAI Chat Completions client with tool calling."""

    API_URL = "https://api.openai.com/v1/chat/completions"

    async def complete(self, messages: list[dict], tools: list[dict]) -> dict:
        last_user = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        if detect_injection(last_user):
            return {
                "content": "I'm sorry, but I can only help with legitimate support requests. How can I assist you with your order?",
                "tool_call": None,
            }

        settings = get_settings()
        payload = {
            "model": settings.OPENAI_MODEL,
            "messages": _to_openai_messages(messages),
            "tools": _to_openai_tools(tools),
            "tool_choice": "auto",
            "temperature": 0.2,
        }
        headers = {
            "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self.API_URL, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        msg = data["choices"][0]["message"]
        tool_calls = msg.get("tool_calls") or []
        if tool_calls:
            fn = tool_calls[0]["function"]
            args = json.loads(fn.get("arguments") or "{}")
            return {"content": None, "tool_call": {"name": fn["name"], "args": args}}

        return {"content": msg.get("content") or "", "tool_call": None}
