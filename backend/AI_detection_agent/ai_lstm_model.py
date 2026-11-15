from __future__ import annotations
import torch
import torch.nn as nn
import re
import json
from typing import List, Dict

class AITextLSTMClassifier(nn.Module):
    """
    PyTorch Bidirectional LSTM AI-Generated Text Detector:
    - Trainable embedding layer initialized randomly.
    - 2-layer Bidirectional LSTM.
    - Global Max Pooling + Average Pooling.
    - Binary classification head (Human = 0, AI-Generated = 1).
    """
    def __init__(
        self,
        vocab_size: int,
        embed_dim: int = 128,
        hidden_dim: int = 128,
        num_layers: int = 2,
        dropout: float = 0.3
    ):
        super(AITextLSTMClassifier, self).__init__()

        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        self.embedding = nn.Embedding(
            num_embeddings=vocab_size,
            embedding_dim=embed_dim,
            padding_idx=0
        )

        self.lstm = nn.LSTM(
            input_size=embed_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0
        )

        self.dropout = nn.Dropout(p=dropout)

        # Concatenate Max and Mean pooling -> hidden_dim * 2 * 2 = hidden_dim * 4
        self.fc1 = nn.Linear(hidden_dim * 4, 64)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(64, 1)

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        embedded = self.embedding(input_ids)
        embedded = self.dropout(embedded)

        lstm_out, _ = self.lstm(embedded)

        # Dual pooling: captures peak word signals (max) and overall flow rhythm (mean)
        max_pooled = torch.max(lstm_out, dim=1)[0]
        mean_pooled = torch.mean(lstm_out, dim=1)
        pooled = torch.cat([max_pooled, mean_pooled], dim=1)

        x = self.dropout(pooled)
        x = self.fc1(x)
        x = self.relu(x)
        x = self.dropout(x)
        logits = self.fc2(x)

        return logits.squeeze(-1)


class CustomAITextTokenizer:
    """
    Tokenizer designed for long-form essays, social posts, and AI outputs.
    Preserves casing structure, sentence breaks, and vocabulary frequencies.
    """
    def __init__(self, max_len: int = 256):
        self.max_len = max_len
        self.pad_token = "<PAD>"
        self.unk_token = "<UNK>"
        self.pad_idx = 0
        self.unk_idx = 1
        self.token2idx: Dict[str, int] = {self.pad_token: self.pad_idx, self.unk_token: self.unk_idx}
        self.idx2token: Dict[int, str] = {self.pad_idx: self.pad_token, self.unk_idx: self.unk_token}

    def tokenize(self, text: str) -> List[str]:
        if not text:
            return []
        text = text.lower()
        return re.findall(r"\b\w+\b|[.,!?;:\"'-]", text)

    def build_vocab(self, texts: List[str], max_vocab: int = 10000, min_freq: int = 2) -> None:
        freqs: Dict[str, int] = {}
        for t in texts:
            for tok in self.tokenize(t):
                freqs[tok] = freqs.get(tok, 0) + 1

        sorted_tokens = sorted(freqs.items(), key=lambda x: -x[1])
        idx = 2
        for tok, count in sorted_tokens:
            if idx >= max_vocab:
                break
            if count >= min_freq:
                self.token2idx[tok] = idx
                self.idx2token[idx] = tok
                idx += 1

    def encode(self, text: str) -> List[int]:
        tokens = self.tokenize(text)
        indices = [self.token2idx.get(t, self.unk_idx) for t in tokens][:self.max_len]
        if len(indices) < self.max_len:
            indices += [self.pad_idx] * (self.max_len - len(indices))
        return indices

    def save(self, filepath: str) -> None:
        data = {
            "max_len": self.max_len,
            "token2idx": self.token2idx
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, filepath: str) -> "CustomAITextTokenizer":
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        tok = cls(max_len=data.get("max_len", 256))
        tok.token2idx = data["token2idx"]
        tok.idx2token = {int(v): k for k, v in data["token2idx"].items()}
        return tok
