# PQC Network Performance Benchmark

Empirical benchmark comparing the network-layer performance of post-quantum
cryptographic (PQC) algorithms against classical algorithms (RSA, ECDSA)
across simulated network conditions ranging from ideal LAN to satellite-grade
latency and packet loss.

Two scripts make up the pipeline: `pqc_benchmark.py` runs the experiment and
collects raw timing data, and `analyze_results.py` consumes that data to
produce statistical tests, publication-ready plots, LaTeX tables, and a
written report.

## What it measures

8 algorithms are benchmarked under 8 network conditions, 50 iterations each
(3,200 measurements total):

**Algorithms**
| Category | Algorithms |
|---|---|
| PQC — Key Encapsulation | Kyber512, Kyber768, Kyber1024 |
| PQC — Signature | Dilithium2, Dilithium3, Dilithium5 |
| Classical — Signature | RSA2048, ECDSA256 |

**Network conditions** (latency / packet loss / jitter)
| Condition | Latency | Loss | Jitter |
|---|---|---|---|
| Ideal | 0 ms | 0% | 0 ms |
| LAN | 5 ms | 0% | 0.5 ms |
| Metro | 25 ms | 0.1% | 2 ms |
| Regional | 75 ms | 0.3% | 8 ms |
| Continental | 150 ms | 0.8% | 15 ms |
| Intercontinental | 300 ms | 1.5% | 30 ms |
| Satellite | 600 ms | 3.0% | 60 ms |
| Poor Mobile | 200 ms | 8.0% | 50 ms |

For each combination, the benchmark records crypto operation time, total
time (including simulated network delay), throughput, packet size, CPU/memory
usage, and success/failure (including simulated packet loss).

## How the benchmark runs

`pqc_benchmark.py` will use real PQC implementations via
[liboqs](https://github.com/open-quantum-safe/liboqs) if it's installed,
and prints which mode it's using on startup:

```
✓ Using real PQC algorithms (liboqs)
```
or
```
⚠ Using simulated PQC algorithms (liboqs not available)
```

In simulation mode, operation timing is drawn from published characteristic
values for each algorithm rather than measured directly — useful for
prototyping the pipeline or running on a machine without liboqs, but **not**
a substitute for real measurements in a final dataset.

Network conditions are applied two ways:
- **Linux with `sudo`**: uses real `tc netem` traffic shaping on the loopback
  interface for genuine OS-level delay/loss/jitter.
- **Everything else (or if `tc` fails)**: falls back to software-simulated
  delay using `time.sleep()` and randomized loss, automatically and silently.

## Setup

### 1. Clone and install Python dependencies

```bash
git clone https://github.com/AryanTakalkar/<repo-name>.git
cd <repo-name>
python3 -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. (Optional) Install liboqs for real PQC algorithms

Without this, the benchmark runs in simulation mode using published timing
characteristics — fully functional, but not measuring real cryptographic
operations. To get real Kyber/Dilithium measurements:

```bash
# Build liboqs (C library) — see https://github.com/open-quantum-safe/liboqs
# for full platform-specific instructions, summarized here for Linux/macOS:
git clone --depth=1 https://github.com/open-quantum-safe/liboqs.git
cmake -S liboqs -B liboqs/build -DBUILD_SHARED_LIBS=ON
cmake --build liboqs/build --parallel
sudo cmake --install liboqs/build

# Then install the Python bindings
pip install git+https://github.com/open-quantum-safe/liboqs-python.git
```

### 3. (Optional) Enable real network shaping on Linux

The benchmark will attempt this automatically if you're on Linux and run it
with permissions to use `sudo`. No setup needed beyond having `tc` available
(part of `iproute2`, present on most distributions by default). If `sudo`
isn't available, it silently falls back to software-simulated delay — the
experiment still runs, just without OS-level traffic shaping.

## Usage

### Run the benchmark

```bash
python3 pqc_benchmark.py
```

You'll be prompted to confirm before it starts (it runs all 3,200 tests,
which takes a few minutes depending on hardware). Progress and an ETA print
every 200 tests. Results write incrementally to CSV as the run progresses,
so a partial run is still usable if interrupted — `Ctrl+C` triggers a
graceful save of whatever completed so far.

### Run the analysis

```bash
python3 analyze_results.py
```

Reads the most recent `data/pqc_network_performance_results.csv`, runs
statistical tests (Kruskal-Wallis across algorithms and network conditions,
Mann-Whitney U for PQC vs. classical, Pearson correlation for
latency/loss vs. timing), generates four publication-ready plots, LaTeX
tables, and a Markdown research report summarizing all of the above.

## Project structure

```
.
├── pqc_benchmark.py        # Experiment runner — generates raw data
├── analyze_results.py      # Statistical analysis + report generator
├── requirements.txt
├── README.md
├── data/                            # created on first benchmark run
│   ├── pqc_network_performance_results.csv
│   ├── pqc_results_<timestamp>.json
│   └── pqc_results_<timestamp>.pkl
└── analysis_results/                # created on first analysis run
    ├── algorithm_summary_<timestamp>.json
    ├── network_summary_<timestamp>.json
    ├── statistical_analysis_<timestamp>.json
    ├── latex_tables_<timestamp>.tex
    ├── research_report_<timestamp>.md
    ├── pqc_performance_overview_<timestamp>.png
    ├── network_condition_heatmap_<timestamp>.png
    ├── success_rate_analysis_<timestamp>.png
    └── network_efficiency_analysis_<timestamp>.png
```

`data/` and `analysis_results/` are generated at runtime and are not
included in the repo — see `.gitignore`.

## Statistical methodology

- **Kruskal-Wallis H-test** — non-parametric test for whether crypto
  operation time differs significantly across algorithms, and separately
  across network conditions (used instead of ANOVA since timing
  distributions are not assumed normal).
- **Mann-Whitney U test** — two-sided comparison of PQC algorithms as a
  group against classical algorithms (RSA2048, ECDSA256) as a group.
- **Pearson correlation** — relationship between latency/packet loss and
  measured operation/total time.

## Notes on data quality

- Results from simulation mode (no liboqs) reflect published timing
  characteristics, not direct measurement — clearly flagged per-row via the
  `has_real_implementation` column in the output CSV, so simulated and real
  runs can be filtered or compared explicitly rather than silently mixed.
- CPU/memory usage columns are captured via `psutil` around each operation
  and are most meaningful as relative comparisons across conditions on the
  same machine, not as absolute benchmarks across different hardware.

## License

MIT
