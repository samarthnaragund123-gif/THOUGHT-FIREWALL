import json
import pandas as pd

cfg  = json.load(open('models_out/phishing/config.json'))
tst  = json.load(open('models_out/phishing/test_evaluation.json'))
hist = pd.read_csv('models_out/phishing/training_history.csv')

print("=== TRAINING CONFIG ===")
print(f"  Architecture : {cfg['architecture']}")
print(f"  Best Epoch   : {cfg['best_epoch']}")
print(f"  Best Val F1  : {cfg['best_val_f1']*100:.2f}%")
print(f"  Epochs run   : {cfg['epochs_trained']}")
print(f"  Train size   : {cfg['split_sizes']['train']:,}")
print(f"  Val size     : {cfg['split_sizes']['val']:,}")
print(f"  Test size    : {cfg['split_sizes']['test']:,}")
print()
print("=== TRAINING HISTORY ===")
for _, row in hist.iterrows():
    print(
        f"  Epoch {int(row['epoch']):02d} | "
        f"Train Loss: {row['train_loss']:.4f} | "
        f"Val Loss: {row['val_loss']:.4f} | "
        f"Val Acc: {row['val_accuracy']:.2f}% | "
        f"Val F1: {row['val_f1']:.2f}% | "
        f"Time: {row['epoch_time_sec']}s"
    )
print()
print("=== HELD-OUT TEST SET RESULTS ===")
m  = tst['metrics']
cm = tst['confusion_matrix']
print(f"  Accuracy  : {m['accuracy']*100:.2f}%")
print(f"  Precision : {m['precision']*100:.2f}%")
print(f"  Recall    : {m['recall']*100:.2f}%")
print(f"  F1-Score  : {m['f1']*100:.2f}%")
print(f"  Test Loss : {m['loss']:.4f}")
print()
print("  Confusion Matrix:")
print(f"                     Pred Legit   Pred Phish")
print(f"    Actual Legit :   {cm['tn']:<12} {cm['fp']}")
print(f"    Actual Phish :   {cm['fn']:<12} {cm['tp']}")
print()
print(f"  TN={cm['tn']}  FP={cm['fp']}  FN={cm['fn']}  TP={cm['tp']}")

