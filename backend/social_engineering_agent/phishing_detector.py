import logging
import os
import sys
import torch
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

device = "cuda" if torch.cuda.is_available() else "cpu"
device_name = "CUDA (GPU)" if device == "cuda" else "CPU"

_phishing_classifier = None

# Resolve paths
_this_dir  = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_this_dir, "..", ".."))

def _get_model_paths():
    """Check primary (models_out/) then secondary (local models/) location."""
    p1_model = os.path.join(_repo_root, "models_out", "phishing", "best_model.pt")
    p1_vocab = os.path.join(_repo_root, "models_out", "phishing", "vocab.json")
    p2_model = os.path.join(_this_dir, "models", "phishing_lstm.pt")
    p2_vocab = os.path.join(_this_dir, "models", "phishing_vocab.json")
    if os.path.isfile(p1_model) and os.path.isfile(p1_vocab):
        return p1_model, p1_vocab
    if os.path.isfile(p2_model) and os.path.isfile(p2_vocab):
        return p2_model, p2_vocab
    return None, None


class PyTorchPhishingClassifier:
    """
    Inference wrapper for the custom-trained PyTorch Bidirectional LSTM Phishing Classifier.
    Exposes a pipeline-compatible interface returning:
      [{'label': 'LABEL_1' (phishing) | 'LABEL_0' (legit), 'score': float}]
    """
    def __init__(self, model_path: str, vocab_path: str, device: str = "cpu"):
        # Import from same package directory
        sys.path.insert(0, _this_dir)
        from phishing_lstm_model import PhishingLSTMClassifier, CustomPhishingTokenizer

        self.device = torch.device(device)
        self.tokenizer = CustomPhishingTokenizer.load(vocab_path)
        checkpoint = torch.load(model_path, map_location=self.device)

        cfg = checkpoint.get("config", {})
        self.model = PhishingLSTMClassifier(
            vocab_size=cfg.get("vocab_size", len(self.tokenizer.token2idx)),
            embed_dim=cfg.get("embed_dim", 128),
            hidden_dim=cfg.get("hidden_dim", 128),
            num_layers=cfg.get("num_layers", 2),
            dropout=cfg.get("dropout", 0.3),
        ).to(self.device)
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()
        logger.info(
            f"Custom PyTorch Phishing LSTM loaded on {device_name} "
            f"(vocab={len(self.tokenizer.token2idx):,}, "
            f"best_epoch={checkpoint.get('best_epoch', '?')})."
        )

    def __call__(self, text: str):
        indices = self.tokenizer.encode(text)
        x = torch.tensor([indices], dtype=torch.long, device=self.device)
        with torch.no_grad():
            prob = torch.sigmoid(self.model(x)).item()
        is_phishing = prob >= 0.5
        label = "LABEL_1" if is_phishing else "LABEL_0"
        score = prob if is_phishing else (1.0 - prob)
        return [{"label": label, "score": float(score)}]


def get_phishing_classifier():
    global _phishing_classifier
    if _phishing_classifier is None:
        model_path, vocab_path = _get_model_paths()

        if model_path and vocab_path:
            logger.info("Initializing Custom PyTorch Phishing LSTM Classifier...")
            try:
                _phishing_classifier = PyTorchPhishingClassifier(model_path, vocab_path, device=device)
            except Exception as e:
                logger.error(f"Failed to load custom phishing model: {e}. Falling back to HuggingFace.")
                _phishing_classifier = None

        if _phishing_classifier is None:
            logger.info("Falling back to HuggingFace pretrained Phishing Classifier...")
            from transformers import pipeline
            device_idx = 0 if device == "cuda" else -1
            _phishing_classifier = pipeline(
                "text-classification",
                model="ealvaradob/bert-finetuned-phishing",
                framework="pt",
                device=device_idx,
            )
            logger.info("Fallback HuggingFace Phishing Classifier initialized.")

    return _phishing_classifier
