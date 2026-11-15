# UCI SMS Spam Collection: Dataset Statistics & Preprocessing Report

**Project:** THOUGHTFW (AI Thought Firewall / Nexus)  
**Task:** Reproducible Dataset Preprocessing & Stratified Partitioning  
**Timestamp:** 2026-10-28  
**Random Seed:** 42  
**Source Dataset:** `C:\Users\Asus\OneDrive\Desktop\AI-Though-Firewall\data\raw\sms_spam\SMSSpamCollection` (Size: 477,907 bytes)

---

## 1. Raw Dataset Audit & Label Validation

| Metric | Count | Percentage |
| :--- | :--- | :--- |
| **Total Lines in File** | 5,574 | 100.0% |
| **Valid Formatted Rows** | 5,574 | 100.0% |
| **Malformed / Missing Delimiter Rows** | 0 | 0.0% |
| **Label Conflict Rows (Ham & Spam)** | 0 | 0.0% |
| **Unique Message Texts** | 5,160 | 92.57% |
| **Duplicate Message Instances** | 414 | 7.43% |

### Label Encoding Mapping:
* `ham`  -> `0` (Safe / Non-Spam message)
* `spam` -> `1` (Malicious / Scam / Unsolicited message)

### Class Distribution (Full Dataset):
* **Ham (Safe):** 4,827 rows (86.6%)
* **Spam (Malicious):** 747 rows (13.4%)
* **Imbalance Ratio:** 6.46:1 (Ham to Spam)

---

## 2. Duplicate Analysis & Cleaning Decisions

### Duplicate Inspection
* The raw dataset contains **414 duplicate instances** spread across **289 distinct message texts**.
* **Zero Cross-Label Conflicts:** None of the duplicate messages contain conflicting labels (e.g. labeled as both ham and spam).
* Examples of frequent duplicates:
  * Common conversational confirmations: *"Sorry, I'll call later"*, *"Ok..."*, *"Where are you?"*
  * Commercial broadcast spam campaigns: Repeated identical lottery or ringtone promotions.

### Cleaning Decision Rationale
1. **Preserving Natural Frequency:**  
   The canonical UCI benchmark retains all 5,574 records. Repeated spam messages model real-world high-volume spam campaigns, while common short ham messages reflect natural conversational frequency. Therefore, all 5,574 valid rows are preserved in the canonical splits.
2. **Deterministic Stratification:**  
   Stratified sampling guarantees that both classes (ham and spam) maintain their exact 86.6% / 13.4% ratio across all three splits.
3. **Immutability of Source Data:**  
   The raw dataset file at `C:\Users\Asus\OneDrive\Desktop\AI-Though-Firewall\data\raw\sms_spam\SMSSpamCollection` remains untouched and intact.
4. **Data Leakage Safeguards:**  
   Vocabulary indices and token frequency thresholds (`min_freq=2`) are fitted **strictly on the Training split (70%)**. The Validation (15%) and Test (15%) splits are treated as unseen held-out sets.

---

## 3. Stratified Partitioning (70% / 15% / 15%)

| Partition | Total Rows | Ham (0) | Spam (1) | Ham % | Spam % |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Training Split (70%)** | **3,901** | 3,378 | 523 | 86.59% | 13.41% |
| **Validation Split (15%)** | **836** | 724 | 112 | 86.6% | 13.4% |
| **Test Split (15%)** | **837** | 725 | 112 | 86.62% | 13.38% |
| **Total** | **5,574** | **4,827** | **747** | **86.6%** | **13.4%** |

---

## 4. Vocabulary Construction (Training Split Only)

To prevent data leakage, the custom rule-based tokenizer and vocabulary are constructed strictly from the **3,901 training messages**.

* **Special Tokens:**
  * `<PAD>`: Index `0`
  * `<UNK>`: Index `1`
* **Minimum Frequency Cutoff (`min_freq`):** 2 occurrences
* **Total Tokens Processed in Train Split:** 66,615
* **Unique Raw Tokens in Train Split:** 7,224
* **Retained Vocabulary Size:** **3,400 tokens**
* **Max Sequence Length Configured:** 65 tokens
* **Pretrained Weights/Embeddings Used:** **None (100% custom from scratch)**

---

## 5. Processed Artifact Locations

* **Training Set:** `data/processed/sms_spam/train.csv`
* **Validation Set:** `data/processed/sms_spam/val.csv`
* **Test Set:** `data/processed/sms_spam/test.csv`
* **Vocabulary JSON:** `data/processed/sms_spam/vocab.json`
* **Metadata JSON:** `data/processed/sms_spam/metadata.json`
