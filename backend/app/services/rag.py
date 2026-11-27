"""
RAG: keyword/TF-IDF retrieval over return_policy.md.
No external embedding model; uses token overlap scoring.
"""
import math
import re
from pathlib import Path

POLICY_PATH = Path(__file__).parent.parent / "policy" / "return_policy.md"


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9₹]+", text.lower())


def _tf(tokens: list[str]) -> dict[str, float]:
    freq: dict[str, int] = {}
    for t in tokens:
        freq[t] = freq.get(t, 0) + 1
    total = len(tokens) or 1
    return {k: v / total for k, v in freq.items()}


def _load_chunks() -> list[tuple[str, dict[str, float]]]:
    text = POLICY_PATH.read_text(encoding="utf-8")
    # split on ## headings
    sections = re.split(r"\n(?=##)", text)
    chunks = []
    for s in sections:
        if s.strip():
            tokens = _tokenize(s)
            chunks.append((s.strip(), _tf(tokens)))
    return chunks


_CHUNKS: list[tuple[str, dict[str, float]]] | None = None


def search_policy(query: str, top_k: int = 3) -> str:
    global _CHUNKS
    if _CHUNKS is None:
        _CHUNKS = _load_chunks()

    q_tokens = set(_tokenize(query))
    scores = []
    for chunk, tf_map in _CHUNKS:
        score = sum(tf_map.get(t, 0) for t in q_tokens)
        scores.append((score, chunk))
    scores.sort(reverse=True)
    top = [c for _, c in scores[:top_k] if _ > 0]
    if not top:
        return "No specific policy found for this query."
    return "\n\n---\n\n".join(top)
