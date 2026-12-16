"""RAG evaluation: test the retriever and the generated answer separately.

Retrieval  – context precision, context recall, hit rate and MRR against labelled relevant documents.
Generation – RAGAS metrics comparing the answer with a reference answer
             (StringPresence, ROUGE-L, non-LLM string similarity). These RAGAS metrics need no LLM,
             so they run in CI without an API key.
"""
import pytest
from ragas.metrics.collections import NonLLMStringSimilarity, RougeScore, StringPresence

from tests.conftest import load_json
from utils.llm_app import SupportAssistant
from utils.rag_metrics import context_precision, context_recall, hit_rate, reciprocal_rank

RAG_SET = load_json("rag_eval_set.json")
pytestmark = pytest.mark.ai


@pytest.fixture(scope="module")
def bot():
    return SupportAssistant()


# --- retrieval quality -----------------------------------------------------------
@pytest.mark.parametrize("case", RAG_SET, ids=lambda c: c["id"])
def test_retriever_finds_relevant_documents(bot, case):
    retrieved = bot.retrieve(case["question"], k=2)
    relevant = set(case["relevant_docs"])
    assert hit_rate(retrieved, relevant) == 1.0, f"no relevant doc in {retrieved}"
    assert context_recall(retrieved, relevant) >= 0.5, f"recall too low: {retrieved} vs {relevant}"


def test_retrieval_metrics_meet_thresholds(bot):
    scores = {"precision": [], "recall": [], "mrr": []}
    for case in RAG_SET:
        retrieved, relevant = bot.retrieve(case["question"], k=2), set(case["relevant_docs"])
        scores["precision"].append(context_precision(retrieved, relevant))
        scores["recall"].append(context_recall(retrieved, relevant))
        scores["mrr"].append(reciprocal_rank(retrieved, relevant))
    avg = {k: sum(v) / len(v) for k, v in scores.items()}
    assert avg["precision"] >= 0.8, avg
    assert avg["recall"] >= 0.8, avg
    assert avg["mrr"] >= 0.8, avg


def test_metric_functions_on_known_values():
    """Unit tests for the metric maths, so a broken metric can't hide a broken retriever."""
    assert context_precision(["KB-1", "KB-2"], {"KB-1"}) == 1.0
    assert context_precision(["KB-2", "KB-1"], {"KB-1"}) == 0.5
    assert context_recall(["KB-1"], {"KB-1", "KB-2"}) == 0.5
    assert reciprocal_rank(["KB-3", "KB-2", "KB-1"], {"KB-1"}) == pytest.approx(1 / 3)
    assert hit_rate([], {"KB-1"}) == 0.0


# --- generation quality with RAGAS -----------------------------------------------
@pytest.mark.parametrize("case", RAG_SET[:5], ids=lambda c: c["id"])
def test_answer_close_to_reference_ragas(bot, case):
    answer = bot.ask(case["question"])["answer"]
    rouge = RougeScore().score(reference=case["reference"], response=answer).value
    similarity = NonLLMStringSimilarity().score(reference=case["reference"], response=answer).value
    assert rouge >= 0.5, f"ROUGE-L {rouge:.2f} too low for: {answer}"
    assert similarity >= 0.4, f"string similarity {similarity:.2f} too low for: {answer}"


def test_key_fact_present_ragas(bot):
    answer = bot.ask("How much does express delivery cost, and when is it free?")["answer"]
    assert StringPresence().score(reference="Rs 99", response=answer).value == 1.0
