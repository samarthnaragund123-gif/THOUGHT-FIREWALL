from __future__ import annotations
import torch
import torch.nn as nn
import re
import json
from typing import List, Dict

class SpamLSTMClassifier(nn.Module):
    """
    A PyTorch LSTM Spam Classifier built entirely from scratch:
    - Randomly initialized weights.
    - Trainable embedding layer (no GloVe, Word2Vec, or pretrained embeddings).
    - Bidirectional LSTM layer.
    - Fully connected classification head with Dropout.
    """
    def __init__(self, vocab_size: int, embed_dim: int = 64, hidden_dim: int = 64, num_layers: int = 1, dropout: float = 0.3):
        super(SpamLSTMClassifier, self).__init__()
        
        self.vocab_size = vocab_size
        self.embed_dim = embed_dim
        self.hidden_dim = hidden_dim
        self.num_layers = num_layers
        
        # Trainable embedding layer initialized randomly, padding_idx=0 maps to zeros
        self.embedding = nn.Embedding(
            num_embeddings=vocab_size,
            embedding_dim=embed_dim,
            padding_idx=0
        )
        
        # Bidirectional LSTM
        self.lstm = nn.LSTM(
            input_size=embed_dim,
            hidden_size=hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0
        )
        
        self.dropout = nn.Dropout(p=dropout)
        
        # Dense classification head (bidirectional means hidden_dim * 2)
        self.fc1 = nn.Linear(hidden_dim * 2, 32)
        self.relu = nn.ReLU()
        self.fc2 = nn.Linear(32, 1)

    def forward(self, input_ids: torch.Tensor) -> torch.Tensor:
        # input_ids: [batch_size, seq_len]
        embedded = self.embedding(input_ids)  # [batch_size, seq_len, embed_dim]
        embedded = self.dropout(embedded)
        
        # LSTM forward pass
        lstm_out, (hn, cn) = self.lstm(embedded)
        # lstm_out: [batch_size, seq_len, hidden_dim * 2]
        
        # Global max-pooling across sequence length for robust feature capture
        pooled = torch.max(lstm_out, dim=1)[0]  # [batch_size, hidden_dim * 2]
        
        x = self.dropout(pooled)
        x = self.fc1(x)
        x = self.relu(x)
        x = self.dropout(x)
        logits = self.fc2(x)  # [batch_size, 1]
        
        return logits.squeeze(-1)  # [batch_size]


class CustomSpamTokenizer:
    """
    A custom rule-based tokenizer and vocabulary:
    - No pretrained tokenizers (no HuggingFace Tokenizers, BERT, or BPE).
    - Basic tokenization preserving alphanumeric tokens and punctuation indicators (!, ?, $, %).
    """
    def __init__(self, max_len: int = 60):
        self.max_len = max_len
        self.pad_token = "<PAD>"
        self.unk_token = "<UNK>"
        self.pad_idx = 0
        self.unk_idx = 1
        self.token2idx = {self.pad_token: self.pad_idx, self.unk_token: self.unk_idx}
        self.idx2token = {self.pad_idx: self.pad_token, self.unk_idx: self.unk_token}

    def tokenize(self, text: str) -> list[str]:
        if not text:
            return []
        text = text.lower()
        # Keep alphanumeric words and meaningful spam punctuation ($ % ! ?)
        tokens = re.findall(r"\b\w+\b|[$%!?,]", text)
        return tokens

    def build_vocab(self, texts: list[str], min_freq: int = 2):
        freqs = {}
        for t in texts:
            for tok in self.tokenize(t):
                freqs[tok] = freqs.get(tok, 0) + 1
        
        idx = 2
        for tok, count in sorted(freqs.items(), key=lambda x: -x[1]):
            if count >= min_freq:
                self.token2idx[tok] = idx
                self.idx2token[idx] = tok
                idx += 1

    def encode(self, text: str) -> list[int]:
        tokens = self.tokenize(text)
        indices = [self.token2idx.get(t, self.unk_idx) for t in tokens][:self.max_len]
        # Pad to max_len
        if len(indices) < self.max_len:
            indices += [self.pad_idx] * (self.max_len - len(indices))
        return indices

    def save(self, filepath: str):
        data = {
            "max_len": self.max_len,
            "token2idx": self.token2idx
        }
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

    @classmethod
    def load(cls, filepath: str):
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        tokenizer = cls(max_len=data.get("max_len", 60))
        tokenizer.token2idx = data["token2idx"]
        tokenizer.idx2token = {int(v): k for k, v in data["token2idx"].items()}
        return tokenizer
