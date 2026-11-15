"""
Training script for the Phishing Email LSTM Classifier.
Follows the same pattern as train_sms_lstm.py.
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

repo_root        = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
social_eng_dir   = os.path.join(repo_root, "backend", "social_engineering_agent")
for p in [repo_root, social_eng_dir]:
    if p not in sys.path:
        sys.path.insert(0, p)

from phishing_lstm_model import PhishingLSTMClassifier, CustomPhishingTokenizer

DATA_DIR   = os.path.join(repo_root, "data", "processed", "phishing")
OUTPUT_DIR = os.path.join(repo_root, "models_out", "phishing")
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
    ids = [tokenizer.encode(t) for t in df["text"].tolist()]
    return torch.tensor(ids, dtype=torch.long), torch.tensor(df["label"].astype(float).tolist(), dtype=torch.float32)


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
    cm = confusion_matrix(all_tgts, all_preds, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()
    return {
        "loss": float(avg_loss),
        "accuracy":  float(accuracy_score(all_tgts, all_preds)),
        "precision": float(precision_score(all_tgts, all_preds, pos_label=1, zero_division=0)),
        "recall":    float(recall_score(all_tgts, all_preds, pos_label=1, zero_division=0)),
        "f1":        float(f1_score(all_tgts, all_preds, pos_label=1, zero_division=0)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "predictions": all_preds, "probabilities": all_probs, "targets": all_tgts,
    }


def run_smoke_test(model, criterion, optimizer, device):
    print("\n" + "="*60)
    print("[SMOKE TEST] Running forward/backward pass on dummy batch...")
    model.train()
    bx = torch.randint(0, model.vocab_size, (4, 32), dtype=torch.long).to(device)
    by = torch.tensor([0.0, 1.0, 0.0, 1.0], dtype=torch.float32).to(device)
    w_before = model.fc2.weight.clone().detach()
    optimizer.zero_grad()
    loss = criterion(model(bx), by)
    loss.backward()
    assert model.fc2.weight.grad is not None
    optimizer.step()
    delta = torch.norm(model.fc2.weight.detach() - w_before).item()
    assert delta > 0.0
    print(f"[SMOKE TEST PASSED] delta={delta:.6f}  loss={loss.item():.4f}")
    print("="*60 + "\n")


def main():
    set_seed(SEED)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    train_df = pd.read_csv(os.path.join(DATA_DIR, "train.csv"))
    val_df   = pd.read_csv(os.path.join(DATA_DIR, "val.csv"))
    test_df  = pd.read_csv(os.path.join(DATA_DIR, "test.csv"))
    print(f"Data: Train={len(train_df):,}  Val={len(val_df):,}  Test={len(test_df):,}")

    tokenizer  = CustomPhishingTokenizer.load(os.path.join(DATA_DIR, "vocab.json"))
    vocab_size = len(tokenizer.token2idx)
    max_len    = tokenizer.max_len
    print(f"Vocab size: {vocab_size:,}  Max len: {max_len}")

    x_train, y_train = encode_dataset(train_df, tokenizer)
    x_val,   y_val   = encode_dataset(val_df,   tokenizer)
    x_test,  y_test  = encode_dataset(test_df,  tokenizer)

    train_loader = DataLoader(TensorDataset(x_train, y_train), batch_size=BATCH_SIZE, shuffle=True)
    val_loader   = DataLoader(TensorDataset(x_val,   y_val),   batch_size=BATCH_SIZE*2)
    test_loader  = DataLoader(TensorDataset(x_test,  y_test),  batch_size=BATCH_SIZE*2)

    n_phish = int(y_train.sum().item())
    n_legit = len(y_train) - n_phish
    pos_w   = torch.tensor([n_legit / max(n_phish, 1)], dtype=torch.float32).to(device)
    print(f"Legit={n_legit:,}  Phishing={n_phish:,}  pos_weight={pos_w.item():.3f}")

    model     = PhishingLSTMClassifier(vocab_size, EMBED_DIM, HIDDEN_DIM, NUM_LAYERS, DROPOUT).to(device)
    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_w)
    optimizer = optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
    print(f"Model parameters: {sum(p.numel() for p in model.parameters() if p.requires_grad):,}")

    run_smoke_test(model, criterion, optimizer, device)

    set_seed(SEED)
    model     = PhishingLSTMClassifier(vocab_size, EMBED_DIM, HIDDEN_DIM, NUM_LAYERS, DROPOUT).to(device)
    optimizer = optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)

    best_val_f1, best_epoch, patience_ctr = -1.0, 0, 0
    best_weights = None
    history      = []
    ckpt_path    = os.path.join(OUTPUT_DIR, "best_model.pt")

    print(f"\nTraining for up to {EPOCHS} epochs (patience={PATIENCE})...\n")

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
        t_ep  = time.perf_counter() - t0

        rec = {
            "epoch": epoch, "train_loss": round(train_loss, 4),
            "val_loss": round(val_m["loss"], 4),
            "val_accuracy": round(val_m["accuracy"]*100, 2),
            "val_precision": round(val_m["precision"]*100, 2),
            "val_recall": round(val_m["recall"]*100, 2),
            "val_f1": round(val_m["f1"]*100, 2),
            "epoch_time_sec": round(t_ep, 2),
        }
        history.append(rec)
        print(
            f"Epoch {epoch:02d}/{EPOCHS} [{t_ep:.1f}s] | "
            f"Train: {rec['train_loss']:.4f} | Val: {rec['val_loss']:.4f} | "
            f"Acc: {rec['val_accuracy']:.2f}% | P: {rec['val_precision']:.2f}% | "
            f"R: {rec['val_recall']:.2f}% | F1: {rec['val_f1']:.2f}%"
        )

        if val_m["f1"] > best_val_f1:
            best_val_f1  = val_m["f1"]
            best_epoch   = epoch
            patience_ctr = 0
            best_weights = copy.deepcopy(model.state_dict())
            torch.save({
                "model_state_dict": best_weights,
                "config": {
                    "vocab_size": vocab_size, "embed_dim": EMBED_DIM,
                    "hidden_dim": HIDDEN_DIM, "num_layers": NUM_LAYERS,
                    "dropout": DROPOUT, "max_len": max_len, "random_seed": SEED,
                },
                "best_epoch": best_epoch,
                "val_metrics": {k: val_m[k] for k in ["loss","accuracy","precision","recall","f1"]},
            }, ckpt_path)
            print(f"  --> Best checkpoint saved (Epoch {epoch}, F1={best_val_f1*100:.2f}%)")
        else:
            patience_ctr += 1
            if patience_ctr >= PATIENCE:
                print(f"Early stopping at epoch {epoch}.")
                break

    pd.DataFrame(history).to_csv(os.path.join(OUTPUT_DIR, "training_history.csv"), index=False)

    config = {
        "architecture": "PhishingLSTMClassifier",
        "vocab_size": vocab_size, "embed_dim": EMBED_DIM,
        "hidden_dim": HIDDEN_DIM, "num_layers": NUM_LAYERS,
        "dropout": DROPOUT, "max_len": max_len, "lr": LR,
        "batch_size": BATCH_SIZE, "epochs_trained": len(history),
        "best_epoch": best_epoch, "best_val_f1": best_val_f1,
        "split_sizes": {"train": len(train_df), "val": len(val_df), "test": len(test_df)},
    }
    with open(os.path.join(OUTPUT_DIR, "config.json"), "w") as f:
        json.dump(config, f, indent=2)
    tokenizer.save(os.path.join(OUTPUT_DIR, "vocab.json"))

    # ── Test evaluation ───────────────────────────────────────────────────────
    print("\n" + "="*60)
    print(f"[TEST] Evaluating best model (Epoch {best_epoch}) on held-out test set...")
    ck = torch.load(ckpt_path, map_location=device)
    model.load_state_dict(ck["model_state_dict"])
    test_m = evaluate_model(model, test_loader, criterion, device)
    cm     = test_m["confusion_matrix"]

    print(f"  Accuracy  : {test_m['accuracy']*100:.2f}%")
    print(f"  Precision : {test_m['precision']*100:.2f}%")
    print(f"  Recall    : {test_m['recall']*100:.2f}%")
    print(f"  F1-Score  : {test_m['f1']*100:.2f}%")
    print(f"  Test Loss : {test_m['loss']:.4f}")
    print("\nConfusion Matrix:")
    print(f"                    Pred Legit(0)   Pred Phish(1)")
    print(f"  Actual Legit(0):  {cm['tn']:<15} {cm['fp']}")
    print(f"  Actual Phish(1):  {cm['fn']:<15} {cm['tp']}")
    print("="*60)

    with open(os.path.join(OUTPUT_DIR, "test_evaluation.json"), "w") as f:
        json.dump({
            "best_epoch": best_epoch, "test_samples": len(test_df),
            "metrics": {k: test_m[k] for k in ["loss","accuracy","precision","recall","f1"]},
            "confusion_matrix": cm,
        }, f, indent=2)

    backend_models = os.path.join(social_eng_dir, "models")
    os.makedirs(backend_models, exist_ok=True)
    torch.save(ck, os.path.join(backend_models, "phishing_lstm.pt"))
    tokenizer.save(os.path.join(backend_models, "phishing_vocab.json"))
    print(f"\nSynced to backend: {backend_models}")
    print("\nPhishing model training complete!")


if __name__ == "__main__":
    main()
