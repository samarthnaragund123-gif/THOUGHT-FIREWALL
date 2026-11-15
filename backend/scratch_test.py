import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from gateway.spam_classifier_service import get_sms_classifier_service

svc = get_sms_classifier_service()
svc.load_model()
print(f"Model ready: {svc.is_ready}")
print(f"Device: {svc.device}")
print()

tests = [
    ("SPAM", "URGENT! You have won a guaranteed £1,000 cash prize! Call 09061701461 now to claim."),
    ("HAM",  "Hey! Are we still meeting for lunch at 12:30 today?"),
    ("SPAM", "FREE entry in 2 a wkly comp to win FA Cup final tkts 21st May 2005."),
    ("HAM",  "Ok I will be late. See you at 7."),
    ("SPAM", "Congratulations! You have been selected for a 500 Pound reward. Text YES to 88600."),
    ("HAM",  "Thanks for the birthday wishes everyone!"),
    ("SPAM", "SIX chances to win CASH! From 100 to 20,000 pounds txt CSH11 and send to 87575."),
    ("HAM",  "What time does the movie start tonight?"),
]

print("=" * 75)
print(f"{'EXPECTED':<10} {'PREDICTED':<10} {'SPAM%':<8} {'CONF%':<8} {'MS':<7} MESSAGE")
print("=" * 75)

correct = 0
for expected, msg in tests:
    r = svc.predict(msg)
    pred = "SPAM" if r["is_spam"] else "HAM"
    ok = "✓" if pred == expected else "✗"
    if pred == expected:
        correct += 1
    short = msg[:40] + "..." if len(msg) > 43 else msg
    print(f"{expected:<10} {pred:<10} {r['spam_score']:<8} {r['confidence']:<8} {r['inference_time_ms']:<7} {short}")

print("=" * 75)
print(f"Accuracy: {correct}/{len(tests)} = {correct/len(tests)*100:.1f}%")
print()
print("All results returned by /api/detect-message endpoint schema:")
sample = svc.predict(tests[0][1])
for k, v in sample.items():
    print(f"  {k}: {v}")

