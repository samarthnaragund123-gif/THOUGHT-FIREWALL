from __future__ import annotations
import os
import sys
import time
import json
import argparse
from typing import List, Dict, Any

import torch

# Ensure repo root and backend/social_engineering_agent are importable
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
social_eng_dir = os.path.join(repo_root, "backend", "social_engineering_agent")
if repo_root not in sys.path:
    sys.path.insert(0, repo_root)
if social_eng_dir not in sys.path:
    sys.path.insert(0, social_eng_dir)

from spam_lstm_model import SpamLSTMClassifier, CustomSpamTokenizer


class SpamPredictor:
    """
    Inference class for the custom PyTorch LSTM Spam Classifier.
    Loads checkpoint, vocab, and classifies arbitrary text payloads.
    """
    def __init__(
        self,
        checkpoint_path: str,
        vocab_path: str,
        device: str | None = None
    ):
        if device is None:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        else:
            self.device = torch.device(device)

        if not os.path.exists(checkpoint_path):
            raise FileNotFoundError(f"Checkpoint not found at: {checkpoint_path}")
        if not os.path.exists(vocab_path):
            raise FileNotFoundError(f"Vocab file not found at: {vocab_path}")

        self.tokenizer = CustomSpamTokenizer.load(vocab_path)
        checkpoint = torch.load(checkpoint_path, map_location=self.device)

        config = checkpoint.get("config", {})
        self.model = SpamLSTMClassifier(
            vocab_size=config.get("vocab_size", len(self.tokenizer.token2idx)),
            embed_dim=config.get("embed_dim", 64),
            hidden_dim=config.get("hidden_dim", 64),
            num_layers=config.get("num_layers", 1),
            dropout=config.get("dropout", 0.3)
        ).to(self.device)

        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()

    def predict(self, text: str) -> Dict[str, Any]:
        """Classifies a single message string."""
        start_time = time.perf_counter()

        indices = self.tokenizer.encode(text)
        input_tensor = torch.tensor([indices], dtype=torch.long, device=self.device)

        with torch.no_grad():
            logits = self.model(input_tensor)
            prob = torch.sigmoid(logits).item()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        is_spam = prob >= 0.5
        label_id = 1 if is_spam else 0
        label_name = "SPAM" if is_spam else "HAM"
        confidence = prob if is_spam else (1.0 - prob)

        return {
            "text": text,
            "label": label_id,
            "label_name": label_name,
            "spam_probability": round(prob * 100, 2),
            "ham_probability": round((1.0 - prob) * 100, 2),
            "confidence": round(confidence * 100, 2),
            "latency_ms": round(elapsed_ms, 2)
        }

    def predict_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        """Classifies a list of message strings."""
        return [self.predict(t) for t in texts]


def verify_determinism(checkpoint_path: str, vocab_path: str) -> bool:
    """
    Requirement 13: Verify that reloading the checkpoint reproduces
    the exact same prediction for the same input.
    """
    print("\n" + "=" * 60)
    print("[DETERMINISM VERIFICATION] Testing checkpoint reloading consistency...")

    test_samples = [
        "URGENT! You have won a 1 week FREE membership in our £100,000 Prize Jackpot! Text CLAIM to 81010",
        "Hey, are we still meeting for lunch at 12:30 today?",
        "WINNER!! As a valued customer you receive £900 prize reward. Call 09061701461 to claim.",
        "Can you please send me the report when you are done?"
    ]

    # Instance 1
    print("Loading Instance 1 from checkpoint...")
    predictor_1 = SpamPredictor(checkpoint_path, vocab_path, device="cpu")
    results_1 = [predictor_1.predict(t) for t in test_samples]
    del predictor_1

    # Instance 2 (fresh reload from disk)
    print("Loading Instance 2 from checkpoint (fresh reload)...")
    predictor_2 = SpamPredictor(checkpoint_path, vocab_path, device="cpu")
    results_2 = [predictor_2.predict(t) for t in test_samples]

    all_identical = True
    for i, (r1, r2) in enumerate(zip(results_1, results_2)):
        prob1 = r1["spam_probability"]
        prob2 = r2["spam_probability"]
        lbl1 = r1["label_name"]
        lbl2 = r2["label_name"]

        prob_diff = abs(prob1 - prob2)
        match = (lbl1 == lbl2) and (prob_diff < 1e-4)
        if not match:
            all_identical = False

        status = "PASS" if match else "FAIL"
        print(f"  [{status}] Sample {i+1}: Pred={lbl1} ({prob1}%) vs Reload={lbl2} ({prob2}%) | Diff={prob_diff:.6f}")

    print("=" * 60)
    if all_identical:
        print("[DETERMINISM VERIFIED] Reloading the checkpoint reproduces identical predictions!\n")
    else:
        print("[DETERMINISM FAILED] Predictions differ between checkpoint loads!\n")

    return all_identical


if __name__ == "__main__":
    default_checkpoint = os.path.join(repo_root, "models_out", "sms_spam", "best_model.pt")
    default_vocab = os.path.join(repo_root, "models_out", "sms_spam", "vocab.json")

    parser = argparse.ArgumentParser(description="Predict SMS Spam using trained PyTorch LSTM Classifier")
    parser.add_argument("--message", type=str, default=None, help="Text message to classify")
    parser.add_argument("--checkpoint", type=str, default=default_checkpoint, help="Path to best_model.pt")
    parser.add_argument("--vocab", type=str, default=default_vocab, help="Path to vocab.json")
    parser.add_argument("--verify_determinism", action="store_true", help="Run determinism verification check")
    parser.add_argument("--interactive", action="store_true", help="Run interactive console loop")

    args = parser.parse_args()

    if args.verify_determinism:
        verify_determinism(args.checkpoint, args.vocab)
        sys.exit(0)

    predictor = SpamPredictor(args.checkpoint, args.vocab)

    if args.message:
        result = predictor.predict(args.message)
        print("\n" + "=" * 50)
        print("PREDICTION RESULT:")
        print(f"  Message:    {result['text']}")
        print(f"  Label:      {result['label_name']} ({result['label']})")
        print(f"  Spam Prob:  {result['spam_probability']}%")
        print(f"  Ham Prob:   {result['ham_probability']}%")
        print(f"  Confidence: {result['confidence']}%")
        print(f"  Latency:    {result['latency_ms']} ms")
        print("=" * 50 + "\n")

    elif args.interactive:
        print("\nInteractive SMS Spam Classifier (Type 'exit' to quit):")
        while True:
            try:
                user_input = input("\nEnter message: ").strip()
                if not user_input or user_input.lower() in ("exit", "quit"):
                    break
                res = predictor.predict(user_input)
                print(f"--> [{res['label_name']}] Confidence: {res['confidence']}% (Spam: {res['spam_probability']}%, Latency: {res['latency_ms']}ms)")
            except (KeyboardInterrupt, EOFError):
                break
    else:
        # Default demo prediction on sample messages
        sample_messages = [
            "URGENT! You have won a $1,000 Walmart Gift Card! Click here to claim your prize now: http://scam.link",
            "Hey, let's meet up at Starbucks around 3pm to study for the exam.",
            "FREE Ringtone! Reply YES to 80088 to get your free tones. Terms apply.",
            "Can you please pick up some milk and eggs on your way home?"
        ]
        print("\nClassifying Demo Messages:")
        for sm in sample_messages:
            res = predictor.predict(sm)
            print(f"[{res['label_name']:<4}] (Spam: {res['spam_probability']:5.1f}%, Conf: {res['confidence']:5.1f}%, {res['latency_ms']:4.1f}ms) | {sm[:60]}...")
