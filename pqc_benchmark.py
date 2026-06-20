#!/usr/bin/env python3
import time
import json
import csv
import subprocess
import platform
import psutil
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.backends import default_backend
import socket
import hashlib

try:
    import oqs
    HAS_LIBOQS = True
    print("✓ Using real PQC algorithms (liboqs)")
except ImportError:
    HAS_LIBOQS = False
    print("⚠ Using simulated PQC algorithms (liboqs not available)")

class NetworkEmulator:
    def __init__(self):
        self.is_linux = platform.system() == "Linux"
        self.current_conditions = None

    def apply_conditions(self, latency_ms, loss_percent, jitter_ms):
        if self.is_linux:
            return self._apply_linux_conditions(latency_ms, loss_percent, jitter_ms)
        else:
            return self._apply_software_conditions(latency_ms, loss_percent, jitter_ms)

    def _apply_linux_conditions(self, latency_ms, loss_percent, jitter_ms):
        try:
            subprocess.run("sudo tc qdisc del dev lo root", shell=True, capture_output=True)
            cmd = f"sudo tc qdisc add dev lo root netem delay {latency_ms}ms {jitter_ms}ms loss {loss_percent}%"
            result = subprocess.run(cmd, shell=True, capture_output=True)
            if result.returncode == 0:
                self.current_conditions = (latency_ms, loss_percent, jitter_ms)
                return True
            else:
                return self._apply_software_conditions(latency_ms, loss_percent, jitter_ms)
        except Exception:
            return self._apply_software_conditions(latency_ms, loss_percent, jitter_ms)

    def _apply_software_conditions(self, latency_ms, loss_percent, jitter_ms):
        self.current_conditions = (latency_ms, loss_percent, jitter_ms)
        return True

    def clear_conditions(self):
        if self.is_linux:
            try:
                subprocess.run("sudo tc qdisc del dev lo root", shell=True, capture_output=True)
            except:
                pass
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

class PQCAlgorithm:
    def __init__(self, name, algorithm_type="KEM"):
        self.name = name
        self.algorithm_type = algorithm_type
        self.has_real_implementation = HAS_LIBOQS
        self._setup_implementation()
        self._setup_simulation()
        self.pre_generate_keys()

    def _setup_implementation(self):
        if HAS_LIBOQS:
            if self.name in ["Kyber512", "Kyber768", "Kyber1024"]:
                self.kem = oqs.KeyEncapsulation(self.name)
            elif self.name in ["Dilithium2", "Dilithium3", "Dilithium5"]:
                self.sig = oqs.Signature(self.name)

    def _setup_simulation(self):
        self.characteristics = {
            "Kyber512": {"key_size": 800, "ct_size": 768, "encap_time": 0.07, "decap_time": 0.08, "network_op": "encap_decap"},
            "Kyber768": {"key_size": 1184, "ct_size": 1088, "encap_time": 0.11, "decap_time": 0.12, "network_op": "encap_decap"},
            "Kyber1024": {"key_size": 1568, "ct_size": 1568, "encap_time": 0.16, "decap_time": 0.17, "network_op": "encap_decap"},
            "Dilithium2": {"key_size": 1312, "sig_size": 2420, "verify_time": 0.15, "network_op": "verify"},
            "Dilithium3": {"key_size": 1952, "sig_size": 3293, "verify_time": 0.20, "network_op": "verify"},
            "Dilithium5": {"key_size": 2592, "sig_size": 4595, "verify_time": 0.30, "network_op": "verify"},
            "RSA2048": {"key_size": 256, "sig_size": 256, "verify_time": 0.05, "network_op": "verify"},
            "ECDSA256": {"key_size": 32, "sig_size": 64, "verify_time": 0.50, "network_op": "verify"}
        }

    def pre_generate_keys(self):
        if self.has_real_implementation and hasattr(self, 'kem'):
            self.public_key = self.kem.generate_keypair()
            self.private_key = self.kem.export_secret_key()
        elif self.has_real_implementation and hasattr(self, 'sig'):
            self.public_key = self.sig.generate_keypair()
            self.private_key = self.sig.export_secret_key()
        else:
            char = self.characteristics.get(self.name, self.characteristics["Kyber512"])
            self.public_key = b"simulated_public_key" + np.random.bytes(char["key_size"])
            self.private_key = b"simulated_private_key" + np.random.bytes(char["key_size"])

    def get_packet_size(self):
        char = self.characteristics.get(self.name, self.characteristics["Kyber512"])
        if self.algorithm_type == "KEM":
            return char.get("ct_size", 768)
        else:
            return char.get("sig_size", 256)

    def perform_network_crypto_operation(self):
        start_time = time.perf_counter()
        
        if self.algorithm_type == "KEM":
            if self.has_real_implementation and hasattr(self, 'kem'):
                ciphertext, shared_secret = self.kem.encap_secret(self.public_key)
                recovered_secret = self.kem.decap_secret(ciphertext)
                success = shared_secret == recovered_secret
            else:
                char = self.characteristics.get(self.name, self.characteristics["Kyber512"])
                time.sleep((char["encap_time"] + char["decap_time"]) / 1000)
                success = True
        else:
            message = b"benchmark_message_for_verification" * 16
            if self.has_real_implementation and hasattr(self, 'sig'):
                signature = self.sig.sign(message)
                verify_start = time.perf_counter()
                success = self.sig.verify(message, signature, self.public_key)
                return (time.perf_counter() - verify_start) * 1000, success
            else:
                char = self.characteristics.get(self.name, self.characteristics["Dilithium2"])
                time.sleep(char["verify_time"] / 1000)
                success = True

        operation_time = (time.perf_counter() - start_time) * 1000
        return operation_time, success

class NetworkPerformanceTester:
    def __init__(self):
        self.network_emulator = NetworkEmulator()
        self.results = []
        self.start_time = None
        self.algorithms = [
            PQCAlgorithm("Kyber512", "KEM"),
            PQCAlgorithm("Kyber768", "KEM"),
            PQCAlgorithm("Kyber1024", "KEM"),
            PQCAlgorithm("Dilithium2", "Signature"),
            PQCAlgorithm("Dilithium3", "Signature"),
            PQCAlgorithm("Dilithium5", "Signature"),
            PQCAlgorithm("RSA2048", "Signature"),
            PQCAlgorithm("ECDSA256", "Signature")
        ]
        
        self.network_conditions = [
            (0, 0, 0, "Ideal"),
            (5, 0, 0.5, "LAN"),
            (25, 0.1, 2, "Metro"),
            (75, 0.3, 8, "Regional"),
            (150, 0.8, 15, "Continental"),
            (300, 1.5, 30, "Intercontinental"),
            (600, 3.0, 60, "Satellite"),
            (200, 8.0, 50, "Poor_Mobile")
        ]
        self.iterations_per_test = 50

    def run_single_test(self, algorithm, latency, loss, jitter, iteration):
        try:
            self.network_emulator.apply_conditions(latency, loss, jitter)
            cpu_before = psutil.cpu_percent(interval=None)
            process = psutil.Process()
            memory_before = process.memory_info().rss / 1024 / 1024
            
            start_total = time.perf_counter()
            self.network_emulator.simulate_network_delay()
            crypto_time, success = algorithm.perform_network_crypto_operation()
            self.network_emulator.simulate_network_delay()
            total_time = (time.perf_counter() - start_total) * 1000
            
            cpu_after = psutil.cpu_percent(interval=None)
            memory_after = process.memory_info().rss / 1024 / 1024
            
            return {
                'timestamp': datetime.now().isoformat(),
                'algorithm': algorithm.name,
                'algorithm_type': algorithm.algorithm_type,
                'latency_ms': latency,
                'loss_percent': loss,
                'jitter_ms': jitter,
                'iteration': iteration,
                'crypto_time_ms': crypto_time,
                'total_time_ms': total_time,
                'packet_size_bytes': algorithm.get_packet_size(),
                'throughput_ops_per_sec': 1000 / crypto_time if crypto_time > 0 else 0,
                'network_efficiency': crypto_time / total_time if total_time > 0 else 0,
                'success': success,
                'cpu_usage_before': cpu_before,
                'cpu_usage_after': cpu_after,
                'memory_usage_before': memory_before,
                'memory_usage_after': memory_after,
                'has_real_implementation': algorithm.has_real_implementation,
                'failure_reason': ''
            }
        except ConnectionError:
            return {
                'timestamp': datetime.now().isoformat(),
                'algorithm': algorithm.name,
                'algorithm_type': algorithm.algorithm_type,
                'latency_ms': latency,
                'loss_percent': loss,
                'jitter_ms': jitter,
                'iteration': iteration,
                'crypto_time_ms': 0,
                'total_time_ms': 0,
                'packet_size_bytes': algorithm.get_packet_size(),
                'throughput_ops_per_sec': 0,
                'network_efficiency': 0,
                'success': False,
                'cpu_usage_before': 0,
                'cpu_usage_after': 0,
                'memory_usage_before': 0,
                'memory_usage_after': 0,
                'has_real_implementation': algorithm.has_real_implementation,
                'failure_reason': 'packet_loss'
            }
        except Exception as e:
            return None

    def run_experiment(self):
        print("=== PQC Network Performance Benchmark ===")
        total_tests = len(self.algorithms) * len(self.network_conditions) * self.iterations_per_test
        print(f"Total tests: {total_tests}")
        print(f"Estimated time: {total_tests * 0.05 / 60:.1f} minutes\n")
        
        self.start_time = time.time()
        test_count = 0
        
        Path("data").mkdir(exist_ok=True)
        csv_file = Path("data/pqc_network_performance_results.csv")
        
        with open(csv_file, 'w', newline='') as f:
            writer = None
            
            for algorithm in self.algorithms:
                print(f"\nTesting: {algorithm.name}")
                
                for latency, loss, jitter, description in self.network_conditions:
                    print(f"  {description}: {latency}ms/{loss}%/{jitter}ms", end="")
                    
                    condition_results = []
                    for iteration in range(self.iterations_per_test):
                        test_count += 1
                        result = self.run_single_test(algorithm, latency, loss, jitter, iteration)
                        
                        if result:
                            self.results.append(result)
                            condition_results.append(result)
                            
                            if writer is None:
                                writer = csv.DictWriter(f, fieldnames=result.keys())
                                writer.writeheader()
                            writer.writerow(result)
                            f.flush()
                    
                    success_rate = sum(1 for r in condition_results if r['success']) / len(condition_results) * 100
                    avg_throughput = np.mean([r['throughput_ops_per_sec'] for r in condition_results if r['success']])
                    print(f" - {success_rate:.0f}% success, {avg_throughput:.0f} ops/sec")
                    
                    if test_count % 200 == 0:
                        elapsed = time.time() - self.start_time
                        progress = test_count / total_tests * 100
                        eta = (elapsed / test_count) * (total_tests - test_count)
                        print(f"    Progress: {progress:.1f}% - ETA: {eta/60:.1f} min")

        self.network_emulator.clear_conditions()
        self.save_results()
        
        elapsed = time.time() - self.start_time
        successful_tests = sum(1 for r in self.results if r['success'])
        success_rate = successful_tests / len(self.results) * 100
        
        print(f"\n✓ Experiment completed in {elapsed/60:.1f} minutes")
        print(f"✓ Results saved to: {csv_file}")
        print(f"✓ Total tests: {len(self.results)}")
        print(f"✓ Successful tests: {successful_tests} ({success_rate:.1f}%)")
        
        return csv_file

    def save_results(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        json_file = f"data/pqc_results_{timestamp}.json"
        
        with open(json_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        df = pd.DataFrame(self.results)
        df.to_pickle(f"data/pqc_results_{timestamp}.pkl")
        
        summary_stats = {}
        for alg in set(r['algorithm'] for r in self.results):
            alg_results = [r for r in self.results if r['algorithm'] == alg and r['success']]
            if alg_results:
                summary_stats[alg] = {
                    'avg_crypto_time_ms': np.mean([r['crypto_time_ms'] for r in alg_results]),
                    'avg_throughput_ops_per_sec': np.mean([r['throughput_ops_per_sec'] for r in alg_results]),
                    'packet_size_bytes': alg_results[0]['packet_size_bytes'],
                    'success_rate': len(alg_results) / len([r for r in self.results if r['algorithm'] == alg]) * 100
                }
        
        with open(f"data/pqc_summary_{timestamp}.json", 'w') as f:
            json.dump(summary_stats, f, indent=2)

def main():
    print("PQC Network Performance Benchmark")
    print("This comprehensive test measures network-relevant cryptographic operations.")
    
    if input("Start experiment? (y/n): ").lower() != 'y':
        print("Cancelled.")
        return
    
    tester = NetworkPerformanceTester()
    
    try:
        results_file = tester.run_experiment()
        print(f"\n🎉 Benchmark completed successfully!")
        print(f"Data file: {results_file}")
        print("Next: Run analysis script to generate performance reports")
        
    except KeyboardInterrupt:
        print("\n⚠ Interrupted by user")
        if tester.results:
            tester.save_results()
            print("Partial results saved")
            
    except Exception as e:
        print(f"\n✗ Error: {e}")
        if tester.results:
            tester.save_results()
            print("Partial results saved")
            
    finally:
        tester.network_emulator.clear_conditions()

if __name__ == "__main__":
    main()