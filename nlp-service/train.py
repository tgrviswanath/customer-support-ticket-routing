"""
Two-stage training script:
  Stage 1 (fast, CPU-friendly): TF-IDF + LinearSVC on synthetic dataset → saved as tfidf_pipeline.pkl
  Stage 2 (GPU recommended):    Fine-tune BERT on same dataset → saved as bert_ticket_classifier/

Run stage 1 only:  python train.py --stage tfidf
Run stage 2 only:  python train.py --stage bert
Run both (default): python train.py
"""
import os
import argparse
import pandas as pd
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from app.core.categories import CATEGORIES

MODEL_DIR = os.path.join(os.path.dirname(__file__), "models")
os.makedirs(MODEL_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Synthetic dataset – enough to demonstrate the pipeline locally
# ---------------------------------------------------------------------------
SAMPLES = {
    "billing": [
        "I was charged twice for my subscription this month",
        "My invoice shows an incorrect amount",
        "I need a refund for the duplicate payment",
        "Why was my credit card charged without authorization?",
        "Please send me a copy of my latest invoice",
        "I cannot find my billing statement for last quarter",
        "The payment failed but money was deducted from my account",
        "I want to upgrade my plan and need pricing information",
        "My discount code was not applied to my bill",
        "I need to update my payment method",
    ],
    "technical": [
        "The app keeps crashing every time I open it",
        "I cannot log in to my account, the page just loads forever",
        "The website is down and I cannot access my data",
        "My integration with the API is returning 500 errors",
        "The export feature is not working properly",
        "I am getting an error message when trying to save",
        "The mobile app is very slow and unresponsive",
        "Two-factor authentication is not sending the code",
        "The dashboard is not loading any charts",
        "I lost all my data after the last update",
    ],
    "account": [
        "I need to change my email address on the account",
        "How do I reset my password?",
        "I want to delete my account permanently",
        "Can I transfer my account to another user?",
        "I need to update my company name and address",
        "My account was suspended without any notice",
        "I cannot access my account after changing my phone number",
        "How do I add a team member to my account?",
        "I want to change my username",
        "Please help me recover my account, I forgot my password",
    ],
    "shipping": [
        "My order has not arrived yet and it has been two weeks",
        "The tracking number shows delivered but I did not receive it",
        "I need to change the delivery address for my order",
        "When will my order be shipped?",
        "My package was damaged during delivery",
        "I received the wrong item in my shipment",
        "Can I expedite the shipping for my order?",
        "The courier attempted delivery but I was not home",
        "My order is stuck in customs",
        "I need a delivery confirmation for my records",
    ],
    "returns": [
        "I want to return the product I bought last week",
        "How do I initiate a return for a defective item?",
        "I received a damaged product and want a replacement",
        "What is your return policy for electronics?",
        "I changed my mind and want to return my purchase",
        "The item does not match the description on the website",
        "I need a prepaid return label",
        "How long does the refund take after I return the item?",
        "I returned the item but have not received my refund yet",
        "Can I exchange the product instead of returning it?",
    ],
}


def build_dataframe() -> pd.DataFrame:
    rows = []
    for label, texts in SAMPLES.items():
        for text in texts:
            rows.append({"text": text, "label": label})
    return pd.DataFrame(rows)


def train_tfidf(df: pd.DataFrame):
    X_train, X_test, y_train, y_test = train_test_split(
        df["text"], df["label"], test_size=0.2, random_state=42, stratify=df["label"]
    )
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(max_features=5000, ngram_range=(1, 2))),
        ("clf", LinearSVC(max_iter=1000)),
    ])
    pipeline.fit(X_train, y_train)
    print("\n=== TF-IDF + LinearSVC ===")
    print(classification_report(y_test, pipeline.predict(X_test)))
    out = os.path.join(MODEL_DIR, "tfidf_pipeline.pkl")
    joblib.dump(pipeline, out)
    print(f"Saved → {out}")


def train_bert(df: pd.DataFrame):
    from transformers import (
        BertTokenizer, BertForSequenceClassification,
        TrainingArguments, Trainer,
    )
    from datasets import Dataset
    import torch

    label2id = {c: i for i, c in enumerate(CATEGORIES)}
    id2label = {i: c for c, i in label2id.items()}

    df["label_id"] = df["label"].map(label2id)
    train_df, eval_df = train_test_split(df, test_size=0.2, random_state=42, stratify=df["label"])

    tokenizer = BertTokenizer.from_pretrained("bert-base-uncased")

    def tokenize(batch):
        return tokenizer(batch["text"], truncation=True, padding="max_length", max_length=128)

    train_ds = Dataset.from_pandas(train_df[["text", "label_id"]].rename(columns={"label_id": "labels"}))
    eval_ds  = Dataset.from_pandas(eval_df[["text", "label_id"]].rename(columns={"label_id": "labels"}))
    train_ds = train_ds.map(tokenize, batched=True)
    eval_ds  = eval_ds.map(tokenize, batched=True)
    train_ds.set_format("torch", columns=["input_ids", "attention_mask", "labels"])
    eval_ds.set_format("torch", columns=["input_ids", "attention_mask", "labels"])

    model = BertForSequenceClassification.from_pretrained(
        "bert-base-uncased",
        num_labels=len(CATEGORIES),
        id2label=id2label,
        label2id=label2id,
    )

    args = TrainingArguments(
        output_dir=os.path.join(MODEL_DIR, "bert_checkpoints"),
        num_train_epochs=3,
        per_device_train_batch_size=8,
        per_device_eval_batch_size=8,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        load_best_model_at_end=True,
        logging_steps=10,
        no_cuda=not torch.cuda.is_available(),
    )

    trainer = Trainer(
        model=model,
        args=args,
        train_dataset=train_ds,
        eval_dataset=eval_ds,
    )
    trainer.train()

    out = os.path.join(MODEL_DIR, "bert_ticket_classifier")
    model.save_pretrained(out)
    tokenizer.save_pretrained(out)
    print(f"\nBERT model saved → {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["tfidf", "bert", "both"], default="both")
    args = parser.parse_args()

    df = build_dataframe()
    print(f"Dataset: {len(df)} samples across {df['label'].nunique()} categories")

    if args.stage in ("tfidf", "both"):
        train_tfidf(df)
    if args.stage in ("bert", "both"):
        train_bert(df)
