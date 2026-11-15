"""
Preprocessing script for AI-Generated Text Detector Dataset.
Reads raw AI/Human data from data/raw/ai_detection/, cleans, balances,
splits into 70/15/15 train/val/test, and builds custom vocabulary.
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
sys.path.insert(0, os.path.join(repo_root, "backend", "AI_detection_agent"))
from ai_lstm_model import CustomAITextTokenizer

SEED = 42
random.seed(SEED)

RAW_DIR   = os.path.join(repo_root, "data", "raw", "ai_detection")
OUT_DIR   = os.path.join(repo_root, "data", "processed", "ai_detection")
MAX_VOCAB = 10000
MAX_LEN   = 256
MAX_CHARS = 1200

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)

def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:MAX_CHARS]

def main():
    print("=" * 60)
    print("AI-GENERATED TEXT DETECTOR DATA PREPROCESSING")
    print("=" * 60)

    raw_files = [f for f in os.listdir(RAW_DIR) if f.endswith(('.csv', '.txt', '.jsonl'))]
    if not raw_files:
        print(f"\n[INFO] No raw files found in: {RAW_DIR}")
        print("Please place your downloaded dataset (e.g. daigt_v2.csv) into:")
        print(f"  {RAW_DIR}")
        print("Supported format: CSV with 'text' and 'label' (0=Human, 1=AI).")
        return

    frames = []
    for fname in raw_files:
        fpath = os.path.join(RAW_DIR, fname)
        try:
            df = pd.read_csv(fpath, on_bad_lines="skip", low_memory=False)
            text_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["text", "essay", "content", "response", "document"])), df.columns[0])
            label_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["label", "generated", "is_ai", "ai", "target"])), df.columns[-1])
            
            sub = df[[text_col, label_col]].copy()
            sub.columns = ["text", "raw_label"]
            frames.append(sub)
            print(f"  Loaded {fname} ({len(sub):,} rows) -> text='{text_col}', label='{label_col}'")
        except Exception as e:
            print(f"  [SKIP] Error loading {fname}: {e}")

    if not frames:
        print("No valid datasets loaded.")
        return

    df_all = pd.concat(frames, ignore_index=True)
    df_all["text"] = df_all["text"].apply(clean_text)
    df_all["label"] = pd.to_numeric(df_all["raw_label"], errors="coerce")
    df_all = df_all.dropna(subset=["text", "label"])
    df_all["label"] = df_all["label"].astype(int)
    df_all = df_all[df_all["label"].isin([0, 1])]
    df_all = df_all[df_all["text"].str.len() >= 20]
    df_all = df_all.drop_duplicates(subset=["text"])

    n_human = (df_all["label"] == 0).sum()
    n_ai = (df_all["label"] == 1).sum()
    print(f"\nCleaned samples: {len(df_all):,} (Human: {n_human:,}, AI: {n_ai:,})")

    # Balance classes if one is dominant
    max_count = min(n_human, n_ai) * 2
    if n_human > max_count:
        df_human = df_all[df_all["label"] == 0].sample(n=max_count, random_state=SEED)
        df_ai = df_all[df_all["label"] == 1]
        df_all = pd.concat([df_human, df_ai]).sample(frac=1, random_state=SEED)
    elif n_ai > max_count:
        df_ai = df_all[df_all["label"] == 1].sample(n=max_count, random_state=SEED)
        df_human = df_all[df_all["label"] == 0]
        df_all = pd.concat([df_human, df_ai]).sample(frac=1, random_state=SEED)

    # Stratified 70/15/15 Split
    df_train, df_temp = train_test_split(df_all, test_size=0.30, random_state=SEED, stratify=df_all["label"])
    df_val, df_test = train_test_split(df_temp, test_size=0.50, random_state=SEED, stratify=df_temp["label"])

    print(f"Splits: Train={len(df_train):,} | Val={len(df_val):,} | Test={len(df_test):,}")

    print(f"\nBuilding custom AI-detection vocabulary (max_vocab={MAX_VOCAB})...")
    tokenizer = CustomAITextTokenizer(max_len=MAX_LEN)
    tokenizer.build_vocab(df_train["text"].tolist(), max_vocab=MAX_VOCAB, min_freq=2)
    print(f"Vocabulary created: {len(tokenizer.token2idx):,} tokens")

    df_train[["text", "label"]].to_csv(os.path.join(OUT_DIR, "train.csv"), index=False)
    df_val[["text", "label"]].to_csv(os.path.join(OUT_DIR, "val.csv"), index=False)
    df_test[["text", "label"]].to_csv(os.path.join(OUT_DIR, "test.csv"), index=False)
    tokenizer.save(os.path.join(OUT_DIR, "vocab.json"))

    print(f"\nSaved processed files to: {OUT_DIR}")
    print("Ready to train with: python scripts/train_ai_detection_lstm.py")

if __name__ == "__main__":
    main()
