# Data and Code — Network Performance Analysis of Post-Quantum Cryptographic Algorithms

This repository contains the raw data, benchmark implementation, and analysis
script underlying the paper *"Network Performance Analysis of Post-Quantum
Cryptographic Algorithms Under Heterogeneous Network Conditions"* (Takalkar,
Bharambe, Bharambe).

## Contents

```
data/
  real_crypto_times_3200.csv       Table 3 dataset: N=400 trials/algorithm,
                                    8 algorithms, no network delay injected
                                    (pure cryptographic compute time).
  real_network_crossed_384.csv     Table 4 dataset: N=48 trials per
                                    (algorithm x network-condition) pair,
                                    8 algorithms x 8 conditions.
code/
  pqc_benchmark_fixed.py           Benchmark harness. Real RSA-2048 / ECDSA-256
                                    via the Python `cryptography` library;
                                    real Kyber/Dilithium via liboqs when
                                    installed. Produces the network-crossed
                                    dataset (real_network_crossed_384.csv).
  generate_baseline.py             Companion script that reuses the same
                                    CryptoAlgorithm class with no network delay
                                    to produce the flat baseline dataset
                                    (real_crypto_times_3200.csv).
  analysis.py                      Reproduces every number in Tables 3-4 and
                                    every statistical test reported in the
                                    Results section directly from the CSVs.
CHANGELOG.md                       What was wrong in the original benchmark
                                    script and what was fixed, for transparency.
```

## Environment used to generate this data

- OS: Linux (single core visible to the benchmark process)
- Python: 3.11+
- `cryptography` >= 43
- `liboqs` core v0.16.0-rc1 (built from source, `OQS_MINIMAL_BUILD` restricted
  to Kyber512/768/1024 and Dilithium2/3/5) with `liboqs-python` v0.15.0
  bindings. Note the version skew between core and bindings — see the paper's
  Limitations section.

## Reproducing the paper's numbers

```bash
pip install pandas scipy
python3 code/analysis.py
```

This prints Table 3, Table 4, and all five statistical tests (Kruskal-Wallis
x2, Mann-Whitney U, Pearson, Spearman) directly from the CSVs in `data/`.

## Regenerating the raw data

```bash
pip install cryptography liboqs-python
python3 code/generate_baseline.py --trials 400 --out data/real_crypto_times_3200.csv
python3 code/pqc_benchmark_fixed.py   # writes data/pqc_network_performance_results_FIXED.csv
```

Note: `pqc_benchmark_fixed.py`'s `iterations_per_test` defaults to 50; the
384-row dataset in this repository was generated with `iterations_per_test=6`
(8 algorithms x 8 conditions x 6 iterations = 384).

## Citation

If you use this data or code, please cite the paper (full citation to be
added once the DOI is assigned).

## License

Code: MIT License (suggested — set explicitly before publishing the repo).
Data: CC-BY 4.0 (suggested).
