#!/usr/bin/env python3
"""Master deterministic v1.4.0 workflow builder & applier.

Combines ``build_new_workflows()`` (9 new-model workflows) and
``build_consolidated_workflows()`` (33 consolidated Kombiworkflows + LiveAvatar-13 INT8 upgrade)
into ``build_all()`` (43 workflows total).

With ``--apply``:
  1. Writes all 43 generated workflows under ``workflows/`` (UTF-8, LF).
  2. Deletes all retired & superseded source workflows declared in
     ``tools/workflow_migration_v140.json``.
  3. Removes empty category directories under ``workflows/``.
  4. Syncs ``assets/live-avatar-v080/LiveAvatar-13-Synthetic-Character-Sheet.template.json``,
     updates ``assets/live-avatar-v072/object-info.json`` with the INT8 Qwen Edit 2511 model,
     and removes retired ``assets/live-avatar-v072/workflow-10.template.json``.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.build_v140_consolidated import build_consolidated_workflows
from tools.build_v140_new_models import build_new_workflows

WORKFLOWS = ROOT / "workflows"
MIGRATION_PATH = ROOT / "tools" / "workflow_migration_v140.json"
SCHEMAS_PATH = ROOT / "tools" / "workflow_templates" / "v140" / "node-schemas.json"
LIVE_AVATAR_13_REL = "Live Avatar/LiveAvatar-13-Synthetic-Character-Sheet.json"
LIVE_AVATAR_13_TPL = ROOT / "assets" / "live-avatar-v080" / "LiveAvatar-13-Synthetic-Character-Sheet.template.json"
LIVE_AVATAR_10_TPL = ROOT / "assets" / "live-avatar-v072" / "workflow-10.template.json"
LIVE_AVATAR_OBJ_INFO = ROOT / "assets" / "live-avatar-v072" / "object-info.json"
QWEN_EDIT_2511_INT8 = "Qwen\\qwen_image_edit_2511_int8_convrot.safetensors"


def load_migration() -> dict[str, Any]:
    return json.loads(MIGRATION_PATH.read_text(encoding="utf-8"))


def build_all(schemas: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    sc = schemas if schemas is not None else json.loads(SCHEMAS_PATH.read_text(encoding="utf-8"))
    new_wfs = build_new_workflows(sc)
    cons_wfs = build_consolidated_workflows(sc)
    overlap = set(new_wfs) & set(cons_wfs)
    if overlap:
        raise RuntimeError(f"Key collision between new and consolidated builders: {sorted(overlap)}")
    merged = {**new_wfs, **cons_wfs}

    mig = load_migration()
    expected_built = set(mig["added"]) | set(mig["modified"]) | set(mig["consolidated"].values())
    if set(merged) != expected_built:
        missing = sorted(expected_built - set(merged))
        extra = sorted(set(merged) - expected_built)
        raise RuntimeError(f"Built workflow set mismatch: missing={missing}, extra={extra}")
    return dict(sorted(merged.items()))


def _dump_json_lf(data: dict[str, Any]) -> bytes:
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def apply_all() -> dict[str, Any]:
    mig = load_migration()
    built = build_all()

    written = 0
    for rel, wf in built.items():
        dst = WORKFLOWS / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(_dump_json_lf(wf))
        written += 1

    # Delete retired and consolidated-away old files (never delete a target that was just written)
    to_delete = set(mig["retired"]) | {
        src for src, dst in mig["consolidated"].items() if src != dst
    }
    to_delete -= set(built)
    deleted = 0
    for rel in sorted(to_delete):
        p = WORKFLOWS / rel
        if p.exists():
            p.unlink()
            deleted += 1

    # Prune empty category directories
    pruned_dirs: list[str] = []
    for d in sorted(WORKFLOWS.iterdir()):
        if d.is_dir() and not any(d.rglob("*")):
            d.rmdir()
            pruned_dirs.append(d.name)

    # Sync LiveAvatar-13 release template byte-identically
    la13_bytes = (WORKFLOWS / LIVE_AVATAR_13_REL).read_bytes()
    LIVE_AVATAR_13_TPL.write_bytes(la13_bytes)

    # Ensure LiveAvatar object-info fixture lists the upgraded INT8 Qwen Edit 2511 model
    obj_info = json.loads(LIVE_AVATAR_OBJ_INFO.read_text(encoding="utf-8"))
    unet_list = obj_info["UNETLoader"]["input"]["required"]["unet_name"][0]
    if QWEN_EDIT_2511_INT8 not in unet_list:
        unet_list.append(QWEN_EDIT_2511_INT8)
        unet_list.sort()
        LIVE_AVATAR_OBJ_INFO.write_bytes(_dump_json_lf(obj_info))

    # Remove retired LiveAvatar-10 template fixture
    if LIVE_AVATAR_10_TPL.exists():
        LIVE_AVATAR_10_TPL.unlink()

    all_files = sorted(p.relative_to(WORKFLOWS).as_posix() for p in WORKFLOWS.rglob("*.json"))
    categories = sorted({p.split("/")[0] for p in all_files})
    expected_final = sorted(set(mig["kept_untouched"]) | set(built))
    if all_files != expected_final:
        raise RuntimeError(
            f"Final workflow set mismatch: extra={sorted(set(all_files) - set(expected_final))}, "
            f"missing={sorted(set(expected_final) - set(all_files))}"
        )

    return {
        "written": written,
        "deleted": deleted,
        "pruned_dirs": pruned_dirs,
        "total_files": len(all_files),
        "total_categories": len(categories),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true", help="Write v1.4.0 workflows and remove retired/superseded files.")
    args = ap.parse_args()

    if args.apply:
        summary = apply_all()
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        built = build_all()
        print(f"Dry-run OK: {len(built)} v1.4.0 workflows ready (pass --apply to write).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
