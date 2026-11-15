from __future__ import annotations
import os
import sys
import unittest
import tempfile
import json
import pandas as pd

# Add repo root and scripts directory to sys.path
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
scripts_dir = os.path.join(repo_root, "scripts")
if scripts_dir not in sys.path:
    sys.path.insert(0, scripts_dir)

from preprocess_sms_spam import (
    locate_dataset,
    read_and_validate_dataset,
    create_stratified_splits,
    tokenize_text,
    build_training_vocabulary,
    run_pipeline
)


class TestPreprocessingPipeline(unittest.TestCase):

    def setUp(self):
        # Create a temporary directory for test artifacts
        self.test_dir = tempfile.TemporaryDirectory()
        self.temp_path = self.test_dir.name

    def tearDown(self):
        self.test_dir.cleanup()

    def test_tokenize_text(self):
        """Test rule-based regex tokenizer on words, symbols, and empty strings."""
        text = "URGENT! You won $1000 cash or 50% discount!! Call now?"
        tokens = tokenize_text(text)
        expected = ["urgent", "!", "you", "won", "$", "1000", "cash", "or", "50", "%", "discount", "!", "!", "call", "now", "?"]
        self.assertEqual(tokens, expected)

        # Empty text
        self.assertEqual(tokenize_text(""), [])
        self.assertEqual(tokenize_text(None), [])

    def test_read_and_validate_mock(self):
        """Test dataset parsing, label mapping, invalid row detection, and duplicate counting."""
        sample_data = (
            "ham\tHello, are we still having lunch?\n"
            "spam\tWin $1000 cash now text WIN to 8888\n"
            "ham\tHello, are we still having lunch?\n"  # Duplicate
            "\n"                                         # Empty line (invalid)
            "corrupted_line_without_tab\n"               # Malformed line (invalid)
            "unknown_label\tThis has an unknown label\n" # Invalid label (invalid)
            "spam\tWin $1000 cash now text WIN to 8888\n" # Another duplicate
            "ham\tSee you tomorrow morning\n"
        )
        mock_file = os.path.join(self.temp_path, "mock_sms.tsv")
        with open(mock_file, "w", encoding="utf-8") as f:
            f.write(sample_data)

        records, stats = read_and_validate_dataset(mock_file)

        # 5 valid rows (out of 8 lines)
        self.assertEqual(stats["valid_rows_count"], 5)
        self.assertEqual(stats["invalid_rows_count"], 3)
        self.assertEqual(stats["ham_count"], 3)
        self.assertEqual(stats["spam_count"], 2)

        # Check label mapping: ham -> 0, spam -> 1
        for r in records:
            if r["label_name"] == "ham":
                self.assertEqual(r["label"], 0)
            elif r["label_name"] == "spam":
                self.assertEqual(r["label"], 1)

        # Duplicates: 2 unique texts with duplicates (1 extra ham, 1 extra spam = 2 duplicate rows)
        self.assertEqual(stats["duplicate_rows_count"], 2)
        self.assertEqual(stats["duplicate_groups_count"], 2)
        self.assertEqual(stats["label_conflicts_count"], 0)

    def test_stratified_split_ratios_and_stratification(self):
        """Test 70/15/15 stratified split sizes and class preservation."""
        # Create a synthetic balanced dataset of 100 rows
        records = []
        for i in range(100):
            lbl = 1 if i < 20 else 0  # 20% spam, 80% ham
            records.append({
                "original_line": i + 1,
                "label_name": "spam" if lbl == 1 else "ham",
                "label": lbl,
                "text": f"Sample message text number {i}"
            })

        train_df, val_df, test_df = create_stratified_splits(
            records, train_ratio=0.70, val_ratio=0.15, test_ratio=0.15, random_seed=42
        )

        self.assertEqual(len(train_df), 70)
        self.assertEqual(len(val_df), 15)
        self.assertEqual(len(test_df), 15)

        # Check stratification (20% spam in each split)
        self.assertEqual((train_df["label"] == 1).sum(), 14)  # 20% of 70 = 14
        self.assertEqual((val_df["label"] == 1).sum(), 3)     # 20% of 15 = 3
        self.assertEqual((test_df["label"] == 1).sum(), 3)    # 20% of 15 = 3

    def test_no_data_leakage_in_vocabulary(self):
        """Ensure vocabulary is strictly built from train set and excludes val/test-only words."""
        train_texts = [
            "apple banana orange apple",
            "banana grape apple melon"
        ]
        val_texts = [
            "exclusive_val_word apple"
        ]
        test_texts = [
            "exclusive_test_word banana"
        ]

        vocab_data = build_training_vocabulary(train_texts, min_freq=1, max_len=20)
        vocab = vocab_data["token2idx"]

        # Train words should be present
        self.assertIn("apple", vocab)
        self.assertIn("banana", vocab)
        self.assertIn("<PAD>", vocab)
        self.assertIn("<UNK>", vocab)

        # Words unique to validation and test MUST NOT be in vocabulary
        self.assertNotIn("exclusive_val_word", vocab)
        self.assertNotIn("exclusive_test_word", vocab)

    def test_reproducibility(self):
        """Test that identical seeds yield identical splits."""
        records = [{"original_line": i, "label": i % 2, "label_name": "spam" if i % 2 else "ham", "text": f"text {i}"} for i in range(50)]
        t1, v1, te1 = create_stratified_splits(records, random_seed=42)
        t2, v2, te2 = create_stratified_splits(records, random_seed=42)

        pd.testing.assert_frame_equal(t1, t2)
        pd.testing.assert_frame_equal(v1, v2)
        pd.testing.assert_frame_equal(te1, te2)

    def test_real_dataset_integrity(self):
        """Test validation on the real UCI SMSSpamCollection file if present."""
        real_file = locate_dataset()
        self.assertTrue(os.path.isfile(real_file))
        records, stats = read_and_validate_dataset(real_file)

        # Real dataset has 5574 records
        self.assertEqual(stats["valid_rows_count"], 5574)
        self.assertEqual(stats["invalid_rows_count"], 0)
        self.assertEqual(stats["ham_count"], 4827)
        self.assertEqual(stats["spam_count"], 747)
        self.assertEqual(stats["label_conflicts_count"], 0)


if __name__ == "__main__":
    unittest.main()
