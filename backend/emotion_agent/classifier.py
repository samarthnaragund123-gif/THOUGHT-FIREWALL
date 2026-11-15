import os
import sys
import logging
import torch
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

_this_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_this_dir, "..", ".."))

device = "cuda" if torch.cuda.is_available() else "cpu"
device_name = "CUDA (GPU)" if device == "cuda" else "CPU"

_emotion_classifier = None

def _get_model_paths():
    p1_model = os.path.join(_repo_root, "models_out", "emotion", "best_model.pt")
    p1_vocab = os.path.join(_repo_root, "models_out", "emotion", "vocab.json")
    p2_model = os.path.join(_this_dir, "models", "emotion_lstm.pt")
    p2_vocab = os.path.join(_this_dir, "models", "emotion_vocab.json")
    if os.path.isfile(p1_model) and os.path.isfile(p1_vocab):
        return p1_model, p1_vocab
    if os.path.isfile(p2_model) and os.path.isfile(p2_vocab):
        return p2_model, p2_vocab
    return None, None


class PyTorchEmotionClassifier:
    """
    Inference wrapper for the custom-trained PyTorch BiLSTM Emotion Classifier.
    Exposes a pipeline-compatible interface returning:
    [[{'label': 'fear', 'score': float}, {'label': 'anger', 'score': float}, ...]]
    """
    def __init__(self, model_path: str, vocab_path: str, device: str = "cpu"):
        sys.path.insert(0, _this_dir)
        from emotion_lstm_model import EmotionLSTMClassifier, CustomEmotionTokenizer, EMOTION_LABELS

        self.device = torch.device(device)
        self.tokenizer = CustomEmotionTokenizer.load(vocab_path)
        checkpoint = torch.load(model_path, map_location=self.device)

        cfg = checkpoint.get("config", {})
        self.labels = cfg.get("labels", EMOTION_LABELS)

        self.model = EmotionLSTMClassifier(
            vocab_size=cfg.get("vocab_size", len(self.tokenizer.token2idx)),
            embed_dim=cfg.get("embed_dim", 128),
            hidden_dim=cfg.get("hidden_dim", 128),
            num_layers=cfg.get("num_layers", 2),
            num_classes=len(self.labels),
            dropout=cfg.get("dropout", 0.3)
        ).to(self.device)
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()
        logger.info(f"Custom PyTorch BiLSTM Emotion Classifier loaded on {device_name} successfully.")

    def __call__(self, text: str):
        indices = self.tokenizer.encode(text)
        input_tensor = torch.tensor([indices], dtype=torch.long, device=self.device)

        with torch.no_grad():
            logits = self.model(input_tensor)
            probs = torch.softmax(logits, dim=-1)[0].cpu().tolist()

        scores_list = [{"label": lbl, "score": float(prob)} for lbl, prob in zip(self.labels, probs)]
        # Return as nested list to match HuggingFace top_k=None format: results[0] = list of dicts
        return [scores_list]


def get_emotion_classifier():
    global _emotion_classifier
    if _emotion_classifier is None:
        model_path, vocab_path = _get_model_paths()

        if model_path and vocab_path:
            logger.info("Initializing Custom PyTorch Emotion Classifier...")
            try:
                _emotion_classifier = PyTorchEmotionClassifier(model_path, vocab_path, device=device)
            except Exception as e:
                logger.error(f"Failed to load custom PyTorch emotion classifier: {e}. Falling back to HuggingFace pipeline.")
                _emotion_classifier = None

        if _emotion_classifier is None:
            logger.info("Falling back to Hugging Face Emotion Classifier...")
            try:
                from transformers import pipeline
                device_idx = 0 if device == "cuda" else -1
                _emotion_classifier = pipeline(
                    "text-classification",
                    model="SamLowe/roberta-base-go_emotions",
                    framework="pt",
                    device=device_idx,
                    top_k=None
                )
                logger.info("Hugging Face Emotion Classifier initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize Hugging Face Emotion Classifier: {e}")
                raise e

    return _emotion_classifier
