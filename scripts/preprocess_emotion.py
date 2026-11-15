"""
Preprocessing script for Emotion & Psychological Manipulation Dataset.
Reads raw emotion data from data/raw/emotion/, cleans, maps labels,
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
sys.path.insert(0, os.path.join(repo_root, "backend", "emotion_agent"))
from emotion_lstm_model import CustomEmotionTokenizer, EMOTION_LABELS, LABEL2IDX

SEED = 42
random.seed(SEED)

RAW_DIR   = os.path.join(repo_root, "data", "raw", "emotion")
OUT_DIR   = os.path.join(repo_root, "data", "processed", "emotion")
MAX_VOCAB = 8000
MAX_LEN   = 128

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(RAW_DIR, exist_ok=True)

# Standardize common emotion aliases to the canonical 6 categories
LABEL_MAP = {
    "fear": "fear", "scared": "fear", "anxiety": "fear", "nervous": "fear", "panic": "fear",
    "anger": "anger", "angry": "anger", "annoyed": "anger", "furious": "anger", "rage": "anger",
    "sadness": "sadness", "sad": "sadness", "depressed": "sadness", "grief": "sadness",
    "disgust": "disgust", "disgusted": "disgust", "hate": "disgust", "revulsion": "disgust",
    "joy": "joy", "happy": "joy", "happiness": "joy", "love": "joy", "optimism": "joy",
    "neutral": "neutral", "surprise": "neutral", "curiosity": "neutral", "confusion": "neutral"
}

def clean_text(text: str) -> str:
    if not isinstance(text, str):
        return ""
    text = re.sub(r"http\S+|www\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:600]

def main():
    print("=" * 60)
    print("EMOTION & MANIPULATION DATA PREPROCESSING")
    print("=" * 60)

    # Locate CSV files in RAW_DIR
    raw_files = [f for f in os.listdir(RAW_DIR) if f.endswith(('.csv', '.txt'))]
    if not raw_files:
        print(f"\n[INFO] No raw files found in: {RAW_DIR}")
        print("Please place your downloaded dataset (e.g. emotions.csv) into:")
        print(f"  {RAW_DIR}")
        print("Supported formats: CSV with 'text' and 'emotion'/'label' columns.")
        return

    frames = []
    for fname in raw_files:
        fpath = os.path.join(RAW_DIR, fname)
        try:
            # Handle comma or tab separated
            df = pd.read_csv(fpath, on_bad_lines="skip", sep=None, engine="python")
            
            # Detect text column
            text_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["text", "sentence", "comment", "tweet"])), df.columns[0])
            # Detect label column
            label_col = next((c for c in df.columns if any(k in str(c).lower() for k in ["label", "emotion", "sentiment", "feeling"])), df.columns[-1])
            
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
    print(f"\nTotal raw samples: {len(df_all):,}")

    # Map labels to canonical names
    def map_label(lbl):
        s = str(lbl).lower().strip()
        # Handle numeric index mappings if applicable
        if s.isdigit():
            idx_map = {0: "sadness", 1: "joy", 2: "joy", 3: "anger", 4: "fear", 5: "neutral"}
            return idx_map.get(int(s), "neutral")
        return LABEL_MAP.get(s, None)

    df_all["clean_label"] = df_all["raw_label"].apply(map_label)
    df_all = df_all.dropna(subset=["clean_label"])
    df_all["label_id"] = df_all["clean_label"].map(LABEL2IDX)
    df_all["text"] = df_all["text"].apply(clean_text)
    df_all = df_all[df_all["text"].str.len() >= 6]
    df_all = df_all.drop_duplicates(subset=["text"])

    print(f"After cleaning and mapping: {len(df_all):,} samples")
    print("\nClass distribution:")
    for lbl, count in df_all["clean_label"].value_counts().items():
        print(f"  - {lbl:<10}: {count:,} ({count/len(df_all)*100:.1f}%)")

    # Stratified 70/15/15 Split
    df_train, df_temp = train_test_split(df_all, test_size=0.30, random_state=SEED, stratify=df_all["label_id"])
    df_val, df_test = train_test_split(df_temp, test_size=0.50, random_state=SEED, stratify=df_temp["label_id"])

    print(f"\nDataset Splits: Train={len(df_train):,} | Val={len(df_val):,} | Test={len(df_test):,}")

    # Build Vocabulary
    print(f"\nBuilding custom emotion vocabulary (max_vocab={MAX_VOCAB})...")
    tokenizer = CustomEmotionTokenizer(max_len=MAX_LEN)
    tokenizer.build_vocab(df_train["text"].tolist(), max_vocab=MAX_VOCAB, min_freq=2)
    print(f"Vocabulary created: {len(tokenizer.token2idx):,} tokens")

    # Save outputs
    cols = ["text", "clean_label", "label_id"]
    df_train[cols].to_csv(os.path.join(OUT_DIR, "train.csv"), index=False)
    df_val[cols].to_csv(os.path.join(OUT_DIR, "val.csv"), index=False)
    df_test[cols].to_csv(os.path.join(OUT_DIR, "test.csv"), index=False)
    tokenizer.save(os.path.join(OUT_DIR, "vocab.json"))

    # Save label map reference
    with open(os.path.join(OUT_DIR, "label_map.json"), "w") as f:
        json.dump({"labels": EMOTION_LABELS, "label2idx": LABEL2IDX}, f, indent=2)

    print(f"\nSaved processed files to: {OUT_DIR}")
    print("Ready to train with: python scripts/train_emotion_lstm.py")

if __name__ == "__main__":
    main()
