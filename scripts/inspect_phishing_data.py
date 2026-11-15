import pandas as pd

# Check actual label distributions across all files properly
files_info = [
    ('data/raw/phishing/phishing_email.csv', 'text_combined', 'label'),
    ('data/raw/phishing/CEAS_08.csv', 'body', 'label'),
    ('data/raw/phishing/Enron.csv', 'body', 'label'),
    ('data/raw/phishing/Ling.csv', 'body', 'label'),
    ('data/raw/phishing/Nazario.csv', 'body', 'label'),
    ('data/raw/phishing/Nigerian_Fraud.csv', 'body', 'label'),
    ('data/raw/phishing/SpamAssasin.csv', 'body', 'label'),
]

for fpath, text_col, label_col in files_info:
    name = fpath.split('/')[-1]
    try:
        df = pd.read_csv(fpath, encoding='utf-8', on_bad_lines='skip')
        print(f"=== {name} ===")
        print(f"  Total rows : {len(df)}")
        print(f"  Columns    : {list(df.columns)}")
        if label_col in df.columns:
            vc = df[label_col].value_counts()
            print(f"  Label dist : {dict(vc)}")
        # check text col
        if text_col in df.columns:
            sample = str(df[text_col].dropna().iloc[0])[:120]
            print(f"  Text sample: {sample}")
        else:
            # find best text col
            for c in ['body', 'subject', 'text_combined', 'text']:
                if c in df.columns:
                    sample = str(df[c].dropna().iloc[0])[:120]
                    print(f"  Text sample ({c}): {sample}")
                    break
        print()
    except Exception as e:
        print(f"  ERROR: {e}\n")
