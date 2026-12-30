
import hashlib
import logging
import chromadb

from src.core.model_manager import get_embedding_model

from src.rag.config import (
    KNOWLEDGE_FOLDER,
    DATABASE_FOLDER,
    COLLECTION_NAME,
    UPLOADED_COLLECTION_NAME,
    CHUNK_SIZE,
    CHUNK_OVERLAP
)

logger = logging.getLogger(__name__)

DATABASE_FOLDER.mkdir(parents=True, exist_ok=True)

client = chromadb.PersistentClient(
    path=str(DATABASE_FOLDER)
)


collection = client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)

uploaded_collection = client.get_or_create_collection(
    name=UPLOADED_COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"}
)


def split_text(
    text,
    tokenizer,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):
    """Split text into coherent, token-bounded overlapping chunks."""
    if not 0 <= overlap < chunk_size:
        raise ValueError("Invalid chunk overlap")

    paragraphs = [
        p.strip()
        for p in text.replace("\r\n", "\n").split("\n\n")
        if p.strip()
    ]

    if not paragraphs:
        return []

    raw_units = []
    for para in paragraphs:
        para_tokens = tokenizer.encode(
            para,
            add_special_tokens=False,
            truncation=False
        )
        if len(para_tokens) <= chunk_size:
            raw_units.append((para, para_tokens))
        else:
            start = 0
            while start < len(para_tokens):
                end = min(start + chunk_size, len(para_tokens))
                sub_text = tokenizer.decode(
                    para_tokens[start:end],
                    skip_special_tokens=True
                ).strip()
                if sub_text:
                    raw_units.append((sub_text, para_tokens[start:end]))
                if end >= len(para_tokens):
                    break
                start = end - overlap

    chunks = []
    current_parts = []
    current_tokens = 0

    for unit_text, unit_tokens in raw_units:
        unit_len = len(unit_tokens)
        if current_parts and current_tokens + unit_len > chunk_size:
            chunk = "\n\n".join(current_parts).strip()
            if chunk:
                chunks.append(chunk)
            if overlap > 0 and len(current_parts) > 1:
                last_text, last_tokens = current_parts[-1], tokenizer.encode(
                    current_parts[-1], add_special_tokens=False, truncation=False
                )
                if len(last_tokens) <= overlap * 2:
                    current_parts = [last_text]
                    current_tokens = len(last_tokens)
                else:
                    current_parts = []
                    current_tokens = 0
            else:
                current_parts = []
                current_tokens = 0

        current_parts.append(unit_text)
        current_tokens += unit_len

    if current_parts:
        chunk = "\n\n".join(current_parts).strip()
        if chunk:
            chunks.append(chunk)

    return chunks


def _extract_doc_header(text, fallback_stem):
    for line in text.splitlines():
        cleaned = line.lstrip("#").strip()
        if cleaned:
            return cleaned
    return fallback_stem.replace("_", " ").upper()


def load_knowledge_base():

    if not KNOWLEDGE_FOLDER.exists():
        raise FileNotFoundError(
            "Knowledge folder not found"
        )

    files = sorted(
        KNOWLEDGE_FOLDER.glob("*.txt")
    )

    if not files:
        print("No knowledge files found.")
        return

    print("Loading embedding model...", flush=True)

    model = get_embedding_model()

    documents = []
    ids = []
    metadatas = []

    seen = set()

    for file_path in files:

        print("Processing:", file_path.name)

        text = file_path.read_text(
            encoding="utf-8"
        )

        header = _extract_doc_header(text, file_path.stem)

        chunks = split_text(
            text,
            model.tokenizer
        )

        for index, chunk in enumerate(chunks):

            if header.lower() not in chunk.lower():
                enriched_chunk = f"[{header}]\n{chunk}"
            else:
                enriched_chunk = chunk

            content_hash = hashlib.sha256(
                enriched_chunk.encode("utf-8")
            ).hexdigest()

            if content_hash in seen:
                continue

            seen.add(content_hash)

            document_id = (
                f"{file_path.stem}_{index}"
            )

            documents.append(enriched_chunk)

            ids.append(document_id)

            metadatas.append({
                "source": file_path.name,
                "category": file_path.stem,
                "chunk_number": index,
                "content_hash": content_hash
            })

    if not documents:
        print("No valid knowledge chunks found.")
        return

    print("\nGenerating embeddings...", flush=True)

    embeddings = model.encode(
        documents,
        batch_size=16,
        normalize_embeddings=True,
        show_progress_bar=True
    ).tolist()

    existing_ids = set(
        collection.get(include=[])["ids"]
    )

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    stale_ids = list(
        existing_ids - set(ids)
    )

    if stale_ids:
        collection.delete(ids=stale_ids)

    print("\n===== KNOWLEDGE BASE REPORT =====")

    print("Knowledge files:", len(files))

    print("Unique chunks:", len(documents))

    print("Removed stale chunks:", len(stale_ids))

    print("Stored chunks:", collection.count())

    print("Knowledge base updated successfully!")


def ensure_knowledge_base_loaded():
    """Ensure ChromaDB collection is populated (useful on fresh persistent volumes)."""
    if collection.count() == 0:
        logger.info("Knowledge base collection is empty; running initial ingestion.")
        load_knowledge_base()
    return collection.count()


def _lightweight_hash_embeddings(texts, dim=384):
    """Deterministic normalized bag-of-ngrams vector embedding for low-memory environments."""
    import math
    import re
    vectors = []
    for text in texts:
        vec = [0.0] * dim
        tokens = re.findall(r"[a-z0-9]+", str(text).lower())
        for tok in tokens:
            digest = hashlib.sha256(tok.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "little") % dim
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign
        for a, b in zip(tokens, tokens[1:]):
            digest = hashlib.sha256(f"{a}_{b}".encode("utf-8")).digest()
            idx = int.from_bytes(digest[:4], "little") % dim
            vec[idx] += 0.5
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        vectors.append([round(v / norm, 6) for v in vec])
    return vectors


def index_uploaded_dataset_vectors(
    records,
    source_filename="uploaded_dataset.csv",
    mode="append",
    target_collection=None
):
    """Convert uploaded dataset rows into vector embeddings and store them in ChromaDB."""
    import os
    target = target_collection if target_collection is not None else uploaded_collection

    if mode == "replace":
        existing = target.get(include=[])
        existing_ids = existing.get("ids") or []
        if existing_ids:
            for start in range(0, len(existing_ids), 500):
                target.delete(ids=existing_ids[start:start + 500])

    documents = []
    ids = []
    metadatas = []
    seen = set()

    for row in records:
        message = str(row.get("message", "")).strip()
        label = str(row.get("label", "")).strip().lower()
        if not message or label not in {"scam", "legitimate"}:
            continue

        doc_text = (
            f"[UPLOADED DATASET - {label.upper()}]\n"
            f"Message: {message}\n"
            f"Classification: {label.upper()}\n"
            f"Source: {source_filename}"
        )
        content_hash = hashlib.sha256(
            f"{label}:{message.lower()}".encode("utf-8")
        ).hexdigest()

        if content_hash in seen:
            continue
        seen.add(content_hash)

        documents.append(doc_text)
        ids.append(f"uploaded_{content_hash[:24]}")
        metadatas.append({
            "source": source_filename,
            "category": f"uploaded_{label}",
            "label": label,
            "content_hash": content_hash
        })

    if not documents:
        return {
            "collection": UPLOADED_COLLECTION_NAME,
            "chunks_indexed": 0,
            "total_vector_chunks": target.count()
        }

    low_memory = (
        os.getenv("LOW_MEMORY_MODE")
        or os.getenv("RENDER", "false")
    ).lower() == "true"

    if low_memory:
        embeddings = _lightweight_hash_embeddings(documents)
    else:
        model = get_embedding_model()
        embeddings = model.encode(
            documents,
            batch_size=32,
            normalize_embeddings=True,
            show_progress_bar=False
        ).tolist()

    batch_size = 250
    for start in range(0, len(documents), batch_size):
        end = start + batch_size
        target.upsert(
            ids=ids[start:end],
            documents=documents[start:end],
            embeddings=embeddings[start:end],
            metadatas=metadatas[start:end]
        )

    return {
        "collection": UPLOADED_COLLECTION_NAME,
        "chunks_indexed": len(documents),
        "total_vector_chunks": target.count()
    }


if __name__ == "__main__":

    load_knowledge_base()
