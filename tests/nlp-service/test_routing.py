import pytest
from unittest.mock import patch, MagicMock
from app.core.categories import CATEGORIES, ROUTING


def test_categories_defined():
    assert len(CATEGORIES) == 5
    assert "billing" in CATEGORIES
    assert "technical" in CATEGORIES


def test_routing_keys_match_categories():
    for cat in CATEGORIES:
        assert cat in ROUTING
        assert "department" in ROUTING[cat]
        assert "priority" in ROUTING[cat]
        assert "sla_hours" in ROUTING[cat]


@patch("app.core.service._tfidf_available", return_value=True)
@patch("app.core.service._bert_available", return_value=False)
@patch("app.core.service._load_tfidf")
def test_predict_tfidf(mock_load, mock_bert, mock_tfidf):
    mock_pipeline = MagicMock()
    mock_pipeline.predict.return_value = ["billing"]
    mock_pipeline.predict_proba.return_value = [[0.8, 0.05, 0.05, 0.05, 0.05]]

    import app.core.service as svc
    svc._tfidf_pipeline = mock_pipeline

    result = svc.predict("I was charged twice")
    assert result["category"] == "billing"
    assert result["routing"]["department"] == "Finance Team"
    assert result["model_used"] == "tfidf"
