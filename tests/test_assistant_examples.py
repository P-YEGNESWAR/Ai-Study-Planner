from study_planner.services.assistant import local_answer

def test_django_mvt_explanation():
    result = local_answer("explain", "What is Django MVT architecture?")

    assert "Model, View and Template" in result
    assert "Fill in the blanks" not in result

def test_requested_django_model_questions(client):
    response = client.post("/assistant/ask", data={
        "mode": "explain",
        "text": "Give me 5 practice questions on Django models.",
    })

    assert response.status_code == 200

    answer = response.json["answer"]
    assert "Practice questions:" in answer
    assert "Answers:" in answer
    assert "5. How does a ForeignKey" in answer

def test_selected_quiz_uses_topic_material():
    result = local_answer("quiz", "Django models")

    assert "What is a Django model?" in result
    assert "Answers:" in result

def test_explicit_question_in_quiz_mode_produces_practice():
    result = local_answer("quiz", "What is Django MVT architecture?")

    assert result.startswith("Practice questions:")
    assert "What does MVT stand for?" in result
