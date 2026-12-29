# Scam Detector

Deep learning project for detecting scams across **text messages** (SMS, email, chat) and **URLs/websites** (phishing links, suspicious domains) using **PyTorch**, **HuggingFace Transformers**, and **Jupyter Notebooks**.

## Project Structure

```text
.
├── .venv/                      # Local Python virtual environment
├── data/
│   ├── raw/                    # Raw datasets (SMS/email text, phishing URLs)
│   ├── processed/              # Cleaned and split train/val/test datasets
│   └── external/               # External blacklists, lexicons, or reference data
├── models/                     # Saved PyTorch checkpoints & HuggingFace weights
├── notebooks/                  # Jupyter notebooks for EDA & experimentation
│   ├── 01_eda_text_scams.ipynb
│   └── 02_eda_phishing_urls.ipynb
├── scripts/                    # CLI / helper scripts for training & evaluation
├── src/
│   └── scam_detector/
│       ├── config.py           # Paths, model names, and training defaults
│       ├── data/               # Dataset loading & preprocessing
│       ├── features/           # URL lexical/domain feature extraction
│       ├── models/             # PyTorch & Transformer model definitions
│       ├── training/           # Training & evaluation loops
│       └── inference/          # Prediction pipelines for text and URLs
├── tests/                      # Unit tests (pytest)
├── .env.example                # Environment variable template
├── pyproject.toml              # Package & pytest configuration
└── requirements.txt            # Python dependencies
```

## Setup

### 1. Activate the virtual environment (Windows PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1
```

### 2. Install or update dependencies

```powershell
pip install -r requirements.txt
pip install -e . --no-deps
```

### 3. Register the Jupyter kernel (optional, if running notebooks)

```powershell
python -m ipykernel install --user --name scam-detector --display-name "Python (scam-detector)"
```

### 4. Run tests

```powershell
pytest
```
