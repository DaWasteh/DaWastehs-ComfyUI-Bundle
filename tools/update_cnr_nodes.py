#!/usr/bin/env python3
"""Update Comfy Registry (CNR) custom nodes in ComfyUI/custom_nodes safely without overwriting RDNA4/DirectML pins.

ComfyUI-Manager installs registry packs without a `.git` folder (tracked via `.tracking` and `pyproject.toml`).
This helper queries `https://api.comfy.org/nodes/<pkg>/install`, backs up replaced packs under
`<ComfyUIRoot>/_update_backups/cnr-<timestamp>/`, updates tracked files in place, and re-applies local bundle patches
(such as the Windows DirectShow/MSMF webcam backend patch for `comfyui-kjnodes`).
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import shutil
import subprocess
import sys
import tomllib
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

API_BASE = "https://api.comfy.org"
REPO_ROOT = Path(__file__).resolve().parents[1]
PATCHES_DIR = REPO_ROOT / "tools" / "patches"

# Locally patched or non-registry directories that must not be overwritten from CNR.
EXCLUDED_DIRS = {
    "comfyui-yue2-trainer",
    "comfyui-krea2t-enhancer",
    "krea_training_safety",
    "__pycache__",
}

POST_UPDATE_PATCHES: dict[str, tuple[str, str]] = {
    # dir_name.lower() -> (patch_filename, marker_substring_in_patched_file)
    "comfyui-kjnodes": (
        "ComfyUI-KJNodes-WebcamCaptureCV2-Windows-Backend.patch",
        '["auto", "DirectShow", "Media Foundation"]',
    ),
}


def read_cnr_package(node_dir: Path) -> tuple[str, str] | None:
    """Return (package_id, installed_version) for a CNR-tracked custom node directory, else None."""
    if not node_dir.is_dir():
        return None
    low = node_dir.name.lower()
    if low.startswith("comfyui-dawasteh-") or low in EXCLUDED_DIRS:
        return None
    if (node_dir / ".git").exists():
        return None
    pyproj = node_dir / "pyproject.toml"
    tracking = node_dir / ".tracking"
    if not pyproj.is_file() or not tracking.is_file():
        return None
    try:
        data = tomllib.loads(pyproj.read_text(encoding="utf-8-sig"))
    except Exception:
        return None
    project = data.get("project")
    if not isinstance(project, dict):
        return None
    name = str(project.get("name") or "").strip()
    version = str(project.get("version") or "").strip()
    if not name or not version:
        return None
    return name, version


def fetch_latest_install_info(pkg_id: str, timeout: int = 20) -> dict | None:
    candidates = [pkg_id] if pkg_id == pkg_id.lower() else [pkg_id, pkg_id.lower()]
    for candidate in candidates:
        url = f"{API_BASE}/nodes/{candidate}/install"
        req = urllib.request.Request(url, headers={"User-Agent": "DaWasteh-ComfyUI-Bundle-Updater/1.4"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            continue
    return None


def _normalize_zip_members(zf: zipfile.ZipFile) -> list[tuple[zipfile.ZipInfo, str]]:
    """Strip a single common top-level wrapper folder if every file sits inside it; validate against path traversal."""
    entries: list[tuple[zipfile.ZipInfo, str]] = []
    for info in zf.infolist():
        if info.is_dir():
            continue
        raw = info.filename.replace("\\", "/").lstrip("/")
        parts = [p for p in raw.split("/") if p not in ("", ".")]
        if not parts or any(p == ".." for p in parts):
            raise ValueError(f"Unsafe zip member path: {info.filename!r}")
        entries.append((info, "/".join(parts)))
    if not entries:
        return []
    top_dirs = {rel.split("/", 1)[0] for _, rel in entries if "/" in rel}
    has_root_files = any("/" not in rel for _, rel in entries)
    if not has_root_files and len(top_dirs) == 1:
        prefix = next(iter(top_dirs)) + "/"
        entries = [(info, rel[len(prefix):]) for info, rel in entries if rel.startswith(prefix) and rel != prefix]
    return entries


def _remove_tracked_files(node_dir: Path) -> None:
    tracking = node_dir / ".tracking"
    if not tracking.is_file():
        return
    base = node_dir.resolve()
    for line in tracking.read_text(encoding="utf-8", errors="ignore").splitlines():
        rel = line.strip().replace("\\", "/")
        if not rel or rel.startswith("#"):
            continue
        target = (node_dir / rel).resolve()
        try:
            target.relative_to(base)
        except ValueError:
            continue
        if target.is_file():
            target.unlink()
    # Clean up now-empty directories inside node_dir.
    for path in sorted(node_dir.rglob("*"), reverse=True):
        if path.is_dir() and not any(path.iterdir()):
            try:
                path.rmdir()
            except OSError:
                pass


def _apply_post_patch(node_dir: Path, patches_dir: Path) -> str | None:
    spec = POST_UPDATE_PATCHES.get(node_dir.name.lower())
    if spec is None:
        return None
    patch_name, marker = spec
    patch_file = patches_dir / patch_name
    if not patch_file.is_file():
        raise FileNotFoundError(f"Expected bundle patch missing: {patch_file}")
    # Check if already present in any target python file mentioned in the patch.
    target_rel = None
    for line in patch_file.read_text(encoding="utf-8").splitlines():
        if line.startswith("+++ b/"):
            target_rel = line[6:].strip()
            break
    if target_rel:
        target_file = node_dir / target_rel
        if target_file.is_file() and marker in target_file.read_text(encoding="utf-8", errors="ignore"):
            return f"patch already present ({patch_name})"
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(node_dir.parent.resolve()))
    res = subprocess.run(
        ["git", "apply", "--ignore-whitespace", "--whitespace=nowarn", str(patch_file)],
        cwd=str(node_dir),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if res.returncode != 0:
        raise RuntimeError(
            f"Failed to apply {patch_name} to {node_dir}:\n{res.stderr or res.stdout}"
        )
    return f"re-applied {patch_name}"


def update_package(
    node_dir: Path,
    download_url: str,
    backup_root: Path,
    patches_dir: Path,
) -> str | None:
    req = urllib.request.Request(download_url, headers={"User-Agent": "DaWasteh-ComfyUI-Bundle-Updater/1.4"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        payload = resp.read()
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        entries = _normalize_zip_members(zf)
        if not entries:
            raise RuntimeError(f"Empty archive from {download_url}")
        backup_dir = backup_root / node_dir.name
        backup_dir.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(node_dir, backup_dir, dirs_exist_ok=True)
        _remove_tracked_files(node_dir)
        base = node_dir.resolve()
        written: list[str] = []
        for info, rel in entries:
            dest = (node_dir / rel).resolve()
            dest.relative_to(base)  # defense-in-depth
            dest.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, dest.open("wb") as out:
                shutil.copyfileobj(src, out)
            written.append(rel)
    (node_dir / ".tracking").write_text("\n".join(sorted(set(written))) + "\n", encoding="utf-8")
    return _apply_post_patch(node_dir, patches_dir)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comfy-root", type=Path, default=Path(r"L:\ComfyUI"))
    parser.add_argument("--patches-dir", type=Path, default=PATCHES_DIR)
    parser.add_argument("--only", default="", help="Comma-separated directory or package names to inspect/update")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Report available CNR updates without modifying files")
    mode.add_argument("--apply", action="store_true", help="Download and apply CNR updates")
    args = parser.parse_args(argv)

    custom_nodes = args.comfy_root / "ComfyUI" / "custom_nodes"
    if not custom_nodes.is_dir():
        print(f"ERROR: custom_nodes directory not found: {custom_nodes}", file=sys.stderr)
        return 1

    only_filter = {item.strip().lower() for item in args.only.split(",") if item.strip()}
    apply_changes = bool(args.apply and not args.dry_run)
    timestamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_root = args.comfy_root / "_update_backups" / f"cnr-{timestamp}"

    checked = 0
    outdated = 0
    updated = 0
    failures: list[str] = []

    for node_dir in sorted(custom_nodes.iterdir()):
        info = read_cnr_package(node_dir)
        if info is None:
            continue
        pkg_id, inst_ver = info
        if only_filter and node_dir.name.lower() not in only_filter and pkg_id.lower() not in only_filter:
            continue
        checked += 1
        latest = fetch_latest_install_info(pkg_id)
        if not latest:
            print(f"  [SKIP] {node_dir.name} ({pkg_id} {inst_ver}): registry lookup unavailable")
            continue
        latest_ver = str(latest.get("version") or "").strip()
        download_url = str(latest.get("downloadUrl") or "").strip()
        if not latest_ver or latest_ver == inst_ver:
            if apply_changes and node_dir.name.lower() in POST_UPDATE_PATCHES:
                try:
                    patch_note = _apply_post_patch(node_dir, args.patches_dir)
                    if patch_note and patch_note.startswith("re-applied"):
                        print(f"  [PATCH]  {node_dir.name}: {patch_note}")
                except Exception as exc:
                    failures.append(f"{node_dir.name}: {exc}")
                    print(f"  [ERROR]  {node_dir.name}: {exc}", file=sys.stderr)
            continue
        outdated += 1
        if not download_url:
            print(f"  [SKIP] {node_dir.name} ({inst_ver} -> {latest_ver}): no downloadUrl")
            continue
        if not apply_changes:
            print(f"  [DRY-RUN] {node_dir.name}: {inst_ver} -> {latest_ver} ({download_url})")
            continue
        print(f"  [UPDATE] {node_dir.name}: {inst_ver} -> {latest_ver} ...")
        try:
            patch_note = update_package(node_dir, download_url, backup_root, args.patches_dir)
            updated += 1
            if patch_note:
                print(f"           {patch_note}")
        except Exception as exc:
            failures.append(f"{node_dir.name}: {exc}")
            print(f"  [ERROR]  {node_dir.name}: {exc}", file=sys.stderr)

    print(f"CNR summary: checked={checked}, outdated={outdated}, updated={updated}, errors={len(failures)}")
    if updated > 0:
        print(f"CNR backup saved to: {backup_root}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
