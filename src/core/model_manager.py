
from functools import lru_cache
from threading import RLock

import logging

logger = logging.getLogger(__name__)

MODEL_LOCK = RLock()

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


def get_model_cache_status():

    with MODEL_LOCK:

        sms = _load_sms_classifier.cache_info()

        embedding = _load_embedding_model.cache_info()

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
            }
        }
