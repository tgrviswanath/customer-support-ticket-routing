"""
Inference service: loads fine-tuned BERT (or fallback TF-IDF model) and predicts ticket category.
Falls back to TF-IDF + LinearSVC if BERT model not found (useful for first run before training).
"""
import os
import joblib
import torch
from app.core.categories import CATEGORIES, ROUTING

_MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "models")

# --- lazy-loaded globals ---
_bert_tokenizer = None
_bert_model = None
_tfidf_pipeline = None


def _load_bert():
    global _bert_tokenizer, _bert_model
    if _bert_tokenizer is None:
        from transformers import BertTokenizer, BertForSequenceClassification
        model_path = os.path.join(_MODEL_DIR, "bert_ticket_classifier")
        _bert_tokenizer = BertTokenizer.from_pretrained(model_path)
        _bert_model = BertForSequenceClassification.from_pretrained(model_path)
        _bert_model.eval()


def _load_tfidf():
    global _tfidf_pipeline
    if _tfidf_pipeline is None:
        _tfidf_pipeline = joblib.load(os.path.join(_MODEL_DIR, "tfidf_pipeline.pkl"))


def _bert_available() -> bool:
    return os.path.isdir(os.path.join(_MODEL_DIR, "bert_ticket_classifier"))


def _tfidf_available() -> bool:
    return os.path.isfile(os.path.join(_MODEL_DIR, "tfidf_pipeline.pkl"))


def predict(text: str) -> dict:
    if _bert_available():
        return _predict_bert(text)
    elif _tfidf_available():
        return _predict_tfidf(text)
    else:
        raise RuntimeError("No model found. Run train.py first.")


def _predict_bert(text: str) -> dict:
    _load_bert()
    inputs = _bert_tokenizer(
        text, return_tensors="pt", truncation=True, max_length=128, padding=True
    )
    with torch.no_grad():
        logits = _bert_model(**inputs).logits
    probs = torch.softmax(logits, dim=-1)[0].tolist()
    idx = int(torch.argmax(logits, dim=-1).item())
    label = CATEGORIES[idx]
    return _build_result(label, probs, model_used="bert")


def _predict_tfidf(text: str) -> dict:
    _load_tfidf()
    label = _tfidf_pipeline.predict([text])[0]
    probs = _tfidf_pipeline.predict_proba([text])[0].tolist()
    return _build_result(label, probs, model_used="tfidf")


def _build_result(label: str, probs: list, model_used: str) -> dict:
    routing = ROUTING[label]
    scores = {cat: round(p, 4) for cat, p in zip(CATEGORIES, probs)}
    confidence = scores[label]
    return {
        "category": label,
        "confidence": confidence,
        "scores": scores,
        "routing": routing,
        "model_used": model_used,
    }
