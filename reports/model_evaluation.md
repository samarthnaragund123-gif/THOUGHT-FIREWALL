# THOUGHTFW SMS Spam Classifier: Independent Evaluation Report

**Model Architecture:** Bidirectional PyTorch LSTM (`SpamLSTMClassifier`) with Randomly Initialized Trainable Embeddings  
**Evaluation Mode:** Held-Out Test Split (Strict zero-leakage evaluation, no training on test data)  
**Date:** 2026-10-28  
**Verification Status:** Verified from disk checkpoint (Epoch 7)  
**Evaluation Command:** `python scripts/evaluate_sms_spam.py`  

---

## 1. Checkpoint Verification & Architecture Integrity

* **Checkpoint Path:** `C:\Users\Asus\OneDrive\Desktop\AI-Though-Firewall\models_out\sms_spam\best_model.pt`
* **Model Parameters Source:** Trained from scratch (No GloVe, no Word2Vec, no BERT, no pretrained tokenizers, no external LLM APIs).
* **Embedding Layer:** Trainable `nn.Embedding(num_embeddings=3400, embedding_dim=64, padding_idx=0)`
* **Encoder:** Bidirectional LSTM (`hidden_dim=64`, 1 layer, Dropout: 0.3)
* **Classification Head:** Linear projection (`128` -> `32` -> `1`) with global max-pooling
* **Vocabulary Source:** Fitted strictly on the 70% Training Split (`data/processed/sms_spam/vocab.json`, 3400 tokens)
* **Best Training Epoch:** Epoch 7 (Selected via validation F1-score)

---

## 2. Held-Out Test Set Overview

The test split was partitioned via stratified sampling (15% of the total dataset) and kept entirely isolated during vocabulary building and training:

* **Test Split Path:** `C:\Users\Asus\OneDrive\Desktop\AI-Though-Firewall\data\processed\sms_spam\test.csv`
* **Total Test Samples:** 837 messages
* **Ham (Safe / Class 0):** 725 messages (86.62%)
* **Spam (Malicious / Class 1):** 112 messages (13.38%)
* **Class Ratio:** 6.47:1 (Reflects natural class imbalance)

---

## 3. Evaluation Metrics

Evaluated across all 837 held-out test messages:

| Metric | Score | Explanation |
| :--- | :--- | :--- |
| **Accuracy** | **98.92%** | Overall proportion of correct classifications (828 / 837) |
| **Spam Precision** | **97.25%** | Out of all flagged spam, 97.25% were genuine spam (106 / 109) |
| **Spam Recall** | **94.64%** | Detected 94.64% of all actual spam threats (106 / 112) |
| **Spam F1-Score** | **95.93%** | Harmonic balance between Precision and Recall |
| **Balanced Accuracy** | **97.11%** | Unweighted mean of Recall (94.64%) and Specificity (99.59%) |
| **Ham Specificity** | **99.59%** | Correctly cleared 99.59% of safe legitimate messages (722 / 725) |
| **Binary Cross-Entropy Loss** | **0.2051** | Average cross-entropy loss across the held-out test split |
| **Inference Latency** | **1.27 ms** | Average execution time per SMS on CPU |

> Visual plots saved to: `reports/figures/training_curves.png` and `reports/figures/confusion_matrix.png`.

---

## 4. Confusion Matrix

```text
                      Predicted Ham (0)    Predicted Spam (1)
  Actual Ham  (0):    722                   3
  Actual Spam (1):    6                     106
```

* **True Negatives (TN):** 722 legitimate messages correctly verified as safe.
* **False Positives (FP):** 3 legitimate messages incorrectly flagged as spam (False alarm rate: 0.41%).
* **False Negatives (FN):** 6 spam messages that bypassed detection (Miss rate: 5.36%).
* **True Positives (TP):** 106 malicious spam messages successfully neutralized.

---

## 5. Error Analysis & Misclassified Samples

### A. False Positives (Safe Messages Flagged as Spam: 3 instances)
- **Sample #350 (Spam Confidence: 63.09%)**:  
  *Text:* "HEY GIRL. HOW R U? HOPE U R WELL ME AN DEL R BAK! AGAIN LONG TIME NO C! GIVE ME A CALL SUM TIME FROM LUCYxx"  
  *Diagnosis:* Contains urgent call-to-action or marketing-like phrasing (e.g. monetary terms, symbols, or phone/link format) that overlaps with spam patterns.
- **Sample #805 (Spam Confidence: 66.4%)**:  
  *Text:* ""Hi missed your Call and my mumHas beendropping red wine all over theplace! what is your adress?""  
  *Diagnosis:* Contains urgent call-to-action or marketing-like phrasing (e.g. monetary terms, symbols, or phone/link format) that overlaps with spam patterns.
- **Sample #831 (Spam Confidence: 78.4%)**:  
  *Text:* "We have sent JD for Customer Service cum Accounts Executive to ur mail id, For details contact us"  
  *Diagnosis:* Contains urgent call-to-action or marketing-like phrasing (e.g. monetary terms, symbols, or phone/link format) that overlaps with spam patterns.

### B. False Negatives (Spam Messages Missed: 6 instances)
- **Sample #63 (Spam Probability: 11.26%, Ham Confidence: 88.74%)**:  
  *Text:* "Xmas & New Years Eve tickets are now on sale from the club, during the day from 10am till 8pm, and on Thurs, Fri & Sat night this week. They're selling fast!"  
  *Diagnosis:* Lacks overt spam keywords or uses conversational cloaking with out-of-vocabulary slang.
- **Sample #80 (Spam Probability: 0.72%, Ham Confidence: 99.28%)**:  
  *Text:* "Sorry I missed your call let's talk when you have the time. I'm on 07090201529"  
  *Diagnosis:* Lacks overt spam keywords or uses conversational cloaking with out-of-vocabulary slang.
- **Sample #91 (Spam Probability: 0.52%, Ham Confidence: 99.48%)**:  
  *Text:* "Not heard from U4 a while. Call me now am here all night with just my knickers on. Make me beg for it like U did last time 01223585236 XX Luv Nikiyu4.net"  
  *Diagnosis:* Lacks overt spam keywords or uses conversational cloaking with out-of-vocabulary slang.
- **Sample #124 (Spam Probability: 1.42%, Ham Confidence: 98.58%)**:  
  *Text:* "Hi ya babe x u 4goten bout me?' scammers getting smart..Though this is a regular vodafone no, if you respond you get further prem rate msg/subscription. Other nos used also. Beware!"  
  *Diagnosis:* Lacks overt spam keywords or uses conversational cloaking with out-of-vocabulary slang.
- **Sample #272 (Spam Probability: 32.81%, Ham Confidence: 67.19%)**:  
  *Text:* "RCT' THNQ Adrian for U text. Rgds Vatian"  
  *Diagnosis:* Lacks overt spam keywords or uses conversational cloaking with out-of-vocabulary slang.
- **Sample #529 (Spam Probability: 0.77%, Ham Confidence: 99.23%)**:  
  *Text:* "Can U get 2 phone NOW? I wanna chat 2 set up meet Call me NOW on 09096102316 U can cum here 2moro Luv JANE xx Calls£1/minmoremobsEMSPOBox45PO139WA"  
  *Diagnosis:* Lacks overt spam keywords or uses conversational cloaking with out-of-vocabulary slang.

---

## 6. Sample Correct Predictions

### True Positives (Accurately Flagged Spam):
- **Sample #1 (Spam Confidence: 99.96%)**:  
  "URGENT! You have won a 1 week FREE membership in our £100,000 Prize Jackpot! Txt the word:..."
- **Sample #11 (Spam Confidence: 99.97%)**:  
  "Sex up ur mobile with a FREE sexy pic of Jordan! Just text BABE to 88600. Then every wk ge..."
- **Sample #14 (Spam Confidence: 99.94%)**:  
  "URGENT! Your mobile No *********** WON a £2,000 Bonus Caller Prize on 02/06/03! This is th..."

### True Negatives (Accurately Cleared Safe Messages):
- **Sample #0 (Ham Confidence: 97.03%)**:  
  "Goodmorning sleeping ga...."
- **Sample #2 (Ham Confidence: 98.82%)**:  
  "Fine am simply sitting...."
- **Sample #3 (Ham Confidence: 99.19%)**:  
  "Aight well keep me informed..."

---

## 7. Model Strengths & Practical Limitations

### Strengths:
1. **High Precision (97.25%):** Only 3 false alarms out of 725 benign messages, preventing user frustration from blocked normal messages.
2. **Ultra-Low Latency (1.27 ms):** Operates under 5 milliseconds per message on ordinary laptop CPUs, making it suitable for real-time firewall intercept overlays.
3. **Zero External Dependencies:** Runs purely within PyTorch without tokenizers libraries, external Hugging Face weight downloads, or third-party cloud API rate limits.

### Limitations:
1. **Out-of-Vocabulary (OOV) Camouflage:** Spam containing heavily corrupted leetspeak, intentional spelling errors, or uncommon zero-width spaces maps to `<UNK>` (index 1), occasionally reducing detection confidence.
2. **Context Shortage in One-liners:** Extremely brief messages (1-3 words) with ambiguous monetary references can trigger false positives if phrasing matches marketing syntax.
3. **Domain Specificity:** The model is trained on SMS short-messages; longer emails or complex multi-paragraph phishing documents require sentence chunking prior to scoring (as handled by `extract_suspicious_sentences` in the Social Engineering agent).
