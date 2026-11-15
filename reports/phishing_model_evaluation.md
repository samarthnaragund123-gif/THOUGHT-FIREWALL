# THOUGHTFW Phishing Email Classifier: Independent Evaluation Report

**Model Architecture:** Bidirectional PyTorch LSTM (`PhishingLSTMClassifier`) with Randomly Initialized Trainable Embeddings  
**Evaluation Mode:** Held-Out Test Split (Strict zero-leakage evaluation, no training on test data)  
**Verification Status:** Verified from disk checkpoint (Epoch 6)  
**Evaluation Command:** `python scripts/evaluate_phishing.py`  

---

## 1. Checkpoint Verification & Architecture Integrity

* **Checkpoint Path:** `C:\Users\Asus\OneDrive\Desktop\AI-Though-Firewall\models_out\phishing\best_model.pt`
* **Model Parameters Source:** Trained from scratch (No GloVe, no Word2Vec, no BERT, no pretrained tokenizers, no external LLM APIs).
* **Embedding Layer:** Trainable `nn.Embedding(num_embeddings=10000, embedding_dim=128, padding_idx=0)`
* **Encoder:** 2-layer Bidirectional LSTM (`hidden_dim=128`, `num_layers=2`, Dropout: 0.3)
* **Classification Head:** `Linear(256 → 64)` → `ReLU` → `Dropout(0.3)` → `Linear(64 → 1)` with global max-pooling
* **Vocabulary Source:** Fitted strictly on the 70% Training Split (`data/processed/phishing/vocab.json`, 10,000 tokens)
* **Best Training Epoch:** Epoch 6 (Selected via validation F1-score)

---

## 2. Held-Out Test Set Overview

* **Test Split Path:** `C:\Users\Asus\OneDrive\Desktop\AI-Though-Firewall\data\processed\phishing\test.csv`
* **Total Test Samples:** 23,176 emails
* **Ham (Safe / Class 0):** 11,404 emails (49.21%)
* **Phishing (Malicious / Class 1):** 11,772 emails (50.79%)
* **Class Ratio:** 0.97:1

---

## 3. Evaluation Metrics

| Metric | Score | Explanation |
| :--- | :--- | :--- |
| **Accuracy** | **98.72%** | Overall proportion of correct classifications |
| **Phishing Precision** | **98.68%** | Out of all flagged phishing emails, 98.68% were genuine threats |
| **Phishing Recall** | **98.79%** | Detected 98.79% of all actual phishing emails |
| **Phishing F1-Score** | **98.74%** | Harmonic balance between Precision and Recall |
| **Ham Specificity** | **98.64%** | Correctly cleared 98.64% of safe legitimate emails |
| **Binary Cross-Entropy Loss** | **0.0414** | Average cross-entropy loss across the test split |
| **Inference Latency** | **14.87 ms** | Average execution time per email on CPU |

---

## 4. Confusion Matrix

```text
                            Predicted Ham (0)    Predicted Phishing (1)
  Actual Ham      (0):      11249                  155
  Actual Phishing (1):      142                    11630
```

* **True Negatives (TN):** 11,249 legitimate emails correctly verified as safe.
* **False Positives (FP):** 155 legitimate emails incorrectly flagged as phishing (False alarm rate: 1.36%).
* **False Negatives (FN):** 142 phishing emails that bypassed detection (Miss rate: 1.21%).
* **True Positives (TP):** 11,630 malicious phishing emails successfully detected.

---

## 5. Error Analysis & Misclassified Samples

### A. False Positives — Safe Emails Flagged as Phishing (155 total, showing first 3)
- **Sample #64 (Confidence: 78.95%)**:  
  *Text:* "mail maildogmaslashnullorg problem spamtrap homeyyyylibspamtrapsh homeyyyyftpspamassassinspamassassin file directory mon 22 jul 2002 161726 0100 nan"  
  *Diagnosis:* Legitimate email containing urgency language, financial terms, or link-heavy phrasing that overlaps with phishing patterns.
- **Sample #263 (Confidence: 96.24%)**:  
  *Text:* "obrona mba pani agato dwa punkty 1 pytania 2 dodatkowe komplikacje pytania controlling wprzedsiebiorstwie 1 prosze przedyskutowac podzial funkcji rachunkowoscia czym rozni sie controlling odwewnetrzne"  
  *Diagnosis:* Legitimate email containing urgency language, financial terms, or link-heavy phrasing that overlaps with phishing patterns.
- **Sample #289 (Confidence: 95.88%)**:  
  *Text:* "maura edelweiss monville vhosbmsbcglobalnet experience using mathtype integrated crossover 620 running suse 103 took almost day put pieces together get integrated tool produce nice looking slides docu"  
  *Diagnosis:* Legitimate email containing urgency language, financial terms, or link-heavy phrasing that overlaps with phishing patterns.

### B. False Negatives — Phishing Emails Missed (142 total, showing first 3)
- **Sample #350 (Phishing Prob: 33.71%, Ham Confidence: 66.29%)**:  
  *Text:* "sondageexpress sondageexpress3ifrancecom _nextpart_84815c5abaf209ef376268c8 contenttype textplain charsetusascii _nextpart_84815c5abaf209ef376268c8 contenttype texthtml charsetusascii contenttransfere"  
  *Diagnosis:* Phishing email using subtle language, low keyword overlap with training vocabulary, or social engineering without obvious trigger words.
- **Sample #402 (Phishing Prob: 40.57%, Ham Confidence: 59.43%)**:  
  *Text:* "high growth investing company ceo interviewsemerging technologies new trends to watchindustry statistics view pdf are americans and the rest of the world becoming addicted to online gaming ? analysts "  
  *Diagnosis:* Phishing email using subtle language, low keyword overlap with training vocabulary, or social engineering without obvious trigger words.
- **Sample #1111 (Phishing Prob: 0.51%, Ham Confidence: 99.49%)**:  
  *Text:* "email thank email email address used sending e newsletter monitored regular basis require information regarding aldwark activity centre offer please visit http www aldwark org alternatively contact us"  
  *Diagnosis:* Phishing email using subtle language, low keyword overlap with training vocabulary, or social engineering without obvious trigger words.

---

## 6. Sample Correct Predictions

### True Positives (Accurately Flagged Phishing):
- **Sample #0 (Phishing Confidence: 100.0%)**:  
  "huge avings best selling xp pro titles opt email special offer unsubscribe search software top 10 new titles sale 1 offi"
- **Sample #2 (Phishing Confidence: 99.99%)**:  
  "hi my name is bailey and i ' m 19 years old . i have voluptuous body , dark brown hair and hazel eyes and a nice dd brea"
- **Sample #6 (Phishing Confidence: 100.0%)**:  
  "inst zbd ant online payday loans fa gya st c wy as ml h payday loans ... our secure online process lets you apply from e"

### True Negatives (Accurately Cleared Safe Emails):
- **Sample #1 (Ham Confidence: 100.00%)**:  
  "txu noms 3 14 01 see attached file hplno 314 xls hplno 314 xls"
- **Sample #3 (Ham Confidence: 78.92%)**:  
  "you're in luck because my mom sends these all the time and i never have anything else to do with them ... an old man liv"
- **Sample #4 (Ham Confidence: 100.00%)**:  
  "paul moore vlasdutgmailcom 24032008 terry reedy wrote install python separately install zope may may make sense zope lis"

---

## 7. Model Strengths & Practical Limitations

### Strengths:
1. **High Phishing Recall (98.79%):** Catches the vast majority of phishing emails, minimizing dangerous misses.
2. **Fast Inference (14.87 ms/email):** Operates at low latency on CPU, suitable for real-time firewall integration.
3. **Zero External Dependencies:** Runs purely within PyTorch without pretrained tokenizers, HuggingFace weight downloads, or cloud API calls.
4. **Multi-dataset Generalization:** Trained across 7 diverse phishing datasets covering Nigerian fraud, Enron, CEAS, and Nazario corpora.

### Limitations:
1. **Out-of-Vocabulary (OOV) Evasion:** Sophisticated phishing emails with uncommon terminology or deliberate obfuscation map to `<UNK>`, potentially reducing detection confidence.
2. **Context Length Ceiling:** Emails are truncated at 300 characters / 256 tokens — very long emails may lose critical phishing indicators in the tail.
3. **Domain Specificity:** Model trained on English-language phishing; multilingual or heavily encoded (base64) email bodies require pre-decoding.
