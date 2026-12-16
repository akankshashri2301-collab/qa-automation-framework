"""LLM evaluation with DeepEval.

DeepEval runs LLM checks like unit tests: each answer becomes an LLMTestCase and
assert_test() fails the test when a metric is below its threshold.

The two custom metrics below run offline:
* GroundednessMetric – every number in the answer must appear in the retrieved context
* JudgeScoreMetric   – the LLM-as-judge score (utils/llm_judge.py), scaled to 0-1

With an OpenAI/Anthropic key you can add DeepEval's built-in LLM metrics
(FaithfulnessMetric, AnswerRelevancyMetric, GEval) to the same test cases.
"""
import os
import re

import pytest

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")

from deepeval import assert_test  # noqa: E402
from deepeval.metrics import BaseMetric  # noqa: E402
from deepeval.test_case import LLMTestCase  # noqa: E402

from tests.conftest import load_json  # noqa: E402
from utils.llm_app import SupportAssistant  # noqa: E402
from utils.llm_judge import judge  # noqa: E402

GOLDEN = load_json("llm_golden_set.json")
pytestmark = pytest.mark.ai


class GroundednessMetric(BaseMetric):
    def __init__(self, threshold: float = 1.0):
        self.threshold = threshold

    def measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        context = " ".join(test_case.retrieval_context or [])
        numbers = re.findall(r"\d+", test_case.actual_output)
        unsupported = [n for n in numbers if n not in context]
        self.score = 1.0 if not numbers else 1 - len(unsupported) / len(numbers)
        self.reason = f"unsupported numbers: {unsupported}" if unsupported else "all figures grounded"
        self.success = self.score >= self.threshold
        return self.score

    async def a_measure(self, test_case, *args, **kwargs):
        return self.measure(test_case)

    def is_successful(self) -> bool:
        return self.success

    @property
    def __name__(self):
        return "Groundedness"


class JudgeScoreMetric(BaseMetric):
    def __init__(self, threshold: float = 0.8):
        self.threshold = threshold

    def measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        verdict = judge(test_case.input, test_case.actual_output,
                        " ".join(test_case.retrieval_context or []))
        self.score = verdict["score"] / 5
        self.reason = verdict["reason"]
        self.success = self.score >= self.threshold
        return self.score

    async def a_measure(self, test_case, *args, **kwargs):
        return self.measure(test_case)

    def is_successful(self) -> bool:
        return self.success

    @property
    def __name__(self):
        return "LLM Judge Score"


@pytest.fixture(scope="module")
def bot():
    return SupportAssistant()


@pytest.mark.parametrize("case", GOLDEN, ids=lambda c: c["id"])
def test_golden_answers_pass_deepeval_metrics(bot, case):
    reply = bot.ask(case["question"])
    test_case = LLMTestCase(input=case["question"], actual_output=reply["answer"],
                            expected_output=" ".join(case["must_contain"]),
                            retrieval_context=reply["_contexts"])
    assert_test(test_case, [GroundednessMetric(), JudgeScoreMetric()])


def test_groundedness_metric_catches_hallucination():
    test_case = LLMTestCase(input="How many days to return?",
                            actual_output="You can return within 45 days.",
                            retrieval_context=["Orders can be returned within 30 days of delivery."])
    metric = GroundednessMetric()
    metric.measure(test_case)
    assert not metric.is_successful() and "45" in metric.reason


def test_judge_metric_catches_wrong_answer():
    test_case = LLMTestCase(input="How much is express delivery?",
                            actual_output="Express delivery costs Rs 149.",
                            retrieval_context=["Express delivery costs Rs 99 and is free on orders above Rs 999."])
    metric = JudgeScoreMetric()
    metric.measure(test_case)
    assert not metric.is_successful()
