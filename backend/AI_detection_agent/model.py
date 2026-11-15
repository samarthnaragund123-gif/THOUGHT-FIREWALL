import os
import sys
import logging
import torch
import torch.nn as nn
from transformers import AutoTokenizer, AutoConfig, AutoModel, PreTrainedModel

logger = logging.getLogger(__name__)

_this_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_this_dir, "..", ".."))

class DesklibAIDetectionModel(PreTrainedModel):
    config_class = AutoConfig

    def __init__(self, config):
        super().__init__(config)
        self.model = AutoModel.from_config(config)
        self.classifier = nn.Linear(config.hidden_size, 1)
        self.init_weights()
        self.post_init()

    def forward(self, input_ids, attention_mask=None, labels=None):
        outputs = self.model(input_ids, attention_mask=attention_mask)
        last_hidden_state = outputs[0]
        input_mask_expanded = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
        sum_embeddings = torch.sum(last_hidden_state * input_mask_expanded, dim=1)
        sum_mask = torch.clamp(input_mask_expanded.sum(dim=1), min=1e-9)
        pooled_output = sum_embeddings / sum_mask

        logits = self.classifier(pooled_output)
        loss = None
        if labels is not None:
            loss_fct = nn.BCEWithLogitsLoss()
            loss = loss_fct(logits.view(-1), labels.float())

        output = {"logits": logits}
        if loss is not None:
            output["loss"] = loss
        return output


# Global caching
_custom_model = None
_custom_tokenizer = None
_pretrained_model = None
_pretrained_tokenizer = None
_device = None

def _get_device():
    global _device
    if _device is None:
        if torch.cuda.is_available():
            _device = torch.device("cuda")
        elif torch.backends.mps.is_available():
            _device = torch.device("mps")
        else:
            _device = torch.device("cpu")
    return _device

def _resolve_custom_model_paths():
    p1_model = os.path.join(_repo_root, "models_out", "ai_detection", "best_model.pt")
    p1_vocab = os.path.join(_repo_root, "models_out", "ai_detection", "vocab.json")
    p2_model = os.path.join(_this_dir, "models", "ai_detector_lstm.pt")
    p2_vocab = os.path.join(_this_dir, "models", "ai_detector_vocab.json")
    if os.path.isfile(p1_model) and os.path.isfile(p1_vocab):
        return p1_model, p1_vocab
    if os.path.isfile(p2_model) and os.path.isfile(p2_vocab):
        return p2_model, p2_vocab
    return None, None

def get_custom_ai_detector():
    global _custom_model, _custom_tokenizer
    if _custom_model is None:
        model_path, vocab_path = _resolve_custom_model_paths()
        if model_path and vocab_path:
            try:
                sys.path.insert(0, _this_dir)
                from ai_lstm_model import AITextLSTMClassifier, CustomAITextTokenizer
                device = _get_device()
                tokenizer = CustomAITextTokenizer.load(vocab_path)
                checkpoint = torch.load(model_path, map_location=device)
                cfg = checkpoint.get("config", {})

                model = AITextLSTMClassifier(
                    vocab_size=cfg.get("vocab_size", len(tokenizer.token2idx)),
                    embed_dim=cfg.get("embed_dim", 128),
                    hidden_dim=cfg.get("hidden_dim", 128),
                    num_layers=cfg.get("num_layers", 2),
                    dropout=cfg.get("dropout", 0.3)
                ).to(device)
                model.load_state_dict(checkpoint["model_state_dict"])
                model.eval()

                _custom_model = model
                _custom_tokenizer = tokenizer
                logger.info("Custom PyTorch AI-Generated Text Detector loaded successfully.")
            except Exception as e:
                logger.error(f"Failed to load custom AI detector model: {e}")
                _custom_model = None
                _custom_tokenizer = None
    return _custom_model, _custom_tokenizer

def get_pretrained_model_and_tokenizer():
    global _pretrained_model, _pretrained_tokenizer
    if _pretrained_model is None or _pretrained_tokenizer is None:
        model_directory = "desklib/ai-text-detector-v1.01"
        device = _get_device()
        _pretrained_tokenizer = AutoTokenizer.from_pretrained(model_directory)
        _pretrained_model = DesklibAIDetectionModel.from_pretrained(model_directory).to(device)
        _pretrained_model.eval()
    return _pretrained_model, _pretrained_tokenizer, _get_device()

def predict_single_text(text: str, max_len: int = 768, threshold: float = 0.5) -> dict:
    device = _get_device()

    # 1. Try Custom PyTorch Trained Model first
    custom_model, custom_tok = get_custom_ai_detector()
    if custom_model is not None and custom_tok is not None:
        indices = custom_tok.encode(text)
        input_tensor = torch.tensor([indices], dtype=torch.long, device=device)
        with torch.no_grad():
            logits = custom_model(input_tensor)
            probability = torch.sigmoid(logits).item()

        label = 1 if probability >= threshold else 0
        classification = "AI Generated" if label == 1 else "Not AI Generated"
        return {
            "probability": float(probability),
            "label": label,
            "classification": classification,
            "model_type": "custom_pytorch_lstm"
        }

    # 2. Fall back to pretrained Hugging Face transformer
    model, tokenizer, device = get_pretrained_model_and_tokenizer()
    encoded = tokenizer(
        text,
        padding='max_length',
        truncation=True,
        max_length=max_len,
        return_tensors='pt'
    )
    input_ids = encoded['input_ids'].to(device)
    attention_mask = encoded['attention_mask'].to(device)

    with torch.no_grad():
        outputs = model(input_ids=input_ids, attention_mask=attention_mask)
        logits = outputs["logits"]
        probability = torch.sigmoid(logits).item()

    label = 1 if probability >= threshold else 0
    classification = "AI Generated" if label == 1 else "Not AI Generated"

    return {
        "probability": float(probability),
        "label": label,
        "classification": classification,
        "model_type": "huggingface_pretrained"
    }
