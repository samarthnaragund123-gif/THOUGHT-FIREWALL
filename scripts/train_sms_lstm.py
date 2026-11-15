from __future__ import annotations
import os
import sys
import time
import json
import copy
import argparse
import random
from typing import List, Dict, Tuple, Any

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import TensorDataset, DataLoader
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

# Ensure repo root and backend/social_engineering_agent are importable
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
social_eng_dir = os.path.join(repo_root, "backend", "social_engineering_agent")
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
if social_eng_dir not in sys.path:
    sys.path.insert(0, social_eng_dir)

from spam_lstm_model import SpamLSTMClassifier, CustomSpamTokenizer


def set_seed(seed: int = 42) -> None:
    """Set random seed across all libraries for deterministic execution."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


def encode_dataset(
    df: pd.DataFrame,
    tokenizer: CustomSpamTokenizer
) -> Tuple[torch.Tensor, torch.Tensor]:
    """
    Encodes DataFrame text and labels into padded PyTorch tensors.
    Uses only tokenizer vocabulary (with <UNK>=1 for out-of-vocab tokens and <PAD>=0).
    """
    texts = df["text"].tolist()
    labels = df["label"].astype(float).tolist()

    input_ids = [tokenizer.encode(t) for t in texts]
    x_tensor = torch.tensor(input_ids, dtype=torch.long)
    y_tensor = torch.tensor(labels, dtype=torch.float32)

    return x_tensor, y_tensor


def run_smoke_test(
    model: nn.Module,
    criterion: nn.Module,
    optimizer: optim.Optimizer,
    device: torch.device
) -> bool:
    """
    Requirement 8 & 9: Run a short smoke test before full training.
    Executes a forward pass, loss calculation, backward pass, and optimizer step on a dummy batch.
    Verifies that gradients are computed and parameters actually update.
    """
    print("\n" + "=" * 60)
    print("[SMOKE TEST] Initializing smoke test on single mini-batch...")
    model.train()

    dummy_input = torch.randint(low=0, high=model.vocab_size, size=(4, 20), dtype=torch.long).to(device)
    dummy_labels = torch.tensor([0.0, 1.0, 0.0, 1.0], dtype=torch.float32).to(device)

    # Record initial weights of classification head and embedding
    fc_weight_before = model.fc2.weight.clone().detach()
    embed_weight_before = model.embedding.weight.clone().detach()

    optimizer.zero_grad()
    logits = model(dummy_input)
    loss = criterion(logits, dummy_labels)
    loss.backward()

    # Verify gradients exist
    assert model.fc2.weight.grad is not None, "Smoke test failed: fc2.weight.grad is None!"
    assert model.embedding.weight.grad is not None, "Smoke test failed: embedding.weight.grad is None!"

    optimizer.step()

    fc_weight_after = model.fc2.weight.clone().detach()
    embed_weight_after = model.embedding.weight.clone().detach()

    # Verify parameter values have changed
    fc_diff = torch.norm(fc_weight_after - fc_weight_before).item()
    embed_diff = torch.norm(embed_weight_after - embed_weight_before).item()

    assert fc_diff > 0.0, f"Smoke test failed: fc2.weight did not update! (diff={fc_diff})"
    assert embed_diff > 0.0, f"Smoke test failed: embedding.weight did not update! (diff={embed_diff})"

    print(f"[SMOKE TEST PASSED] Parameter update verified:")
    print(f"  - fc2.weight delta norm:     {fc_diff:.6f}")
    print(f"  - embedding.weight delta norm: {embed_diff:.6f}")
    print(f"  - Smoke test loss:           {loss.item():.4f}")
    print("=" * 60 + "\n")
    return True


def evaluate_model(
    model: nn.Module,
    data_loader: DataLoader,
    criterion: nn.Module,
    device: torch.device
) -> Dict[str, Any]:
    """
    Evaluates model on a given DataLoader, calculating loss, accuracy,
    precision, recall, F1-score, and confusion matrix.
    """
    model.eval()
    total_loss = 0.0
    all_preds: List[int] = []
    all_targets: List[int] = []
    all_probs: List[float] = []

    with torch.no_grad():
        for batch_x, batch_y in data_loader:
            batch_x = batch_x.to(device)
            batch_y = batch_y.to(device)

            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            total_loss += loss.item() * len(batch_y)

            probs = torch.sigmoid(logits).cpu().numpy()
            preds = (probs >= 0.5).astype(int)

            all_probs.extend(probs.tolist())
            all_preds.extend(preds.tolist())
            all_targets.extend(batch_y.cpu().numpy().astype(int).tolist())

    avg_loss = total_loss / len(data_loader.dataset)
    acc = accuracy_score(all_targets, all_preds)
    prec = precision_score(all_targets, all_preds, pos_label=1, zero_division=0)
    rec = recall_score(all_targets, all_preds, pos_label=1, zero_division=0)
    f1 = f1_score(all_targets, all_preds, pos_label=1, zero_division=0)
    cm = confusion_matrix(all_targets, all_preds, labels=[0, 1])

    tn, fp, fn, tp = cm.ravel()

    return {
        "loss": float(avg_loss),
        "accuracy": float(acc),
        "precision": float(prec),
        "recall": float(rec),
        "f1": float(f1),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp)
        },
        "predictions": all_preds,
        "probabilities": all_probs,
        "targets": all_targets
    }


def train_and_evaluate(
    train_path: str,
    val_path: str,
    test_path: str,
    vocab_path: str,
    output_dir: str,
    embed_dim: int = 64,
    hidden_dim: int = 64,
    num_layers: int = 1,
    dropout: float = 0.3,
    lr: float = 0.001,
    weight_decay: float = 1e-5,
    batch_size: int = 32,
    epochs: int = 15,
    patience: int = 4,
    seed: int = 42
) -> Dict[str, Any]:
    """
    Main training and evaluation routine meeting all strict requirements.
    """
    set_seed(seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"PyTorch executing on: {device}")

    os.makedirs(output_dir, exist_ok=True)

    # 1. Load Datasets
    print(f"Loading training data from:   {train_path}")
    print(f"Loading validation data from: {val_path}")
    print(f"Loading test data from:       {test_path}")

    train_df = pd.read_csv(train_path)
    val_df = pd.read_csv(val_path)
    test_df = pd.read_csv(test_path)

    print(f"Dataset split sizes: Train={len(train_df)}, Val={len(val_df)}, Test={len(test_df)}")

    # 2. Load Vocabulary (strictly built from training split)
    print(f"Loading training vocabulary from: {vocab_path}")
    tokenizer = CustomSpamTokenizer.load(vocab_path)
    vocab_size = len(tokenizer.token2idx)
    max_len = tokenizer.max_len
    print(f"Vocabulary loaded: {vocab_size} tokens (<PAD>=0, <UNK>=1), max_len={max_len}")

    # 3. Vectorize datasets into tensors
    x_train, y_train = encode_dataset(train_df, tokenizer)
    x_val, y_val = encode_dataset(val_df, tokenizer)
    x_test, y_test = encode_dataset(test_df, tokenizer)

    train_loader = DataLoader(TensorDataset(x_train, y_train), batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=batch_size * 2, shuffle=False)
    test_loader = DataLoader(TensorDataset(x_test, y_test), batch_size=batch_size * 2, shuffle=False)

    # 4. Handle class imbalance via positive weight
    spam_count_train = int(y_train.sum().item())
    ham_count_train = len(y_train) - spam_count_train
    pos_weight_val = ham_count_train / max(spam_count_train, 1)
    pos_weight = torch.tensor([pos_weight_val], dtype=torch.float32).to(device)
    print(f"Train class balance: Ham={ham_count_train}, Spam={spam_count_train} -> pos_weight={pos_weight_val:.2f}")

    # 5. Initialize model from scratch with randomly initialized parameters
    model = SpamLSTMClassifier(
        vocab_size=vocab_size,
        embed_dim=embed_dim,
        hidden_dim=hidden_dim,
        num_layers=num_layers,
        dropout=dropout
    ).to(device)

    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)

    # 6. Execute Smoke Test before full training
    run_smoke_test(model, criterion, optimizer, device)

    # Re-initialize weights cleanly after smoke test with fixed seed
    set_seed(seed)
    model = SpamLSTMClassifier(
        vocab_size=vocab_size,
        embed_dim=embed_dim,
        hidden_dim=hidden_dim,
        num_layers=num_layers,
        dropout=dropout
    ).to(device)
    optimizer = optim.Adam(model.parameters(), lr=lr, weight_decay=weight_decay)

    # Keep track of initial weights to verify post-training update (Requirement 9)
    initial_weights_snapshot = copy.deepcopy(model.fc2.weight.detach().cpu())

    # 7. Training loop with model selection and early stopping
    print(f"Starting Training for up to {epochs} epochs (Early stopping patience={patience})...")
    history_records = []
    best_val_f1 = -1.0
    best_epoch = 0
    patience_counter = 0
    best_model_weights = None

    best_checkpoint_path = os.path.join(output_dir, "best_model.pt")

    for epoch in range(1, epochs + 1):
        t_start = time.perf_counter()
        model.train()
        running_loss = 0.0

        for batch_x, batch_y in train_loader:
            batch_x = batch_x.to(device)
            batch_y = batch_y.to(device)

            optimizer.zero_grad()
            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()

            running_loss += loss.item() * len(batch_y)

        train_loss = running_loss / len(train_loader.dataset)

        # Validation phase
        val_metrics = evaluate_model(model, val_loader, criterion, device)
        t_epoch = time.perf_counter() - t_start

        record = {
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "val_loss": round(val_metrics["loss"], 4),
            "val_accuracy": round(val_metrics["accuracy"] * 100, 2),
            "val_precision": round(val_metrics["precision"] * 100, 2),
            "val_recall": round(val_metrics["recall"] * 100, 2),
            "val_f1": round(val_metrics["f1"] * 100, 2),
            "epoch_time_sec": round(t_epoch, 2)
        }
        history_records.append(record)

        print(
            f"Epoch {epoch:02d}/{epochs:02d} [{t_epoch:.1f}s] | "
            f"Train Loss: {record['train_loss']:.4f} | "
            f"Val Loss: {record['val_loss']:.4f} | "
            f"Val Acc: {record['val_accuracy']:.2f}% | "
            f"Val Prec: {record['val_precision']:.2f}% | "
            f"Val Rec: {record['val_recall']:.2f}% | "
            f"Val F1: {record['val_f1']:.2f}%"
        )

        # Model selection: check for validation F1 improvement
        if val_metrics["f1"] > best_val_f1:
            best_val_f1 = val_metrics["f1"]
            best_epoch = epoch
            patience_counter = 0
            best_model_weights = copy.deepcopy(model.state_dict())

            # Save best checkpoint
            torch.save({
                "model_state_dict": best_model_weights,
                "config": {
                    "vocab_size": vocab_size,
                    "embed_dim": embed_dim,
                    "hidden_dim": hidden_dim,
                    "num_layers": num_layers,
                    "dropout": dropout,
                    "max_len": max_len,
                    "random_seed": seed
                },
                "best_epoch": best_epoch,
                "val_metrics": {
                    "loss": val_metrics["loss"],
                    "accuracy": val_metrics["accuracy"],
                    "precision": val_metrics["precision"],
                    "recall": val_metrics["recall"],
                    "f1": val_metrics["f1"]
                }
            }, best_checkpoint_path)
            print(f"  --> Saved new best checkpoint at epoch {epoch} (Val F1: {best_val_f1*100:.2f}%)")
        else:
            patience_counter += 1
            if patience_counter >= patience:
                print(f"Early stopping triggered at epoch {epoch} (no improvement for {patience} epochs).")
                break

    # Verify model parameters updated during training (Requirement 9)
    trained_weights_snapshot = model.fc2.weight.detach().cpu()
    weight_delta = torch.norm(trained_weights_snapshot - initial_weights_snapshot).item()
    print(f"\n[PARAMETER UPDATE VERIFIED] Total weight delta norm across training: {weight_delta:.6f}")
    assert weight_delta > 0.0, "Critical error: Model weights did not update during training!"

    # 8. Save Training History CSV
    history_df = pd.DataFrame(history_records)
    history_csv_path = os.path.join(output_dir, "training_history.csv")
    history_df.to_csv(history_csv_path, index=False)
    print(f"Saved training history to: {history_csv_path}")

    # Save model config JSON
    config_data = {
        "architecture": "SpamLSTMClassifier",
        "vocab_size": vocab_size,
        "embed_dim": embed_dim,
        "hidden_dim": hidden_dim,
        "num_layers": num_layers,
        "dropout": dropout,
        "max_len": max_len,
        "lr": lr,
        "weight_decay": weight_decay,
        "batch_size": batch_size,
        "epochs_trained": len(history_records),
        "best_epoch": best_epoch,
        "best_val_f1": best_val_f1,
        "random_seed": seed,
        "split_sizes": {
            "train": len(train_df),
            "val": len(val_df),
            "test": len(test_df)
        }
    }
    config_json_path = os.path.join(output_dir, "config.json")
    with open(config_json_path, "w", encoding="utf-8") as f:
        json.dump(config_data, f, indent=2)

    # Save copy of vocabulary to models_out
    vocab_out_path = os.path.join(output_dir, "vocab.json")
    tokenizer.save(vocab_out_path)

    # 9. Evaluate Best Model on Held-out Test Set (Requirement 10 & 11)
    print("\n" + "=" * 60)
    print(f"[TEST EVALUATION] Evaluating best model (Epoch {best_epoch}) on held-out test set...")
    best_checkpoint = torch.load(best_checkpoint_path, map_location=device)
    model.load_state_dict(best_checkpoint["model_state_dict"])

    test_metrics = evaluate_model(model, test_loader, criterion, device)
    cm = test_metrics["confusion_matrix"]

    print("\n" + "=" * 60)
    print("HELD-OUT TEST EVALUATION RESULTS:")
    print(f"  Test Loss:        {test_metrics['loss']:.4f}")
    print(f"  Test Accuracy:    {test_metrics['accuracy']*100:.2f}%")
    print(f"  Spam Precision:   {test_metrics['precision']*100:.2f}%")
    print(f"  Spam Recall:      {test_metrics['recall']*100:.2f}%")
    print(f"  Spam F1-Score:    {test_metrics['f1']*100:.2f}%")
    print("\nConfusion Matrix:")
    print(f"                      Predicted Ham (0)    Predicted Spam (1)")
    print(f"  Actual Ham  (0):    {cm['tn']:<18}    {cm['fp']}")
    print(f"  Actual Spam (1):    {cm['fn']:<18}    {cm['tp']}")
    print("=" * 60 + "\n")

    test_eval_path = os.path.join(output_dir, "test_evaluation.json")
    with open(test_eval_path, "w", encoding="utf-8") as f:
        json.dump({
            "checkpoint_evaluated": best_checkpoint_path,
            "best_epoch": best_epoch,
            "test_sample_count": len(test_df),
            "metrics": {
                "loss": test_metrics["loss"],
                "accuracy": test_metrics["accuracy"],
                "precision": test_metrics["precision"],
                "recall": test_metrics["recall"],
                "f1": test_metrics["f1"]
            },
            "confusion_matrix": cm
        }, f, indent=2)

    # Synchronize with backend/social_engineering_agent/models/
    backend_model_dir = os.path.join(social_eng_dir, "models")
    os.makedirs(backend_model_dir, exist_ok=True)
    torch.save(best_checkpoint, os.path.join(backend_model_dir, "spam_lstm.pt"))
    tokenizer.save(os.path.join(backend_model_dir, "vocab.json"))
    print(f"Synchronized checkpoint and vocab to: {backend_model_dir}")

    # Generate training report markdown
    report_path = os.path.join(repo_root, "reports", "model_training_report.md")
    generate_markdown_report(report_path, config_data, history_records, test_metrics, cm, best_checkpoint_path)

    return {
        "checkpoint_path": best_checkpoint_path,
        "history_csv": history_csv_path,
        "config_json": config_json_path,
        "test_metrics": test_metrics
    }


def generate_markdown_report(
    report_path: str,
    config: Dict[str, Any],
    history: List[Dict[str, Any]],
    test_metrics: Dict[str, Any],
    cm: Dict[str, int],
    checkpoint_path: str
) -> None:
    """Generates a detailed markdown report of the training run and evaluation."""
    os.makedirs(os.path.dirname(report_path), exist_ok=True)

    history_table_rows = "\n".join([
        f"| {h['epoch']} | {h['train_loss']:.4f} | {h['val_loss']:.4f} | {h['val_accuracy']:.2f}% | {h['val_precision']:.2f}% | {h['val_recall']:.2f}% | {h['val_f1']:.2f}% | {h['epoch_time_sec']}s |"
        for h in history
    ])

    report = f"""# PyTorch LSTM SMS Spam Classifier: Training & Evaluation Report

**Model:** `SpamLSTMClassifier` (Bidirectional LSTM with Random Initialized Trainable Embeddings)  
**Task:** Binary SMS Spam Detection (ham = 0, spam = 1)  
**Date:** 2026-10-28  
**Random Seed:** {config['random_seed']}  
**Checkpoint Path:** `{checkpoint_path}`  

---

## 1. Model Configuration & Architecture

* **Framework:** PyTorch (No external pretrained weights, embeddings, or tokenizers)
* **Embedding Layer:** Trainable `nn.Embedding(num_embeddings={config['vocab_size']}, embedding_dim={config['embed_dim']}, padding_idx=0)`
* **Sequence Encoder:** Bidirectional `nn.LSTM(input_size={config['embed_dim']}, hidden_size={config['hidden_dim']}, num_layers={config['num_layers']}, batch_first=True)`
* **Temporal Pooling:** Global Max Pooling across sequence length
* **Classification Head:** `Linear({config['hidden_dim']*2}, 32)` -> `ReLU` -> `Dropout({config['dropout']})` -> `Linear(32, 1)`
* **Loss Function:** `nn.BCEWithLogitsLoss` with positive class weighting
* **Optimizer:** Adam (LR: {config['lr']}, Weight Decay: {config['weight_decay']})
* **Max Sequence Length:** {config['max_len']} tokens

---

## 2. Dataset Partitions

* **Training Set:** {config['split_sizes']['train']:,} rows (70%)
* **Validation Set:** {config['split_sizes']['val']:,} rows (15%)
* **Held-out Test Set:** {config['split_sizes']['test']:,} rows (15%)
* **Total Records:** {sum(config['split_sizes'].values()):,} rows

---

## 3. Epoch-wise Training History

| Epoch | Train Loss | Val Loss | Val Acc | Val Prec | Val Rec | Val F1 | Time |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
{history_table_rows}

* **Best Validation Epoch:** Epoch {config['best_epoch']}
* **Best Validation F1-Score:** {config['best_val_f1']*100:.2f}%

---

## 4. Held-out Test Set Evaluation Results

Evaluated strictly after model selection on the **{config['split_sizes']['test']} held-out test messages**:

| Metric | Score |
| :--- | :--- |
| **Test Accuracy** | **{test_metrics['accuracy']*100:.2f}%** |
| **Spam Precision** | **{test_metrics['precision']*100:.2f}%** |
| **Spam Recall** | **{test_metrics['recall']*100:.2f}%** |
| **Spam F1-Score** | **{test_metrics['f1']*100:.2f}%** |
| **Test Loss** | {test_metrics['loss']:.4f} |

### Confusion Matrix

```text
                      Predicted Ham (0)    Predicted Spam (1)
  Actual Ham  (0):    {cm['tn']:<18}    {cm['fp']}
  Actual Spam (1):    {cm['fn']:<18}    {cm['tp']}
```

* **True Negatives (TN):** {cm['tn']} (Correctly classified non-spam)
* **False Positives (FP):** {cm['fp']} (Safe messages incorrectly flagged)
* **False Negatives (FN):** {cm['fn']} (Spam messages missed)
* **True Positives (TP):** {cm['tp']} (Spam messages caught)

---

## 5. Generated Artifacts

* Checkpoint: `models_out/sms_spam/best_model.pt`
* Vocabulary: `models_out/sms_spam/vocab.json`
* Configuration: `models_out/sms_spam/config.json`
* Training History: `models_out/sms_spam/training_history.csv`
* Test Evaluation JSON: `models_out/sms_spam/test_evaluation.json`
"""

    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    print(f"Generated training report at: {report_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train PyTorch LSTM SMS Spam Classifier from Scratch")
    parser.add_argument("--train_path", type=str, default=os.path.join(repo_root, "data", "processed", "sms_spam", "train.csv"))
    parser.add_argument("--val_path", type=str, default=os.path.join(repo_root, "data", "processed", "sms_spam", "val.csv"))
    parser.add_argument("--test_path", type=str, default=os.path.join(repo_root, "data", "processed", "sms_spam", "test.csv"))
    parser.add_argument("--vocab_path", type=str, default=os.path.join(repo_root, "data", "processed", "sms_spam", "vocab.json"))
    parser.add_argument("--output_dir", type=str, default=os.path.join(repo_root, "models_out", "sms_spam"))
    parser.add_argument("--embed_dim", type=int, default=64)
    parser.add_argument("--hidden_dim", type=int, default=64)
    parser.add_argument("--num_layers", type=int, default=1)
    parser.add_argument("--dropout", type=float, default=0.3)
    parser.add_argument("--lr", type=float, default=0.001)
    parser.add_argument("--weight_decay", type=float, default=1e-5)
    parser.add_argument("--batch_size", type=int, default=32)
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--patience", type=int, default=4)
    parser.add_argument("--seed", type=int, default=42)

    args = parser.parse_args()

    train_and_evaluate(
        train_path=args.train_path,
        val_path=args.val_path,
        test_path=args.test_path,
        vocab_path=args.vocab_path,
        output_dir=args.output_dir,
        embed_dim=args.embed_dim,
        hidden_dim=args.hidden_dim,
        num_layers=args.num_layers,
        dropout=args.dropout,
        lr=args.lr,
        weight_decay=args.weight_decay,
        batch_size=args.batch_size,
        epochs=args.epochs,
        patience=args.patience,
        seed=args.seed
    )
