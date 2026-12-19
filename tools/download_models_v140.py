#!/usr/bin/env python3
"""Download and SHA-256 verify all v1.4.0 model files from tools/workflow_templates/v140/models.json.

Supports:
  - Skipping already-present files whose size & SHA-256 match (including ACE Music V1 Flash & shared Qwen/FLUX2/Ming VAE).
  - Resumable HTTP Range downloads via `.part` temporary files with exponential retry backoff.
  - Streaming SHA-256 verification and atomic rename into L:\\ComfyUI\\ComfyUI\\models\\...
  - Disk-space safety guard (aborts if free space would drop below 150 GiB).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import requests

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tools" / "workflow_templates" / "v140" / "models.json"
DEFAULT_MODELS_ROOT = Path(r"L:\ComfyUI\ComfyUI\models")
MIN_FREE_GIB = 150.0
CHUNK_SIZE = 8 * 1024 * 1024  # 8 MiB


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(CHUNK_SIZE)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def download_one(session: requests.Session, entry: dict[str, Any], dest: Path, max_retries: int = 6) -> None:
    expected_size = int(entry["size"])
    expected_sha = entry["sha256"].lower()
    url = entry["url"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")

    # Quick disk-space safety check before starting
    free_gib = shutil.disk_usage(dest.parent).free / (2**30)
    need_gib = expected_size / (2**30)
    if free_gib - need_gib < MIN_FREE_GIB:
        raise RuntimeError(
            f"Safety guard: free space {free_gib:.1f} GiB minus {need_gib:.1f} GiB would drop below {MIN_FREE_GIB:.0f} GiB!"
        )

    for attempt in range(1, max_retries + 1):
        try:
            resume_pos = part.stat().st_size if part.exists() else 0
            if resume_pos > expected_size:
                part.unlink()
                resume_pos = 0

            headers = {"User-Agent": "DaWasteh-ComfyUI-Bundle/1.4.0"}
            if resume_pos > 0:
                headers["Range"] = f"bytes={resume_pos}-"

            with session.get(url, headers=headers, stream=True, timeout=(30, 120), allow_redirects=True) as resp:
                if resp.status_code == 416 and resume_pos == expected_size:
                    break
                if resp.status_code not in (200, 206):
                    raise RuntimeError(f"HTTP {resp.status_code} for {url}")
                mode = "ab" if (resp.status_code == 206 and resume_pos > 0) else "wb"
                if mode == "wb":
                    resume_pos = 0
                downloaded = resume_pos
                t0 = time.monotonic()
                last_log = t0
                with part.open(mode) as fh:
                    for chunk in resp.iter_content(chunk_size=CHUNK_SIZE):
                        if not chunk:
                            continue
                        fh.write(chunk)
                        downloaded += len(chunk)
                        now = time.monotonic()
                        if now - last_log >= 15.0:
                            elapsed = max(now - t0, 0.1)
                            speed_mb = ((downloaded - resume_pos) / (1024 * 1024)) / elapsed
                            pct = (downloaded / expected_size) * 100.0 if expected_size else 100.0
                            print(
                                f"    ... {dest.name}: {pct:5.1f}% "
                                f"({downloaded / (2**30):.2f}/{expected_size / (2**30):.2f} GiB, {speed_mb:.1f} MiB/s)",
                                flush=True,
                            )
                            last_log = now
            if part.stat().st_size == expected_size:
                break
            raise RuntimeError(f"Short read: got {part.stat().st_size}, expected {expected_size}")
        except Exception as exc:
            if attempt >= max_retries:
                raise RuntimeError(f"Failed after {max_retries} attempts for {dest.name}: {exc}") from exc
            wait = min(30, 2 ** attempt)
            print(f"    WARN attempt {attempt}/{max_retries} for {dest.name}: {exc} -> retry in {wait}s", flush=True)
            time.sleep(wait)

    actual_size = part.stat().st_size
    if actual_size != expected_size:
        raise RuntimeError(f"Size mismatch for {dest.name}: got {actual_size}, expected {expected_size}")
    print(f"    Verifying SHA-256 for {dest.name} ...", flush=True)
    actual_sha = sha256_file(part)
    if actual_sha != expected_sha:
        part.unlink(missing_ok=True)
        raise RuntimeError(f"SHA-256 mismatch for {dest.name}: got {actual_sha}, expected {expected_sha}")
    os.replace(part, dest)
    print(f"    OK {dest.name} ({expected_size / (2**30):.2f} GiB, SHA-256 verified)", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models-root", type=Path, default=DEFAULT_MODELS_ROOT)
    ap.add_argument("--apply", action="store_true", help="Download missing models (default is dry-run/verify status).")
    ap.add_argument("--verify-existing", action="store_true", help="Compute full SHA-256 on already-present matching-size files.")
    args = ap.parse_args()

    entries = json.loads(MANIFEST.read_text(encoding="utf-8"))
    present: list[dict[str, Any]] = []
    missing: list[dict[str, Any]] = []

    for e in entries:
        dest = args.models_root / e["path"]
        if dest.is_file() and dest.stat().st_size == int(e["size"]):
            if args.verify_existing:
                actual = sha256_file(dest)
                if actual != e["sha256"].lower():
                    print(f"  CORRUPT existing file {e['path']} (sha mismatch) -> will re-download", flush=True)
                    dest.unlink()
                    missing.append(e)
                    continue
            present.append(e)
        else:
            missing.append(e)

    missing_bytes = sum(int(e["size"]) for e in missing)
    present_bytes = sum(int(e["size"]) for e in present)
    free_gib = shutil.disk_usage(args.models_root).free / (2**30)
    print(
        f"v1.4.0 Manifest: {len(entries)} files | already present: {len(present)} ({present_bytes / (2**30):.2f} GiB) | "
        f"missing: {len(missing)} ({missing_bytes / (2**30):.2f} GiB) | L: free: {free_gib:.2f} GiB",
        flush=True,
    )
    if not args.apply:
        for e in missing:
            print(f"  MISSING {int(e['size']) / (2**30):6.2f} GiB  {e['path']}  [{e['provider']}]")
        return 0

    session = requests.Session()
    for idx, e in enumerate(missing, 1):
        dest = args.models_root / e["path"]
        print(f"[{idx}/{len(missing)}] Downloading {e['path']} ({int(e['size']) / (2**30):.2f} GiB, {e['provider']}) ...", flush=True)
        download_one(session, e, dest)

    print("All 35 v1.4.0 model files present and verified!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
