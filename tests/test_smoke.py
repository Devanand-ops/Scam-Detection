"""Smoke tests to verify package structure and core library imports."""

from scam_detector.config import DATA_DIR, MODELS_DIR, PROJECT_ROOT, ModelConfig


def test_project_paths_exist() -> None:
    """Ensure core project directories are present."""
    assert PROJECT_ROOT.exists()
    assert DATA_DIR.exists()
    assert MODELS_DIR.exists()


def test_default_model_config() -> None:
    """Ensure default ModelConfig initializes with expected defaults."""
    cfg = ModelConfig()
    assert cfg.max_text_length > 0
    assert cfg.max_url_length > 0
    assert cfg.text_model_name
    assert cfg.url_model_name


def test_core_dependencies_importable() -> None:
    """Ensure PyTorch, Transformers, pandas, and tldextract import cleanly."""
    import pandas  # noqa: F401
    import tldextract  # noqa: F401
    import torch  # noqa: F401
    import transformers  # noqa: F401
