"""Optimized implementation of priority customer spending analysis.

Applies algorithmic and data-structure improvements over ``slow_function.py``:
- O(1) hash-set lookups for priority customers and seen transaction IDs.
- Single O(1) dictionary-indexed accumulator per customer.
- O(1) set accumulation for categories, sorted once per customer after aggregation.
- Local method bindings for fast hot-loop execution.
"""

from typing import Any

from src.slow_function import validate_inputs


def summarize_priority_customer_spending_fast(
    transactions: list[dict[str, Any]],
    priority_customer_ids: list[str],
) -> list[dict[str, Any]]:
    """Summarize deduplicated spending for priority customers (optimized version).

    Preserves exact output semantics, floating-point summation order,
    validation rules, and deterministic tie-breaking of the baseline function.
    """
    validate_inputs(transactions, priority_customer_ids)

    if not transactions or not priority_customer_ids:
        return []

    priority_set = set(priority_customer_ids)
    seen_transaction_ids: set[str] = set()
    seen_add = seen_transaction_ids.add

    # Single dictionary mapping customer_id -> [total_spent, count, categories_set].
    accumulators: dict[str, list[Any]] = {}

    for tx in transactions:
        tx_id = tx["transaction_id"]
        if tx_id in seen_transaction_ids:
            continue
        seen_add(tx_id)

        customer_id = tx["customer_id"]
        if customer_id not in priority_set:
            continue

        amount = float(tx["amount"])
        category = tx["category"]

        entry = accumulators.get(customer_id)
        if entry is None:
            accumulators[customer_id] = [amount, 1, {category}]
        else:
            entry[0] += amount
            entry[1] += 1
            entry[2].add(category)

    customer_summaries = [
        {
            "customer_id": customer_id,
            "total_spent": round(entry[0], 2),
            "transaction_count": entry[1],
            "categories": sorted(entry[2]),
        }
        for customer_id, entry in accumulators.items()
    ]

    customer_summaries.sort(key=lambda item: (-item["total_spent"], item["customer_id"]))
    return customer_summaries
