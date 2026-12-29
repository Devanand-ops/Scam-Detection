
import os
import json

from src.llm.groq_client import call_groq_with_retry
from src.llm.response_validator import parse_and_validate_llm_response
from src.rag.retriever import retrieve_knowledge
from src.rag.rag_prompt import (
    CONTEXTUAL_INSTRUCTIONS,
    RAG_SYSTEM_PROMPT
)
from src.llm.token_optimizer import (
    optimize_context,
    get_usage_statistics
)


MODEL_NAME = os.getenv("GROQ_MODEL")


def _format_retrieved_sources(retrieved_docs):
    return [
        {
            "source": doc["source"],
            "category": doc["category"],
            "distance": doc["distance"]
        }
        for doc in retrieved_docs
    ]


def _extract_retrieval_query(content, retrieval_query=None):
    """Extract clean text for RAG retrieval even when content is JSON-encoded."""
    if isinstance(retrieval_query, str) and retrieval_query.strip():
        return retrieval_query.strip()

    if isinstance(content, str):
        stripped = content.strip()
        if stripped.startswith("{"):
            try:
                parsed = json.loads(stripped)
                if isinstance(parsed, dict):
                    parts = [
                        parsed.get("subject"),
                        parsed.get("content")
                    ]
                    joined = " ".join(
                        str(p).strip()
                        for p in parts
                        if isinstance(p, str) and p.strip()
                    )
                    if joined:
                        return joined
            except json.JSONDecodeError:
                pass
        return stripped

    return str(content)


def analyze_with_rag(
    content,
    contextual_evidence=None,
    retrieval_query=None
):

    if not content or not str(content).strip():
        return {
            "status": "INVALID",
            "message": "Content cannot be empty"
        }

    model_name = MODEL_NAME or os.getenv("GROQ_MODEL")
    if not model_name:
        return {
            "status": "ERROR",
            "error_type": "CONFIG_ERROR",
            "message": "GROQ_MODEL is missing",
            "retrieved_sources": []
        }

    retrieved_docs = []

    try:

        # Step 1: Retrieve relevant documents using clean query text

        query_text = _extract_retrieval_query(
            content,
            retrieval_query=retrieval_query
        )

        retrieved_docs = retrieve_knowledge(
            query_text,
            top_k=3
        )

        # Step 2: Prepare the context

        context = optimize_context(retrieved_docs)

        # Step 3: Combine input, contextual evidence, and knowledge

        prompt_payload = {
            "content_to_analyze": content,
            "retrieved_knowledge": context
        }

        if contextual_evidence is not None:
            compact_context_ev = {
                "context_type": contextual_evidence.get("context_type"),
                "has_safety_advice": contextual_evidence.get("has_safety_advice"),
                "has_warning_signs": contextual_evidence.get("has_warning_signs"),
                "warning_categories": contextual_evidence.get("warning_categories"),
                "evidence": {
                    k: v
                    for k, v in (contextual_evidence.get("evidence") or {}).items()
                    if v
                }
            }
            prompt_payload["contextual_evidence"] = compact_context_ev

        user_prompt = json.dumps(prompt_payload, default=str)

        # Step 4: Send request to Groq with bounded retry

        call_result = call_groq_with_retry(
            model=model_name,
            messages=[
                {
                    "role": "system",
                    "content": RAG_SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            temperature=0.1,
            max_completion_tokens=800,
            response_format={
                "type": "json_object"
            }
        )

        if call_result.get("status") != "SUCCESS":
            return {
                "status": "ERROR",
                "error_type": call_result.get("error_type", "API_ERROR"),
                "message": call_result.get("message", "Groq API request failed"),
                "attempts": call_result.get("attempts", 1),
                "contextual_evidence": contextual_evidence,
                "retrieved_sources": _format_retrieved_sources(retrieved_docs)
            }

        response = call_result["response"]
        usage_statistics = get_usage_statistics(response)

        # Step 5: Parse & validate LLM JSON response

        choices = getattr(response, "choices", None) or []
        raw_content = (
            getattr(getattr(choices[0], "message", None), "content", None)
            if choices
            else None
        )

        validation = parse_and_validate_llm_response(raw_content)

        if validation["malformed"] or validation["analysis"] is None:
            return {
                "status": "ERROR",
                "error_type": "MALFORMED_RESPONSE",
                "message": "; ".join(validation["errors"]),
                "attempts": call_result.get("attempts", 1),
                "token_usage": usage_statistics,
                "contextual_evidence": contextual_evidence,
                "retrieved_sources": _format_retrieved_sources(retrieved_docs)
            }

        # Step 6: Return validated analysis and sources

        return {
            "status": "SUCCESS",
            "analysis": validation["analysis"],
            "response_validation": {
                "valid": validation["valid"],
                "incomplete": validation["incomplete"],
                "errors": validation["errors"]
            },
            "attempts": call_result.get("attempts", 1),
            "contextual_evidence": contextual_evidence,
            "token_usage": usage_statistics,
            "retrieved_sources": _format_retrieved_sources(retrieved_docs)
        }

    except Exception as error:

        return {
            "status": "ERROR",
            "error_type": type(error).__name__,
            "message": str(error),
            "contextual_evidence": contextual_evidence,
            "retrieved_sources": _format_retrieved_sources(retrieved_docs)
        }


if __name__ == "__main__":

    content = input("Enter suspicious content: ")

    result = analyze_with_rag(content)

    print("\n===== RAG SCAM ANALYSIS =====\n")

    print(json.dumps(result, indent=4))
