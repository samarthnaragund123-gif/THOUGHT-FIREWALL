from __future__ import annotations
import os
import re
import json
import random
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import TensorDataset, DataLoader
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, confusion_matrix

from spam_lstm_model import SpamLSTMClassifier, CustomSpamTokenizer

def set_seed(seed=42):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

def load_data(data_path: str):
    texts = []
    labels = []
    with open(data_path, "r", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t", 1)
            if len(parts) == 2:
                label_str, text_str = parts
                if label_str.lower() in ("ham", "spam"):
                    labels.append(1 if label_str.lower() == "spam" else 0)
                    texts.append(text_str)
    return texts, labels

def main():
    set_seed(42)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training on device: {device}")

    # Paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_file = os.path.join(base_dir, "data", "SMSSpamCollection")
    models_dir = os.path.join(base_dir, "models")
    os.makedirs(models_dir, exist_ok=True)
    
    reports_dir = os.path.abspath(os.path.join(base_dir, "..", "..", "reports"))
    os.makedirs(reports_dir, exist_ok=True)

    print(f"Loading dataset from: {data_file}")
    texts, labels = load_data(data_file)
    total_samples = len(texts)
    spam_count = sum(labels)
    ham_count = total_samples - spam_count
    print(f"Total samples: {total_samples} (Ham: {ham_count}, Spam: {spam_count}, {spam_count/total_samples*100:.1f}% spam)")

    # Stratified Split: 80% Train, 10% Validation, 10% Test
    train_texts, temp_texts, train_labels, temp_labels = train_test_split(
        texts, labels, test_size=0.20, random_state=42, stratify=labels
    )
    val_texts, test_texts, val_labels, test_labels = train_test_split(
        temp_texts, temp_labels, test_size=0.50, random_state=42, stratify=temp_labels
    )
    print(f"Dataset split: Train={len(train_texts)}, Val={len(val_texts)}, Test={len(test_texts)}")

    # Build Vocabulary strictly on Train set
    max_len = 65
    tokenizer = CustomSpamTokenizer(max_len=max_len)
    tokenizer.build_vocab(train_texts, min_freq=2)
    vocab_size = len(tokenizer.token2idx)
    print(f"Vocabulary built: {vocab_size} tokens (including <PAD>=0, <UNK>=1)")

    # Vectorize datasets
    X_train = torch.tensor([tokenizer.encode(t) for t in train_texts], dtype=torch.long)
    y_train = torch.tensor(train_labels, dtype=torch.float32)

    X_val = torch.tensor([tokenizer.encode(t) for t in val_texts], dtype=torch.long)
    y_val = torch.tensor(val_labels, dtype=torch.float32)

    X_test = torch.tensor([tokenizer.encode(t) for t in test_texts], dtype=torch.long)
    y_test = torch.tensor(test_labels, dtype=torch.float32)

    train_loader = DataLoader(TensorDataset(X_train, y_train), batch_size=32, shuffle=True)
    val_loader = DataLoader(TensorDataset(X_val, y_val), batch_size=64, shuffle=False)
    test_loader = DataLoader(TensorDataset(X_test, y_test), batch_size=64, shuffle=False)

    # Class weighting for imbalance
    pos_weight_val = (len(train_labels) - sum(train_labels)) / sum(train_labels)
    pos_weight = torch.tensor([pos_weight_val], dtype=torch.float32).to(device)
    print(f"Computed loss positive weight: {pos_weight_val:.2f}")

    # Model architecture
    embed_dim = 64
    hidden_dim = 64
    num_layers = 1
    dropout = 0.3

    model = SpamLSTMClassifier(
        vocab_size=vocab_size,
        embed_dim=embed_dim,
        hidden_dim=hidden_dim,
        num_layers=num_layers,
        dropout=dropout
    ).to(device)

    criterion = nn.BCEWithLogitsLoss(pos_weight=pos_weight)
    optimizer = optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-5)

    epochs = 15
    best_val_f1 = 0.0
    best_epoch = 0
    saved_model_path = os.path.join(models_dir, "spam_lstm.pt")
    vocab_path = os.path.join(models_dir, "vocab.json")

    print("\nStarting Training Loop...")
    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0

        for batch_x, batch_y in train_loader:
            batch_x = batch_x.to(device)
            batch_y = batch_y.to(device)

            optimizer.zero_grad()
            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()

            total_loss += loss.item() * len(batch_y)

        train_loss = total_loss / len(train_loader.dataset)

        # Validation phase
        model.eval()
        val_loss = 0.0
        val_preds = []
        val_targets = []

        with torch.no_grad():
            for batch_x, batch_y in val_loader:
                batch_x = batch_x.to(device)
                batch_y = batch_y.to(device)

                logits = model(batch_x)
                loss = criterion(logits, batch_y)
                val_loss += loss.item() * len(batch_y)

                probs = torch.sigmoid(logits).cpu().numpy()
                preds = (probs >= 0.5).astype(int)

                val_preds.extend(preds)
                val_targets.extend(batch_y.cpu().numpy().astype(int))

        val_loss = val_loss / len(val_loader.dataset)
        val_acc = accuracy_score(val_targets, val_preds)
        val_prec = precision_score(val_targets, val_preds, zero_division=0)
        val_rec = recall_score(val_targets, val_preds, zero_division=0)
        val_f1 = f1_score(val_targets, val_preds, zero_division=0)

        print(f"Epoch {epoch:02d}/{epochs:02d} | Train Loss: {train_loss:.4f} | Val Loss: {val_loss:.4f} | "
              f"Acc: {val_acc*100:.2f}% | Prec: {val_prec*100:.2f}% | Rec: {val_rec*100:.2f}% | F1: {val_f1*100:.2f}%")

        if val_f1 > best_val_f1:
            best_val_f1 = val_f1
            best_epoch = epoch
            torch.save({
                "model_state_dict": model.state_dict(),
                "vocab_size": vocab_size,
                "embed_dim": embed_dim,
                "hidden_dim": hidden_dim,
                "num_layers": num_layers,
                "dropout": dropout,
                "max_len": max_len,
                "best_epoch": best_epoch,
                "best_val_f1": best_val_f1
            }, saved_model_path)
            tokenizer.save(vocab_path)

    print(f"\nBest Validation F1: {best_val_f1*100:.2f}% at Epoch {best_epoch}. Saved model to {saved_model_path}")

    # Evaluate on held-out Test Set using best checkpoint
    checkpoint = torch.load(saved_model_path, map_location=device)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    test_loss = 0.0
    test_probs = []
    test_preds = []
    test_targets = []

    with torch.no_grad():
        for batch_x, batch_y in test_loader:
            batch_x = batch_x.to(device)
            batch_y = batch_y.to(device)

            logits = model(batch_x)
            loss = criterion(logits, batch_y)
            test_loss += loss.item() * len(batch_y)

            probs = torch.sigmoid(logits).cpu().numpy()
            preds = (probs >= 0.5).astype(int)

            test_probs.extend(probs)
            test_preds.extend(preds)
            test_targets.extend(batch_y.cpu().numpy().astype(int))

    test_loss = test_loss / len(test_loader.dataset)
    test_acc = accuracy_score(test_targets, test_preds)
    test_prec = precision_score(test_targets, test_preds, zero_division=0)
    test_rec = recall_score(test_targets, test_preds, zero_division=0)
    test_f1 = f1_score(test_targets, test_preds, zero_division=0)
    cm = confusion_matrix(test_targets, test_preds)
    tn, fp, fn, tp = cm.ravel()

    print("\n" + "="*50)
    print("FINAL TEST EVALUATION RESULTS:")
    print(f"Test Loss:        {test_loss:.4f}")
    print(f"Test Accuracy:    {test_acc*100:.2f}%")
    print(f"Test Precision:   {test_prec*100:.2f}%")
    print(f"Test Recall:      {test_rec*100:.2f}%")
    print(f"Test F1-Score:    {test_f1*100:.2f}%")
    print("Confusion Matrix:")
    print(f"  True Negatives (Ham correctly identified):  {tn}")
    print(f"  False Positives (Ham flagged as Spam):      {fp}")
    print(f"  False Negatives (Spam missed):              {fn}")
    print(f"  True Positives (Spam correctly detected):   {tp}")
    print("="*50)

    # Write evaluation report
    report_file = os.path.join(reports_dir, "model_evaluation.md")
    report_content = f"""# PyTorch LSTM SMS Spam Classifier — Evaluation Report

**Model Architecture:** Bidirectional LSTM with Randomly Initialized Trainable Embeddings  
**Dataset:** UCI Machine Learning Repository SMS Spam Collection (5,574 messages)  
**Date:** October 27, 2026  
**Training Device:** {device}  

---

## 1. Model Configuration

* **Vocabulary Size:** {vocab_size} tokens (no external pretrained tokenizer)
* **Embedding Dimension:** {embed_dim} (trainable `nn.Embedding`, random init)
* **Hidden Dimension:** {hidden_dim}
* **LSTM Layers:** {num_layers} (Bidirectional, yielding {hidden_dim * 2} feature channels)
* **Max Sequence Length:** {max_len} tokens
* **Dropout:** {dropout}
* **Loss Function:** `BCEWithLogitsLoss` with positive class weight {pos_weight_val:.2f}
* **Optimizer:** Adam (LR: 0.001, Weight Decay: 1e-5)

---

## 2. Dataset Partitioning

| Split | Count | Ham | Spam | Spam % |
| :--- | :--- | :--- | :--- | :--- |
| **Train (80%)** | {len(train_texts)} | {len(train_texts) - sum(train_labels)} | {sum(train_labels)} | {sum(train_labels)/len(train_texts)*100:.1f}% |
| **Validation (10%)** | {len(val_texts)} | {len(val_texts) - sum(val_labels)} | {sum(val_labels)} | {sum(val_labels)/len(val_texts)*100:.1f}% |
| **Test (10%)** | {len(test_texts)} | {len(test_texts) - sum(test_labels)} | {sum(test_labels)} | {sum(test_labels)/len(test_texts)*100:.1f}% |
| **Total** | {total_samples} | {ham_count} | {spam_count} | {spam_count/total_samples*100:.1f}% |

---

## 3. Held-Out Test Set Performance

| Metric | Score |
| :--- | :--- |
| **Accuracy** | **{test_acc*100:.2f}%** |
| **Precision (Spam)** | **{test_prec*100:.2f}%** |
| **Recall (Spam)** | **{test_rec*100:.2f}%** |
| **F1-Score** | **{test_f1*100:.2f}%** |
| **Test Loss** | {test_loss:.4f} |

---

## 4. Confusion Matrix

```text
               Predicted Ham    Predicted Spam
Actual Ham          {tn:<12}       {fp}
Actual Spam         {fn:<12}       {tp}
```

* **True Negatives (TN):** {tn}
* **False Positives (FP):** {fp}
* **False Negatives (FN):** {fn}
* **True Positives (TP):** {tp}

---

## 5. Artifacts Generated

* Checkpoint: `backend/social_engineering_agent/models/spam_lstm.pt`
* Vocabulary: `backend/social_engineering_agent/models/vocab.json`
"""
    with open(report_file, "w", encoding="utf-8") as f:
        f.write(report_content)
    print(f"Evaluation report written to: {report_file}")

if __name__ == "__main__":
    main()
