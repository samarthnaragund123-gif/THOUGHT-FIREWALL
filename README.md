# 🧠 THOUGHTFW — Nexus Cognitive Firewall

> Protecting Human Cognition in the Age of AI Manipulation

THOUGHTFW is an AI-powered **Cognitive Firewall** designed to defend users against emotional manipulation, misinformation, phishing attacks, AI-generated propaganda, and social engineering in real time.

Unlike traditional antivirus systems that protect machines, THOUGHTFW protects **human reasoning and perception**.

---

# 🎥 Demo Videos

## 🚨 Threat Detection Demo
Shows THOUGHTFW detecting phishing, manipulation, and misinformation in real time.

https://github.com/user-attachments/assets/9fee33de-e6d2-4ce1-b7ec-4b6f54b2c589

---

## 📢 Advertisement Manipulation Demo
Demonstrates emotional persuasion and advertising manipulation analysis.

https://github.com/user-attachments/assets/7aa6bf47-7719-4d83-8ed3-83d55c874935

---

## ℹ️ Normal Content Analysis Demo
Example of benign/safe content receiving low-risk classification.

https://github.com/user-attachments/assets/3897ec2f-1816-4a88-8e30-cf62edbd7ad2

---

# 🌐 What is Nexus?

**Nexus** is the social-media intelligence ecosystem powering THOUGHTFW.

The platform combines:
- 🛡️ Browser Extension Overlay
- ⚡ FastAPI AI Microservices
- 🎨 React Cyberpunk Dashboard
- 🧠 Multi-Agent AI Threat Analysis
- 📱 Custom-Trained PyTorch SMS Spam Classifier

Together, they create a real-time cognitive threat defense platform for the modern internet.

---

# 🏗️ System Architecture & Model Landscape

THOUGHTFW separates **instant message & SMS defense** (requiring microsecond local inference) from **deep cognitive reasoning** (requiring multi-agent LLM analysis):

```text
┌────────────────────────────────────────────────────────────────────────┐
│                        THOUGHTFW CLIENT OVERLAYS                       │
│     Browser Extension (DOM Injection)  │  SMS / Message Input Feeds    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                          FASTAPI BACKEND GATEWAY                       │
│                                                                        │
│   [POST /api/detect-message]                  [POST /api/analyze]      │
│   Dedicated SMS Spam Classifier               Multi-Agent Orchestrator │
│   ┌─────────────────────────────┐             ┌──────────────────────┐ │
│   │  PyTorch BiLSTM (In-House)  │             │ 1. AI Detector       │ │
│   │  - 100% Trained from Scratch│             │    (RoBERTa)         │ │
│   │  - 288,321 Parameters       │             │ 2. Emotion Profiler  │ │
│   │  - Zero External API Calls  │             │    (Groq LLM)        │ │
│   │  - ~1.4 ms CPU Latency      │             │ 3. Fact Checker      │ │
│   │  - Preloaded at Startup     │             │    (Groq + Google)   │ │
│   └─────────────────────────────┘             │ 4. Social Engineer   │ │
│                                               │    (Threat Heuristics│ │
│                                               └──────────────────────┘ │
└───────────────────────────────────┬────────────────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                    REACT CYBERPUNK ANALYTICS DASHBOARD                 │
│      3D Holographic Graph │ Manipulation Radar │ Threat Intelligence   │
└────────────────────────────────────────────────────────────────────────┘
```

### Model & Service Attribution
To ensure full transparency:
* **SMS Spam Classifier (`POST /api/detect-message`):** Built and trained **100% from scratch** in PyTorch. Does **not** use pretrained weights, external LLM APIs, or cloud services. Runs locally in memory in ~1.4 ms.
* **AI Generation Detector:** Uses HuggingFace `roberta-base-openai-detector`.
* **Emotional Manipulation Agent:** Uses Groq Cloud API (`openai/gpt-oss-120b`).
* **Misinformation Fact-Checking Agent:** Uses Groq Cloud API for claim extraction paired with the Google Fact Check Tools API for public database verification.

---

# 📱 PyTorch SMS Spam Classifier (Complete Guide)

The SMS Spam Classifier is a dedicated neural network trained from scratch for high-throughput, privacy-preserving threat filtering.

> [!IMPORTANT]
> **Task Scope & Clear Boundary:**  
> This model is specifically an **SMS Spam Classifier**. It specializes in detecting unsolicited commercial promos, lottery/prize scams, banking/advance-fee fraud, and urgent SMS bait.  
> It is **NOT** a general website fact-checker or political truth detector (those tasks are handled separately by the cognitive orchestrator).

---

## 1. Prerequisites & Dependencies

### Python Environment
* Python **3.8 or higher** (Windows, Linux, or macOS).

### Required Python Packages
Install all required machine learning and serving libraries:

```bash
pip install torch pandas numpy scikit-learn fastapi uvicorn requests httpx
```

*(Or from the backend directory: `pip install -r backend/requirements.txt`)*

---

## 2. Dataset Source & Exact File Path

* **Dataset:** UCI Machine Learning Repository — SMS Spam Collection (Almeida & Yamakami).
* **Official Download Page:** [UCI SMS Spam Collection Repository](https://archive.ics.uci.edu/dataset/228/sms+spam+collection)
* **Direct Zip Download:** `https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip`
* **Canonical Raw File Path in Repository:**
  ```text
  data/raw/sms_spam/SMSSpamCollection
  ```
  *(Size: 477,907 bytes | Total Records: 5,574 lines: 4,827 ham, 747 spam)*

* **Format:** Tab-separated values: `<label>\t<message>`
* **Label Mapping:**
  * `ham` $\rightarrow$ `0` (Safe / Legitimate personal message)
  * `spam` $\rightarrow$ `1` (Unsolicited commercial, prize scam, or phishing SMS)

---

## 3. How to Prepare the Data (Reproducible Preprocessing)

Run the automated preprocessing script to validate labels, inspect duplicates, generate stratified partitions, and build a zero-leakage vocabulary:

```bash
python scripts/preprocess_sms_spam.py
```

### What This Does:
1. Audits `data/raw/sms_spam/SMSSpamCollection` (5,574 valid rows, 0 conflicts).
2. Preserves the canonical 414 duplicate instances to represent natural real-world burst distributions.
3. Performs deterministic **stratified sampling (70% / 15% / 15%)** with fixed random seed `42`:
   * **Train split (70%):** 3,901 messages (3,378 ham, 523 spam)
   * **Validation split (15%):** 836 messages (724 ham, 112 spam)
   * **Held-out Test split (15%):** 837 messages (725 ham, 112 spam)
4. Constructs the vocabulary **strictly from the 70% training split** (frequency threshold `min_freq=2`), yielding exactly **3,400 tokens** (`<PAD>=0`, `<UNK>=1`). The validation and test sets remain completely unseen.
5. Saves processed splits to:
   * `data/processed/sms_spam/train.csv`
   * `data/processed/sms_spam/val.csv`
   * `data/processed/sms_spam/test.csv`
   * `data/processed/sms_spam/vocab.json`
   * `data/processed/sms_spam/metadata.json`
6. Writes comprehensive dataset statistics to [`reports/data_stats.md`](reports/data_stats.md).

### Run Preprocessing Unit Tests:
```bash
python tests/test_preprocessing.py
```
*(Runs 6 unit tests verifying split sizes, label mappings, and zero vocabulary leakage)*.

---

## 4. How to Train the Model from Scratch

Execute the training script to train the Bidirectional LSTM with randomly initialized weights:

```bash
python scripts/train_sms_lstm.py
```

### Optional Training Arguments:
```bash
python scripts/train_sms_lstm.py \
  --embed_dim 64 \
  --hidden_dim 64 \
  --dropout 0.3 \
  --lr 0.001 \
  --weight_decay 1e-5 \
  --batch_size 32 \
  --epochs 15 \
  --patience 4 \
  --seed 42
```

### Architecture Specifications:
* **Class:** `SpamLSTMClassifier` in [`backend/social_engineering_agent/spam_lstm_model.py`](backend/social_engineering_agent/spam_lstm_model.py)
* **Embedding:** Trainable `nn.Embedding(num_embeddings=3400, embedding_dim=64, padding_idx=0)` (217,600 parameters)
* **Encoder:** Bidirectional `nn.LSTM(input_size=64, hidden_size=64, num_layers=1, batch_first=True)` (66,560 parameters)
* **Pooling:** Global Max-Pooling across sequence length ($\rightarrow 128$-dim feature vector)
* **Classifier Head:** `Linear(128, 32)` $\rightarrow$ `ReLU` $\rightarrow$ `Dropout(0.3)` $\rightarrow$ `Linear(32, 1)` (4,161 parameters)
* **Total Parameters:** **288,321** (100% trainable, zero pretrained weights)
* **Loss Function:** `nn.BCEWithLogitsLoss(pos_weight=6.4589)` (balances the 6.46:1 class imbalance)
* **Learning Proof:** Pre-training smoke test verifies non-null gradients; post-training parameter update verification confirms weight delta norm $\Delta W = 0.714581 > 0$.

---

## 5. Artifact Locations

All training and evaluation outputs are deterministically saved in the repository:

| Artifact | File Path | Description |
| :--- | :--- | :--- |
| **Model Checkpoint** | `models_out/sms_spam/best_model.pt` | Best model state dict (Epoch 7, 1,158,242 bytes) |
| **Backend Synchronized Checkpoint** | `backend/social_engineering_agent/models/spam_lstm.pt` | Checkpoint used by the backend service |
| **Vocabulary** | `models_out/sms_spam/vocab.json` | 3,400 token-to-index mapping dictionary |
| **Model Configuration** | `models_out/sms_spam/config.json` | JSON record of architecture and hyperparameters |
| **Training History** | `models_out/sms_spam/training_history.csv` | Epoch-wise train/val loss, accuracy, precision, recall, and F1 |
| **Test Evaluation JSON** | `models_out/sms_spam/test_evaluation.json` | Machine-readable held-out test metrics and confusion matrix |
| **Model Provenance Dossier** | `reports/model_provenance.md` | Comprehensive technical dossier for judges & audits |
| **Training Report** | `reports/model_training_report.md` | Full training history and epoch curves |
| **Independent Evaluation Report** | `reports/model_evaluation.md` | Held-out test evaluation, false-positive & false-negative analysis |

---

## 6. Verified Test Metrics

The model was independently evaluated on the **837 held-out test messages** (`data/processed/sms_spam/test.csv`) using [`scripts/evaluate_sms_spam.py`](scripts/evaluate_sms_spam.py):

| Metric | Verified Score | Description |
| :--- | :---: | :--- |
| **Test Accuracy** | **98.92%** | Overall correct predictions (828 / 837) |
| **Spam Precision** | **97.25%** | Proportion of flagged messages that were true spam (106 / 109) |
| **Spam Recall** | **94.64%** | Proportion of actual spam caught (106 / 112) |
| **Spam F1-Score** | **95.93%** | Harmonic balance of precision and recall |
| **Ham Specificity** | **99.59%** | Legitimate messages correctly cleared (722 / 725) |
| **Test BCE Loss** | **0.2051** | Binary cross-entropy loss across held-out split |
| **CPU Latency** | **1.27 ms** | Average single-message execution time on CPU |

### Confusion Matrix (Test Split)
```text
                      Predicted Ham (0)    Predicted Spam (1)
  Actual Ham  (0):    722 (True Neg)       3   (False Pos)
  Actual Spam (1):    6   (False Neg)      106 (True Pos)
```
* **False Alarms:** Only 3 out of 725 safe messages were flagged (0.41% false alarm rate).
* **Missed Spam:** Only 6 out of 112 spam messages were missed (5.36% miss rate).

---

## 7. How to Evaluate the Model

Run the independent evaluation script:

```bash
python scripts/evaluate_sms_spam.py
```

This reloads `best_model.pt` from disk, tests it against `data/processed/sms_spam/test.csv`, prints the confusion matrix, and updates [`reports/model_evaluation.md`](reports/model_evaluation.md).

---

## 8. How to Test Messages via CLI

### Classify a Single Custom Message
```bash
python scripts/predict_sms_spam.py --message "URGENT! You have won a £1,000 cash prize! Call 09061701461 to claim now."
```

### Test a Built-in Demo Batch
```bash
python scripts/predict_sms_spam.py --sample_batch
```

### Verify Determinism Across Checkpoint Reloads
```bash
python scripts/predict_sms_spam.py --verify_determinism
```
*(Verifies that unloading and reloading the model from disk produces identical 0.000000 score difference on the same input).*

---

## 9. How to Start the Backend & Call the API

### Start Backend Server
```bash
cd backend
python main.py
```
*(FastAPI server starts on `http://0.0.0.0:8000`. The checkpoint and vocabulary are loaded into memory once at startup via the application lifecycle event).*

### Endpoint Specification: `POST /api/detect-message`

#### Request Format
* **Method:** `POST`
* **URL:** `http://localhost:8000/api/detect-message`
* **Headers:** `Content-Type: application/json`
* **Payload:** JSON with a `message` string (1 to 1,000 characters).

```json
{
  "message": "WINNER! You have been selected to win £1,000 cash. Call 09061701461 to claim."
}
```

#### Response Format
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

#### Example cURL
```bash
curl -X POST http://localhost:8000/api/detect-message \
  -H "Content-Type: application/json" \
  -d '{"message": "Hey, let us grab lunch at 12:30 today."}'
```

#### Example Python
```python
import requests

res = requests.post(
    "http://localhost:8000/api/detect-message",
    json={"message": "FreeMsg: Claim your £500 gift voucher now by texting GIFT to 88200."}
)
print(res.json())
```

### Run Backend Endpoint Tests
```bash
python tests/test_backend_spam_endpoint.py
```
*(Executes 8 automated tests checking valid ham/spam, empty messages, type validation, length limits, and checkpoint loading)*.

---

## 10. Known Limitations & Troubleshooting

### Known Limitations
1. **Adversarial Leetspeak:**  
   Spammers using extreme character substitutions (e.g., `w!n c@$h fr33`) map novel words to `<UNK>` (index 1). While punctuation cues ($!?,) and recurrent pooling capture structure, severe obfuscation can reduce detection confidence.
2. **Urgent Transactional Ham (False Positives):**  
   Short messages with urgent business phrasing (e.g., *"We sent your job description, please contact us immediately"*) share structural patterns with spam marketing, accounting for the 0.41% false alarm rate.
3. **SMS Domain Boundary:**  
   The model is optimized for short messages ($\le 65$ tokens). Long multi-page articles or academic essays should be analyzed using the main orchestrator (`POST /api/analyze`), which handles paragraph extraction.

### Troubleshooting Steps

| Issue | Cause | Solution |
| :--- | :--- | :--- |
| **HTTP 503: Model unavailable or checkpoint missing** | Backend cannot find `models_out/sms_spam/best_model.pt` | Run `python scripts/train_sms_lstm.py` to regenerate the checkpoint. |
| **HTTP 400: Message exceeds maximum length** | Message payload is $> 1,000$ characters | Truncate or sentence-split the text before sending to `/api/detect-message`. |
| **HTTP 422: Unprocessable Entity** | Request missing `"message"` field or sent invalid JSON | Ensure payload is formatted as `{"message": "your text here"}` with `Content-Type: application/json`. |
| **Port 8000 already in use** | An existing backend process is holding port 8000 | Terminate the old process or start with `uvicorn main:app --port 8001` (update client URL accordingly). |

---

# 🚀 Concise List: Run the Complete Pipeline from Start to Finish

Copy and paste these commands to execute the complete pipeline from scratch:

```bash
# 1. Run preprocessing unit tests
python tests/test_preprocessing.py

# 2. Preprocess raw UCI dataset and build zero-leakage vocabulary
python scripts/preprocess_sms_spam.py

# 3. Train the PyTorch BiLSTM model from scratch
python scripts/train_sms_lstm.py

# 4. Run independent held-out evaluation on test split
python scripts/evaluate_sms_spam.py

# 5. Verify determinism and test sample predictions via CLI
python scripts/predict_sms_spam.py --verify_determinism
python scripts/predict_sms_spam.py --message "URGENT! You have won £1,000 cash. Call 09061701461 to claim."

# 6. Run automated backend endpoint tests
python tests/test_backend_spam_endpoint.py

# 7. Start the FastAPI backend server
cd backend
python main.py
```

*(Once running, test live with:)*
```bash
curl -X POST http://localhost:8000/api/detect-message -H "Content-Type: application/json" -d "{\"message\": \"Congratulations! You won a free prize.\"}"
```

---

# 🎨 Frontend & Dummy Website Setup

### React Dashboard
```bash
cd frontend
npm install
npm run dev
```
*(Runs on `http://localhost:5173`)*

### Dummy Target Website (For Extension Testing)
```bash
cd dummy_website
npm install
npm run dev -- --port 3000
```
*(Runs on `http://localhost:3000`)*

---

# 🔐 Mission Statement

> “The next generation of cybersecurity is not about protecting devices.  
> It’s about protecting minds.”

THOUGHTFW exists to defend:
- Perception
- Reasoning
- Emotional autonomy
- Digital trust

in an era dominated by algorithmic manipulation and AI-generated deception.
