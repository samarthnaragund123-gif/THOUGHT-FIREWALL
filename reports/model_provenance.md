# THOUGHTFW SMS Spam Classifier: Model Provenance & Technical Dossier

**Project:** THOUGHTFW (AI Thought Firewall / Cognitive Defense System)  
**Model Name:** `SpamLSTMClassifier-v1`  
**Classification Task:** Binary SMS Spam Detection (`ham = 0` [Legitimate], `spam = 1` [Spam / Fraud / Promo])  
**Date of Record:** 2026-10-28  
**Verification Status:** **100% Verified from Source Code, Disk Checkpoint, and Execution Logs**

---

## 1. Provenance Statement: From Scratch vs. Pretrained

> [!IMPORTANT]
> **Definitive Provenance Declaration:**  
> The `SpamLSTMClassifier-v1` model was **trained 100% from scratch**.  
> - **Pretrained Weights:** **None**. No GloVe, Word2Vec, FastText, BERT, RoBERTa, or Hugging Face checkpoints were used.  
> - **Pretrained Tokenizers:** **None**. The vocabulary was extracted using a custom rule-based regex tokenizer strictly from the training split.  
> - **External LLM APIs:** **None**. No OpenAI, Groq, Anthropic, or external API calls are made during message classification or in the `POST /api/detect-message` endpoint.  
> - **Weight Origins:** All 288,321 parameters were initialized from random distributions (Gaussian for embeddings, uniform for recurrent and dense layers) and updated end-to-end via PyTorch backpropagation.

---

## 2. Model Architecture Breakdown

The neural network is defined in [`backend/social_engineering_agent/spam_lstm_model.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/social_engineering_agent/spam_lstm_model.py) as `SpamLSTMClassifier`.

```
Raw Text SMS
     │
     ▼
[CustomSpamTokenizer] (Regex tokenization, lowercase, retain $ % ! ?)
     │  Sequence capped/padded to 65 tokens
     ▼
[nn.Embedding] (3,400 vocab size × 64 embedding dimension, padding_idx=0)
     │  Dropout (p = 0.3)
     ▼
[nn.LSTM] (Bidirectional, 1 layer, input_dim=64, hidden_dim=64)
     │  Output shape: [batch_size, 65, 128]
     ▼
[Global Max-Pooling] (Temporal reduction: torch.max(lstm_out, dim=1)[0])
     │  Captures peak activation features across sequence length -> [batch_size, 128]
     │  Dropout (p = 0.3)
     ▼
[Linear Layer 1] (128 -> 32)
     │  nn.ReLU() activation
     │  Dropout (p = 0.3)
     ▼
[Linear Layer 2] (32 -> 1)
     │  Produces single scalar logit z
     ▼
Sigmoid Activation: σ(z) = 1 / (1 + e^-z) -> Probability p ∈ [0.0, 1.0]
     │
     ▼
Output: spam_score = round(p * 100, 2) | Classification Threshold: 50.0%
```

### Exact Parameter Audit (Total Parameters: 288,321)

Every parameter was verified through PyTorch runtime inspection:

| Layer Component | Tensor Name | Tensor Shape | Parameter Count | Trainable? |
| :--- | :--- | :--- | :---: | :---: |
| **Embedding Layer** | `embedding.weight` | `[3400, 64]` | 217,600 | Yes |
| **LSTM Forward IH** | `lstm.weight_ih_l0` | `[256, 64]` | 16,384 | Yes |
| **LSTM Forward HH** | `lstm.weight_hh_l0` | `[256, 64]` | 16,384 | Yes |
| **LSTM Forward Biases** | `lstm.bias_ih_l0`, `bias_hh_l0` | `[256]` each | 512 | Yes |
| **LSTM Reverse IH** | `lstm.weight_ih_l0_reverse`| `[256, 64]` | 16,384 | Yes |
| **LSTM Reverse HH** | `lstm.weight_hh_l0_reverse`| `[256, 64]` | 16,384 | Yes |
| **LSTM Reverse Biases**| `lstm.bias_ih_l0_reverse`, `bias_hh_l0_reverse` | `[256]` each | 512 | Yes |
| **Dense Projection 1**| `fc1.weight`, `fc1.bias` | `[32, 128]`, `[32]` | 4,128 | Yes |
| **Output Projection 2**| `fc2.weight`, `fc2.bias` | `[1, 32]`, `[1]` | 33 | Yes |
| **Total Parameter Count**| — | — | **288,321** | **100% (0 frozen)** |

---

## 3. Dataset Name, Source, and Label Mapping

* **Dataset Name:** UCI Machine Learning Repository — SMS Spam Collection (Almeida & Yamakami).
* **Raw File Path:** [`data/raw/sms_spam/SMSSpamCollection`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/data/raw/sms_spam/SMSSpamCollection) (Size: 477,907 bytes).
* **Format:** Tab-separated text (`<label>\t<message>`).
* **Canonical Count:** 5,574 rows (0 malformed rows, 0 missing delimiters).
* **Label Mapping:**
  * `ham` $\rightarrow$ Class `0` (Safe, conversational, or legitimate SMS).
  * `spam` $\rightarrow$ Class `1` (Unsolicited promotional, lottery, prize phishing, or scam SMS).
* **Class Distribution (Full Dataset):**
  * `ham`: 4,827 rows (86.60%)
  * `spam`: 747 rows (13.40%)
  * **Imbalance Ratio:** 6.46:1
* **Duplicate Analysis & Decisions:**
  * Total unique texts: 5,160.
  * Duplicate instances: 414 rows across 289 distinct message texts.
  * Conflict audit: **0 cross-label conflicts** (no message text appears with conflicting labels).
  * Cleaning decision: Preserved all 5,574 canonical records to accurately reflect real-world spam campaign burst volumes and conversational frequencies.
* **Stratified Split (Random Seed = 42):**
  * **Train Set (70%):** 3,901 messages (3,378 ham, 523 spam)
  * **Validation Set (15%):** 836 messages (724 ham, 112 spam)
  * **Held-Out Test Set (15%):** 837 messages (725 ham, 112 spam)

---

## 4. Vocabulary Construction (Strict Zero-Leakage)

* **Isolation Rule:** Built **strictly from the 3,901 training messages**. The validation and test sets were completely shielded from vocabulary construction to prevent target and distribution leakage.
* **Tokenizer Logic:** Implemented in `CustomSpamTokenizer` in [`backend/social_engineering_agent/spam_lstm_model.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/social_engineering_agent/spam_lstm_model.py):
  1. Converts text to lowercase.
  2. Extracts alphanumeric tokens while preserving financial and urgency indicators via regex: `r"\b\w+\b|[$%!?,]"`.
* **Frequency Threshold:** Minimum frequency cutoff of `min_freq = 2` occurrences across the training partition.
* **Special Tokens:**
  * `<PAD>`: Index `0` (Padding value).
  * `<UNK>`: Index `1` (Out-of-vocabulary fallback).
* **Vocabulary Statistics:**
  * Total training tokens processed: 66,615
  * Unique raw tokens in training set: 7,224
  * Filtered vocabulary size: **3,400 tokens** (Indices `0` to `3399`)
* **Maximum Sequence Length:** Fixed at 65 tokens (covers >99% of SMS messages without truncation).
* **Artifact Locations:** [`models_out/sms_spam/vocab.json`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/models_out/sms_spam/vocab.json) and [`data/processed/sms_spam/vocab.json`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/data/processed/sms_spam/vocab.json).

---

## 5. Weight Initialization, Training Execution & Proof of Learning

### Initialization
* Embeddings: Random standard normal $\mathcal{N}(0, 1)$ with `padding_idx=0` clamped to zero.
* BiLSTM: PyTorch uniform distribution $\mathcal{U}(-\sqrt{k}, \sqrt{k})$, where $k = 1 / \text{hidden\_size}$.
* Dense Linear Layers: PyTorch Kaiming uniform initialization.

### Verification of Learning (Smoke Test & Weight Evolution)
To guarantee the model did not maintain frozen or random weights:
1. **Pre-Training Smoke Test (`run_smoke_test`):**
   * Forward pass, loss calculation, backward pass, and optimizer step executed on a mini-batch.
   * Gradient check: `fc2.weight.grad` and `embedding.weight.grad` confirmed non-null.
   * Parameter change verified: `fc2.weight` delta norm = `0.111803`, `embedding.weight` delta norm = `0.031623`.
2. **Post-Training Parameter Delta Verification:**
   * An initial snapshot of `model.fc2.weight` was recorded after deterministic seed reset (`seed=42`).
   * After 11 epochs of backpropagation, the L2 norm difference between initial and final weights was verified as:
     $$\Delta W = \|\mathbf{W}_{\text{final}} - \mathbf{W}_{\text{init}}\|_2 = \mathbf{0.714581} > 0$$
   * This confirms genuine parameter convergence through gradient descent.

### Loss Function & Class Imbalance Handling
* Loss: `nn.BCEWithLogitsLoss(pos_weight=pos_weight)`.
* Positive class weight: $\text{pos\_weight} = \frac{3,378 \text{ (ham)}}{523 \text{ (spam)}} = \mathbf{6.4589}$.
* This heavily penalizes missed spam messages, ensuring high recall despite the 6.46:1 class imbalance.

### Optimizer & Regularization
* Optimizer: Adam (`lr = 0.001`, `weight_decay = 1e-05`).
* Gradient Clipping: `nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)`.
* Dropout: 30% dropout (`p=0.3`) applied after embedding, after pooling, and after intermediate projection.

---

## 6. Exact Training Command & Configuration

### Execution Command
```bash
python scripts/train_sms_lstm.py \
  --train_path data/processed/sms_spam/train.csv \
  --val_path data/processed/sms_spam/val.csv \
  --test_path data/processed/sms_spam/test.csv \
  --vocab_path data/processed/sms_spam/vocab.json \
  --output_dir models_out/sms_spam \
  --embed_dim 64 \
  --hidden_dim 64 \
  --num_layers 1 \
  --dropout 0.3 \
  --lr 0.001 \
  --weight_decay 1e-5 \
  --batch_size 32 \
  --epochs 15 \
  --patience 4 \
  --seed 42
```

### Full Configuration Object ([`models_out/sms_spam/config.json`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/models_out/sms_spam/config.json))
```json
{
  "architecture": "SpamLSTMClassifier",
  "vocab_size": 3400,
  "embed_dim": 64,
  "hidden_dim": 64,
  "num_layers": 1,
  "dropout": 0.3,
  "max_len": 65,
  "lr": 0.001,
  "weight_decay": 1e-05,
  "batch_size": 32,
  "epochs_trained": 11,
  "best_epoch": 7,
  "best_val_f1": 0.9541284403669724,
  "random_seed": 42,
  "split_sizes": {
    "train": 3901,
    "val": 836,
    "test": 837
  }
}
```

### Epoch-Wise Training Progression

Recorded in [`models_out/sms_spam/training_history.csv`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/models_out/sms_spam/training_history.csv):

| Epoch | Train Loss | Val Loss | Val Acc | Val Prec | Val Rec | Val F1 | Checkpoint Status |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | 1.0921 | 0.6069 | 91.99% | 65.31% | 85.71% | 74.13% | Checkpoint saved |
| 2 | 0.4168 | 0.3373 | 91.03% | 60.57% | 94.64% | 73.87% | — |
| 3 | 0.2801 | 0.2439 | 97.73% | 90.43% | 92.86% | 91.63% | Checkpoint saved |
| 4 | 0.2228 | 0.2522 | 97.49% | 90.27% | 91.07% | 90.67% | — |
| 5 | 0.1545 | 0.1994 | 97.49% | 88.24% | 93.75% | 90.91% | — |
| 6 | 0.1546 | 0.1971 | 97.49% | 88.89% | 92.86% | 90.83% | — |
| **7** | **0.1371** | **0.2336** | **98.80%** | **98.11%** | **92.86%** | **95.41%** | **BEST MODEL SAVED** |
| 8 | 0.1058 | 0.1891 | 98.56% | 96.30% | 92.86% | 94.55% | — |
| 9 | 0.0700 | 0.2518 | 98.44% | 95.41% | 92.86% | 94.12% | — |
| 10 | 0.0688 | 0.2939 | 98.44% | 96.26% | 91.96% | 94.06% | — |
| 11 | 0.0562 | 0.2941 | 98.68% | 96.33% | 93.75% | 95.02% | Early stopping triggered |

---

## 7. Checkpoint Locations & Checkpoint Schema

* **Primary Artifact:** [`models_out/sms_spam/best_model.pt`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/models_out/sms_spam/best_model.pt) (Size: 1,158,242 bytes).
* **Synchronized Backend Copy:** [`backend/social_engineering_agent/models/spam_lstm.pt`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/social_engineering_agent/models/spam_lstm.pt).
* **Contents of `best_model.pt`:**
  * `model_state_dict`: Full PyTorch state dict (all 288,321 weights and biases).
  * `config`: Complete hyperparameter metadata dictionary.
  * `best_epoch`: Integer `7`.
  * `val_metrics`: Epoch 7 validation performance dictionary (`loss=0.2336`, `accuracy=0.9880`, `precision=0.9811`, `recall=0.9286`, `f1=0.9541`).

---

## 8. Held-Out Test Evaluation & Metrics

Evaluated independently using [`scripts/evaluate_sms_spam.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/scripts/evaluate_sms_spam.py) strictly on the **837 held-out test messages** (`data/processed/sms_spam/test.csv`).

### Test Results ([`models_out/sms_spam/test_evaluation.json`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/models_out/sms_spam/test_evaluation.json))

| Metric | Score | Scientific Meaning |
| :--- | :---: | :--- |
| **Test Accuracy** | **98.92%** | Proportion of total test messages correctly identified (828 / 837) |
| **Spam Precision** | **97.25%** | Out of all messages flagged as spam, 97.25% were true malicious spam (106 / 109) |
| **Spam Recall** | **94.64%** | Caught 94.64% of all actual spam threats present in the test set (106 / 112) |
| **Spam F1-Score** | **95.93%** | Harmonic mean balancing false positives and false negatives |
| **Ham Specificity** | **99.59%** | Correctly passed 99.59% of benign conversational messages (722 / 725) |
| **Test BCE Loss** | **0.2051** | Cross-entropy loss across the held-out distribution |
| **Average Latency** | **1.27 ms** | CPU inference time per single SMS message |

### Confusion Matrix

```text
                      Predicted Ham (0)    Predicted Spam (1)
  Actual Ham  (0):    722 (True Neg)       3   (False Pos)
  Actual Spam (1):    6   (False Neg)      106 (True Pos)
```

* **True Negatives (722):** Legitimate personal or conversational messages safely delivered.
* **False Positives (3):** Benign messages flagged as spam (False alarm rate: **0.41%**).
  1. *"We have sent JD for Customer Service cum Accounts Executive to ur mail id, For details contact us"* (Corporate recruitment language mimics marketing syntax).
  2. *""Hi missed your Call and my mumHas beendropping red wine all over theplace! what is your adress?""* (Missing call + urgent question).
  3. *"HEY GIRL. HOW R U? HOPE U R WELL ME AN DEL R BAK! AGAIN LONG TIME NO C! GIVE ME A CALL SUM TIME FROM LUCYxx"* (All-caps greeting + call-to-action).
* **False Negatives (6):** Spam that evaded detection (Miss rate: **5.36%**).
  - Common factor: Conversational cloaking lacking explicit financial terms or lottery keywords (e.g. *"Sorry I missed your call let's talk when you have the time. I'm on 07090201529"*).
* **True Positives (106):** Prize scams, lottery alerts, subscription traps, and unsolicited commercial broadcasts intercepted.

---

## 9. Inference Pipeline & Backend API

### Architecture & Memory Management
* The backend does **not** reload weights or the vocabulary on incoming HTTP requests.
* A singleton service [`SMSClassifierService`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/gateway/spam_classifier_service.py) initializes at application startup via [`backend/main.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/main.py) (`@app.on_event("startup")`).
* Model weights and vocabulary remain permanently memory-resident in CPU RAM (~2.5 MB total RAM footprint).

### API Specification
* **Route:** `POST /api/detect-message`
* **Controller:** [`backend/gateway/routes.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/gateway/routes.py)
* **Request Validation:** Rejects empty payloads, non-string types, and enforces `len(message) <= 1000` characters.

#### Request Example
```json
POST /api/detect-message
Content-Type: application/json

{
  "message": "WINNER! You have been selected to win £1,000 cash. Call 09061701461 to claim."
}
```

#### Response Example
```json
{
  "message": "WINNER! You have been selected to win £1,000 cash. Call 09061701461 to claim.",
  "is_spam": true,
  "label": "SPAM",
  "label_id": 1,
  "spam_score": 99.74,
  "spam_probability": 0.9974,
  "confidence": 99.74,
  "inference_time_ms": 1.41,
  "model_name": "SpamLSTMClassifier-v1"
}
```

---

## 10. Traceable Source File Directory

All components are fully implemented, tested, and traceable in the repository:

| Functional Stage | Source File | Description |
| :--- | :--- | :--- |
| **Model & Tokenizer Definition** | [`backend/social_engineering_agent/spam_lstm_model.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/social_engineering_agent/spam_lstm_model.py) | PyTorch `SpamLSTMClassifier` and `CustomSpamTokenizer` |
| **Dataset Preprocessing** | [`scripts/preprocess_sms_spam.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/scripts/preprocess_sms_spam.py) | Stratified 70/15/15 partitioning and zero-leakage vocab builder |
| **Model Training & Selection** | [`scripts/train_sms_lstm.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/scripts/train_sms_lstm.py) | Training loop, smoke test, parameter delta verification, early stopping |
| **Trained Checkpoint** | [`models_out/sms_spam/best_model.pt`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/models_out/sms_spam/best_model.pt) | Saved model state dictionary and config |
| **Model Vocabulary** | [`models_out/sms_spam/vocab.json`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/models_out/sms_spam/vocab.json) | 3,400 token vocabulary mapping |
| **Independent Evaluation** | [`scripts/evaluate_sms_spam.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/scripts/evaluate_sms_spam.py) | Held-out test split evaluation and confusion matrix generator |
| **Standalone Predictor CLI** | [`scripts/predict_sms_spam.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/scripts/predict_sms_spam.py) | CLI inference and determinism verification tool |
| **In-Memory Singleton Service** | [`backend/gateway/spam_classifier_service.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/gateway/spam_classifier_service.py) | Preloaded memory cache and inference handler |
| **FastAPI Route** | [`backend/gateway/routes.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/gateway/routes.py) | `POST /api/detect-message` HTTP route |
| **Application Lifecycle** | [`backend/main.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/backend/main.py) | Pre-loads checkpoint at FastAPI startup event |
| **API Automated Tests** | [`tests/test_backend_spam_endpoint.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/tests/test_backend_spam_endpoint.py) | 8/8 unit and integration tests (HTTP 200, 400, 422, accuracy) |
| **Preprocessing Automated Tests** | [`tests/test_preprocessing.py`](file:///c:/Users/Asus/OneDrive/Desktop/AI-Though-Firewall/tests/test_preprocessing.py) | 6/6 tests verifying stratified splits and vocabulary leakage prevention |

---

## 11. How to Explain the Model to Judges

### 30-Second Elevator Pitch
> *"In THOUGHTFW, while high-level cognitive analysis (such as detecting website bias or fact-checking complex arguments) uses LLM reasoning, incoming SMS and instant messages require instant, privacy-preserving, zero-cost classification.  
> We built, trained, and integrated a custom **Bidirectional PyTorch LSTM** from scratch on the UCI SMS Spam benchmark. With **288,321 trainable parameters** and zero external dependencies, it operates in **1.4 milliseconds** directly on CPU, catching **94.6% of spam** with an ultra-low **0.4% false alarm rate**."*

### Key Selling Points for Technical Judges
1. **Real Deep Learning Engineering vs. "Wrapper" Apps:**  
   Most hackathon projects simply wrap an OpenAI API call with a prompt. We wrote the custom tokenization regex, implemented the PyTorch sequence architecture, handled class imbalance through positive-class loss weighting ($\approx 6.46\times$), and proved learning through mathematical parameter delta verification ($\Delta W = 0.714581$).
2. **Why Not an LLM for SMS Filtering?**
   * **Latency:** Calling an LLM takes 500 to 2,000 ms; our PyTorch LSTM evaluates in **1.27 ms** (over 400x faster).
   * **Cost & Scalability:** Running 1,000,000 SMS checks through an LLM costs thousands of dollars; our model has **zero incremental token cost**.
   * **Privacy & Security:** Personal SMS texts do not need to be transmitted to third-party cloud LLM providers; inference runs locally on the edge or private server.
   * **Uptime & Determinism:** The classifier is immune to cloud API outages, rate limits, or model deprecations.
3. **Strict Zero-Leakage Data Science:**  
   The vocabulary (3,400 tokens) was constructed exclusively from the 70% training split. The test set was held out entirely until final verification.

### Honest Limitations & Failure Cases (What to Tell Judges When Asked)
Every genuine machine learning model has boundaries. Demonstrating self-awareness of these limitations proves technical maturity:
1. **Adversarial Obfuscation & Out-of-Vocabulary Slang:**  
   If a spammer uses extreme leetspeak (e.g., `cl1ck h3r3 n0w`), unseen words map to the `<UNK>` token (index 1). While global max-pooling and punctuation cues ($!?,) often compensate, highly obscured messages can escape detection.
2. **Short, Ambiguous Business Messages (False Positives):**  
   Short messages with urgent transactional verbs (e.g., *"We sent your job description, call us immediately"*) can mimic commercial marketing templates, contributing to the 0.41% false positive rate.
3. **Domain Boundary (SMS vs. Long Articles):**  
   This model is trained specifically on short SMS sequences ($\le 65$ tokens). It is not designed to evaluate full website news articles, academic papers, or long emails without prior sentence chunking.
