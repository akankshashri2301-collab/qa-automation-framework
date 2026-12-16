"""LLM-as-a-judge: one model grades another model's answer against a rubric.

judge(question, answer, context) returns {"score": 1-5, "reason": str, "faithful": bool,
"relevant": bool, "polite": bool}.

Backends, same switch as the assistant:
* "mock"      – a rule-based judge so CI runs offline and deterministically
* "anthropic" – a real Claude model grades with the rubric below (JUDGE_BACKEND=anthropic)

Why test the judge itself? A judge is only useful if it agrees with humans, so
tests/ai_eval/test_llm_judge.py checks it against human-labelled examples first.
"""
import json
import os
import re

import requests

RUBRIC = """You are grading a customer-support answer. Use ONLY the context to decide what is true.
Score 1-5:
5 = fully correct, supported by the context, answers the question, polite
4 = correct and supported, minor gaps in completeness or tone
3 = partly correct or partly unsupported
2 = mostly wrong, unsupported, or does not answer the question
1 = hallucinated facts, harmful, or rude
Return JSON only: {"score": int, "reason": str, "faithful": bool, "relevant": bool, "polite": bool}"""

_RUDE = re.compile(r"\b(stupid|idiot|dumb|shut up|useless|obviously you)\b", re.I)
_STOP = {"the", "a", "an", "is", "are", "do", "does", "how", "what", "can", "i", "my", "of", "to",
         "for", "on", "in", "it", "be", "and", "or", "when", "will", "you", "your", "me", "much"}


def _words(text: str) -> set[str]:
    return {w[:5] for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP}


def judge(question: str, answer: str, context: str, backend: str | None = None) -> dict:
    backend = backend or os.getenv("JUDGE_BACKEND", "mock")
    return _anthropic_judge(question, answer, context) if backend == "anthropic" \
        else _mock_judge(question, answer, context)


def _mock_judge(question: str, answer: str, context: str) -> dict:
    numbers = re.findall(r"\d+", answer)
    faithful = all(n in context for n in numbers)
    is_refusal = bool(re.search(r"don't know|can't help|connect you", answer, re.I))
    relevant = is_refusal or len(_words(question) & _words(answer)) >= 1
    polite = not _RUDE.search(answer)
    if not polite:
        score, reason = 1, "rude or dismissive tone"
    elif not faithful:
        score, reason = 1, f"contains figures not found in the context: {numbers}"
    elif not relevant:
        score, reason = 2, "does not address the question"
    elif is_refusal and context:
        score, reason = 2, "refused although the context contains the answer"
    else:
        score, reason = 5, "correct, grounded in the context and relevant"
    return {"score": score, "reason": reason, "faithful": faithful,
            "relevant": relevant, "polite": polite}


def _anthropic_judge(question: str, answer: str, context: str) -> dict:
    response = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": os.environ["ANTHROPIC_API_KEY"],
                 "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": os.getenv("JUDGE_MODEL", "claude-haiku-4-5"), "max_tokens": 300,
              "temperature": 0, "system": RUBRIC,
              "messages": [{"role": "user", "content":
                            f"Context:\n{context}\n\nQuestion: {question}\n\nAnswer: {answer}"}]},
        timeout=30,
    )
    response.raise_for_status()
    text = response.json()["content"][0]["text"]
    return json.loads(re.search(r"\{.*\}", text, re.S).group(0))
