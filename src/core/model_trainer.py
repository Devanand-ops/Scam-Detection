from datetime import datetime, timezone
import io
import json
from pathlib import Path
import re

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    precision_score,
    recall_score
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
MODELS_DIR = PROJECT_ROOT / "models"

TRAIN_PATH = PROCESSED_DIR / "train.csv"
TEST_PATH = PROCESSED_DIR / "test.csv"
DATASET_PATH = PROCESSED_DIR / "scam_dataset.csv"
MODEL_PATH = MODELS_DIR / "scam_detector.pkl"
METADATA_PATH = MODELS_DIR / "training_metadata.json"

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

TEXT_COLUMN_CANDIDATES = (
    "message",
    "content",
    "text",
    "clean_message",
    "sms",
    "email",
    "body"
)

LABEL_COLUMN_CANDIDATES = (
    "label",
    "actual",
    "class",
    "target",
    "is_scam"
)

SCAM_LABELS = {
    "1", "1.0", "scam", "spam", "fraud", "phishing", "malicious", "true"
}

LEGIT_LABELS = {
    "0", "0.0", "legitimate", "ham", "safe", "normal", "benign", "false"
}


def _normalize_label(value):
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    cleaned = str(value).strip().lower()
    if cleaned in SCAM_LABELS:
        return "scam"
    if cleaned in LEGIT_LABELS:
        return "legitimate"
    return None


def _clean_message(text):
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def parse_uploaded_dataset(file_bytes, filename="dataset.csv"):
    """Parse an uploaded CSV/TSV/TXT dataset into normalized (message, label) records."""
    if not file_bytes:
        raise ValueError("Uploaded dataset file is empty.")
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise ValueError("Dataset file exceeds the 10 MB limit.")

    try:
        text_data = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text_data = file_bytes.decode("latin-1")

    ext = Path(filename or "").suffix.lower()
    sep = "\t" if ext in {".tsv", ".txt"} else ","

    try:
        df = pd.read_csv(io.StringIO(text_data), sep=sep)
    except Exception as exc:
        raise ValueError(f"Could not parse dataset file: {exc}") from exc

    if df.empty:
        raise ValueError("Uploaded dataset has no rows.")

    # Handle headerless 2-column files (like SMSSpamCollection)
    lower_cols = {str(c).strip().lower(): c for c in df.columns}
    text_col = next((lower_cols[c] for c in TEXT_COLUMN_CANDIDATES if c in lower_cols), None)
    label_col = next((lower_cols[c] for c in LABEL_COLUMN_CANDIDATES if c in lower_cols), None)

    if (text_col is None or label_col is None) and len(df.columns) >= 2:
        # Retry reading without header if first row looks like label+text
        df_no_header = pd.read_csv(io.StringIO(text_data), sep=sep, header=None)
        first_col_norm = _normalize_label(df_no_header.iloc[0, 0])
        second_col_norm = _normalize_label(df_no_header.iloc[0, 1])
        if first_col_norm is not None:
            df = df_no_header.iloc[:, :2].copy()
            df.columns = ["label", "message"]
            label_col = "label"
            text_col = "message"
        elif second_col_norm is not None:
            df = df_no_header.iloc[:, :2].copy()
            df.columns = ["message", "label"]
            text_col = "message"
            label_col = "label"

    if text_col is None or label_col is None:
        raise ValueError(
            "Dataset must contain text ('message' or 'content') and label ('label' or 'actual') columns."
        )

    cleaned = pd.DataFrame({
        "message": df[text_col].apply(_clean_message),
        "label": df[label_col].apply(_normalize_label)
    })
    cleaned = cleaned[(cleaned["message"] != "") & cleaned["label"].notna()].copy()
    cleaned = cleaned.drop_duplicates(subset=["message", "label"]).reset_index(drop=True)

    if cleaned.empty:
        raise ValueError(
            "No valid rows found. Labels must be scam/spam/1 or legitimate/ham/0."
        )

    return cleaned


def train_and_save_model(uploaded_df, mode="append", source_filename="uploaded_dataset.csv"):
    """Update the processed dataset, train the TF-IDF + LogisticRegression model, and persist artifacts."""
    mode_normalized = str(mode or "append").strip().lower()
    if mode_normalized not in {"append", "replace"}:
        raise ValueError("Training mode must be 'append' or 'replace'.")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    uploaded_rows = len(uploaded_df)

    if mode_normalized == "append" and TRAIN_PATH.exists():
        existing_frames = [pd.read_csv(TRAIN_PATH)]
        if TEST_PATH.exists():
            existing_frames.append(pd.read_csv(TEST_PATH))
        existing_df = pd.concat(existing_frames, ignore_index=True)
        existing_df = pd.DataFrame({
            "message": existing_df["message"].apply(_clean_message),
            "label": existing_df["label"].apply(_normalize_label)
        })
        combined_df = pd.concat([existing_df, uploaded_df], ignore_index=True)
    else:
        combined_df = uploaded_df.copy()

    combined_df = combined_df[
        (combined_df["message"] != "") & combined_df["label"].notna()
    ].drop_duplicates(subset=["message", "label"]).reset_index(drop=True)

    label_counts = combined_df["label"].value_counts().to_dict()
    if len(label_counts) < 2:
        raise ValueError(
            "Training dataset must contain both 'scam' and 'legitimate' examples."
        )

    min_class_count = min(label_counts.values())
    if len(combined_df) >= 10 and min_class_count >= 2:
        X_train, X_test, y_train, y_test = train_test_split(
            combined_df["message"],
            combined_df["label"],
            test_size=0.20,
            random_state=42,
            stratify=combined_df["label"]
        )
    else:
        X_train = combined_df["message"]
        y_train = combined_df["label"]
        X_test = combined_df["message"]
        y_test = combined_df["label"]

    pipeline = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                stop_words="english",
                ngram_range=(1, 2),
                max_features=10000
            )
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced"
            )
        )
    ])

    pipeline.fit(X_train, y_train)
    y_pred = pipeline.predict(X_test)

    train_df = pd.DataFrame({"message": X_train, "label": y_train})
    test_df = pd.DataFrame({"message": X_test, "label": y_test})
    full_df = pd.DataFrame({
        "label": combined_df["label"],
        "message": combined_df["message"],
        "clean_message": combined_df["message"].str.lower()
    })

    train_df.to_csv(TRAIN_PATH, index=False, encoding="utf-8")
    test_df.to_csv(TEST_PATH, index=False, encoding="utf-8")
    full_df.to_csv(DATASET_PATH, index=False, encoding="utf-8")
    joblib.dump(pipeline, MODEL_PATH)

    # Convert uploaded dataset records into vectors and store them in ChromaDB
    from src.rag.knowledge_base import index_uploaded_dataset_vectors
    vector_report = index_uploaded_dataset_vectors(
        records=uploaded_df.to_dict(orient="records"),
        source_filename=source_filename,
        mode=mode_normalized
    )

    metadata = {
        "trained_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mode": mode_normalized,
        "source_filename": source_filename,
        "uploaded_rows": int(uploaded_rows),
        "total_dataset_rows": int(len(combined_df)),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "label_distribution": {str(k): int(v) for k, v in label_counts.items()},
        "metrics": {
            "accuracy": round(float(accuracy_score(y_test, y_pred)) * 100, 2),
            "precision": round(float(precision_score(y_test, y_pred, pos_label="scam", zero_division=0)) * 100, 2),
            "recall": round(float(recall_score(y_test, y_pred, pos_label="scam", zero_division=0)) * 100, 2),
            "f1_score": round(float(f1_score(y_test, y_pred, pos_label="scam", zero_division=0)) * 100, 2)
        },
        "vector_store": vector_report,
        "model_path": (
            str(MODEL_PATH.relative_to(PROJECT_ROOT)).replace("\\", "/")
            if MODEL_PATH.is_relative_to(PROJECT_ROOT)
            else str(MODEL_PATH).replace("\\", "/")
        )
    }

    METADATA_PATH.write_text(json.dumps(metadata, indent=4), encoding="utf-8")

    from src.core.model_manager import reload_custom_scam_model
    reload_custom_scam_model()

    return metadata


def get_training_status():
    """Return latest model training metadata and dataset statistics if available."""
    metadata = None
    if METADATA_PATH.exists():
        try:
            metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
        except Exception:
            metadata = None

    dataset_rows = None
    if DATASET_PATH.exists():
        try:
            dataset_rows = len(pd.read_csv(DATASET_PATH))
        except Exception:
            dataset_rows = None

    return {
        "model_available": MODEL_PATH.exists(),
        "dataset_rows": dataset_rows,
        "last_training": metadata
    }
