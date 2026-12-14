# Task 17 – Performance with AI

## 1. Project Title

**Priority Customer Transaction Summarizer: Profiling & AI-Guided Performance Optimization in Python**

## 2. Task Objective

Profile a realistically slow Python data-processing function, analyze bottlenecks with AI-assisted optimization reasoning, implement a faster version using appropriate algorithms and data structures, verify identical behavior with automated `pytest` tests, and keep only changes backed by reproducible benchmark measurements.

## 3. Problem Statement

Given:
- A list of e-commerce `transactions`, each containing `transaction_id`, `customer_id`, `amount`, and `category`.
- A collection of `priority_customer_ids`.

The function must:
1. Validate all inputs and raise `TypeError` or `ValueError` on malformed data.
2. Deduplicate transactions by `transaction_id` (keeping the first occurrence in input order).
3. Filter transactions belonging to priority customers.
4. Aggregate `total_spent` (rounded to 2 decimal places), `transaction_count`, and sorted unique `categories` per customer.
5. Return summaries sorted by `total_spent` descending, with `customer_id` ascending as a deterministic tie-breaker.

## 4. Why the Original Function Was Slow

The baseline implementation (`summarize_priority_customer_spending_slow` in [src/slow_function.py](src/slow_function.py)) relies on linear list scans inside a loop over `N` transactions:

1. **O(N²) Deduplication**: `if tx_id in seen_transaction_ids:` scans a growing list on every transaction.
2. **O(N × M) Filtering**: `if customer_id not in priority_list:` linearly scans `priority_list` (`M = 2,000`) for every unique transaction.
3. **O(N × P) Summary Lookup**: Finding the matching customer dictionary scans `customer_summaries` (`P <= 2,000`) sequentially.
4. **Repeated Category Checks & Sorting**: Checking `category not in target_summary["categories"]` and calling `.sort()` inside the loop triggered `5,856` sort operations on the benchmark dataset.

## 5. Original Implementation

See [src/slow_function.py](src/slow_function.py) (`summarize_priority_customer_spending_slow`). The original implementation is preserved untouched so reviewers and benchmarks can directly compare behavior and performance.

## 6. Profiling Method

Execution was analyzed using:
- `cProfile` and `pstats` (sorted by cumulative time `cumtime`) to inspect function-level hotspots and call counts.
- `time.perf_counter()` across `1` warm-up run and `5` timed repetitions on identical deterministic input (`15,000` transactions, `4,000` customers, `2,000` priority IDs, `10%` duplicates, `seed=42`).

Key `cProfile` observations on the original function:
- `185,122` function calls in `3.399 s` under profiler instrumentation.
- `3.294 s` (`96.9%` of cumulative time) spent inside `summarize_priority_customer_spending_slow` itself.
- `5,856` calls to `list.sort` and `21,395` calls to `list.append`.

## 7. AI Optimization Suggestions

Detailed reasoning is documented in [AI_OPTIMIZATION_NOTES.md](AI_OPTIMIZATION_NOTES.md). The key implemented suggestions were:
- Convert `priority_customer_ids` and `seen_transaction_ids` to `set`s for `O(1)` average lookups.
- Aggregate per-customer state in a single `dict` (`customer_id -> [total_spent, count, categories_set]`) so each matching transaction requires only one `dict.get()` lookup.
- Defer sorting of each customer's categories (`sorted(...)`) until building the final summary list once per customer.
- Bind `seen_transaction_ids.add` locally inside the function and return early when inputs are empty (after validation).

## 8. Optimized Implementation

See [src/optimized_function.py](src/optimized_function.py) (`summarize_priority_customer_spending_fast`). It reduces algorithmic complexity from `O(N² + N·M + N·P)` to `O(N + M + K log K)` average time while preserving validation rules, summation order, and deterministic tie-breaking.

## 9. Before vs After Benchmark Table

Measured on Python `3.14.3` (Windows 10, `15,000` transactions, `2,000` priority customer IDs, `1` warm-up run, `5` repetitions, saved in [results/performance_results.txt](results/performance_results.txt)):

| Metric | Original | Optimized |
| --- | --- | --- |
| Execution Time (Total, 5 runs) | 24.919796 s | 0.178626 s |
| Average Time | 4.983959 s | 0.035725 s |
| Minimum Time | 3.456860 s | 0.026358 s |
| Speed Improvement | 1.00x (baseline) | 139.51x (99.28%) |

## 10. Speedup Calculation

Using the measured average execution times:

$$\text{Speedup} = \frac{\text{Original Average Time}}{\text{Optimized Average Time}} = \frac{4.983959\text{ s}}{0.035725\text{ s}} \approx 139.51\times$$

$$\text{Improvement (\%)} = \frac{4.983959 - 0.035725}{4.983959} \times 100 \approx 99.28\%$$

## 11. Correctness Testing

The test suite in [tests/test_correctness.py](tests/test_correctness.py) verifies **37 parameterized test cases** covering:
- Empty transaction lists and empty priority ID lists
- Normal multi-customer aggregation and deterministic tie-breaking
- Duplicate `transaction_id` handling (including duplicates crossing non-priority and priority customers) and duplicate priority IDs
- Boundary cases (zero amounts, floating-point `0.1 + 0.2` rounding, no matching priority customers)
- Large dataset equivalence (`3,000` transactions) comparing original and optimized outputs directly
- Invalid inputs (`None`, bad container types, missing keys, empty strings, booleans, negative numbers, `NaN`, `Inf`)

## 12. Project Folder Structure

```text
Task-17-Performance-with-AI/
├── src/
│   ├── __init__.py
│   ├── data_generator.py
│   ├── slow_function.py
│   └── optimized_function.py
├── benchmarks/
│   └── benchmark.py
├── tests/
│   ├── __init__.py
│   └── test_correctness.py
├── results/
│   └── performance_results.txt
├── AI_OPTIMIZATION_NOTES.md
├── LINKEDIN_POST.md
├── README.md
├── requirements.txt
└── .gitignore
```

## 13. Installation Instructions

From the project root (`Task-17-Performance-with-AI/`):

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

## 14. How to Run the Project

Run the profiling and benchmark script from the project root:

```bash
python benchmarks/benchmark.py
```

This generates the deterministic dataset, runs `cProfile` on both implementations, executes the warm-up and 5 timed repetitions, verifies output equivalence, prints the comparison table, and writes the report to `results/performance_results.txt`.

## 15. How to Run Tests

Run the full `pytest` suite from the project root:

```bash
python -m pytest -v
```

## 16. Results and Observations

- Replacing linear `list` scans with `set` and `dict` lookups cut average execution time from **4.983959 s** to **0.035725 s** (**139.51x speedup**, **99.28% reduction**).
- `cProfile` after optimization shows the core aggregation loop takes only **0.014 s** self-time (`0.102 s` total under profiler), with `validate_inputs` (**0.078 s**) becoming the new largest cost—illustrating that once quadratic work is eliminated, linear input validation dominates runtime.
- Both implementations produce **1,933** identical priority customer summary records on the benchmark dataset.

## 17. What I Learned

- **Measure before optimizing**: `cProfile` pinpointed that almost all runtime (`96.9%`) was inside the main loop rather than validation or sorting the final output.
- **Data structure choice matters**: Changing `list` membership and linear searches to hash-based `set` and `dict` operations yielded over two orders of magnitude improvement without sacrificing readability.
- **Correctness first**: Keeping shared validation and verifying edge cases (like duplicate transaction IDs across non-priority/priority records and floating-point summation order) ensures speedups never introduce subtle bugs.

## 18. Conclusion

By profiling a realistic transaction-processing bottleneck and applying targeted data-structure improvements, this project achieved a verified **139.51x speedup** (**99.28% faster**) while passing all **37 correctness tests** with identical deterministic output.
