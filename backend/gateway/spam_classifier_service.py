from __future__ import annotations
import os
import sys
import time
import logging
from typing import Dict, Any, Optional

import torch
from fastapi import HTTPException

# Ensure backend root is in sys.path
backend_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if backend_root not in sys.path:
    sys.path.insert(0, backend_root)

from social_engineering_agent.spam_lstm_model import SpamLSTMClassifier, CustomSpamTokenizer

logger = logging.getLogger(__name__)

# Constants
MAX_MESSAGE_LENGTH = 1000  # Sensible max length for SMS messages to prevent abuse


class SMSClassifierService:
    """
    Singleton service managing the trained PyTorch LSTM SMS Spam Classifier.
    Loads checkpoint and vocabulary once at startup into memory.
    """
    _instance: Optional[SMSClassifierService] = None

    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model: Optional[SpamLSTMClassifier] = None
        self.tokenizer: Optional[CustomSpamTokenizer] = None
        self.config: Dict[str, Any] = {}
        self.is_ready: bool = False
        self.checkpoint_path: str = ""
        self.vocab_path: str = ""

    @classmethod
    def get_instance(cls) -> SMSClassifierService:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def _resolve_model_paths(self) -> tuple[str, str]:
        """Locates the trained checkpoint and vocabulary in standard repository locations."""
        repo_root = os.path.abspath(os.path.join(backend_root, ".."))

        # Primary location: models_out/sms_spam/
        p1_model = os.path.join(repo_root, "models_out", "sms_spam", "best_model.pt")
        p1_vocab = os.path.join(repo_root, "models_out", "sms_spam", "vocab.json")

        # Secondary location: backend/social_engineering_agent/models/
        p2_model = os.path.join(backend_root, "social_engineering_agent", "models", "spam_lstm.pt")
        p2_vocab = os.path.join(backend_root, "social_engineering_agent", "models", "vocab.json")

        if os.path.isfile(p1_model) and os.path.isfile(p1_vocab):
            return p1_model, p1_vocab
        elif os.path.isfile(p2_model) and os.path.isfile(p2_vocab):
            return p2_model, p2_vocab
        else:
            raise FileNotFoundError(
                f"Trained SMS Spam Classifier files not found. Looked in:\n"
                f"  - {p1_model} and {p1_vocab}\n"
                f"  - {p2_model} and {p2_vocab}\n"
                "Please run 'python scripts/train_sms_lstm.py' to generate the model."
            )

    def load_model(self) -> None:
        """Loads the checkpoint, configuration, and vocabulary into memory at application startup."""
        if self.is_ready:
            return

        try:
            model_path, vocab_path = self._resolve_model_paths()
            self.checkpoint_path = model_path
            self.vocab_path = vocab_path

            logger.info(f"Loading SMS Spam Classifier from: {model_path}")
            self.tokenizer = CustomSpamTokenizer.load(vocab_path)
            checkpoint = torch.load(model_path, map_location=self.device)

            self.config = checkpoint.get("config", {})
            vocab_size = self.config.get("vocab_size", len(self.tokenizer.token2idx))
            embed_dim = self.config.get("embed_dim", 64)
            hidden_dim = self.config.get("hidden_dim", 64)
            num_layers = self.config.get("num_layers", 1)
            dropout = self.config.get("dropout", 0.3)

            self.model = SpamLSTMClassifier(
                vocab_size=vocab_size,
                embed_dim=embed_dim,
                hidden_dim=hidden_dim,
                num_layers=num_layers,
                dropout=dropout
            ).to(self.device)

            self.model.load_state_dict(checkpoint["model_state_dict"])
            self.model.eval()
            self.is_ready = True
            logger.info(
                f"SMS Spam Classifier loaded successfully on {self.device}. "
                f"Vocab size: {vocab_size}, best epoch: {checkpoint.get('best_epoch', 'unknown')}."
            )
        except Exception as e:
            logger.error(f"Failed to load SMS Spam Classifier model: {e}")
            self.is_ready = False
            self.model = None
            self.tokenizer = None

    def predict(self, message: str) -> Dict[str, Any]:
        """
        Validates input, runs inference using exact training tokenization/padding,
        and returns a detailed prediction dictionary.
        """
        # Validate model readiness
        if not self.is_ready or self.model is None or self.tokenizer is None:
            # Attempt a lazy reload in case it was generated after startup
            self.load_model()
            if not self.is_ready or self.model is None or self.tokenizer is None:
                raise HTTPException(
                    status_code=503,
                    detail="SMS Spam classifier model is unavailable or checkpoint is missing."
                )

        # Validate message input
        if not isinstance(message, str):
            raise HTTPException(status_code=400, detail="The 'message' field must be a string.")

        clean_message = message.strip()
        if not clean_message:
            raise HTTPException(status_code=400, detail="The 'message' field cannot be empty.")

        if len(clean_message) > MAX_MESSAGE_LENGTH:
            raise HTTPException(
                status_code=400,
                detail=f"Message exceeds maximum allowed length of {MAX_MESSAGE_LENGTH} characters."
            )

        start_time = time.perf_counter()

        # Tokenize and pad using exact training parameters
        indices = self.tokenizer.encode(clean_message)
        input_tensor = torch.tensor([indices], dtype=torch.long, device=self.device)

        with torch.no_grad():
            logits = self.model(input_tensor)
            prob = torch.sigmoid(logits).item()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        is_spam = bool(prob >= 0.5)
        label_id = 1 if is_spam else 0
        label_name = "SPAM" if is_spam else "HAM"
        confidence = prob if is_spam else (1.0 - prob)

        return {
            "message": clean_message,
            "is_spam": is_spam,
            "label": label_name,
            "label_id": label_id,
            "spam_score": round(prob * 100.0, 2),        # Clearly named spam score: 0.0 - 100.0
            "spam_probability": round(prob, 4),           # 0.0 - 1.0 probability
            "confidence": round(confidence * 100.0, 2),   # 50.0 - 100.0% confidence
            "inference_time_ms": round(elapsed_ms, 2),
            "model_name": "SpamLSTMClassifier-v1"
        }


def get_sms_classifier_service() -> SMSClassifierService:
    """Helper to retrieve the singleton instance."""
    return SMSClassifierService.get_instance()
