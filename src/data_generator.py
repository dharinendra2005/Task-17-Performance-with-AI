"""Deterministic dataset generator for testing and benchmarking."""

import random
from typing import Any


CATEGORIES = [
    "Electronics",
    "Books",
    "Clothing",
    "Home & Kitchen",
    "Sports",
    "Beauty",
    "Toys",
    "Grocery",
    "Office",
    "Automotive",
    "Garden",
    "Health",
]


def generate_transaction_dataset(
    num_transactions: int = 15000,
    num_customers: int = 4000,
    num_priority_customers: int = 2000,
    duplicate_rate: float = 0.10,
    seed: int = 42,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Generate a deterministic dataset of transactions and priority customer IDs.

    Args:
        num_transactions: Total number of transaction dictionaries to produce.
        num_customers: Total distinct customer IDs in the pool.
        num_priority_customers: Number of priority customer IDs selected.
        duplicate_rate: Fraction of transactions that reuse an earlier transaction_id.
        seed: Random seed for full reproducibility.

    Returns:
        A tuple ``(transactions, priority_customer_ids)``.
    """
    rng = random.Random(seed)
    all_customer_ids = [f"CUST-{idx:05d}" for idx in range(num_customers)]
    priority_customer_ids = rng.sample(all_customer_ids, k=min(num_priority_customers, num_customers))

    transactions: list[dict[str, Any]] = []
    unique_tx_ids: list[str] = []

    for idx in range(num_transactions):
        if unique_tx_ids and rng.random() < duplicate_rate:
            tx_id = rng.choice(unique_tx_ids)
        else:
            tx_id = f"TX-{idx:06d}"
            unique_tx_ids.append(tx_id)

        transactions.append(
            {
                "transaction_id": tx_id,
                "customer_id": rng.choice(all_customer_ids),
                "amount": round(rng.uniform(5.0, 500.0), 2),
                "category": rng.choice(CATEGORIES),
            }
        )

    return transactions, priority_customer_ids
