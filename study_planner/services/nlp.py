# Local text analysis: splitting sentences, finding key terms,
# summarising notes, and matching a question to syllabus topics.

import logging
import re
from functools import lru_cache

import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# words students type that don't tell us anything about the topic
EXTRA_STOP_WORDS = {
    "explain", "summarize", "summary", "topic", "topics",
    "question", "questions", "practice", "quiz", "please",
    "give", "notes", "define", "teach",
}
STOP_WORDS = set(ENGLISH_STOP_WORDS) | EXTRA_STOP_WORDS

@lru_cache(maxsize=1)
def sentence_pipeline():
    try:
        import spacy

        pipeline = spacy.blank("en")
        pipeline.add_pipe("sentencizer")
        return pipeline
    except Exception:
        logging.getLogger(__name__).warning(
            "spaCy could not start; using basic sentence splitting.",
            exc_info=True,
        )
        return None

def sentences(text):
    if not text.strip():
        return []

    lines = []
    for line in text.splitlines():
        if line.strip():
            lines.append(line.strip())

    # spaCy is only worth loading for longer text
    pipeline = None
    if len(text) >= 400:
        pipeline = sentence_pipeline()

    result = []

    if pipeline is None:
        for line in lines:
            parts = re.split(r"(?<=[.!?])\s+", line)
            for part in parts:
                if part.strip():
                    result.append(part.strip())
        return result

    for line in lines:
        for sentence in pipeline(line).sents:
            if sentence.text.strip():
                result.append(sentence.text.strip())
    return result

def word_vectorizer():
    return TfidfVectorizer(
        stop_words=list(STOP_WORDS),
        ngram_range=(1, 2),
        sublinear_tf=True,
        token_pattern=r"(?u)\b\w\w+\b",
    )

def key_terms(text, limit=6):
    parts = sentences(text)
    if not parts:
        return []

    vectorizer = word_vectorizer()
    try:
        matrix = vectorizer.fit_transform(parts)
    except ValueError:
        return []

    weights = np.asarray(matrix.sum(axis=0)).ravel()
    names = vectorizer.get_feature_names_out()

    def rank(index):
        return (-weights[index], -len(names[index].split()), names[index])

    ranked = sorted(range(len(names)), key=rank)

    result = []
    for index in ranked:
        term = names[index]

        # skip terms that are already covered, like "sql" after "sql joins"
        already_covered = False
        for chosen in result:
            if term in chosen or chosen in term:
                already_covered = True
                break
        if already_covered:
            continue

        result.append(term)
        if len(result) == limit:
            break

    return result

def summarize(text, limit=3):
    # Pick the most representative sentences, but avoid picking
    # two sentences that say almost the same thing.
    parts = sentences(text)
    if len(parts) <= limit:
        return parts

    try:
        matrix = word_vectorizer().fit_transform(parts)
    except ValueError:
        return parts[:limit]

    centroid = np.asarray(matrix.mean(axis=0))
    relevance = cosine_similarity(matrix, centroid).ravel()

    selected = []
    redundancy = np.zeros(len(parts))

    for _ in range(limit):
        candidates = []
        for i in range(len(parts)):
            if i not in selected:
                candidates.append(i)

        def score(i):
            value = 0.75 * relevance[i] - 0.25 * redundancy[i]
            return (value, -i)

        best = max(candidates, key=score)
        selected.append(best)

        similarity = cosine_similarity(matrix, matrix[best]).ravel()
        redundancy = np.maximum(redundancy, similarity)

    selected.sort()
    return [parts[i] for i in selected]

def related_topics(text, candidates, limit=3):
    # Rank syllabus topics against the question using
    # both word similarity and character similarity.
    if not text.strip() or not candidates:
        return []

    # if the student named a subject, only look inside that subject
    subjects = set()
    for item in candidates:
        subjects.add(item["label"].split(" · ", 1)[0])

    mentioned = set()
    for subject in subjects:
        if len(subject) <= 2:
            continue
        pattern = r"(?<!\w)" + re.escape(subject) + r"(?!\w)"
        if re.search(pattern, text, re.I):
            mentioned.add(subject)

    if mentioned:
        filtered = []
        for item in candidates:
            subject = item["label"].split(" · ", 1)[0]
            if subject in mentioned:
                filtered.append(item)
        candidates = filtered

    labels = [item["label"] for item in candidates]
    documents = labels + [text]

    try:
        words = word_vectorizer().fit_transform(documents)
        word_scores = cosine_similarity(words[-1], words[:-1]).ravel()

        char_vectorizer = TfidfVectorizer(
            analyzer="char_wb",
            ngram_range=(3, 5),
            sublinear_tf=True,
        )
        chars = char_vectorizer.fit_transform(documents)
        char_scores = cosine_similarity(chars[-1], chars[:-1]).ravel()
    except ValueError:
        return []

    scores = 0.8 * word_scores + 0.2 * char_scores
    minimum = max(0.12, float(scores.max()) * 0.55)

    ranked = sorted(
        range(len(candidates)),
        key=lambda i: (-scores[i], i),
    )

    result = []
    for i in ranked:
        if scores[i] < minimum:
            continue
        if word_scores[i] == 0 and char_scores[i] < 0.55:
            continue

        result.append(candidates[i])
        if len(result) == limit:
            break

    return result