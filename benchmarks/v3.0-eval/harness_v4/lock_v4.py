#!/usr/bin/env python3
"""Generate cryptographic SHA-256 lockfile (`LOCK.json`) for Sealed Benchmark v4 + Frozen v3 Vault."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

V4_DIR = Path(__file__).resolve().parent
V3_DIR = Path("<prior_v3_root>/benchmark_v3")
V2_DIR = Path("<prior_v3_root>/benchmark_v2")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    v4_files = sorted(
        list(V4_DIR.glob("*.py")) + list((V4_DIR / "fixtures").glob("*.py"))
    )
    v3_frozen_files = [
        V3_DIR / "eval_v3.py",
        V3_DIR / "run_v3.py",
        V3_DIR / "sanitize_v3.py",
        V3_DIR / "PREREGISTRATION.md",
        V2_DIR / "forgetting_models.py",
        V2_DIR / "fixtures" / "open_domain.py",
        V2_DIR / "fixtures" / "econ202.py",
    ]
    lock = {
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "v4_sealed_sha256": {
            str(p.relative_to(V4_DIR)): sha256_file(p) for p in v4_files if p.exists()
        },
        "v3_frozen_vault_sha256": {
            str(p): sha256_file(p) for p in v3_frozen_files if p.exists()
        },
    }
    out = V4_DIR / "LOCK.json"
    out.write_text(json.dumps(lock, indent=2))
    print(f"Wrote {out} with {len(lock['v4_sealed_sha256'])} v4 files + {len(lock['v3_frozen_vault_sha256'])} frozen v3 files.")


if __name__ == "__main__":
    main()
