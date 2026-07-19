#!/usr/bin/env python3
"""
generate_baseline.py

Produces the flat, no-network-delay baseline dataset used in Table 3 / Section 5.1
of the paper (real_crypto_times_3200.csv: N=400 trials per algorithm, 8 algorithms,
3200 rows total).

This reuses the exact same CryptoAlgorithm class and perform_crypto_operation()
method from pqc_benchmark_fixed.py, so the classical (RSA-2048, ECDSA-256) and
PQC (Kyber/Dilithium via liboqs) code paths are identical to the ones used to
produce real_network_crossed_384.csv — only the network-delay injection step is
skipped here, isolating pure cryptographic compute time.

Usage:
    python3 generate_baseline.py [--trials 400] [--out data/real_crypto_times_3200.csv]
"""
import argparse
import csv
from pathlib import Path

from pqc_benchmark_fixed import CryptoAlgorithm


def run(trials_per_algorithm: int, out_path: Path):
    algorithms = [
        CryptoAlgorithm("Kyber512", "KEM"),
        CryptoAlgorithm("Kyber768", "KEM"),
        CryptoAlgorithm("Kyber1024", "KEM"),
        CryptoAlgorithm("Dilithium2", "Signature"),
        CryptoAlgorithm("Dilithium3", "Signature"),
        CryptoAlgorithm("Dilithium5", "Signature"),
        CryptoAlgorithm("RSA2048", "Signature"),
        CryptoAlgorithm("ECDSA256", "Signature"),
    ]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["algorithm", "trial", "crypto_time_ms", "throughput_ops_per_sec"])
        for algorithm in algorithms:
            print(f"Running {trials_per_algorithm} trials: {algorithm.name} "
                  f"(real crypto: {algorithm.has_real_implementation})")
            for trial in range(trials_per_algorithm):
                crypto_time_ms, _success = algorithm.perform_crypto_operation()
                throughput = 1000.0 / crypto_time_ms if crypto_time_ms > 0 else 0.0
                writer.writerow([algorithm.name, trial, crypto_time_ms, throughput])

    print(f"\nDone. Wrote {trials_per_algorithm * len(algorithms)} rows to {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=400)
    parser.add_argument("--out", type=str, default="data/real_crypto_times_3200.csv")
    args = parser.parse_args()
    run(args.trials, Path(args.out))
