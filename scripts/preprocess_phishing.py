"""
Preprocessing script for Phishing Email Detector.
Merges all 7 CSV sources, cleans text, splits 70/15/15, builds vocabulary.
"""
from __future__ import annotations
import os
import sys
import re
import json
import random
import pandas as pd
from sklearn.model_selection import train_test_split

repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(repo_root, "backend", "social_engineering_agent"))
from phishing_lstm_model import CustomPhishingTokenizer

SEED = 42
random.seed(SEED)

RAW_DIR    = os.path.join(repo_root, "data", "raw", "phishing")
OUT_DIR    = os.path.join(repo_root, "data", "processed", "phishing")
MAX_VOCAB  = 10000
MAX_LEN    = 256
MAX_CHARS  = 1500

os.makedirs(OUT_DIR, exist_ok=True)

# ── 1. Load & merge all sources ──────────────────────────────────────────────
sources = [
    ("phishing_email.csv",  "text_combined", "label"),
    ("CEAS_08.csv",         "body",          "label"),
    ("Enron.csv",           "body",          "label"),
    ("Ling.csv",            "body",          "label"),
    ("Nazario.csv",         "body",          "label"),
    ("Nigerian_Fraud.csv",  "body",          "label"),
    ("SpamAssasin.csv",     "body",          "label"),
]

frames = []
for fname, tcol, lcol in sources:
    path = os.path.join(RAW_DIR, fname)
    df = pd.read_csv(path, encoding="utf-8", on_bad_lines="skip", low_memory=False)
    missing = [c for c in [tcol, lcol] if c not in df.columns]
    if missing:
        print(f"  [SKIP] {fname} - missing columns {missing}")
        continue
    sub = df[[tcol, lcol]].copy()
    sub.columns = ["text", "label"]
    frames.append(sub)
    print(f"  Loaded {fname}: {len(sub):,} rows")

df_all = pd.concat(frames, ignore_index=True)
print(f"\nTotal after merge: {len(df_all):,} rows")

# ── 2. Clean & validate ───────────────────────────────────────────────────────
def clean_text(text):
    if not isinstance(text, str):
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:MAX_CHARS]

df_all["text"] = df_all["text"].apply(clean_text)
df_all["label"] = pd.to_numeric(df_all["label"], errors="coerce")
df_all = df_all.dropna(subset=["text", "label"])
df_all = df_all[df_all["text"].str.len() >= 10]
df_all["label"] = df_all["label"].astype(int)
df_all = df_all[df_all["label"].isin([0, 1])]
df_all = df_all.drop_duplicates(subset=["text"])
print(f"After cleaning & dedup: {len(df_all):,} rows")

n_legit = (df_all["label"] == 0).sum()
n_phish = (df_all["label"] == 1).sum()
print(f"  Legit (0): {n_legit:,}   Phishing (1): {n_phish:,}")

# Cap phishing at 2x legit
MAX_PHISH = min(n_phish, n_legit * 2)
df_legit  = df_all[df_all["label"] == 0]
df_phish  = df_all[df_all["label"] == 1].sample(n=MAX_PHISH, random_state=SEED)
df_bal    = pd.concat([df_legit, df_phish], ignore_index=True).sample(frac=1, random_state=SEED)
print(f"After balancing: {len(df_bal):,} rows  (legit={len(df_legit):,}, phishing={len(df_phish):,})")

# ── 3. Stratified 70/15/15 split ─────────────────────────────────────────────
df_train, df_temp = train_test_split(df_bal,  test_size=0.30, random_state=SEED, stratify=df_bal["label"])
df_val,   df_test = train_test_split(df_temp, test_size=0.50, random_state=SEED, stratify=df_temp["label"])
print(f"\nSplit: Train={len(df_train):,}  Val={len(df_val):,}  Test={len(df_test):,}")

# ── 4. Build vocabulary ONLY on training texts ────────────────────────────────
print(f"Building vocabulary (max_vocab={MAX_VOCAB})...")
tokenizer = CustomPhishingTokenizer(max_len=MAX_LEN)
tokenizer.build_vocab(df_train["text"].tolist(), max_vocab=MAX_VOCAB, min_freq=2)
print(f"Vocabulary size: {len(tokenizer.token2idx):,} tokens")

# ── 5. Save ───────────────────────────────────────────────────────────────────
df_train[["text", "label"]].to_csv(os.path.join(OUT_DIR, "train.csv"), index=False)
df_val  [["text", "label"]].to_csv(os.path.join(OUT_DIR, "val.csv"),   index=False)
df_test [["text", "label"]].to_csv(os.path.join(OUT_DIR, "test.csv"),  index=False)
tokenizer.save(os.path.join(OUT_DIR, "vocab.json"))

print(f"\nSaved to: {OUT_DIR}")
print("  train.csv / val.csv / test.csv / vocab.json")
print("\nPreprocessing complete - ready to train.")
