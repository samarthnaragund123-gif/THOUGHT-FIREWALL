import os
import logging
import torch
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Device auto-detection
device = "cuda" if torch.cuda.is_available() else "cpu"
device_name = "CUDA (GPU)" if device == "cuda" else "CPU"

_spam_classifier = None

class PyTorchSpamClassifier:
    """
    Inference wrapper for the custom-trained PyTorch LSTM Spam Classifier.
    Exposes a pipeline-compatible interface returning:
    [{'label': 'LABEL_1' (spam) | 'LABEL_0' (ham), 'score': float}]
    """
    def __init__(self, model_path: str, vocab_path: str, device: str = "cpu"):
        from .spam_lstm_model import SpamLSTMClassifier, CustomSpamTokenizer
        self.device = torch.device(device)
        self.tokenizer = CustomSpamTokenizer.load(vocab_path)
        checkpoint = torch.load(model_path, map_location=self.device)
        
        self.config = checkpoint.get("config", {})
        vocab_size = self.config.get("vocab_size", checkpoint.get("vocab_size", len(self.tokenizer.token2idx)))
        embed_dim = self.config.get("embed_dim", checkpoint.get("embed_dim", 64))
        hidden_dim = self.config.get("hidden_dim", checkpoint.get("hidden_dim", 64))
        num_layers = self.config.get("num_layers", checkpoint.get("num_layers", 1))
        dropout = self.config.get("dropout", checkpoint.get("dropout", 0.3))

        self.model = SpamLSTMClassifier(
            vocab_size=vocab_size,
            embed_dim=embed_dim,
            hidden_dim=hidden_dim,
            num_layers=num_layers,
            dropout=dropout
        ).to(self.device)
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()
        logger.info(f"Custom PyTorch LSTM Spam Classifier loaded on {device_name} successfully.")

    def __call__(self, text: str):
        indices = self.tokenizer.encode(text)
        input_tensor = torch.tensor([indices], dtype=torch.long, device=self.device)
        with torch.no_grad():
            logits = self.model(input_tensor)
            prob = torch.sigmoid(logits).item()

        is_spam = prob >= 0.5
        label = "LABEL_1" if is_spam else "LABEL_0"
        score = prob if is_spam else (1.0 - prob)
        return [{"label": label, "score": float(score)}]


def get_spam_classifier():
    global _spam_classifier
    if _spam_classifier is None:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        model_path = os.path.join(base_dir, "models", "spam_lstm.pt")
        vocab_path = os.path.join(base_dir, "models", "vocab.json")

        if os.path.exists(model_path) and os.path.exists(vocab_path):
            logger.info("Initializing Custom PyTorch LSTM Spam Classifier...")
            try:
                _spam_classifier = PyTorchSpamClassifier(model_path, vocab_path, device=device)
            except Exception as e:
                logger.error(f"Failed to load custom PyTorch LSTM classifier: {e}. Falling back to HuggingFace pipeline.")
                _spam_classifier = None

        if _spam_classifier is None:
            logger.info("Falling back to HuggingFace pretrained Spam Classifier...")
            from transformers import pipeline
            device_idx = 0 if device == "cuda" else -1
            _spam_classifier = pipeline(
                "text-classification",
                model="mrm8488/bert-tiny-finetuned-sms-spam-detection",
                framework="pt",
                device=device_idx
            )
            logger.info("Fallback HuggingFace Spam Classifier initialized.")

    return _spam_classifier

