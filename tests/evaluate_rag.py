
import json
import time
import pandas as pd

from pathlib import Path
from statistics import mean

from src.rag.knowledge_base import (
    collection,
    ensure_knowledge_base_loaded
)
from src.rag.retriever import retrieve_knowledge
from src.rag.config import TOP_K


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = (
    PROJECT_ROOT / "data" / "evaluation" /
    "rag_dataset.csv"
)

REPORT_FOLDER = PROJECT_ROOT / "reports"


def normalize_source(source):

    return str(source).replace("\\", "/").split("/")[-1].lower()


def retrieve_documents(query):

    start = time.perf_counter()

    docs = retrieve_knowledge(query, top_k=TOP_K)

    retrieved = [
        {
            "source": normalize_source(doc.get("source", "unknown")),
            "category": doc.get("category", "unknown"),
            "distance": float(doc.get("distance", 1.0)),
            "rerank_score": float(doc.get("rerank_score", 0.0)),
            "keyword_score": float(doc.get("keyword_score", 0.0)),
            "semantic_score": float(doc.get("semantic_score", 0.0))
        }
        for doc in docs
    ]

    elapsed = round(
        time.perf_counter() - start,
        4
    )

    return retrieved, elapsed


def evaluate_query(
    query,
    expected_source
):

    retrieved, elapsed = retrieve_documents(query)

    expected = normalize_source(
        expected_source
    )

    sources = [
        document["source"]
        for document in retrieved
    ]

    relevance = [
        int(source == expected)
        for source in sources
    ]

    relevant_count = sum(relevance)

    precision = (
        relevant_count / len(sources)
        if sources else 0.0
    )

    hit = int(relevant_count > 0)

    source_recall = float(hit)

    reciprocal_rank = 0.0

    for rank, relevant in enumerate(
        relevance, start=1
    ):

        if relevant:

            reciprocal_rank = 1 / rank

            break

    return {
        "query": query,
        "expected_source": expected,
        "retrieved_sources": sources,
        "retrieved_count": len(sources),
        "relevant_count": relevant_count,
        "precision_at_3": round(precision, 4),
        "source_recall_at_3": source_recall,
        "reciprocal_rank": round(
            reciprocal_rank, 4
        ),
        "hit_at_3": hit,
        "retrieval_time": elapsed,
        "retrieved_documents": retrieved
    }


def main():

    print("===== OPTIMIZED HYBRID RAG EVALUATION =====")

    if not DATASET_PATH.exists():

        print("RAG evaluation dataset not found.")

        return 1

    document_count = ensure_knowledge_base_loaded()

    print("Total indexed chunks:", document_count)

    if document_count == 0:

        print("Knowledge base is empty.")

        return 1

    # Verify source metadata before evaluation.

    metadata_result = collection.get(
        include=["metadatas"]
    )

    indexed_sources = {
        normalize_source(
            (metadata or {}).get(
                "source", "unknown"
            )
        )
        for metadata in metadata_result["metadatas"]
    }

    print("Indexed sources:", sorted(indexed_sources))

    dataset = pd.read_csv(DATASET_PATH)

    if dataset.empty:

        print("Evaluation dataset is empty.")

        return 1

    expected_sources = {
        normalize_source(source)
        for source in dataset["expected_source"]
    }

    missing_sources = (
        expected_sources - indexed_sources
    )

    if missing_sources:

        print(
            "Expected sources missing from index:",
            sorted(missing_sources)
        )

        print(
            "Check knowledge base metadata before evaluation."
        )

        return 1

    # Warm up hybrid retriever.

    retrieve_knowledge("Retrieval warm-up", top_k=1)

    results = []

    for index, row in dataset.iterrows():

        print(
            f"\nTesting {index + 1}/{len(dataset)}",
            flush=True
        )

        result = evaluate_query(
            row["query"],
            row["expected_source"]
        )

        results.append({
            "id": int(row["id"]),
            **result
        })

        print("Query:", result["query"])

        print(
            "Expected Source:",
            result["expected_source"]
        )

        print(
            "Retrieved Sources:",
            result["retrieved_sources"]
        )

        print(
            "Precision@3:",
            result["precision_at_3"]
        )

        print(
            "Source Recall@3:",
            result["source_recall_at_3"]
        )

        print(
            "Reciprocal Rank:",
            result["reciprocal_rank"]
        )

        print(
            "Retrieval Time:",
            result["retrieval_time"],
            "seconds"
        )

    summary = {
        "total_queries": len(results),
        "indexed_chunks": document_count,
        "top_k": TOP_K,

        "mean_precision_at_3": round(
            mean(
                item["precision_at_3"]
                for item in results
            ) * 100,
            2
        ),

        "mean_source_recall_at_3": round(
            mean(
                item["source_recall_at_3"]
                for item in results
            ) * 100,
            2
        ),

        "mean_reciprocal_rank": round(
            mean(
                item["reciprocal_rank"]
                for item in results
            ),
            4
        ),

        "hit_rate_at_3": round(
            mean(
                item["hit_at_3"]
                for item in results
            ) * 100,
            2
        ),

        "average_retrieval_time": round(
            mean(
                item["retrieval_time"]
                for item in results
            ),
            4
        )
    }

    REPORT_FOLDER.mkdir(
        parents=True,
        exist_ok=True
    )

    pd.DataFrame(results).to_csv(
        REPORT_FOLDER /
        "rag_evaluation_results.csv",
        index=False
    )

    report = {
        "evaluation_method": "Source-level relevance proxy",
        "summary": summary,
        "query_results": results
    }

    report_path = (
        REPORT_FOLDER /
        "rag_evaluation_report.json"
    )

    report_path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\n===== FINAL RAG EVALUATION REPORT =====")

    print(json.dumps(summary, indent=4))

    print("\nRAG evaluation reports saved successfully.")

    return 0


if __name__ == "__main__":

    raise SystemExit(main())
