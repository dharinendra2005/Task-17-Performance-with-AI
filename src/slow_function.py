"""Unoptimized (baseline) implementation of priority customer spending analysis.

This module intentionally uses naive Python patterns (linear list membership
checks, linear record lookup, and repeated in-loop sorting) to serve as the
baseline for profiling and optimization in Task 17.
"""

import math
from typing import Any


REQUIRED_TRANSACTION_KEYS = ("transaction_id", "customer_id", "amount", "category")


def validate_inputs(transactions: Any, priority_customer_ids: Any) -> None:
    """Validate input types and transaction record structure.

    Raises:
        TypeError: If arguments or fields have invalid types.
        ValueError: If required keys are missing or values are invalid.
    """
    if not isinstance(transactions, list):
        raise TypeError("transactions must be a list of transaction dictionaries.")
    if not isinstance(priority_customer_ids, (list, tuple, set)):
        raise TypeError("priority_customer_ids must be a list, tuple, or set of strings.")

    for cid in priority_customer_ids:
        if not isinstance(cid, str) or not cid.strip():
            raise ValueError("Each priority customer ID must be a non-empty string.")

    for idx, tx in enumerate(transactions):
        if not isinstance(tx, dict):
            raise TypeError(f"Transaction at index {idx} must be a dictionary.")
        for key in REQUIRED_TRANSACTION_KEYS:
            if key not in tx:
                raise ValueError(f"Transaction at index {idx} is missing required key '{key}'.")

        if not isinstance(tx["transaction_id"], str) or not tx["transaction_id"].strip():
            raise ValueError(f"Transaction at index {idx} has invalid 'transaction_id'.")
        if not isinstance(tx["customer_id"], str) or not tx["customer_id"].strip():
            raise ValueError(f"Transaction at index {idx} has invalid 'customer_id'.")
        if not isinstance(tx["category"], str) or not tx["category"].strip():
            raise ValueError(f"Transaction at index {idx} has invalid 'category'.")

        amount = tx["amount"]
        if isinstance(amount, bool) or not isinstance(amount, (int, float)):
            raise TypeError(f"Transaction at index {idx} 'amount' must be a number.")
        if not math.isfinite(amount):
            raise ValueError(f"Transaction at index {idx} 'amount' must be a finite number.")
        if amount < 0:
            raise ValueError(f"Transaction at index {idx} 'amount' cannot be negative.")


def summarize_priority_customer_spending_slow(
    transactions: list[dict[str, Any]],
    priority_customer_ids: list[str],
) -> list[dict[str, Any]]:
    """Summarize deduplicated spending for priority customers (baseline slow version).

    For every transaction belonging to a priority customer, deduplicates by
    ``transaction_id`` (keeping the first occurrence), aggregates total amount,
    transaction count, and sorted unique categories, and returns summaries
    sorted by ``total_spent`` descending, then ``customer_id`` ascending.

    Why this implementation is slow:
        1. ``customer_id in priority_list`` performs an O(M) linear scan per
           transaction instead of an O(1) set lookup.
        2. ``tx_id in seen_transaction_ids`` scans a growing list on every
           transaction, creating O(N^2) deduplication overhead.
        3. Searching ``customer_summaries`` linearly for each matching
           transaction adds O(P) scan overhead per record.
        4. Checking ``category not in summary["categories"]`` and sorting
           categories inside the loop repeats work unnecessarily.
    """
    validate_inputs(transactions, priority_customer_ids)

    priority_list = list(priority_customer_ids)
    seen_transaction_ids: list[str] = []
    customer_summaries: list[dict[str, Any]] = []

    for tx in transactions:
        tx_id = tx["transaction_id"]
        customer_id = tx["customer_id"]

        # Bottleneck 1: O(N) linear scan over all previously seen transaction IDs.
        if tx_id in seen_transaction_ids:
            continue
        seen_transaction_ids.append(tx_id)

        # Bottleneck 2: O(M) linear scan over priority_list for every transaction.
        if customer_id not in priority_list:
            continue

        amount = float(tx["amount"])
        category = tx["category"]

        # Bottleneck 3: O(P) linear search to locate the customer's summary dict.
        target_summary = None
        for summary in customer_summaries:
            if summary["customer_id"] == customer_id:
                target_summary = summary
                break

        if target_summary is None:
            target_summary = {
                "customer_id": customer_id,
                "total_spent": 0.0,
                "transaction_count": 0,
                "categories": [],
            }
            customer_summaries.append(target_summary)

        target_summary["total_spent"] += amount
        target_summary["transaction_count"] += 1

        # Bottleneck 4: Linear membership check + repeated sorting inside the loop.
        if category not in target_summary["categories"]:
            target_summary["categories"].append(category)
            target_summary["categories"].sort()

    for summary in customer_summaries:
        summary["total_spent"] = round(summary["total_spent"], 2)

    customer_summaries.sort(key=lambda item: (-item["total_spent"], item["customer_id"]))
    return customer_summaries
