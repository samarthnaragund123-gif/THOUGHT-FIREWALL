from __future__ import annotations
import torch
import torch.nn as nn
import re
import json
from typing import List, Dict


class PhishingLSTMClassifier(nn.Module):
    """
    PyTorch Bidirectional LSTM Phishing Email Detector — trained from scratch.
    - Randomly initialized weights (no GloVe, Word2Vec, or pretrained embeddings).
    - 2-layer Bidirectional LSTM with Global Max Pooling.
    """
    def __init__(self, vocab_size: int, embed_dim: int = 128, hidden_dim: int = 128,
                 num_layers: int = 2, dropout: float = 0.3):
        super(PhishingLSTMClassifier, self).__init__()
        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers

        self.embedding = nn.Embedding(num_embeddings=vocab_size, embedding_dim=embed_dim, padding_idx=0)
        self.lstm = nn.LSTM(
            input_size=embed_dim, hidden_size=hidden_dim, num_layers=num_layers,
            batch_first=True, bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0
        )
        self.dropout = nn.Dropout(p=dropout)
        self.fc1 = nn.Linear(hidden_dim * 2, 64)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(64, 1)

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        embedded = self.dropout(self.embedding(input_ids))
        lstm_out, _ = self.lstm(embedded)
        pooled = torch.max(lstm_out, dim=1)[0]
        x = self.dropout(pooled)
        x = self.relu(self.fc1(x))
        x = self.dropout(x)
        return self.fc2(x).squeeze(-1)


class CustomPhishingTokenizer:
    """
    Custom rule-based tokenizer for phishing email detection.
    No pretrained tokenizers — pure regex + frequency-based vocab.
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
        return re.findall(r"\b\w+\b|[$%!?,@]", text.lower())

    def build_vocab(self, texts: List[str], max_vocab: int = 10000, min_freq: int = 2) -> None:
        freqs: Dict[str, int] = {}
        for t in texts:
            for tok in self.tokenize(t):
                freqs[tok] = freqs.get(tok, 0) + 1
        idx = 2
        for tok, count in sorted(freqs.items(), key=lambda x: -x[1]):
            if idx >= max_vocab or count < min_freq:
                break
            self.token2idx[tok] = idx
            self.idx2token[idx] = tok
            idx += 1

    def encode(self, text: str) -> List[int]:
        indices = [self.token2idx.get(t, self.unk_idx) for t in self.tokenize(text)][:self.max_len]
        return indices + [self.pad_idx] * (self.max_len - len(indices))

    def save(self, filepath: str) -> None:
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump({"max_len": self.max_len, "token2idx": self.token2idx}, f, indent=2)

    @classmethod
    def load(cls, filepath: str) -> "CustomPhishingTokenizer":
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        tok = cls(max_len=data.get("max_len", 256))
        tok.token2idx = data["token2idx"]
        tok.idx2token = {int(v): k for k, v in data["token2idx"].items()}
        return tok
