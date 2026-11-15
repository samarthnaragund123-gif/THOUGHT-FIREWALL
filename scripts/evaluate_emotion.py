"""
Standalone evaluation script for Emotion & Manipulation Classifier.
Evaluates the best checkpoint from models_out/emotion/ on data/processed/emotion/test.csv.
"""
from __future__ import annotations
import os, sys, json
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
agent_dir = os.path.join(repo_root, "backend", "emotion_agent")
for p in [repo_root, agent_dir]:
    if p not in sys.path:
        sys.path.insert(0, p)

from emotion_lstm_model import EmotionLSTMClassifier, CustomEmotionTokenizer, EMOTION_LABELS

MODEL_PATH = os.path.join(repo_root, "models_out", "emotion", "best_model.pt")
VOCAB_PATH = os.path.join(repo_root, "models_out", "emotion", "vocab.json")
TEST_PATH  = os.path.join(repo_root, "data", "processed", "emotion", "test.csv")

def main():
    if not os.path.isfile(MODEL_PATH) or not os.path.isfile(VOCAB_PATH):
        print(f"[ERROR] Model or vocab not found in {os.path.dirname(MODEL_PATH)}.")
        print("Please train the model first with 'python scripts/train_emotion_lstm.py'.")
        return

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Evaluating Emotion Model on: {device}")

    tokenizer = CustomEmotionTokenizer.load(VOCAB_PATH)
    checkpoint = torch.load(MODEL_PATH, map_location=device)
    cfg = checkpoint.get("config", {})

    model = EmotionLSTMClassifier(
        vocab_size=cfg.get("vocab_size", len(tokenizer.token2idx)),
        embed_dim=cfg.get("embed_dim", 128),
        hidden_dim=cfg.get("hidden_dim", 128),
        num_layers=cfg.get("num_layers", 2),
        num_classes=len(EMOTION_LABELS)
    ).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    test_df = pd.read_csv(TEST_PATH).dropna(subset=["text", "label_id"])
    ids = [tokenizer.encode(str(t)) for t in test_df["text"].tolist()]
    labels = test_df["label_id"].astype(int).tolist()

    loader = DataLoader(TensorDataset(torch.tensor(ids, dtype=torch.long), torch.tensor(labels, dtype=torch.long)), batch_size=128)

    all_preds, all_tgts = [], []
    with torch.no_grad():
        for bx, by in loader:
            bx = bx.to(device)
            logits = model(bx)
            preds = torch.argmax(logits, dim=-1)
            all_preds.extend(preds.cpu().tolist())
            all_tgts.extend(by.tolist())

    acc = accuracy_score(all_tgts, all_preds)
    f1_m = f1_score(all_tgts, all_preds, average="macro", zero_division=0)
    cm = confusion_matrix(all_tgts, all_preds, labels=list(range(len(EMOTION_LABELS))))

    print("\n" + "=" * 60)
    print("EMOTION & MANIPULATION CLASSIFIER TEST RESULTS:")
    print(f"  Test Accuracy   : {acc * 100:.2f}%")
    print(f"  Test Macro F1   : {f1_m * 100:.2f}%")
    print(f"  Best Epoch      : {checkpoint.get('best_epoch', '?')}")
    print("\nPer-Class Breakdown:")
    for idx, lbl in enumerate(EMOTION_LABELS):
        p = precision_score(all_tgts, all_preds, labels=[idx], average="macro", zero_division=0)
        r = recall_score(all_tgts, all_preds, labels=[idx], average="macro", zero_division=0)
        f = f1_score(all_tgts, all_preds, labels=[idx], average="macro", zero_division=0)
        print(f"  - {lbl:<10}: Prec={p*100:5.1f}% | Rec={r*100:5.1f}% | F1={f*100:5.1f}%")
    print("=" * 60)

if __name__ == "__main__":
    main()
