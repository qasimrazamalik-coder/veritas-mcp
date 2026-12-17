# VERITAS · Local release evidence verifier

On Linux (Python 3.10+), compare a locally supplied receipt, approved manifest and exact expected commit ID, then verify the listed artifact bytes. This tool does not execute artifacts or commands, read Git state, use the network, or change inputs. A pass certifies only consistency with the approved manifest, not artifact authenticity, test execution, signatures, provenance, or release fitness. Supply the expected commit and approved manifest independently of the untrusted receipt. Use a trusted, stable local directory.

```sh
python -B -m unittest -v
python -B veritas.py --root ./example --commit aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa
```

Both documents have the same schema: an exact lowercase 40- or 64-character Git object ID as `commit`, and a `checks` list containing objects with `id`, root-relative `file`, and lowercase `sha256`. See `example/` for synthetic fixtures. Exit codes: 0 pass, 1 fail (invalid or mismatch), 2 stale (wrong commit), 3 missing (document, ID or artifact). Bounds: 64 KiB per JSON, 32 checks, 4 MiB per artifact, 12 path components. The Linux implementation forbids symlinks within the evidence root and refuses non-regular file reads. It is not a sandbox for an OS-controlled or concurrently modified directory.
