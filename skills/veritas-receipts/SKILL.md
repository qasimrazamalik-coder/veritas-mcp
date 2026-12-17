---
name: veritas-receipts
description: Verify a local evidence receipt against an independently approved manifest and exact commit using VERITAS. Use for offline integrity checks, not provenance attestation or executing tests.
---
Use only the approved local root and exact expected commit. Run `python -B veritas.py --root ROOT --commit COMMIT`. Report pass, fail, stale, or missing verbatim. A pass checks consistency, not artifact provenance or correctness.
