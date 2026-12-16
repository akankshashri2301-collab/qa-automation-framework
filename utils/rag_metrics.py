"""Retrieval metrics for RAG evaluation.

These follow the same ideas as the RAGAS context metrics, computed from document ids
so they run offline and give exact, explainable numbers:

* context precision@k – of the documents retrieved, how many are relevant,
  weighted so a relevant document ranked first counts more (RAGAS style)
* context recall      – of the relevant documents, how many were retrieved
* hit rate            – was at least one relevant document retrieved
* MRR                 – 1 / rank of the first relevant document
"""


def context_precision(retrieved: list[str], relevant: set[str]) -> float:
    """Average of precision@i over the ranks i where a relevant document appears."""
    if not retrieved:
        return 0.0
    hits, total = 0, 0.0
    for i, doc in enumerate(retrieved, start=1):
        if doc in relevant:
            hits += 1
            total += hits / i
    return total / hits if hits else 0.0


def context_recall(retrieved: list[str], relevant: set[str]) -> float:
    if not relevant:
        return 1.0
    return len(set(retrieved) & relevant) / len(relevant)


def hit_rate(retrieved: list[str], relevant: set[str]) -> float:
    return 1.0 if set(retrieved) & relevant else 0.0


def reciprocal_rank(retrieved: list[str], relevant: set[str]) -> float:
    for i, doc in enumerate(retrieved, start=1):
        if doc in relevant:
            return 1 / i
    return 0.0
