from unittest.mock import patch

from study_planner.services.assistant import answer
from study_planner.services.nlp import key_terms, related_topics, summarize

def test_extracts_terms_and_representative_sentences():
    text = (
        "Binary search works on sorted arrays. "
        "Binary search halves the search range. "
        "A sorted array stores values in order. "
        "A compiler translates source code."
    )

    terms = key_terms(text)
    assert terms
    assert any("search" in term or "array" in term for term in terms)

    summary = summarize(text, limit=3)
    assert len(summary) == 3
    assert len(set(summary)) == 3
    assert all(sentence in text for sentence in summary)

def test_related_topics_rank_matching_syllabus():
    candidates = [
        {"id": 1, "label": "Django · Models and database migrations"},
        {"id": 2, "label": "Computer Graphics · Line drawing"},
        {"id": 3, "label": "Data Structures · Binary search"},
    ]

    matches = related_topics("Explain Django database migrations", candidates)
    assert matches[0]["id"] == 1

    assert related_topics("", candidates) == []

def test_related_topics_respect_explicit_subject():
    candidates = [
        {
            "id": 1,
            "label": "Django · Django project structure and MVT architecture",
        },
        {"id": 2, "label": "Microprocessors · Processor architecture"},
        {"id": 3, "label": "Django · Forms and validation"},
    ]

    matches = related_topics("What is Django MVT architecture?", candidates)

    assert matches[0]["id"] == 1
    assert all(item["id"] != 2 for item in matches)

def test_local_mode_never_calls_generation(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "mock-value")

    with patch("openai.OpenAI") as api:
        result, source = answer(
            "explain",
            "What is binary search?",
            use_ai=False,
        )

    api.assert_not_called()
    assert "sorted" in result
    assert source == "Local study tools"

def test_generation_uses_selected_context_and_model(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "mock-value")
    monkeypatch.setenv("OPENAI_MODEL", "configured-model")

    with patch("openai.OpenAI") as api:
        create = api.return_value.responses.create
        create.return_value.output_text = "A generated explanation."

        result, source = answer(
            "explain",
            "Explain this topic.",
            "Django · Models",
        )

    assert result == "A generated explanation."
    assert source == "OpenAI"

    args = create.call_args.kwargs
    assert args["model"] == "configured-model"
    assert args["store"] is False
    assert "Django · Models" in args["input"]

def test_assistant_returns_local_nlp_metadata(client):
    response = client.post(
        "/assistant/ask",
        data={
            "mode": "summarize",
            "text": (
                "Binary search uses sorted arrays. "
                "Binary search halves the search range."
            ),
        },
    )

    assert response.status_code == 200
    assert response.json["answer"].startswith("Key points:")
    assert response.json["key_terms"]
    assert response.json["ai_fallback"] is False
