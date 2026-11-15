"""
Standalone evaluation script for AI-Generated Text Detector.
Evaluates the best checkpoint from models_out/ai_detection/ on data/processed/ai_detection/test.csv.
"""
from __future__ import annotations
import os, sys, json
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
agent_dir = os.path.join(repo_root, "backend", "AI_detection_agent")
for p in [repo_root, agent_dir]:
    if p not in sys.path:
        sys.path.insert(0, p)

from ai_lstm_model import AITextLSTMClassifier, CustomAITextTokenizer

MODEL_PATH = os.path.join(repo_root, "models_out", "ai_detection", "best_model.pt")
VOCAB_PATH = os.path.join(repo_root, "models_out", "ai_detection", "vocab.json")
TEST_PATH  = os.path.join(repo_root, "data", "processed", "ai_detection", "test.csv")

def main():
    if not os.path.isfile(MODEL_PATH) or not os.path.isfile(VOCAB_PATH):
        print(f"[ERROR] Model or vocab not found in {os.path.dirname(MODEL_PATH)}.")
        print("Please train the model first with 'python scripts/train_ai_detection_lstm.py'.")
        return

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Evaluating AI Detector on: {device}")

    tokenizer = CustomAITextTokenizer.load(VOCAB_PATH)
    checkpoint = torch.load(MODEL_PATH, map_location=device)
    cfg = checkpoint.get("config", {})

    model = AITextLSTMClassifier(
        vocab_size=cfg.get("vocab_size", len(tokenizer.token2idx)),
        embed_dim=cfg.get("embed_dim", 128),
        hidden_dim=cfg.get("hidden_dim", 128),
        num_layers=cfg.get("num_layers", 2)
    ).to(device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    test_df = pd.read_csv(TEST_PATH).dropna(subset=["text", "label"])
    ids = [tokenizer.encode(str(t)) for t in test_df["text"].tolist()]
    labels = test_df["label"].astype(float).tolist()

    loader = DataLoader(TensorDataset(torch.tensor(ids, dtype=torch.long), torch.tensor(labels, dtype=torch.float32)), batch_size=128)

    all_preds, all_probs, all_tgts = [], [], []
    with torch.no_grad():
        for bx, by in loader:
            bx = bx.to(device)
            logits = model(bx)
            probs = torch.sigmoid(logits).cpu().numpy()
            all_probs.extend(probs.tolist())
            all_preds.extend((probs >= 0.5).astype(int).tolist())
            all_tgts.extend(by.tolist())

    acc = accuracy_score(all_tgts, all_preds)
    prec = precision_score(all_tgts, all_preds, pos_label=1, zero_division=0)
    rec = recall_score(all_tgts, all_preds, pos_label=1, zero_division=0)
    f1 = f1_score(all_tgts, all_preds, pos_label=1, zero_division=0)
    cm = confusion_matrix(all_tgts, all_preds, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    print("\n" + "=" * 60)
    print("AI-GENERATED TEXT DETECTOR TEST RESULTS:")
    print(f"  Test Accuracy   : {acc * 100:.2f}%")
    print(f"  AI Precision    : {prec * 100:.2f}%")
    print(f"  AI Recall       : {rec * 100:.2f}%")
    print(f"  AI F1-Score     : {f1 * 100:.2f}%")
    print(f"  Best Epoch      : {checkpoint.get('best_epoch', '?')}")
    print("\nConfusion Matrix:")
    print(f"                    Pred Human (0)   Pred AI (1)")
    print(f"  Actual Human (0): {tn:<16} {fp}")
    print(f"  Actual AI    (1): {fn:<16} {tp}")
    print("=" * 60)

if __name__ == "__main__":
    main()
