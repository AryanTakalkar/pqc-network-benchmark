# Changelog

## pqc_benchmark_fixed.py (current version, used to generate the data in this repository)

Fixes relative to an earlier internal draft of the benchmark harness:

1. **RSA-2048 / ECDSA-256 were never actually computed.** The earlier draft's
   implementation-setup routine only wired up real cryptographic objects for
   the Kyber*/Dilithium* algorithm names; the two classical algorithms fell
   through to a `time.sleep(hardcoded_constant)` stand-in instead of running
   real RSA/ECDSA operations. Fixed by adding a real classical-crypto code
   path using the `cryptography` library's `rsa`/`ec` primitives, timed with
   `time.perf_counter()` exactly like the PQC path.
2. **Success/failure was decoupled from algorithm identity.** Only the
   packet-loss random draw could produce a `success=False` row; the
   per-algorithm `success` field carried no real signal about cryptographic
   correctness. This is unchanged in the current version (the field still
   only reflects packet loss, not decryption/verification failure), and the
   paper does not draw algorithm-level conclusions from this field —
   `success`/`success_pct` in Table 4 should be read purely as a network
   packet-loss indicator, not as a cryptographic-correctness measure.
3. **Signature timing was inconsistent with KEM timing.** The PQC signature
   path originally timed only `verify()`, while the KEM path timed
   encapsulation and decapsulation together. Fixed so signature operations
   time `sign()` + `verify()` together, matching the KEM convention (and
   matching the classical RSA/ECDSA path, which also times sign+verify
   together).

All data in `data/` was generated with the fixed script above; no data in
this repository was generated with the earlier, buggy version.
