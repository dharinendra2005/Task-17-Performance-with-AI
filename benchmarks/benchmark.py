"""Reproducible profiling and benchmarking script for Task 17: Performance with AI."""

import cProfile
import io
import os
import platform
import pstats
import sys
import time
from pathlib import Path
from typing import Any, Callable

# Ensure project root is on sys.path when invoked directly as `python benchmarks/benchmark.py`.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_generator import generate_transaction_dataset
from src.optimized_function import summarize_priority_customer_spending_fast
from src.slow_function import summarize_priority_customer_spending_slow


def profile_function(
    func: Callable[..., Any],
    transactions: list[dict[str, Any]],
    priority_customer_ids: list[str],
    top_n: int = 8,
) -> str:
    """Profile a single execution of ``func`` using cProfile and return formatted pstats output."""
    profiler = cProfile.Profile()
    profiler.enable()
    func(transactions, priority_customer_ids)
    profiler.disable()

    stream = io.StringIO()
    stats = pstats.Stats(profiler, stream=stream).sort_stats("cumtime")
    stats.print_stats(top_n)
    return stream.getvalue()


def time_function(
    func: Callable[..., Any],
    transactions: list[dict[str, Any]],
    priority_customer_ids: list[str],
    repetitions: int = 5,
    warmup_runs: int = 1,
) -> dict[str, Any]:
    """Run warm-ups and timed repetitions using time.perf_counter()."""
    for _ in range(warmup_runs):
        func(transactions, priority_customer_ids)

    timings: list[float] = []
    last_result = None
    for _ in range(repetitions):
        start = time.perf_counter()
        last_result = func(transactions, priority_customer_ids)
        end = time.perf_counter()
        timings.append(end - start)

    total_time = sum(timings)
    avg_time = total_time / repetitions
    min_time = min(timings)
    max_time = max(timings)

    return {
        "timings": timings,
        "total_time": total_time,
        "avg_time": avg_time,
        "min_time": min_time,
        "max_time": max_time,
        "result": last_result,
    }


def main() -> None:
    """Run profiling, benchmarking, correctness check, and persist results."""
    num_transactions = 15000
    num_customers = 4000
    num_priority_customers = 2000
    duplicate_rate = 0.10
    seed = 42
    warmup_runs = 1
    repetitions = 5

    transactions, priority_customer_ids = generate_transaction_dataset(
        num_transactions=num_transactions,
        num_customers=num_customers,
        num_priority_customers=num_priority_customers,
        duplicate_rate=duplicate_rate,
        seed=seed,
    )

    print("Generating dataset and running cProfile analysis...")
    slow_profile = profile_function(
        summarize_priority_customer_spending_slow,
        transactions,
        priority_customer_ids,
    )
    fast_profile = profile_function(
        summarize_priority_customer_spending_fast,
        transactions,
        priority_customer_ids,
    )

    print(f"Benchmarking original slow implementation ({warmup_runs} warm-up, {repetitions} runs)...")
    slow_stats = time_function(
        summarize_priority_customer_spending_slow,
        transactions,
        priority_customer_ids,
        repetitions=repetitions,
        warmup_runs=warmup_runs,
    )

    print(f"Benchmarking optimized implementation ({warmup_runs} warm-up, {repetitions} runs)...")
    fast_stats = time_function(
        summarize_priority_customer_spending_fast,
        transactions,
        priority_customer_ids,
        repetitions=repetitions,
        warmup_runs=warmup_runs,
    )

    if slow_stats["result"] != fast_stats["result"]:
        raise AssertionError("Correctness check failed: optimized output differs from original output!")

    orig_total = slow_stats["total_time"]
    opt_total = fast_stats["total_time"]
    orig_avg = slow_stats["avg_time"]
    opt_avg = fast_stats["avg_time"]
    orig_min = slow_stats["min_time"]
    opt_min = fast_stats["min_time"]

    speedup_avg = orig_avg / opt_avg
    improvement_pct = ((orig_avg - opt_avg) / orig_avg) * 100.0

    report_lines = [
        "======================================================================",
        "TASK 17 - PERFORMANCE WITH AI: BENCHMARK & PROFILING RESULTS",
        "======================================================================",
        f"Python Version        : {platform.python_version()}",
        f"Platform              : {platform.platform()}",
        f"Processor             : {platform.processor() or os.environ.get('PROCESSOR_IDENTIFIER', 'Unknown')}",
        f"Dataset Size          : {num_transactions:,} transactions, {num_customers:,} customers, {num_priority_customers:,} priority IDs",
        f"Duplicate Rate        : {duplicate_rate * 100:.0f}% (seed={seed})",
        f"Output Records        : {len(fast_stats['result']):,} priority customer summaries",
        f"Warm-up Runs          : {warmup_runs}",
        f"Benchmark Repetitions : {repetitions}",
        "Correctness Verified  : PASS (original output == optimized output)",
        "",
        "----------------------------------------------------------------------",
        "COMPARISON TABLE",
        "----------------------------------------------------------------------",
        f"| {'Metric':<24} | {'Original':<18} | {'Optimized':<18} |",
        f"|{'-'*26}|{'-'*20}|{'-'*20}|",
        f"| {'Execution Time (Total)':<24} | {f'{orig_total:.6f} s':<18} | {f'{opt_total:.6f} s':<18} |",
        f"| {'Average Time':<24} | {f'{orig_avg:.6f} s':<18} | {f'{opt_avg:.6f} s':<18} |",
        f"| {'Minimum Time':<24} | {f'{orig_min:.6f} s':<18} | {f'{opt_min:.6f} s':<18} |",
        f"| {'Speed Improvement':<24} | {'1.00x (baseline)':<18} | {f'{speedup_avg:.2f}x ({improvement_pct:.2f}%)':<18} |",
        "",
        f"Individual Original Run Times (s)  : {[round(t, 6) for t in slow_stats['timings']]}",
        f"Individual Optimized Run Times (s) : {[round(t, 6) for t in fast_stats['timings']]}",
        "",
        "----------------------------------------------------------------------",
        "CPROFILE SUMMARY - ORIGINAL (SLOW) FUNCTION",
        "----------------------------------------------------------------------",
        slow_profile.strip(),
        "",
        "----------------------------------------------------------------------",
        "CPROFILE SUMMARY - OPTIMIZED (FAST) FUNCTION",
        "----------------------------------------------------------------------",
        fast_profile.strip(),
        "",
    ]

    report_text = "\n".join(report_lines)
    print("\n" + report_text)

    results_path = PROJECT_ROOT / "results" / "performance_results.txt"
    results_path.parent.mkdir(parents=True, exist_ok=True)
    results_path.write_text(report_text, encoding="utf-8")
    print(f"Saved benchmark results to: {results_path}")


if __name__ == "__main__":
    main()
