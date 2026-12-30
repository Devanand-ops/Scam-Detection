
import hashlib
import json
import math
import os
import re
from collections import Counter

from src.rag.knowledge_base import (
    collection,
    uploaded_collection,
    ensure_knowledge_base_loaded
)

from src.rag.config import (
    TOP_K,
    SEARCH_CANDIDATES,
    MAX_DISTANCE,
    MIN_RELEVANCE_SCORE,
    SEMANTIC_WEIGHT,
    KEYWORD_WEIGHT
)


STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "has", "have", "he", "in", "is", "it", "its", "me", "my", "of",
    "on", "or", "our", "she", "that", "the", "their", "them", "they",
    "this", "to", "us", "was", "we", "will", "with", "you", "your"
}

TOKEN_SYNONYMS = {
    "one-time": ["otp"],
    "verification": ["otp", "kyc"],
    "password": ["otp", "pin"],
    "package": ["parcel", "courier", "shipment"],
    "parcel": ["package", "courier", "shipment"],
    "prize": ["lottery", "reward"],
    "reward": ["lottery", "prize"],
    "cashback": ["upi", "reward"],
    "qr": ["upi"],
    "recruiter": ["job", "recruitment"],
    "appointment": ["job", "joining"],
    "identity": ["kyc"],
    "banking": ["bank", "kyc", "upi", "otp"]
}


def _tokenize(text, expand_synonyms=False):
    tokens = re.findall(r"[a-z0-9]+", str(text).lower())
    filtered = [
        tok for tok in tokens
        if len(tok) > 1 and tok not in STOPWORDS
    ]
    if expand_synonyms:
        expanded = list(filtered)
        for tok in filtered:
            expanded.extend(TOKEN_SYNONYMS.get(tok, []))
        return expanded
    return filtered


def _compute_bm25_scores(query_tokens, docs):
    """Compute normalized BM25 keyword scores across all indexed documents."""
    if not query_tokens or not docs:
        return {}

    n_docs = len(docs)
    doc_tokens_map = {}
    df = Counter()
    total_len = 0

    for doc_id, text in docs:
        tokens = _tokenize(text)
        doc_tokens_map[doc_id] = tokens
        total_len += len(tokens)
        for term in set(tokens):
            df[term] += 1

    avg_len = max(total_len / n_docs, 1.0)
    k1 = 1.5
    b = 0.75

    raw_scores = {}
    query_counts = Counter(query_tokens)

    for doc_id, tokens in doc_tokens_map.items():
        if not tokens:
            raw_scores[doc_id] = 0.0
            continue
        tf = Counter(tokens)
        doc_len = len(tokens)
        score = 0.0
        for term, q_weight in query_counts.items():
            if term not in tf:
                continue
            idf = math.log(1.0 + (n_docs - df[term] + 0.5) / (df[term] + 0.5))
            freq = tf[term]
            denom = freq + k1 * (1.0 - b + b * (doc_len / avg_len))
            score += q_weight * idf * (freq * (k1 + 1.0)) / max(denom, 1e-9)
        raw_scores[doc_id] = score

    max_score = max(raw_scores.values(), default=0.0)
    if max_score <= 0.0:
        return {doc_id: 0.0 for doc_id in doc_tokens_map}

    return {
        doc_id: round(score / max_score, 4)
        for doc_id, score in raw_scores.items()
    }


def _bigrams(tokens):
    if len(tokens) < 2:
        return set()
    return set(zip(tokens, tokens[1:]))


def _jaccard_similarity(tokens_a, tokens_b):
    set_a, set_b = set(tokens_a), set(tokens_b)
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / len(set_a | set_b)


def _rerank_candidate(query_tokens, query_bigrams, doc_text, metadata, semantic_score, keyword_score):
    """Rerank candidate combining hybrid score, bigram matches, and category alignment."""
    doc_tokens = _tokenize(doc_text)
    doc_bigrams = _bigrams(doc_tokens)

    bigram_overlap = (
        len(query_bigrams & doc_bigrams) / max(len(query_bigrams), 1)
        if query_bigrams else 0.0
    )

    category = str((metadata or {}).get("category", "")).replace("_", " ").lower()
    category_tokens = set(_tokenize(category))
    category_overlap = (
        len(set(query_tokens) & category_tokens) / max(len(category_tokens), 1)
        if category_tokens else 0.0
    )

    hybrid = (
        SEMANTIC_WEIGHT * semantic_score
        + KEYWORD_WEIGHT * keyword_score
    )

    rerank_score = (
        0.75 * hybrid
        + 0.15 * bigram_overlap
        + 0.10 * category_overlap
    )
    return round(min(1.0, max(0.0, rerank_score)), 4)


def _compute_tfidf_cosine_scores(query_tokens, docs):
    """Lightweight pure-Python TF-IDF cosine similarity for low-memory environments."""
    if not query_tokens or not docs:
        return {}

    n_docs = len(docs)
    doc_tokens_map = {}
    df = Counter()
    for doc_id, text in docs:
        tokens = _tokenize(text, expand_synonyms=False)
        doc_tokens_map[doc_id] = tokens
        for term in set(tokens):
            df[term] += 1

    idf = {
        term: math.log((n_docs + 1.0) / (freq + 1.0)) + 1.0
        for term, freq in df.items()
    }

    q_tf = Counter(query_tokens)
    q_vec = {t: c * idf.get(t, 1.0) for t, c in q_tf.items()}
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0

    scores = {}
    for doc_id, tokens in doc_tokens_map.items():
        if not tokens:
            scores[doc_id] = 0.0
            continue
        d_tf = Counter(tokens)
        d_vec = {t: c * idf.get(t, 1.0) for t, c in d_tf.items()}
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec[t] * d_vec.get(t, 0.0) for t in q_vec)
        scores[doc_id] = max(0.0, min(1.0, dot / (q_norm * d_norm)))
    return scores


def retrieve_knowledge(query, top_k=TOP_K):

    if not query or not str(query).strip():
        return []

    if top_k <= 0:
        return []

    low_memory = (
        os.getenv("LOW_MEMORY_MODE")
        or os.getenv("RENDER", "false")
    ).lower() == "true"

    document_count = collection.count()
    if document_count == 0:
        document_count = ensure_knowledge_base_loaded()

    if document_count == 0:
        raise RuntimeError(
            "Knowledge base is empty. Run ingestion first."
        )

    all_records = collection.get(
        include=["documents", "metadatas"]
    )

    all_ids = list(all_records.get("ids") or [])
    all_docs = list(all_records.get("documents") or [])
    all_metas = list(all_records.get("metadatas") or [])

    uploaded_count = uploaded_collection.count()
    if uploaded_count > 0:
        up_records = uploaded_collection.get(
            include=["documents", "metadatas"]
        )
        all_ids.extend(up_records.get("ids") or [])
        all_docs.extend(up_records.get("documents") or [])
        all_metas.extend(up_records.get("metadatas") or [])

    query_tokens = _tokenize(query, expand_synonyms=True)
    query_bigrams = _bigrams(_tokenize(query, expand_synonyms=False))

    bm25_scores = _compute_bm25_scores(
        query_tokens,
        list(zip(all_ids, all_docs))
    )

    candidate_count = min(
        max(SEARCH_CANDIDATES, top_k * 3),
        document_count
    )

    candidates = {}

    if low_memory:
        tfidf_scores = _compute_tfidf_cosine_scores(
            query_tokens,
            list(zip(all_ids, all_docs))
        )
        for doc_id, doc, meta in zip(all_ids, all_docs, all_metas):
            if not doc:
                continue
            sim = tfidf_scores.get(doc_id, 0.0)
            candidates[doc_id] = {
                "id": doc_id,
                "content": doc,
                "metadata": meta or {},
                "distance": round(max(0.0, 1.0 - sim), 4)
            }
    else:
        from src.core.model_manager import get_embedding_model

        model = get_embedding_model()

        query_embedding = model.encode(
            [query],
            normalize_embeddings=True
        ).tolist()

        collections_to_query = [(collection, candidate_count)]
        if uploaded_count > 0:
            collections_to_query.append(
                (uploaded_collection, min(candidate_count, uploaded_count))
            )

        for target_col, n_res in collections_to_query:
            semantic_results = target_col.query(
                query_embeddings=query_embedding,
                n_results=n_res,
                include=[
                    "documents",
                    "metadatas",
                    "distances"
                ]
            )

            sem_ids = (semantic_results.get("ids") or [[]])[0]
            sem_docs = (semantic_results.get("documents") or [[]])[0]
            sem_metas = (semantic_results.get("metadatas") or [[]])[0]
            sem_dists = (semantic_results.get("distances") or [[]])[0]

            for doc_id, doc, meta, dist in zip(sem_ids, sem_docs, sem_metas, sem_dists):
                if not doc:
                    continue
                candidates[doc_id] = {
                    "id": doc_id,
                    "content": doc,
                    "metadata": meta or {},
                    "distance": float(dist)
                }

        top_keyword_ids = sorted(
            bm25_scores.keys(),
            key=lambda did: bm25_scores[did],
            reverse=True
        )[:candidate_count]

        id_to_record = {
            did: (doc, meta or {})
            for did, doc, meta in zip(all_ids, all_docs, all_metas)
        }

        for doc_id in top_keyword_ids:
            if bm25_scores.get(doc_id, 0.0) <= 0.0:
                continue
            if doc_id not in candidates and doc_id in id_to_record:
                doc, meta = id_to_record[doc_id]
                if not doc:
                    continue
                doc_emb = model.encode([doc], normalize_embeddings=True)[0]
                q_emb = query_embedding[0]
                cosine_sim = sum(a * b for a, b in zip(q_emb, doc_emb))
                candidates[doc_id] = {
                    "id": doc_id,
                    "content": doc,
                    "metadata": meta,
                    "distance": max(0.0, 1.0 - float(cosine_sim))
                }

    scored_candidates = []
    for item in candidates.values():
        distance = item["distance"]
        semantic_score = round(max(0.0, 1.0 - distance), 4)
        keyword_score = bm25_scores.get(item["id"], 0.0)

        # Relevance filter: reject low-signal noise
        if not low_memory and distance > MAX_DISTANCE and keyword_score < 0.2:
            continue
        if low_memory and keyword_score < 0.15 and semantic_score < 0.15:
            continue

        rerank_score = _rerank_candidate(
            query_tokens=query_tokens,
            query_bigrams=query_bigrams,
            doc_text=item["content"],
            metadata=item["metadata"],
            semantic_score=semantic_score,
            keyword_score=keyword_score
        )

        min_score = 0.12 if low_memory else MIN_RELEVANCE_SCORE
        if rerank_score < min_score:
            continue

        scored_candidates.append({
            **item,
            "semantic_score": semantic_score,
            "keyword_score": keyword_score,
            "rerank_score": rerank_score
        })

    # Sort by rerank_score descending, then distance ascending
    scored_candidates.sort(
        key=lambda c: (-c["rerank_score"], c["distance"])
    )

    retrieved_documents = []
    seen_hashes = set()
    seen_token_sets = []

    for item in scored_candidates:
        document = item["content"]
        metadata = item["metadata"]

        content_hash = metadata.get("content_hash") or hashlib.sha256(
            document.encode("utf-8")
        ).hexdigest()

        if content_hash in seen_hashes:
            continue

        doc_tokens = _tokenize(document)
        if any(_jaccard_similarity(doc_tokens, prev) >= 0.80 for prev in seen_token_sets):
            continue

        seen_hashes.add(content_hash)
        seen_token_sets.append(doc_tokens)

        retrieved_documents.append({
            "content": document,
            "source": metadata.get("source", "Unknown"),
            "category": metadata.get("category", "Unknown"),
            "distance": round(float(item["distance"]), 4),
            "semantic_score": item["semantic_score"],
            "keyword_score": item["keyword_score"],
            "rerank_score": item["rerank_score"]
        })

        if len(retrieved_documents) >= top_k:
            break

    return retrieved_documents


def main():

    print("===== OPTIMIZED RAG RETRIEVER =====")

    query = input(
        "Enter suspicious message: "
    )

    results = retrieve_knowledge(query)

    print("\nRetrieved chunks:", len(results))

    print(json.dumps(
        results,
        indent=4,
        ensure_ascii=False
    ))


if __name__ == "__main__":

    main()
