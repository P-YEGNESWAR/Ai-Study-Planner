import os
import re
from collections import Counter

from nltk.tokenize import wordpunct_tokenize

from .nlp import sentences, summarize
from .tutor_content import django_material

STOP = set(
    "a an the and or but is are was were be been to of in on for with "
    "by as it its this that from at into can will has have you your we "
    "they their how what why when which do does not than then also".split()
)

# topics the local tutor can explain without AI
GLOSSARY = {
    "recursion": "Recursion solves a problem by calling the same function on a smaller version of the problem. A base case stops the calls. For example, factorial can multiply a number by the factorial of the number before it.",
    "binary search": "Binary search finds an item in a sorted collection by checking the middle item. It discards the half that cannot contain the target and repeats until it finds the item or runs out of items.",
    "normalization": "Database normalization organizes data into related tables to reduce duplication. For example, a student table can store student details while an enrollment table links students to courses.",
    "operating system": "An operating system manages a computer's resources. It schedules programs, organizes files and helps applications use hardware such as memory and storage.",
    "deadlock": "A deadlock happens when two or more processes each wait for a resource held by another. Imagine two tasks each holding one of two required resources and waiting for the other.",
    "derivative": "A derivative describes how quickly a quantity changes at a particular point. On a graph, it is the slope of the tangent line. For f(x) = x², the derivative is 2x.",
    "stack": "A stack stores items in last-in, first-out order. You add an item with push and remove the most recently added item with pop, like taking a plate from the top of a pile.",
    "queue": "A queue stores items in first-in, first-out order. Items enter at the back and leave from the front, like people waiting in a line.",
}

def keywords(text):
    words = []
    for word in wordpunct_tokenize(text):
        word = word.lower()
        if word.isalpha() and len(word) > 3 and word not in STOP:
            words.append(word)

    most_common = Counter(words).most_common(12)
    return [word for word, count in most_common]

def task_mode(mode, text):
    # If the student typed "quiz me" but left the tool on Explain,
    # treat it as a quiz anyway.
    if mode != "explain":
        return mode

    prefix = r"\s*(?:please\s+)?(?:(?:can|could|would|will)\s+you\s+)?"

    if re.match(prefix + r"(quiz me|test me)\b", text, re.I):
        return "quiz"

    pattern = (
        prefix
        + r"(give|make|create|generate|write|provide|ask)\b.{0,45}"
        + r"\b(practice questions|quiz questions|questions|a quiz)\b"
    )
    if re.match(pattern, text, re.I):
        return "quiz"

    return mode

def question_count(text):
    pattern = (
        r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)"
        r"\s+(?:practice\s+)?(?:questions|quiz)"
    )
    match = re.search(pattern, text, re.I)
    if not match:
        return 5

    numbers = {
        "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
        "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    }

    value = match.group(1).lower()
    if value.isdigit():
        count = int(value)
    else:
        count = numbers[value]

    return max(1, min(10, count))

def make_quiz(text, topic, material):
    if material:
        items = material["questions"][:question_count(text)]

        questions = []
        answers = []
        for i, (question, answer_text) in enumerate(items):
            questions.append(str(i + 1) + ". " + question)
            answers.append(str(i + 1) + ". " + answer_text)

        return (
            "Practice questions:\n" + "\n".join(questions)
            + "\n\nAnswers:\n" + "\n".join(answers)
        )

    asked_for_quiz = task_mode("explain", text) == "quiz"
    short_request = len(text.split()) <= 5

    if asked_for_quiz or short_request:
        source = GLOSSARY.get(topic.lower(), "")

        if not source:
            for term, explanation in GLOSSARY.items():
                if term in text.lower():
                    source = explanation
                    break

        if not source:
            return (
                "I don't have local practice material for that topic yet. "
                "Paste a few sentences of notes and I can make "
                "fill-in-the-blank questions."
            )
    else:
        source = text

    if not source:
        return "Paste a short passage about the topic and I can turn it into practice questions."

    if source != text:
        limit = question_count(text)
    else:
        limit = 5

    questions = []
    for sentence in sentences(source)[:limit]:
        words = keywords(sentence)
        if not words:
            continue

        word = words[0]
        blank = re.sub(
            r"\b" + re.escape(word) + r"\b",
            "____",
            sentence,
            count=1,
            flags=re.I,
        )
        questions.append((blank, word))

    if not questions:
        return "Please provide a passage with a few full sentences."

    question_lines = []
    answer_lines = []
    for i, (question, answer_text) in enumerate(questions):
        question_lines.append(str(i + 1) + ". " + question)
        answer_lines.append(str(i + 1) + ". " + answer_text)

    result = (
        "Fill in the blanks:\n" + "\n".join(question_lines)
        + "\n\nAnswers:\n" + "\n".join(answer_lines)
    )

    if source != text and len(questions) < question_count(text):
        result += (
            "\n\nLocal material supports "
            + str(len(questions))
            + " question(s) for this topic. "
            + "Paste more notes for additional exercises."
        )

    return result

def local_answer(mode, text, topic=""):
    mode = task_mode(mode, text)
    material = django_material(text, topic)

    if mode == "summarize":
        points = []
        for point in summarize(text):
            points.append("• " + point)
        return "Key points:\n" + "\n".join(points)

    if mode == "quiz":
        return make_quiz(text, topic, material)

    # explain mode
    if material:
        return material["explanation"]

    query = (text + " " + topic).lower()
    for term, explanation in GLOSSARY.items():
        if term in query:
            return explanation

    if len(text.split()) > 25:
        summary = local_answer("summarize", text)
        return "Here are the main ideas in your notes.\n" + summary

    return (
        "I can explain recursion, binary search, normalization, "
        "operating systems, deadlock, derivatives, stacks and queues. "
        "You can also paste notes and choose Summarize or Practice questions."
    )

def ai_available():
    return bool(os.getenv("OPENAI_API_KEY", "").strip())

def answer(mode, text, topic="", use_ai=True):
    mode = task_mode(mode, text)
    key = os.getenv("OPENAI_API_KEY", "").strip()

    if key and use_ai:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=key, timeout=15, max_retries=0)

            if mode == "quiz":
                count = question_count(text)
            else:
                count = "N/A"

            result = client.responses.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                instructions=(
                    "You are a concise study tutor for university students. "
                    "Explain clearly with examples. "
                    "For summaries use only the supplied text. "
                    "For practice questions include an answer key "
                    "and follow the requested count. "
                    "State uncertainty when needed."
                ),
                input=(
                    "Task: " + mode + "\n"
                    "Topic: " + topic + "\n"
                    "Requested question count: " + str(count) + "\n"
                    "Text: " + text
                ),
                max_output_tokens=1000,
                store=False,
            )

            content = (result.output_text or "").strip()
            if content:
                return content, "OpenAI"
        except Exception:
            # fall through to the local tools below
            pass

    return local_answer(mode, text, topic), "Local study tools"