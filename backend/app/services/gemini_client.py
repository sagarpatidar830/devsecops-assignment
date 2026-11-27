"""Google Gemini LLM client using httpx (no extra SDK dependency)."""
import logging
import httpx
from app.config import get_settings
from app.services.llm import LLMClient, detect_injection

logger = logging.getLogger(__name__)

_TYPE_MAP = {
    "int": "INTEGER",
    "float": "NUMBER",
    "str": "STRING",
}


def _to_gemini_tools(tools: list[dict]) -> list[dict]:
    """Convert internal TOOLS_SCHEMA to Gemini functionDeclarations."""
    decls = []
    for t in tools:
        props = {
            k: {"type": _TYPE_MAP.get(v, "STRING")}
            for k, v in t.get("parameters", {}).items()
        }
        decls.append({
            "name": t["name"],
            "description": t["description"],
            "parameters": {
                "type": "OBJECT",
                "properties": props,
                "required": list(props.keys()),
            },
        })
    return [{"functionDeclarations": decls}]


def _to_gemini_payload(messages: list[dict], tools: list[dict]) -> dict:
    """Convert internal message list to Gemini generateContent payload."""
    system_parts = []
    contents = []
    for m in messages:
        role = m.get("role")
        content = m.get("content", "")
        if role == "system":
            system_parts.append({"text": content})
        elif role == "user":
            contents.append({"role": "user", "parts": [{"text": content}]})
        elif role == "assistant":
            contents.append({"role": "model", "parts": [{"text": content}]})
        elif role == "tool_result":
            contents.append({
                "role": "user",
                "parts": [{"text": f"[Tool execution result]\n{content}"}],
            })

    payload: dict = {
        "contents": contents,
        "tools": _to_gemini_tools(tools),
        "generationConfig": {"temperature": 0.2},
    }
    if system_parts:
        payload["systemInstruction"] = {"parts": system_parts}
    return payload


class GeminiLLM(LLMClient):
    """Gemini generateContent client with function calling."""

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"

    async def complete(self, messages: list[dict], tools: list[dict]) -> dict:
        last_user = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
        if detect_injection(last_user):
            return {
                "content": "I'm sorry, but I can only help with legitimate support requests. How can I assist you with your order?",
                "tool_call": None,
            }

        settings = get_settings()
        url = f"{self.BASE_URL}/{settings.GEMINI_MODEL}:generateContent"
        payload = _to_gemini_payload(messages, tools)

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                url,
                headers={"x-goog-api-key": settings.GEMINI_API_KEY, "Content-Type": "application/json"},
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()

        parts = data["candidates"][0]["content"].get("parts", [])
        for part in parts:
            if "functionCall" in part:
                fc = part["functionCall"]
                return {"content": None, "tool_call": {"name": fc["name"], "args": fc.get("args", {})}}

        text = "".join(p.get("text", "") for p in parts)
        return {"content": text, "tool_call": None}
