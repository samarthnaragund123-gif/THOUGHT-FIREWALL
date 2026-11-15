"""Direct inference test bypassing the get_phishing_classifier() wrapper."""
import sys, os, torch
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'social_engineering_agent'))

from phishing_lstm_model import PhishingLSTMClassifier, CustomPhishingTokenizer

REPO_ROOT  = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MODEL_PATH = os.path.join(REPO_ROOT, "models_out", "phishing", "best_model.pt")
VOCAB_PATH = os.path.join(REPO_ROOT, "models_out", "phishing", "vocab.json")

device = torch.device("cpu")
tokenizer = CustomPhishingTokenizer.load(VOCAB_PATH)
ck        = torch.load(MODEL_PATH, map_location=device)
cfg       = ck["config"]

model = PhishingLSTMClassifier(
    vocab_size=cfg["vocab_size"],
    embed_dim=cfg["embed_dim"],
    hidden_dim=cfg["hidden_dim"],
    num_layers=cfg["num_layers"],
    dropout=cfg["dropout"],
).to(device)
model.load_state_dict(ck["model_state_dict"])
model.eval()
print(f"Loaded epoch {ck['best_epoch']} | Val F1={ck['val_metrics']['f1']*100:.2f}%\n")

tests = [
    ("PHISH", "Dear Customer, your PayPal account has been suspended. Click here immediately to verify: http://login-paypal-verify.com"),
    ("LEGIT", "Hey, meeting is moved to 3pm tomorrow. See you then!"),
    ("PHISH", "URGENT: Your bank account will be frozen unless you confirm your details at http://secure-bank-verify.net"),
    ("LEGIT", "The quarterly report has been uploaded to the shared drive. Please review by Friday."),
    ("PHISH", "Congratulations! Send us 500 dollar transfer fee to claim your 10 million dollar inheritance."),
    ("LEGIT", "Hi John, can you send me the invoice for last month? Thanks"),
    ("PHISH", "Hello my friend I am a prince from Nigeria and I need your help to transfer money out of the country."),
    ("LEGIT", "Reminder: team standup at 10am. Agenda sent separately."),
]

print(f"{'EXPECTED':<8} {'PRED':<8} {'PHISH%':>7}  VERDICT  MESSAGE")
print("=" * 85)
correct = 0
for expected, msg in tests:
    indices = tokenizer.encode(msg)
    x       = torch.tensor([indices], dtype=torch.long)
    with torch.no_grad():
        prob = torch.sigmoid(model(x)).item()
    pred    = "PHISH" if prob >= 0.5 else "LEGIT"
    ok      = "✓" if pred == expected else "✗"
    if pred == expected:
        correct += 1
    short = (msg[:55] + "...") if len(msg) > 58 else msg
    print(f"{expected:<8} {pred:<8} {prob*100:>6.1f}%  {ok}        {short}")

print("=" * 85)
print(f"Ad-hoc accuracy: {correct}/{len(tests)} = {correct/len(tests)*100:.1f}%")

