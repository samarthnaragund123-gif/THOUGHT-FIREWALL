# PyTorch LSTM SMS Spam Classifier: Training & Evaluation Report

**Model:** `SpamLSTMClassifier` (Bidirectional LSTM with Random Initialized Trainable Embeddings)  
**Task:** Binary SMS Spam Detection (ham = 0, spam = 1)  
**Date:** 2026-10-28  
**Random Seed:** 42  
**Checkpoint Path:** `C:\Users\Asus\OneDrive\Desktop\AI-Though-Firewall\models_out\sms_spam\best_model.pt`  

---

## 1. Model Configuration & Architecture

* **Framework:** PyTorch (No external pretrained weights, embeddings, or tokenizers)
* **Embedding Layer:** Trainable `nn.Embedding(num_embeddings=3400, embedding_dim=64, padding_idx=0)`
* **Sequence Encoder:** Bidirectional `nn.LSTM(input_size=64, hidden_size=64, num_layers=1, batch_first=True)`
* **Temporal Pooling:** Global Max Pooling across sequence length
* **Classification Head:** `Linear(128, 32)` -> `ReLU` -> `Dropout(0.3)` -> `Linear(32, 1)`
* **Loss Function:** `nn.BCEWithLogitsLoss` with positive class weighting
* **Optimizer:** Adam (LR: 0.001, Weight Decay: 1e-05)
* **Max Sequence Length:** 65 tokens

---

## 2. Dataset Partitions

* **Training Set:** 3,901 rows (70%)
* **Validation Set:** 836 rows (15%)
* **Held-out Test Set:** 837 rows (15%)
* **Total Records:** 5,574 rows

---

## 3. Epoch-wise Training History

| Epoch | Train Loss | Val Loss | Val Acc | Val Prec | Val Rec | Val F1 | Time |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | 1.0921 | 0.6069 | 91.99% | 65.31% | 85.71% | 74.13% | 2.33s |
| 2 | 0.4168 | 0.3373 | 91.03% | 60.57% | 94.64% | 73.87% | 2.57s |
| 3 | 0.2801 | 0.2439 | 97.73% | 90.43% | 92.86% | 91.63% | 3.19s |
| 4 | 0.2228 | 0.2522 | 97.49% | 90.27% | 91.07% | 90.67% | 2.57s |
| 5 | 0.1545 | 0.1994 | 97.49% | 88.24% | 93.75% | 90.91% | 2.55s |
| 6 | 0.1546 | 0.1971 | 97.49% | 88.89% | 92.86% | 90.83% | 2.18s |
| 7 | 0.1371 | 0.2336 | 98.80% | 98.11% | 92.86% | 95.41% | 2.15s |
| 8 | 0.1058 | 0.1891 | 98.56% | 96.30% | 92.86% | 94.55% | 4.18s |
| 9 | 0.0700 | 0.2518 | 98.44% | 95.41% | 92.86% | 94.12% | 2.73s |
| 10 | 0.0688 | 0.2939 | 98.44% | 96.26% | 91.96% | 94.06% | 2.3s |
| 11 | 0.0562 | 0.2941 | 98.68% | 96.33% | 93.75% | 95.02% | 2.26s |

* **Best Validation Epoch:** Epoch 7
* **Best Validation F1-Score:** 95.41%

---

## 4. Held-out Test Set Evaluation Results

Evaluated strictly after model selection on the **837 held-out test messages**:

| Metric | Score |
| :--- | :--- |
| **Test Accuracy** | **98.92%** |
| **Spam Precision** | **97.25%** |
| **Spam Recall** | **94.64%** |
| **Spam F1-Score** | **95.93%** |
| **Test Loss** | 0.2051 |

### Confusion Matrix

```text
                      Predicted Ham (0)    Predicted Spam (1)
  Actual Ham  (0):    722                   3
  Actual Spam (1):    6                     106
```

* **True Negatives (TN):** 722 (Correctly classified non-spam)
* **False Positives (FP):** 3 (Safe messages incorrectly flagged)
* **False Negatives (FN):** 6 (Spam messages missed)
* **True Positives (TP):** 106 (Spam messages caught)

---

## 5. Generated Artifacts

* Checkpoint: `models_out/sms_spam/best_model.pt`
* Vocabulary: `models_out/sms_spam/vocab.json`
* Configuration: `models_out/sms_spam/config.json`
* Training History: `models_out/sms_spam/training_history.csv`
* Test Evaluation JSON: `models_out/sms_spam/test_evaluation.json`
