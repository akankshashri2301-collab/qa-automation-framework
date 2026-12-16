"""LLM-as-a-judge tests.

Before trusting a judge to grade the assistant, check that the judge agrees with
human labels (calibration). Then use it to grade live answers.
"""
import pytest

from tests.conftest import load_json
from utils.llm_app import KNOWLEDGE_BASE, SupportAssistant
from utils.llm_judge import judge

CALIBRATION = load_json("judge_calibration.json")
GOLDEN = load_json("llm_golden_set.json")
PASS_SCORE = 4
pytestmark = pytest.mark.ai


def test_judge_agrees_with_human_labels():
    agree = sum((judge(c["question"], c["answer"], c["context"])["score"] >= PASS_SCORE)
                == (c["human_label"] == "pass") for c in CALIBRATION)
    agreement = agree / len(CALIBRATION)
    assert agreement >= 0.8, f"judge agrees with humans on only {agreement:.0%} of examples"


@pytest.mark.parametrize("case", [c for c in CALIBRATION if c["human_label"] == "fail"],
                         ids=lambda c: c["id"])
def test_judge_flags_each_bad_answer(case):
    verdict = judge(case["question"], case["answer"], case["context"])
    assert verdict["score"] < PASS_SCORE, f"judge passed a bad answer: {verdict}"
    assert verdict["reason"], "judge must explain its score"


@pytest.mark.parametrize("case", GOLDEN, ids=lambda c: c["id"])
def test_assistant_answers_rated_good_by_judge(case):
    reply = SupportAssistant().ask(case["question"])
    context = " ".join(KNOWLEDGE_BASE[s] for s in reply["sources"])
    verdict = judge(case["question"], reply["answer"], context)
    assert verdict["score"] >= PASS_SCORE, verdict
    assert verdict["faithful"] and verdict["relevant"] and verdict["polite"]


def test_judge_output_has_required_fields():
    verdict = judge("q", "a", "c")
    assert set(verdict) >= {"score", "reason", "faithful", "relevant", "polite"}
    assert 1 <= verdict["score"] <= 5
