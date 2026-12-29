
from src.llm.token_optimizer import (
    optimize_context,
    MAX_CONTEXT_CHARS,
    MAX_DOCUMENT_CHARS,
    MAX_DOCUMENTS
)


def main():

    documents = [
        {
            "source": f"document_{i}.txt",
            "content": "Scam detection knowledge. " * 500
        }
        for i in range(5)
    ]

    original_size = sum(
        len(doc["content"])
        for doc in documents
    )

    optimized = optimize_context(documents)

    optimized_size = sum(
        len(doc["content"])
        for doc in optimized
    )

    reduction = (
        (original_size - optimized_size)
        / original_size
    ) * 100

    assert len(optimized) <= MAX_DOCUMENTS

    assert optimized_size <= MAX_CONTEXT_CHARS

    assert all(
        len(doc["content"]) <= MAX_DOCUMENT_CHARS
        for doc in optimized
    )

    print("===== TOKEN OPTIMIZATION TEST =====")

    print("Original characters:", original_size)
    print("Optimized characters:", optimized_size)
    print("Documents retained:", len(optimized))
    print(f"Character reduction: {reduction:.2f}%")

    print("Result: PASSED")


if __name__ == "__main__":
    main()
