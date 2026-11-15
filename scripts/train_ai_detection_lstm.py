"""
Training script for Custom PyTorch AI-Generated Text Detector.
Binary classification: Human-written (0) vs AI-generated (1).
"""
from __future__ import annotations
import os, sys, time, json, copy, random
from typing import List, Dict, Tuple, Any

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import TensorDataset, DataLoader
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
agent_dir = os.path.join(repo_root, "backend", "AI_detection_agent")
for p in [repo_root, agent_dir]:
    if p not in sys.path:
        sys.path.insert(0, p)

from ai_lstm_model import AITextLSTMClassifier, CustomAITextTokenizer

DATA_DIR   = os.path.join(repo_root, "data", "processed", "ai_detection")
OUTPUT_DIR = os.path.join(repo_root, "models_out", "ai_detection")
os.makedirs(OUTPUT_DIR, exist_ok=True)

EMBED_DIM    = 128
HIDDEN_DIM   = 128
NUM_LAYERS   = 2
DROPOUT      = 0.3
LR           = 0.001
WEIGHT_DECAY = 1e-5
BATCH_SIZE   = 64
EPOCHS       = 15
PATIENCE     = 4
SEED         = 42

def set_seed(seed=42):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

def encode_dataset(df, tokenizer):
    ids = [tokenizer.encode(str(t)) for t in df["text"].tolist()]
    labels = df["label"].astype(float).tolist()
    return torch.tensor(ids, dtype=torch.long), torch.tensor(labels, dtype=torch.float32)

def evaluate_model(model, loader, criterion, device):
    model.eval()
    total_loss, all_preds, all_probs, all_tgts = 0.0, [], [], []
    with torch.no_grad():
        for bx, by in loader:
            bx, by = bx.to(device), by.to(device)
            logits = model(bx)
            total_loss += criterion(logits, by).item() * len(by)
            probs = torch.sigmoid(logits).cpu().numpy()
            all_probs.extend(probs.tolist())
            all_preds.extend((probs >= 0.5).astype(int).tolist())
            all_tgts.extend(by.cpu().numpy().astype(int).tolist())

    avg_loss = total_loss / len(loader.dataset)
    acc = accuracy_score(all_tgts, all_preds)
    prec = precision_score(all_tgts, all_preds, pos_label=1, zero_division=0)
    rec = recall_score(all_tgts, all_preds, pos_label=1, zero_division=0)
    f1 = f1_score(all_tgts, all_preds, pos_label=1, zero_division=0)
    cm = confusion_matrix(all_tgts, all_preds, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    return {
        "loss": float(avg_loss),
        "accuracy": float(acc),
        "precision": float(prec),
        "recall": float(rec),
        "f1": float(f1),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "predictions": all_preds,
        "probabilities": all_probs,
        "targets": all_tgts
    }

def main():
    set_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    train_path = os.path.join(DATA_DIR, "train.csv")
    val_path   = os.path.join(DATA_DIR, "val.csv")
    test_path  = os.path.join(DATA_DIR, "test.csv")
    vocab_path = os.path.join(DATA_DIR, "vocab.json")

    if not os.path.isfile(train_path) or not os.path.isfile(vocab_path):
        print(f"[ERROR] Processed data not found in {DATA_DIR}.")
        print("Please run 'python scripts/preprocess_ai_detection.py' first.")
        return

    train_df = pd.read_csv(train_path).dropna(subset=["text", "label"])
    val_df   = pd.read_csv(val_path).dropna(subset=["text", "label"])
    test_df  = pd.read_csv(test_path).dropna(subset=["text", "label"])

    print(f"Data: Train={len(train_df):,}  Val={len(val_df):,}  Test={len(test_df):,}")

    tokenizer = CustomAITextTokenizer.load(vocab_path)
    vocab_size = len(tokenizer.token2idx)
    max_len = tokenizer.max_len
    print(f"Vocab size: {vocab_size:,} | Max len: {max_len}")

    x_train, y_train = encode_dataset(train_df, tokenizer)
    x_val,   y_val   = encode_dataset(val_df,   tokenizer)
    x_test,  y_test  = encode_dataset(test_df,  tokenizer)

    train_loader = DataLoader(TensorDataset(x_train, y_train), batch_size=BATCH_SIZE, shuffle=True)
    val_loader   = DataLoader(TensorDataset(x_val,   y_val),   batch_size=BATCH_SIZE * 2)
    test_loader  = DataLoader(TensorDataset(x_test,  y_test),  batch_size=BATCH_SIZE * 2)

    n_ai = int(y_train.sum().item())
    n_human = len(y_train) - n_ai
    pos_w = torch.tensor([n_human / max(n_ai, 1)], dtype=torch.float32).to(device)

    model = AITextLSTMClassifier(vocab_size, EMBED_DIM, HIDDEN_DIM, NUM_LAYERS, DROPOUT).to(device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_w)
    optimizer = optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)

    best_val_f1 = -1.0
    best_epoch = 0
    patience_ctr = 0
    best_weights = None
    history = []
    ckpt_path = os.path.join(OUTPUT_DIR, "best_model.pt")

    print(f"\nTraining for up to {EPOCHS} epochs (Early stopping patience={PATIENCE})...\n")

    for epoch in range(1, EPOCHS + 1):
        t0 = time.perf_counter()
        model.train()
        running_loss = 0.0

        for bx, by in train_loader:
            bx, by = bx.to(device), by.to(device)
            optimizer.zero_grad()
            loss = criterion(model(bx), by)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()
            running_loss += loss.item() * len(by)

        train_loss = running_loss / len(train_loader.dataset)
        val_m = evaluate_model(model, val_loader, criterion, device)
        t_ep = time.perf_counter() - t0

        rec = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "val_loss": round(val_m["loss"], 4),
            "val_accuracy": round(val_m["accuracy"] * 100, 2),
            "val_precision": round(val_m["precision"] * 100, 2),
            "val_recall": round(val_m["recall"] * 100, 2),
            "val_f1": round(val_m["f1"] * 100, 2),
            "epoch_time_sec": round(t_ep, 2)
        }
        history.append(rec)

        print(
            f"Epoch {epoch:02d}/{EPOCHS} [{t_ep:.1f}s] | "
            f"Train Loss: {rec['train_loss']:.4f} | Val Loss: {rec['val_loss']:.4f} | "
            f"Acc: {rec['val_accuracy']:.2f}% | Prec: {rec['val_precision']:.2f}% | "
            f"Rec: {rec['val_recall']:.2f}% | F1: {rec['val_f1']:.2f}%"
        )

        if val_m["f1"] > best_val_f1:
            best_val_f1 = val_m["f1"]
            best_epoch = epoch
            patience_ctr = 0
            best_weights = copy.deepcopy(model.state_dict())
            torch.save({
                "model_state_dict": best_weights,
                "config": {
                    "vocab_size": vocab_size, "embed_dim": EMBED_DIM,
                    "hidden_dim": HIDDEN_DIM, "num_layers": NUM_LAYERS,
                    "dropout": DROPOUT, "max_len": max_len, "random_seed": SEED
                },
                "best_epoch": best_epoch,
                "val_metrics": {k: val_m[k] for k in ["loss", "accuracy", "precision", "recall", "f1"]}
            }, ckpt_path)
            print(f"  --> Saved new best checkpoint at epoch {epoch} (Val F1: {best_val_f1*100:.2f}%)")
        else:
            patience_ctr += 1
            if patience_ctr >= PATIENCE:
                print(f"Early stopping triggered at epoch {epoch}.")
                break

    pd.DataFrame(history).to_csv(os.path.join(OUTPUT_DIR, "training_history.csv"), index=False)
    tokenizer.save(os.path.join(OUTPUT_DIR, "vocab.json"))

    config_data = {
        "architecture": "AITextLSTMClassifier",
        "vocab_size": vocab_size, "embed_dim": EMBED_DIM, "hidden_dim": HIDDEN_DIM,
        "num_layers": NUM_LAYERS, "best_epoch": best_epoch, "best_val_f1": best_val_f1
    }
    with open(os.path.join(OUTPUT_DIR, "config.json"), "w") as f:
        json.dump(config_data, f, indent=2)

    # Held-out Test Evaluation
    print("\n" + "=" * 60)
    print(f"[TEST EVALUATION] Evaluating best model (Epoch {best_epoch}) on held-out test set...")
    ck = torch.load(ckpt_path, map_location=device)
    model.load_state_dict(ck["model_state_dict"])
    test_m = evaluate_model(model, test_loader, criterion, device)
    cm = test_m["confusion_matrix"]

    print(f"  Test Accuracy : {test_m['accuracy']*100:.2f}%")
    print(f"  Test Precision: {test_m['precision']*100:.2f}%")
    print(f"  Test Recall   : {test_m['recall']*100:.2f}%")
    print(f"  Test F1-Score : {test_m['f1']*100:.2f}%")
    print(f"  Test Loss     : {test_m['loss']:.4f}")
    print(f"\n  Confusion Matrix: TN={cm['tn']}, FP={cm['fp']}, FN={cm['fn']}, TP={cm['tp']}")

    with open(os.path.join(OUTPUT_DIR, "test_evaluation.json"), "w") as f:
        json.dump({
            "best_epoch": best_epoch, "test_samples": len(test_df),
            "metrics": {k: test_m[k] for k in ["loss", "accuracy", "precision", "recall", "f1"]},
            "confusion_matrix": cm
        }, f, indent=2)

    # Sync to backend/AI_detection_agent/models/
    backend_models = os.path.join(agent_dir, "models")
    os.makedirs(backend_models, exist_ok=True)
    torch.save(ck, os.path.join(backend_models, "ai_detector_lstm.pt"))
    tokenizer.save(os.path.join(backend_models, "ai_detector_vocab.json"))
    print(f"\nSynced checkpoint to: {backend_models}")
    print("AI Detector training script complete!")

if __name__ == "__main__":
    main()
