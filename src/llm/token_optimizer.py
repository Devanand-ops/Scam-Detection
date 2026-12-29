
import re

MAX_CONTEXT_CHARS = 3000
MAX_DOCUMENT_CHARS = 1000
MAX_DOCUMENTS = 3
MAX_CONTEXT_TOKENS = 600


def estimate_tokens(text):
    """Lightweight deterministic token estimator (~4 chars/token heuristic)."""
    if not isinstance(text, str) or not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def _compact_text(text):
    lines = []
    seen_lines = set()
    for line in text.splitlines():
        cleaned = re.sub(r"[ \t]+", " ", line).strip()
        if not cleaned:
            continue
        key = cleaned.lower()
        if key in seen_lines:
            continue
        seen_lines.add(key)
        lines.append(cleaned)
    return "\n".join(lines)


def optimize_context(documents):

    optimized = []
    remaining_chars = MAX_CONTEXT_CHARS
    remaining_tokens = MAX_CONTEXT_TOKENS
    seen_contents = set()

    for document in documents[:MAX_DOCUMENTS]:

        if remaining_chars <= 0 or remaining_tokens <= 0:
            break

        content = document.get("content", "")

        if not isinstance(content, str):
            continue

        content = _compact_text(content)

        if not content:
            continue

        normalized_key = content.lower()
        if normalized_key in seen_contents:
            continue
        seen_contents.add(normalized_key)

        token_char_limit = remaining_tokens * 4
        limit = min(
            MAX_DOCUMENT_CHARS,
            remaining_chars,
            token_char_limit
        )

        if limit <= 0:
            break

        content = content[:limit].strip()
        if not content:
            break

        entry = {
            "source": document.get(
                "source", "Unknown"
            ),
            "content": content
        }

        if "rerank_score" in document:
            entry["relevance"] = document["rerank_score"]

        optimized.append(entry)

        remaining_chars -= len(content)
        remaining_tokens -= estimate_tokens(content)

    return optimized


def get_usage_statistics(response):

    usage = getattr(response, "usage", None)

    if usage is None:
        return None

    return {
        "prompt_tokens": usage.prompt_tokens,
        "completion_tokens": usage.completion_tokens,
        "total_tokens": usage.total_tokens
    }
