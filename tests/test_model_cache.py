
import time
import json

from src.core.model_manager import (
    get_embedding_model,
    get_sms_classifier,
    get_model_cache_status
)


def test_model(name, loader):

    print(f"\n===== {name} =====", flush=True)

    start = time.perf_counter()

    first_model = loader()

    first_time = time.perf_counter() - start

    start = time.perf_counter()

    second_model = loader()

    second_time = time.perf_counter() - start

    same_instance = first_model is second_model

    print(f"First load: {first_time:.6f} seconds")
    print(f"Second load: {second_time:.6f} seconds")
    print("Same model instance:", same_instance)

    assert same_instance, "Model caching failed"

    print("Result: PASSED")


def main():

    print("===== MODEL CACHE TEST =====")

    print("\nInitial cache status:")

    print(json.dumps(
        get_model_cache_status(),
        indent=4
    ))

    test_model(
        "Embedding Model",
        get_embedding_model
    )

    test_model(
        "SMS Classifier",
        get_sms_classifier
    )

    print("\n===== FINAL CACHE STATUS =====")

    print(json.dumps(
        get_model_cache_status(),
        indent=4
    ))


if __name__ == "__main__":
    main()
