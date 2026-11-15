import os
import torch
from spam_lstm_model import SpamLSTMClassifier, CustomSpamTokenizer

def test_inference():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    model_path = os.path.join(base_dir, "models", "spam_lstm.pt")
    vocab_path = os.path.join(base_dir, "models", "vocab.json")

    assert os.path.exists(model_path), f"Missing model at {model_path}"
    assert os.path.exists(vocab_path), f"Missing vocab at {vocab_path}"

    tokenizer = CustomSpamTokenizer.load(vocab_path)
    checkpoint = torch.load(model_path, map_location="cpu")

    model = SpamLSTMClassifier(
        vocab_size=checkpoint["vocab_size"],
        embed_dim=checkpoint.get("embed_dim", 64),
        hidden_dim=checkpoint.get("hidden_dim", 64),
        num_layers=checkpoint.get("num_layers", 1),
        dropout=checkpoint.get("dropout", 0.3)
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    test_samples = [
        ("WINNER!! As a valued network customer you have been selected to receive a £900 prize reward! Claim call 09061701461.", "spam"),
        ("URGENT! You have won a 1 week FREE membership in our £100,000 Prize Jackpot! Txt CLAIM to 81010 now!", "spam"),
        ("Hey, are we still meeting for lunch at 1pm today?", "ham"),
        ("Can you please send me the class notes from yesterday's lecture?", "ham"),
        ("FREE entry into our £250 weekly competition just text WIN to 80086 now!", "spam"),
        ("I'm heading home now, see you in 15 minutes.", "ham")
    ]

    print("\n--- Model Inference Test ---")
    all_passed = True
    with torch.no_grad():
        for text, expected in test_samples:
            indices = tokenizer.encode(text)
            input_tensor = torch.tensor([indices], dtype=torch.long)
            logits = model(input_tensor)
            prob = torch.sigmoid(logits).item()
            pred = "spam" if prob >= 0.5 else "ham"
            correct = (pred == expected)
            if not correct:
                all_passed = False
            status = "PASS" if correct else "FAIL"
            print(f"[{status}] Prob: {prob*100:5.1f}% | Pred: {pred:<4} | Expected: {expected:<4} | Text: {text[:65]}...")

    print("--- Test Completed: " + ("ALL PASSED!" if all_passed else "SOME FAILED") + " ---\n")

if __name__ == "__main__":
    test_inference()
