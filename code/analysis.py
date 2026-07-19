#!/usr/bin/env python3
"""
analysis.py

Reproduces every number reported in the paper's Results section (Tables 3 and 4,
and the four statistical tests in Section 5.3) directly from the two raw CSV
files. Run this after generating (or downloading) the two datasets to verify
the manuscript's figures before submission, or to regenerate them if the
underlying benchmark is re-run.

Requires: pandas, scipy
Usage: python3 analysis.py
"""
import pandas as pd
from scipy import stats

PQC = ["Kyber512", "Kyber768", "Kyber1024", "Dilithium2", "Dilithium3", "Dilithium5"]
CLASSICAL = ["RSA2048", "ECDSA256"]


def table3_algorithm_performance(df3200: pd.DataFrame):
    print("=" * 70)
    print("Table 3 — Algorithm Performance Summary (N=400 per algorithm)")
    print("=" * 70)
    summary = df3200.groupby("algorithm")["crypto_time_ms"].agg(
        mean="mean", std="std", median="median", count="count"
    )
    summary["throughput_ops_per_sec"] = 1000.0 / summary["mean"]
    print(summary.round(4).to_string())
    print()


def table4_network_condition_impact(df384: pd.DataFrame):
    print("=" * 70)
    print("Table 4 — Network Condition Impact Analysis (N=48 per condition)")
    print("=" * 70)
    g = df384.groupby("latency_ms").agg(
        mean_total_ms=("total_time_ms", "mean"),
        std_total_ms=("total_time_ms", "std"),
        mean_efficiency=("network_efficiency", "mean"),
        success_rate=("success", "mean"),
    )
    g["success_pct"] = g["success_rate"] * 100
    print(g.round(4).to_string())
    print()


def statistical_tests(df3200: pd.DataFrame, df384: pd.DataFrame):
    print("=" * 70)
    print("Statistical Analysis Results")
    print("=" * 70)

    # Algorithm differences (Kruskal-Wallis, N=3200 dataset)
    groups = [g["crypto_time_ms"].values for _, g in df3200.groupby("algorithm")]
    h, p = stats.kruskal(*groups)
    print(f"Algorithm differences (Kruskal-Wallis): H={h:.2f}, p={p:.3e}")

    # Network condition impact (Kruskal-Wallis, N=384 dataset)
    groups2 = [g["total_time_ms"].values for _, g in df384.groupby("latency_ms")]
    h2, p2 = stats.kruskal(*groups2)
    print(f"Network condition impact (Kruskal-Wallis): H={h2:.2f}, p={p2:.3e}")

    # PQC vs classical (Mann-Whitney U, N=3200 dataset)
    pqc = df3200[df3200["algorithm"].isin(PQC)]["crypto_time_ms"]
    classical = df3200[df3200["algorithm"].isin(CLASSICAL)]["crypto_time_ms"]
    u, p3 = stats.mannwhitneyu(pqc, classical, alternative="two-sided")
    print(f"PQC vs classical (Mann-Whitney U): U={u:.1f}, p={p3:.3e}, "
          f"PQC mean={pqc.mean():.4f} ms, classical mean={classical.mean():.4f} ms, "
          f"ratio={classical.mean()/pqc.mean():.2f}x")

    # Correlation: latency vs crypto time (N=384 dataset)
    r, p4 = stats.pearsonr(df384["latency_ms"], df384["crypto_time_ms"])
    print(f"Latency vs crypto time (Pearson): r={r:.3f}, p={p4:.3f}")

    # Correlation: packet loss vs total time (N=384 dataset)
    rho, p5 = stats.spearmanr(df384["loss_percent"], df384["total_time_ms"])
    print(f"Packet loss vs total time (Spearman): rho={rho:.3f}, p={p5:.3e}")
    print()


if __name__ == "__main__":
    df3200 = pd.read_csv("data/real_crypto_times_3200.csv")
    df384 = pd.read_csv("data/real_network_crossed_384.csv")

    table3_algorithm_performance(df3200)
    table4_network_condition_impact(df384)
    statistical_tests(df3200, df384)
