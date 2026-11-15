import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from social_engineering_agent.phishing_detector import get_phishing_classifier

clf = get_phishing_classifier()

tests = [
    ("PHISH", "Dear Customer, your PayPal account has been suspended. Click here immediately to verify: http://login-paypal-verify.com"),
    ("LEGIT", "Hey, meeting is moved to 3pm tomorrow. See you then!"),
    ("PHISH", "URGENT: Your bank account will be frozen. Confirm your details at http://secure-bank-verify.net"),
    ("LEGIT", "The quarterly report has been uploaded to the shared drive. Please review by Friday."),
    ("PHISH", "Congratulations! Send us 500 dollar transfer fee to claim your 10 million dollar inheritance."),
    ("LEGIT", "Hi John, can you send me the invoice for last month? Thanks"),
    ("PHISH", "Hello my friend I am a prince from Nigeria and I need your help to transfer money out of the country."),
    ("LEGIT", "Reminder: team standup at 10am. Agenda sent separately."),
]

print()
print(f"{'EXPECTED':<8} {'PREDICTED':<10} {'SCORE':>6}   MESSAGE")
print("=" * 80)
correct = 0
for expected, msg in tests:
    r    = clf(msg)[0]
    pred = "PHISH" if r["label"] == "LABEL_1" else "LEGIT"
    ok   = "✓" if pred == expected else "✗"
    if pred == expected:
        correct += 1
    short = (msg[:52] + "...") if len(msg) > 55 else msg
    print(f"{expected:<8} {pred:<10} {r['score']*100:>5.1f}%  {ok}  {short}")

print("=" * 80)
print(f"Accuracy on ad-hoc tests: {correct}/{len(tests)} = {correct/len(tests)*100:.1f}%")

