"""Correctness test suite comparing slow and optimized implementations."""

import math
import pytest

from src.data_generator import generate_transaction_dataset
from src.optimized_function import summarize_priority_customer_spending_fast
from src.slow_function import summarize_priority_customer_spending_slow


IMPLEMENTATIONS = [
    summarize_priority_customer_spending_slow,
    summarize_priority_customer_spending_fast,
]


@pytest.mark.parametrize("func", IMPLEMENTATIONS)
def test_empty_inputs(func):
    """Empty transactions or empty priority list should return an empty list."""
    assert func([], []) == []
    assert func([], ["CUST-001"]) == []
    assert (
        func(
            [
                {
                    "transaction_id": "TX-1",
                    "customer_id": "CUST-001",
                    "amount": 50.0,
                    "category": "Books",
                }
            ],
            [],
        )
        == []
    )


def test_normal_input_and_sorting_tie_breaker():
    """Normal multi-customer dataset produces expected totals and deterministic order."""
    transactions = [
        {"transaction_id": "TX-1", "customer_id": "CUST-B", "amount": 100.0, "category": "Books"},
        {"transaction_id": "TX-2", "customer_id": "CUST-A", "amount": 100.0, "category": "Tech"},
        {"transaction_id": "TX-3", "customer_id": "CUST-C", "amount": 250.5, "category": "Home"},
        {"transaction_id": "TX-4", "customer_id": "CUST-B", "amount": 50.25, "category": "Audio"},
        {"transaction_id": "TX-5", "customer_id": "CUST-NON", "amount": 999.0, "category": "Tech"},
    ]
    priority_ids = ["CUST-A", "CUST-B", "CUST-C"]

    expected = [
        {
            "customer_id": "CUST-C",
            "total_spent": 250.5,
            "transaction_count": 1,
            "categories": ["Home"],
        },
        {
            "customer_id": "CUST-B",
            "total_spent": 150.25,
            "transaction_count": 2,
            "categories": ["Audio", "Books"],
        },
        {
            "customer_id": "CUST-A",
            "total_spent": 100.0,
            "transaction_count": 1,
            "categories": ["Tech"],
        },
    ]

    slow_out = summarize_priority_customer_spending_slow(transactions, priority_ids)
    fast_out = summarize_priority_customer_spending_fast(transactions, priority_ids)

    assert slow_out == expected
    assert fast_out == expected


def test_tie_breaking_on_equal_totals():
    """Equal total_spent values sort alphabetically by customer_id."""
    transactions = [
        {"transaction_id": "TX-1", "customer_id": "CUST-Z", "amount": 75.0, "category": "Books"},
        {"transaction_id": "TX-2", "customer_id": "CUST-A", "amount": 75.0, "category": "Books"},
    ]
    priority_ids = ["CUST-Z", "CUST-A"]

    slow_out = summarize_priority_customer_spending_slow(transactions, priority_ids)
    fast_out = summarize_priority_customer_spending_fast(transactions, priority_ids)

    assert [row["customer_id"] for row in slow_out] == ["CUST-A", "CUST-Z"]
    assert fast_out == slow_out


def test_duplicate_transactions_and_duplicate_priority_ids():
    """Duplicate transaction IDs keep only the first occurrence; duplicate priority IDs do not double-count."""
    transactions = [
        {"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": 40.0, "category": "Books"},
        {"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": 40.0, "category": "Books"},
        {"transaction_id": "TX-2", "customer_id": "CUST-NON", "amount": 90.0, "category": "Toys"},
        # Same TX-2 ID appearing later with a priority customer must still be treated as duplicate.
        {"transaction_id": "TX-2", "customer_id": "CUST-1", "amount": 90.0, "category": "Toys"},
        {"transaction_id": "TX-3", "customer_id": "CUST-1", "amount": 10.0, "category": "Books"},
    ]
    priority_ids = ["CUST-1", "CUST-1"]

    expected = [
        {
            "customer_id": "CUST-1",
            "total_spent": 50.0,
            "transaction_count": 2,
            "categories": ["Books"],
        }
    ]

    slow_out = summarize_priority_customer_spending_slow(transactions, priority_ids)
    fast_out = summarize_priority_customer_spending_fast(transactions, priority_ids)

    assert slow_out == expected
    assert fast_out == expected


def test_boundary_cases():
    """Zero amounts, float precision, single record, and no matching priority customers."""
    zero_tx = [
        {"transaction_id": "TX-0", "customer_id": "CUST-1", "amount": 0, "category": "Promo"},
        {"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": 0.1, "category": "Books"},
        {"transaction_id": "TX-2", "customer_id": "CUST-1", "amount": 0.2, "category": "Books"},
    ]
    slow_zero = summarize_priority_customer_spending_slow(zero_tx, ["CUST-1"])
    fast_zero = summarize_priority_customer_spending_fast(zero_tx, ["CUST-1"])
    assert slow_zero == fast_zero
    assert slow_zero == [
        {
            "customer_id": "CUST-1",
            "total_spent": 0.3,
            "transaction_count": 3,
            "categories": ["Books", "Promo"],
        }
    ]

    # No matching priority customers
    slow_none = summarize_priority_customer_spending_slow(zero_tx, ["CUST-999"])
    fast_none = summarize_priority_customer_spending_fast(zero_tx, ["CUST-999"])
    assert slow_none == []
    assert fast_none == []


def test_large_input_equivalence():
    """Large generated dataset produces bit-for-bit identical output across both versions."""
    transactions, priority_ids = generate_transaction_dataset(
        num_transactions=3000,
        num_customers=800,
        num_priority_customers=400,
        duplicate_rate=0.15,
        seed=123,
    )

    slow_out = summarize_priority_customer_spending_slow(transactions, priority_ids)
    fast_out = summarize_priority_customer_spending_fast(transactions, priority_ids)

    assert fast_out == slow_out
    assert len(fast_out) > 0


@pytest.mark.parametrize("func", IMPLEMENTATIONS)
@pytest.mark.parametrize(
    "bad_transactions,bad_priority,exc_type",
    [
        (None, ["CUST-1"], TypeError),
        ("not-a-list", ["CUST-1"], TypeError),
        ([], None, TypeError),
        ([], [123], ValueError),
        ([], [""], ValueError),
        (["not-a-dict"], ["CUST-1"], TypeError),
        ([{"transaction_id": "TX-1"}], ["CUST-1"], ValueError),
        (
            [{"transaction_id": "", "customer_id": "CUST-1", "amount": 10.0, "category": "Books"}],
            ["CUST-1"],
            ValueError,
        ),
        (
            [{"transaction_id": "TX-1", "customer_id": "  ", "amount": 10.0, "category": "Books"}],
            ["CUST-1"],
            ValueError,
        ),
        (
            [{"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": 10.0, "category": ""}],
            ["CUST-1"],
            ValueError,
        ),
        (
            [{"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": "10.0", "category": "Books"}],
            ["CUST-1"],
            TypeError,
        ),
        (
            [{"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": True, "category": "Books"}],
            ["CUST-1"],
            TypeError,
        ),
        (
            [{"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": -0.01, "category": "Books"}],
            ["CUST-1"],
            ValueError,
        ),
        (
            [{"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": math.nan, "category": "Books"}],
            ["CUST-1"],
            ValueError,
        ),
        (
            [{"transaction_id": "TX-1", "customer_id": "CUST-1", "amount": math.inf, "category": "Books"}],
            ["CUST-1"],
            ValueError,
        ),
    ],
)
def test_invalid_inputs_raise_appropriate_errors(func, bad_transactions, bad_priority, exc_type):
    """Both implementations validate inputs and raise the exact same exception types."""
    with pytest.raises(exc_type):
        func(bad_transactions, bad_priority)
