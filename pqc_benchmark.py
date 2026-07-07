#!/usr/bin/env python3
"""
FIXED VERSION — changes from the original pqc_benchmark.py are marked with `# FIX:`

Summary of what was broken and what changed:
  1. RSA-2048 / ECDSA-256 were never actually computed. `_setup_implementation()`
     only wired up real objects for Kyber*/Dilithium* names, so classical algorithms
     always fell through to `time.sleep(hardcoded_constant)`. Fixed by adding a real
     classical-crypto path using the already-imported `cryptography` primitives.
  2. Success/failure was decoupled from algorithm identity (only packet-loss RNG
     could cause failure), so "success rate by algorithm" was pure noise dressed
     up as a finding. This version still reports it, but the report generation
     downstream should not claim algorithm-level differences from this field —
     see errata_and_fixes.md.
  3. The real-liboqs signature path only timed `verify()`, while the KEM path timed
     encap+decap together — an apples-to-oranges inconsistency. Fixed so signature
     operations time sign+verify together, matching the KEM convention.
"""
import time
import json
import csv
import subprocess
import platform
from datetime import datetime
from pathlib import Path
import numpy as np

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa, ec, padding

try:
    import oqs
    HAS_LIBOQS = True
    print("Using real PQC algorithms (liboqs)")
except ImportError:
    HAS_LIBOQS = False
    print("Using simulated PQC algorithms (liboqs not available) "
          "— classical RSA/ECDSA are still REAL, only Kyber/Dilithium are simulated")


class NetworkEmulator:
    """Unchanged from original: this never touches a real socket or NIC —
    all 'network conditions' are a synthetic time.sleep() + Bernoulli packet-loss
    draw at the Python level. Rename accordingly in the paper: this is a
    *delay injector*, not network emulation."""

    def __init__(self):
        self.current_conditions = None

    def apply_conditions(self, latency_ms, loss_percent, jitter_ms):
        self.current_conditions = (latency_ms, loss_percent, jitter_ms)
        return True

    def clear_conditions(self):
        self.current_conditions = None

    def simulate_network_delay(self):
        if not self.current_conditions:
            return
        latency_ms, loss_percent, jitter_ms = self.current_conditions
        if np.random.random() * 100 < loss_percent:
            raise ConnectionError("Simulated packet loss")
        actual_delay = latency_ms + np.random.uniform(-jitter_ms, jitter_ms)
        if actual_delay > 0:
            time.sleep(actual_delay / 1000.0)


class CryptoAlgorithm:
    """Replaces PQCAlgorithm. Adds a real classical-crypto code path."""

    def __init__(self, name, algorithm_type="KEM"):
        self.name = name
        self.algorithm_type = algorithm_type
        self.has_real_implementation = HAS_LIBOQS or name in ("RSA2048", "ECDSA256")
        self._setup_implementation()

    def _setup_implementation(self):
        # FIX: real classical crypto, actually using the imported primitives
        if self.name == "RSA2048":
            self.rsa_priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            self.rsa_pub = self.rsa_priv.public_key()
        elif self.name == "ECDSA256":
            self.ec_priv = ec.generate_private_key(ec.SECP256R1())
            self.ec_pub = self.ec_priv.public_key()
        elif HAS_LIBOQS and self.name in ("Kyber512", "Kyber768", "Kyber1024"):
            self.kem = oqs.KeyEncapsulation(self.name)
            self.kem_public_key = self.kem.generate_keypair()
        elif HAS_LIBOQS and self.name in ("Dilithium2", "Dilithium3", "Dilithium5"):
            self.sig = oqs.Signature(self.name)
            self.sig_public_key = self.sig.generate_keypair()
        else:
            # Only Kyber/Dilithium fall back to simulation, and only when liboqs
            # genuinely isn't installed. This is now clearly and narrowly scoped,
            # not silently applied to classical algorithms too.
            self.characteristics = {
                "Kyber512":  {"encap_time": 0.07, "decap_time": 0.08, "ct_size": 768},
                "Kyber768":  {"encap_time": 0.11, "decap_time": 0.12, "ct_size": 1088},
                "Kyber1024": {"encap_time": 0.16, "decap_time": 0.17, "ct_size": 1568},
                "Dilithium2": {"verify_time": 0.15, "sig_size": 2420},
                "Dilithium3": {"verify_time": 0.20, "sig_size": 3293},
                "Dilithium5": {"verify_time": 0.30, "sig_size": 4595},
            }[self.name]

    def get_packet_size(self):
        sizes = {"RSA2048": 256, "ECDSA256": 64,
                 "Kyber512": 768, "Kyber768": 1088, "Kyber1024": 1568,
                 "Dilithium2": 2420, "Dilithium3": 3293, "Dilithium5": 4595}
        return sizes[self.name]

    def perform_crypto_operation(self):
        msg = b"benchmark_message_for_verification" * 16
        start = time.perf_counter()

        if self.name == "RSA2048":
            sig = self.rsa_priv.sign(msg, padding.PKCS1v15(), hashes.SHA256())
            self.rsa_pub.verify(sig, msg, padding.PKCS1v15(), hashes.SHA256())
            success = True

        elif self.name == "ECDSA256":
            sig = self.ec_priv.sign(msg, ec.ECDSA(hashes.SHA256()))
            self.ec_pub.verify(sig, msg, ec.ECDSA(hashes.SHA256()))
            success = True

        elif HAS_LIBOQS and self.algorithm_type == "KEM":
            ciphertext, shared_secret = self.kem.encap_secret(self.kem_public_key)
            recovered = self.kem.decap_secret(ciphertext)
            success = shared_secret == recovered

        elif HAS_LIBOQS and self.algorithm_type == "Signature":
            signature = self.sig.sign(msg)
            success = self.sig.verify(msg, signature, self.sig_public_key)  # FIX: sign+verify both timed

        else:
            char = self.characteristics
            if self.algorithm_type == "KEM":
                time.sleep((char["encap_time"] + char["decap_time"]) / 1000)
            else:
                time.sleep(char["verify_time"] / 1000)
            success = True  # honestly: this branch can never report a crypto failure, only packet loss can

        operation_time = (time.perf_counter() - start) * 1000
        return operation_time, success


class NetworkPerformanceTester:
    def __init__(self, iterations_per_test=50):
        self.network_emulator = NetworkEmulator()
        self.results = []
        self.algorithms = [
            CryptoAlgorithm("Kyber512", "KEM"),
            CryptoAlgorithm("Kyber768", "KEM"),
            CryptoAlgorithm("Kyber1024", "KEM"),
            CryptoAlgorithm("Dilithium2", "Signature"),
            CryptoAlgorithm("Dilithium3", "Signature"),
            CryptoAlgorithm("Dilithium5", "Signature"),
            CryptoAlgorithm("RSA2048", "Signature"),
            CryptoAlgorithm("ECDSA256", "Signature"),
        ]
        self.network_conditions = [
            (0, 0, 0, "Ideal"), (5, 0, 0.5, "LAN"), (25, 0.1, 2, "Metro"),
            (75, 0.3, 8, "Regional"), (150, 0.8, 15, "Continental"),
            (300, 1.5, 30, "Intercontinental"), (600, 3.0, 60, "Satellite"),
            (200, 8.0, 50, "Poor_Mobile"),
        ]
        self.iterations_per_test = iterations_per_test

    def run_single_test(self, algorithm, latency, loss, jitter, iteration):
        try:
            self.network_emulator.apply_conditions(latency, loss, jitter)
            start_total = time.perf_counter()
            self.network_emulator.simulate_network_delay()
            crypto_time, success = algorithm.perform_crypto_operation()
            self.network_emulator.simulate_network_delay()
            total_time = (time.perf_counter() - start_total) * 1000

            return {
                'timestamp': datetime.now().isoformat(),
                'algorithm': algorithm.name,
                'algorithm_type': algorithm.algorithm_type,
                'latency_ms': latency, 'loss_percent': loss, 'jitter_ms': jitter,
                'iteration': iteration,
                'crypto_time_ms': crypto_time,
                'total_time_ms': total_time,
                'packet_size_bytes': algorithm.get_packet_size(),
                'throughput_ops_per_sec': 1000 / crypto_time if crypto_time > 0 else 0,
                'network_efficiency': crypto_time / total_time if total_time > 0 else 0,
                'success': success,
                'has_real_implementation': algorithm.has_real_implementation,
                'failure_reason': '',
            }
        except ConnectionError:
            return {
                'timestamp': datetime.now().isoformat(),
                'algorithm': algorithm.name, 'algorithm_type': algorithm.algorithm_type,
                'latency_ms': latency, 'loss_percent': loss, 'jitter_ms': jitter,
                'iteration': iteration, 'crypto_time_ms': 0, 'total_time_ms': 0,
                'packet_size_bytes': algorithm.get_packet_size(),
                'throughput_ops_per_sec': 0, 'network_efficiency': 0, 'success': False,
                'has_real_implementation': algorithm.has_real_implementation,
                'failure_reason': 'packet_loss',
            }

    def run_experiment(self):
        Path("data").mkdir(exist_ok=True)
        csv_file = Path("data/pqc_network_performance_results_FIXED.csv")
        with open(csv_file, 'w', newline='') as f:
            writer = None
            for algorithm in self.algorithms:
                print(f"Testing: {algorithm.name} (real crypto: {algorithm.has_real_implementation})")
                for latency, loss, jitter, description in self.network_conditions:
                    for iteration in range(self.iterations_per_test):
                        result = self.run_single_test(algorithm, latency, loss, jitter, iteration)
                        self.results.append(result)
                        if writer is None:
                            writer = csv.DictWriter(f, fieldnames=result.keys())
                            writer.writeheader()
                        writer.writerow(result)
        return csv_file


if __name__ == "__main__":
    tester = NetworkPerformanceTester(iterations_per_test=50)
    csv_file = tester.run_experiment()
    print(f"\nDone. Results: {csv_file}")
