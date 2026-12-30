
from functools import lru_cache
from pathlib import Path
from threading import RLock

import logging

logger = logging.getLogger(__name__)

MODEL_LOCK = RLock()

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CUSTOM_MODEL_PATH = PROJECT_ROOT / "models" / "scam_detector.pkl"

SMS_MODEL = "rasheq/scam-shield-distilbert"

EMBEDDING_MODEL = (
    "sentence-transformers/all-MiniLM-L6-v2"
)


@lru_cache(maxsize=1)
def _load_sms_classifier():

    from transformers import pipeline

    logger.info("Initializing SMS classifier")

    classifier = pipeline(
        "text-classification",
        model=SMS_MODEL,
        device=-1
    )

    return classifier


def get_sms_classifier():

    with MODEL_LOCK:
        return _load_sms_classifier()


@lru_cache(maxsize=1)
def _load_embedding_model():

    from sentence_transformers import SentenceTransformer

    logger.info("Initializing embedding model")

    model = SentenceTransformer(
        EMBEDDING_MODEL,
        device="cpu"
    )

    return model


def get_embedding_model():

    with MODEL_LOCK:
        return _load_embedding_model()


@lru_cache(maxsize=1)
def _load_custom_scam_model():
    if not CUSTOM_MODEL_PATH.exists():
        return None
    import joblib
    logger.info("Loading custom trained scam classifier from %s", CUSTOM_MODEL_PATH)
    return joblib.load(CUSTOM_MODEL_PATH)


def get_custom_scam_model():
    with MODEL_LOCK:
        return _load_custom_scam_model()


def reload_custom_scam_model():
    with MODEL_LOCK:
        _load_custom_scam_model.cache_clear()
        return _load_custom_scam_model()


def predict_with_custom_model(text):
    if not isinstance(text, str) or not text.strip():
        return None
    model = get_custom_scam_model()
    if model is None:
        return None
    try:
        label = str(model.predict([text])[0])
        confidence = None
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba([text])[0]
            classes = list(model.classes_)
            if label in classes:
                confidence = round(float(probs[classes.index(label)]) * 100, 2)
        return {
            "classification": label,
            "confidence": confidence
        }
    except Exception as exc:
        logger.warning("Custom scam model prediction failed: %s", exc)
        return None


def get_model_cache_status():

    with MODEL_LOCK:

        sms = _load_sms_classifier.cache_info()

        embedding = _load_embedding_model.cache_info()

        custom = _load_custom_scam_model.cache_info()

        return {
            "sms_classifier": {
                "loaded": sms.currsize > 0,
                "cache_hits": sms.hits,
                "cache_misses": sms.misses
            },
            "embedding_model": {
                "loaded": embedding.currsize > 0,
                "cache_hits": embedding.hits,
                "cache_misses": embedding.misses
            },
            "custom_scam_model": {
                "loaded": custom.currsize > 0 and CUSTOM_MODEL_PATH.exists(),
                "available_on_disk": CUSTOM_MODEL_PATH.exists()
            }
        }
