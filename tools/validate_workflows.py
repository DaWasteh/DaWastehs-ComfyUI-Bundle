#!/usr/bin/env python3
"""Static validation for the curated ComfyUI workflow collection."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable

try:
    from tools.refine_workflows import DOC_TYPES, NOTE_PROPERTY, REFINEMENT_KEY, graph_children, is_target
    from tools.integrate_pixaroma_prompts import pause_node as expected_pause_node, prompt as expected_prompt_node
    from tools.integrate_h3_turbo_lora import DIRECTOR_WORKFLOW, VISIBLE_WORKFLOWS, integrate_director, integrate_visible
    from tools.migrate_workflows_v092 import (
        ADDITIONS,
        DELETED_PATHS,
        MIGRATION_KEY,
        MIGRATION_VERSION,
        build_addition,
        migrate_workflow,
    )
    from tools.consolidate_ace_autosongwriters_v093 import (
        SOURCE_WORKFLOWS as V093_SOURCE_WORKFLOWS,
        TARGET_WORKFLOWS as V093_TARGET_WORKFLOWS,
        consolidate_workflow as consolidate_v093_autosongwriter,
    )
    from tools.upgrade_v095 import addition_sources as v095_addition_sources
    from tools.upgrade_v111 import MARKER_KEY as V111_MARKER_KEY, MARKER_VERSION as V111_MARKER_VERSION, apply as v111_apply
    from tools.upgrade_v112 import MARKER_KEY as V112_MARKER_KEY, MARKER_VERSION as V112_MARKER_VERSION, apply as v112_apply
    from tools.upgrade_v113 import MARKER_KEY as V113_MARKER_KEY, MARKER_VERSION as V113_MARKER_VERSION, apply as v113_apply
    from tools.upgrade_v115 import MARKER_KEY as V115_MARKER_KEY, MARKER_VERSION as V115_MARKER_VERSION, apply as v115_apply
    from tools import workflow_fixes_v131 as v131_fixes
    from tools.consolidate_workflows_v113 import (
        ADDED_PATHS as V113_ADDED_PATHS,
        REMOVED_PATHS as V113_REMOVED_PATHS,
        TARGET_PATH as V113_TARGET_PATH,
        TARGET_SOURCE as V113_TARGET_SOURCE,
        build_target as build_v113_target,
    )
except ModuleNotFoundError:  # Direct execution: python tools/validate_workflows.py
    import workflow_fixes_v131 as v131_fixes
    from refine_workflows import DOC_TYPES, NOTE_PROPERTY, REFINEMENT_KEY, graph_children, is_target
    from integrate_pixaroma_prompts import pause_node as expected_pause_node, prompt as expected_prompt_node
    from integrate_h3_turbo_lora import DIRECTOR_WORKFLOW, VISIBLE_WORKFLOWS, integrate_director, integrate_visible
    from migrate_workflows_v092 import (
        ADDITIONS,
        DELETED_PATHS,
        MIGRATION_KEY,
        MIGRATION_VERSION,
        build_addition,
        migrate_workflow,
    )
    from consolidate_ace_autosongwriters_v093 import (
        SOURCE_WORKFLOWS as V093_SOURCE_WORKFLOWS,
        TARGET_WORKFLOWS as V093_TARGET_WORKFLOWS,
        consolidate_workflow as consolidate_v093_autosongwriter,
    )
    from upgrade_v095 import addition_sources as v095_addition_sources
    from upgrade_v111 import MARKER_KEY as V111_MARKER_KEY, MARKER_VERSION as V111_MARKER_VERSION, apply as v111_apply
    from upgrade_v112 import MARKER_KEY as V112_MARKER_KEY, MARKER_VERSION as V112_MARKER_VERSION, apply as v112_apply
    from upgrade_v113 import MARKER_KEY as V113_MARKER_KEY, MARKER_VERSION as V113_MARKER_VERSION, apply as v113_apply
    from upgrade_v115 import MARKER_KEY as V115_MARKER_KEY, MARKER_VERSION as V115_MARKER_VERSION, apply as v115_apply
    from consolidate_workflows_v113 import (
        ADDED_PATHS as V113_ADDED_PATHS,
        REMOVED_PATHS as V113_REMOVED_PATHS,
        TARGET_PATH as V113_TARGET_PATH,
        TARGET_SOURCE as V113_TARGET_SOURCE,
        build_target as build_v113_target,
    )

BLACKLIST = ("cudaexecutionprovider", "nunchaku", "svdq", "nvfp4", "tensorrt", "xformers", "flash_attn")
BASELINE_REF = "HEAD"
INTEGRATION_MARKER = "dawasteh_pixaroma_prompt_integration"
MANIFEST_PATH = Path(__file__).with_name("pixaroma_prompt_manifest.json")
AUTHORIZED_WIDGET_DELTAS: dict[str, dict[int, set[int]]] = {
    "workflows/LoRA Generation/Qwen3_TTS_0_6B_Base-Recordings-to-Voice-LoRA.json": {
        1: {0},  # document the supported <audio-stem>_Text.txt transcript alias
        2: {9},  # serialize numeric-looking COMBO choices as strings for ComfyUI validation
    },
    "workflows/Music Generation/YuE_7B_ICL_FP16-Voice+Lyrics-to-Song.json": {
        2: {1, 4},  # restore the 20-section/600-second-safe lyrics capacity
    },
    "workflows/Music Generation/YuE_7B_FP16-Tags+Lyrics-to-Song.json": {
        2: {1, 4, 5},  # restore 20 sections and the documented 540-second target
        8: {0},  # keep the generated parameter note synchronized with those values
    },
    "workflows/Music Generation/HeartMuLa_3B_HappyNewYear-Tags+Lyrics-to-Song.json": {
        3: {2},  # restore the documented 300-second default upper bound
        10: {0},  # keep the generated parameter note synchronized with that value
    },
}
AUTHORIZED_NODE_REPLACEMENTS: dict[str, dict[int, str]] = {
    # Pin the v0.8.4 Identity-Lock Director serialization, user-facing guide,
    # and schema-generated parameter note. This includes ComfyUI's control-after-
    # generate widget immediately after the integer seed.
    "workflows/Reference to Video/MiniMax_FastH3_INT8-Song+Lyrics-to-Music-Video.json": {
        1: "31109d644802d5d7fea67f890802fec3bf3b5e6c5dda3d6979e7e09a91b85cbb",
        2: "692d4b2a3dba7827b661f8560e0723f57a5a3e01e95a910d7ee4accd2741a042",
        4: "8d1d238d1f26397d0458d6db5f9278878e67b3674b0a3eb3ecbb67e259813aaa",
    },
    # Persistent latest-frame Spout replaces the transient Jovi writer; hashes
    # pin both the runtime node and its synchronized generated documentation.
    "workflows/Live Avatar/LiveAvatar-03-LivePortrait-Webcam-Spout-OBS.json": {
        10: "d4bb2789e112b14be5bf66383540c5052a1faa5deccb03fe2782316ae7fbfe88",
        12: "9a7babbb37f4d9dc927d74b1e09c6877a35a0e4db591ed2eaddcc35a55bdeac9",
        22: "faa3cd6ecddd426a253d7980a54f10f1b196f83521e4436b8b3cecffaad6299a",
    },
    "workflows/Live Avatar/LiveAvatar-04-LivePortrait-Webcam-Spout-OBS+Qwen3TTS-Voice-LoRA.json": {
        10: "d4bb2789e112b14be5bf66383540c5052a1faa5deccb03fe2782316ae7fbfe88",
        12: "06da5ed6eb7dbfe3ed1b8ea1d01d0c85c51d8487c0dc4c78f64106019d29c5cf",
        22: "faa3cd6ecddd426a253d7980a54f10f1b196f83521e4436b8b3cecffaad6299a",
    },
    # v0.8.5 LiveAvatar replacements are limited to runtime configuration and
    # their synchronized user-facing notes. Every link and unrelated node must
    # remain byte/semantic-equivalent to the v0.8.4 historical baseline.
    "workflows/Live Avatar/LiveAvatar-06-VRM-Full-Body-Hand-Face+Live-Mic.json": {
        1: "4cc78378109966b9de2d770f658126cd89c15937937bf225c108c9e40ca2e707",
        2: "7dd4252891ebb25f0ce14354628a95b2323c822390ff9958ccf8efc0da8c3f2c",
    },
    "workflows/Live Avatar/LiveAvatar-07-AI-Webcam-Character-Swap-Experimental.json": {
        1: "2361a22fd22235cc672625fc5b0845be047c7ac3c52db19e665c88bafc522f90",
        17: "152f37b21391c7712e3b079dc7776948bc1318224e4cf1eb8a61c6f1b29875eb",
    },
    "workflows/Live Avatar/LiveAvatar-11-AI-Webcam-Character-Swap-Cached-OpenPose.json": {
        1: "d86ee2a8c23c8ac6b52a07ec45960072e611cf22199dedb7e0454daff27249c7",
        3: "971e99f2ff08df81b087faed16bb9a488b93e5d8fcd86f07000074e7ce597172",
        17: "95cd470aea323cc09e0235a006bb1b19bf5b88c2880355975a60322984814fca",
        20: "da7c2069cc9422c6e417490ee00329566226f22d71cc57a0dfe8e55b4087a782",
    },
    "workflows/Live Avatar/LiveAvatar-12-III-Reliable-VRM-Mode.json": {
        1: "1fafcb08a29d256031edfd5599bf1f94f03ad225853ad9c2ade2a8986739c9a8",
        2: "8ed5786ad1e52558c93c1bfe6c40d23eb8a38021cf6607394c915ff0f7e40c29",
    },
}
AUTHORIZED_WIDGET_VALUE_HASHES: dict[str, dict[int, dict[int, str]]] = {
    "workflows/LoRA Generation/Qwen3_TTS_0_6B_Base-Recordings-to-Voice-LoRA.json": {
        1: {0: "2709348679a192c731239fc1f71f73a1d1deb3369d821717d6279b5d9d1ba08f"},
        2: {9: "17eed2c0e7c9788d0b46fafdf328b3e955aa0a22132c16cde72aa4f32dcd5282"},
    },
}


_V140_BUILD_CACHE: dict[str, dict[str, Any]] | None = None


def _v140_built() -> dict[str, dict[str, Any]]:
    global _V140_BUILD_CACHE
    if _V140_BUILD_CACHE is None:
        try:
            from tools.build_v140_workflows import build_all as build_v140
        except ModuleNotFoundError:
            from build_v140_workflows import build_all as build_v140
        _V140_BUILD_CACHE = build_v140()
    return _V140_BUILD_CACHE


def _v140_migration() -> dict[str, Any]:
    return json.loads((Path(__file__).with_name("workflow_migration_v140.json")).read_text(encoding="utf-8"))


def _widget_value_hash(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def graph_locator(workflow: dict[str, Any]) -> Iterable[tuple[str, dict[str, Any]]]:
    yield "root", workflow
    def descend(graph: dict[str, Any], prefix: str):
        for sg in graph.get("definitions", {}).get("subgraphs", []):
            loc = f"{prefix}/subgraph:{sg.get('id')}"
            yield loc, sg
            yield from descend(sg, loc)
    yield from descend(workflow, "root")


def link_id(entry: Any) -> Any:
    if isinstance(entry, list) and entry:
        return entry[0]
    if isinstance(entry, dict):
        return entry.get("id")
    return None


def endpoints(entry: Any) -> tuple[Any, Any]:
    origin, _, target, _, _ = connection(entry)
    return origin, target


def connection(entry: Any) -> tuple[Any, Any, Any, Any, Any]:
    if isinstance(entry, list) and len(entry) >= 5:
        return entry[1], entry[2], entry[3], entry[4], entry[5] if len(entry) > 5 else None
    if isinstance(entry, dict):
        origin = entry.get("origin_id", entry.get("originId", entry.get("from", entry.get("source"))))
        target = entry.get("target_id", entry.get("targetId", entry.get("to", entry.get("target"))))
        if isinstance(origin, dict): origin = origin.get("node_id", origin.get("nodeId", origin.get("id")))
        if isinstance(target, dict): target = target.get("node_id", target.get("nodeId", target.get("id")))
        origin_slot = entry.get("origin_slot", entry.get("originSlot", entry.get("source_slot", entry.get("sourceSlot"))))
        target_slot = entry.get("target_slot", entry.get("targetSlot"))
        return origin, origin_slot, target, target_slot, entry.get("type")
    return None, None, None, None, None


def _compatible_link_type(slot_type: Any, link_type: Any) -> bool:
    if slot_type in (None, "*") or link_type in (None, "*"):
        return True
    slot_types = {value.strip() for value in str(slot_type).split(",")}
    link_types = {value.strip() for value in str(link_type).split(",")}
    return bool(slot_types.intersection(link_types))


def rect(node: dict[str, Any]) -> tuple[float, float, float, float]:
    x, y = (list(node.get("pos", [0, 0])) + [0, 0])[:2]
    w, h = (list(node.get("size", [260, 120])) + [260, 120])[:2]
    return float(x), float(y), float(x)+float(w), float(y)+float(h)


def overlaps(a, b) -> bool:
    return a[0] < b[2] and a[2] > b[0] and a[1] < b[3] and a[3] > b[1]


def git_ref_json(path_key: str) -> dict[str, Any]:
    raw = subprocess.check_output(
        ["git", "show", f"{BASELINE_REF}:{path_key}"], text=True, encoding="utf-8",
        stderr=subprocess.DEVNULL,
    )
    return json.loads(raw)


def git_head_json(path: Path) -> dict[str, Any]:
    return git_ref_json(_path_key(path))


def baseline_path(path: Path) -> Path:
    """v1.3.1 renamed 207 workflows (tools/workflow_renames_v131.json); an older baseline has them under the old name."""
    key = _path_key(path).removeprefix("workflows/")
    old = v131_fixes.old_key(key)
    if old == key:
        return path
    try:
        git_ref_json(f"workflows/{key}")
        return path
    except subprocess.CalledProcessError:
        return Path("workflows") / old


def git_baseline_workflow_paths() -> set[str]:
    raw = subprocess.check_output(
        ["git", "ls-tree", "-r", "--name-only", BASELINE_REF, "workflows"],
        text=True,
        encoding="utf-8",
        stderr=subprocess.DEVNULL,
    )
    return {line.strip().replace("\\", "/") for line in raw.splitlines() if line.strip().endswith(".json")}


def validate_graph(path: Path, locator: str, graph: dict[str, Any], errors: list[str]) -> tuple[int, int, int]:
    nodes = graph.get("nodes", [])
    ids = [n.get("id") for n in nodes]
    if len(ids) != len(set(ids)):
        errors.append(f"{path}:{locator}: duplicate node IDs")
    numeric = [i for i in ids if isinstance(i, int)]
    is_subgraph = locator != "root"
    if "last_node_id" not in graph:
        errors.append(f"{path}:{locator}: last_node_id missing")
    elif numeric and int(graph.get("last_node_id", -1)) < max(numeric):
        errors.append(f"{path}:{locator}: last_node_id below maximum")
    if is_subgraph and not isinstance(graph.get("state"), dict):
        errors.append(f"{path}:{locator}: subgraph state missing")

    targets = [n for n in nodes if is_target(n) and not n.get("properties", {}).get("dawasteh_generated_note")]
    notes = [n for n in nodes if n.get("properties", {}).get("dawasteh_generated_note")]
    by_target: dict[Any, list[dict[str, Any]]] = {}
    for note in notes:
        if note.get("type") != "MarkdownNote":
            errors.append(f"{path}:{locator}: generated note {note.get('id')} is not MarkdownNote")
        by_target.setdefault(note.get("properties", {}).get(NOTE_PROPERTY), []).append(note)
    target_ids = {n.get("id") for n in targets}
    if set(by_target) != target_ids:
        errors.append(f"{path}:{locator}: note target set differs (missing={target_ids-set(by_target)}, extra={set(by_target)-target_ids})")
    for target, matches in by_target.items():
        if len(matches) != 1:
            errors.append(f"{path}:{locator}: target {target} has {len(matches)} notes")
    marker = graph.get("extra", {}).get(REFINEMENT_KEY, {})
    if marker.get("generated_notes") != len(notes):
        errors.append(f"{path}:{locator}: refinement marker note count mismatch")

    link_entries = graph.get("links", []) or []
    if isinstance(link_entries, dict):
        entries = list(link_entries.values())
    else:
        entries = list(link_entries)
    link_ids = [link_id(e) for e in entries]
    if len(link_ids) != len(set(link_ids)):
        errors.append(f"{path}:{locator}: duplicate link IDs")
    known_links = set(link_ids)
    numeric_links = [value for value in link_ids if isinstance(value, int)]
    if not is_subgraph and "last_link_id" not in graph:
        errors.append(f"{path}:{locator}: last_link_id missing")
    elif "last_link_id" in graph and numeric_links and int(graph.get("last_link_id", -1)) < max(numeric_links):
        errors.append(f"{path}:{locator}: last_link_id below maximum")
    state = graph.get("state")
    if isinstance(state, dict):
        if "lastNodeId" not in state:
            errors.append(f"{path}:{locator}: state.lastNodeId missing")
        elif numeric and int(state.get("lastNodeId", -1)) < max(numeric):
            errors.append(f"{path}:{locator}: state.lastNodeId below maximum")
        if "lastLinkId" not in state:
            errors.append(f"{path}:{locator}: state.lastLinkId missing")
        elif numeric_links and int(state.get("lastLinkId", -1)) < max(numeric_links):
            errors.append(f"{path}:{locator}: state.lastLinkId below maximum")
    node_ids = set(ids)
    nodes_by_id = {node.get("id"): node for node in nodes}
    input_interface = graph.get("inputNode") if isinstance(graph.get("inputNode"), dict) else None
    output_interface = graph.get("outputNode") if isinstance(graph.get("outputNode"), dict) else None
    input_interface_id = input_interface.get("id") if input_interface else None
    output_interface_id = output_interface.get("id") if output_interface else None
    interface_ids = {value for value in (input_interface_id, output_interface_id) if value is not None}
    allowed_nodes = node_ids | interface_ids
    entries_by_id = {link_id(entry): entry for entry in entries}
    for entry in entries:
        lid = link_id(entry)
        origin, origin_slot, target, target_slot, linked_type = connection(entry)
        if linked_type in (None, ""):
            errors.append(f"{path}:{locator}: link {lid} type missing")
        if origin not in allowed_nodes or target not in allowed_nodes:
            errors.append(f"{path}:{locator}: link {lid} endpoint missing ({origin}->{target})")
            continue
        if origin == output_interface_id:
            errors.append(f"{path}:{locator}: link {lid} cannot originate at outputNode")
        elif origin == input_interface_id:
            graph_inputs = graph.get("inputs", []) or []
            if not isinstance(origin_slot, int) or not 0 <= origin_slot < len(graph_inputs):
                errors.append(f"{path}:{locator}: link {lid} inputNode source slot missing ({origin_slot})")
            elif not _compatible_link_type(graph_inputs[origin_slot].get("type"), linked_type):
                errors.append(f"{path}:{locator}: link {lid} inputNode type mismatch")
        if target == input_interface_id:
            errors.append(f"{path}:{locator}: link {lid} cannot target inputNode")
        elif target == output_interface_id:
            graph_outputs = graph.get("outputs", []) or []
            if not isinstance(target_slot, int) or not 0 <= target_slot < len(graph_outputs):
                errors.append(f"{path}:{locator}: link {lid} outputNode target slot missing ({target_slot})")
            elif not _compatible_link_type(graph_outputs[target_slot].get("type"), linked_type):
                errors.append(f"{path}:{locator}: link {lid} outputNode type mismatch")
        if origin in nodes_by_id:
            outputs = nodes_by_id[origin].get("outputs", []) or []
            if not isinstance(origin_slot, int) or not 0 <= origin_slot < len(outputs):
                errors.append(f"{path}:{locator}: link {lid} source slot missing ({origin}:{origin_slot})")
            else:
                output = outputs[origin_slot]
                if lid not in (output.get("links") or []):
                    errors.append(f"{path}:{locator}: link {lid} absent from source output ({origin}:{origin_slot})")
                if not _compatible_link_type(output.get("type"), linked_type):
                    errors.append(f"{path}:{locator}: link {lid} source type mismatch ({output.get('type')} != {linked_type})")
        if target in nodes_by_id:
            inputs = nodes_by_id[target].get("inputs", []) or []
            if not isinstance(target_slot, int) or not 0 <= target_slot < len(inputs):
                errors.append(f"{path}:{locator}: link {lid} target slot missing ({target}:{target_slot})")
            else:
                input_slot = inputs[target_slot]
                if input_slot.get("link") != lid:
                    errors.append(f"{path}:{locator}: link {lid} absent from target input ({target}:{target_slot})")
                if not _compatible_link_type(input_slot.get("type"), linked_type):
                    errors.append(f"{path}:{locator}: link {lid} target type mismatch ({input_slot.get('type')} != {linked_type})")
    for node in nodes:
        for slot, inp in enumerate(node.get("inputs", []) or []):
            lid = inp.get("link")
            if lid is not None and lid not in known_links:
                errors.append(f"{path}:{locator}: node {node.get('id')} input link {lid} missing")
            elif lid is not None:
                _, _, target, target_slot, _ = connection(entries_by_id[lid])
                if (target, target_slot) != (node.get("id"), slot):
                    errors.append(f"{path}:{locator}: node {node.get('id')} input {slot} is not reciprocal with link {lid}")
        for slot, out in enumerate(node.get("outputs", []) or []):
            for lid in out.get("links") or []:
                if lid not in known_links:
                    errors.append(f"{path}:{locator}: node {node.get('id')} output link {lid} missing")
                else:
                    origin, origin_slot, _, _, _ = connection(entries_by_id[lid])
                    if (origin, origin_slot) != (node.get("id"), slot):
                        errors.append(f"{path}:{locator}: node {node.get('id')} output {slot} is not reciprocal with link {lid}")

    # Every node rectangle must be collision-free. Touching edges is allowed.
    rects = [(n.get("id"), rect(n)) for n in nodes]
    for i, (aid, ar) in enumerate(rects):
        for bid, br in rects[i+1:]:
            if overlaps(ar, br):
                errors.append(f"{path}:{locator}: overlapping nodes {aid} and {bid}")
                if sum("overlapping nodes" in e for e in errors) > 30:
                    break
        if sum("overlapping nodes" in e for e in errors) > 30:
            break
    return len(nodes), len(notes), len(entries)


def _manifest_entries() -> dict[str, dict[str, Any]]:
    data = load(MANIFEST_PATH)
    return {entry["path"]: entry for entry in data.get("entries", [])}


def _path_key(path: Path) -> str:
    if not path.is_absolute():
        # relative to the repository root; resolve() would also fold case-only renames onto the file on disk
        return path.as_posix()
    root = Path(__file__).resolve().parents[1]
    try:
        return path.resolve().relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _input_index(node: dict[str, Any], name: str) -> int | None:
    return next((index for index, item in enumerate(node.get("inputs", []) or []) if item.get("name") == name), None)


def validate_integration_delta(
    path: Path,
    before: dict[str, Any],
    after: dict[str, Any],
    manifest: dict[str, Any],
    errors: list[str],
) -> None:
    """Normalize only manifest-authorized Pixaroma deltas, then demand HEAD equality."""
    prefix = f"{path}:root"
    before_nodes = {node.get("id"): node for node in before.get("nodes", [])}
    after_nodes = {node.get("id"): node for node in after.get("nodes", [])}

    # Newer release baselines already contain the authorized integration. In
    # that case validate the committed marked graph directly rather than trying
    # to replay the historical one-shot migration against itself.
    committed_marks = {
        node_id: node.get("properties", {}).get(INTEGRATION_MARKER)
        for node_id, node in before_nodes.items()
        if node.get("properties", {}).get(INTEGRATION_MARKER)
    }
    if committed_marks:
        if before == after:
            return
        for node_id, marker in committed_marks.items():
            original = before_nodes[node_id]
            current = after_nodes.get(node_id)
            if current is None:
                errors.append(f"{prefix}: committed integration node {node_id} missing")
                continue
            if marker.get("kind") == "pause":
                old_link = (original.get("inputs") or [{}])[0].get("link")
                new_link = (current.get("inputs") or [{}])[0].get("link")
                if new_link != old_link:
                    errors.append(f"{prefix}: Pause {node_id} upstream link changed from committed baseline")
            if current != original:
                label = "Prompt" if marker.get("kind") == "prompt" else "Pause"
                errors.append(f"{prefix}: {label} {node_id} schema/state differs from committed baseline")
        if set(after_nodes) != set(before_nodes):
            errors.append(f"{prefix}: committed node ID set changed")
        if after.get("links", []) != before.get("links", []):
            errors.append(f"{prefix}: committed link set changed")
        if after != before:
            errors.append(f"{prefix}: graph differs from committed HEAD baseline")
        return
    before_links = {entry[0]: entry for entry in before.get("links", []) if isinstance(entry, list)}
    after_links = {entry[0]: entry for entry in after.get("links", []) if isinstance(entry, list)}
    before_ids = set(before_nodes)
    after_ids = set(after_nodes)
    marked = {
        node_id: node for node_id, node in after_nodes.items()
        if node.get("properties", {}).get(INTEGRATION_MARKER)
    }

    if not before_ids <= after_ids:
        errors.append(f"{prefix}: original node IDs removed ({before_ids-after_ids})")
    unexpected_new = (after_ids - before_ids) - set(marked)
    if unexpected_new:
        errors.append(f"{prefix}: unmarked new node IDs {unexpected_new}")

    normalized = copy.deepcopy(after)
    norm_nodes = {node.get("id"): node for node in normalized.get("nodes", [])}
    norm_links = {entry[0]: entry for entry in normalized.get("links", []) if isinstance(entry, list)}
    consumed_nodes: set[Any] = set()
    consumed_links: set[Any] = set()

    for target in manifest.get("targets", []):
        target_id = target["node_id"]
        input_name = target["input"]
        widget_index = target["widget_index"]
        original = before_nodes.get(target_id)
        current = after_nodes.get(target_id)
        if original is None or current is None:
            errors.append(f"{prefix}: prompt target node {target_id} missing")
            continue
        prompts = [
            node for node in marked.values()
            if node.get("properties", {}).get(INTEGRATION_MARKER, {}).get("kind") == "prompt"
            and node.get("properties", {}).get(INTEGRATION_MARKER, {}).get("target") == [target_id, input_name]
        ]
        if len(prompts) != 1:
            errors.append(f"{prefix}: target {target_id}:{input_name} has {len(prompts)} marked Prompt nodes")
            continue
        prompt = prompts[0]
        consumed_nodes.add(prompt.get("id"))
        if prompt.get("type") != "PixaromaPrompt":
            errors.append(f"{prefix}: integration node {prompt.get('id')} is not PixaromaPrompt")
        state = prompt.get("properties", {}).get("promptState", {})
        if state.get("text") != target.get("source_text"):
            errors.append(f"{prefix}: Prompt {prompt.get('id')} did not preserve source text")
        if widget_index >= len(current.get("widgets_values", [])) or current["widgets_values"][widget_index] != "":
            errors.append(f"{prefix}: target {target_id} source widget was not cleared")
            continue
        expected_widgets = copy.deepcopy(original.get("widgets_values", []))
        expected_widgets[widget_index] = ""
        if current.get("widgets_values", []) != expected_widgets:
            errors.append(f"{prefix}: target {target_id} widgets changed beyond source clearing")
        slot = _input_index(current, input_name)
        if slot is None:
            errors.append(f"{prefix}: target {target_id} lacks input {input_name}")
            continue
        link_id_value = current["inputs"][slot].get("link")
        link = after_links.get(link_id_value)
        expected_link = [link_id_value, prompt.get("id"), 0, target_id, slot, "STRING"]
        if link != expected_link:
            errors.append(f"{prefix}: Prompt {prompt.get('id')} link is not reciprocal/exact")
        expected_prompt = expected_prompt_node(
            prompt.get("id"), target.get("source_text"), prompt.get("pos"), [target_id, input_name]
        )
        expected_prompt["outputs"][0]["links"] = [link_id_value]
        if prompt != expected_prompt:
            errors.append(f"{prefix}: Prompt {prompt.get('id')} schema/state differs from the authorized node")
        consumed_links.add(link_id_value)

        original_inputs = copy.deepcopy(original.get("inputs", []) or [])
        original_slot = _input_index(original, input_name)
        expected_inputs = copy.deepcopy(original_inputs)
        if original_slot is None:
            expected_inputs.append({
                "name": input_name,
                "type": "STRING",
                "widget": {"name": input_name},
                "link": link_id_value,
            })
        else:
            expected_inputs[original_slot]["link"] = link_id_value
        if current.get("inputs", []) != expected_inputs:
            errors.append(f"{prefix}: target {target_id} inputs changed beyond authorized Prompt wiring")

        norm_target = norm_nodes[target_id]
        norm_target["inputs"] = original_inputs
        norm_target["widgets_values"] = copy.deepcopy(original.get("widgets_values", []))
        norm_links.pop(link_id_value, None)

    for gate_spec in manifest.get("pauses", []):
        old_link_id = gate_spec["target_link"]
        original_link = before_links.get(old_link_id)
        gates = [
            node for node in marked.values()
            if node.get("properties", {}).get(INTEGRATION_MARKER, {}).get("kind") == "pause"
            and node.get("properties", {}).get(INTEGRATION_MARKER, {}).get("pause_target") == old_link_id
        ]
        if len(gates) != 1:
            errors.append(f"{prefix}: link {old_link_id} has {len(gates)} marked Pause nodes")
            continue
        gate = gates[0]
        consumed_nodes.add(gate.get("id"))
        if gate.get("type") != "PixaromaPauseText":
            errors.append(f"{prefix}: integration node {gate.get('id')} is not PixaromaPauseText")
        fresh_id = gate.get("inputs", [{}])[0].get("link")
        fresh_link = after_links.get(fresh_id)
        expected_fresh = [
            fresh_id,
            gate_spec["source_node"],
            gate_spec.get("source_slot", 0),
            gate.get("id"),
            0,
            "STRING",
        ]
        if fresh_link != expected_fresh:
            errors.append(f"{prefix}: Pause {gate.get('id')} upstream link is missing or incorrect")
        consumed_links.add(fresh_id)
        current_old = after_links.get(old_link_id)
        expected_old = copy.deepcopy(original_link)
        if expected_old is not None:
            expected_old[1] = gate.get("id")
            expected_old[2] = 0
        if current_old != expected_old:
            errors.append(f"{prefix}: Pause {gate.get('id')} downstream link changed unexpectedly")
        expected_gate = expected_pause_node(gate.get("id"), gate.get("pos"), fresh_id, old_link_id)
        if gate != expected_gate:
            errors.append(f"{prefix}: Pause {gate.get('id')} schema/state differs from the authorized node")

        source_id = gate_spec["source_node"]
        source_slot = gate_spec.get("source_slot", 0)
        original_source = before_nodes.get(source_id)
        current_source = after_nodes.get(source_id)
        if original_source is None or current_source is None:
            errors.append(f"{prefix}: Pause source {source_id} missing")
        else:
            expected_outputs = copy.deepcopy(original_source.get("outputs", []))
            source_links = expected_outputs[source_slot].get("links") or []
            if old_link_id not in source_links:
                errors.append(f"{prefix}: HEAD source {source_id}:{source_slot} lacks link {old_link_id}")
            else:
                source_links.remove(old_link_id)
                source_links.append(fresh_id)
            if current_source.get("outputs", []) != expected_outputs:
                errors.append(f"{prefix}: Pause source {source_id} outputs changed beyond gate split")
            norm_nodes[source_id]["outputs"] = copy.deepcopy(original_source.get("outputs", []))
        if original_link is not None:
            norm_links[old_link_id] = copy.deepcopy(original_link)
        norm_links.pop(fresh_id, None)

    if set(marked) != consumed_nodes:
        errors.append(f"{prefix}: unexpected or missing marked integration nodes ({set(marked)^consumed_nodes})")
    new_link_ids = set(after_links) - set(before_links)
    if new_link_ids != consumed_links:
        errors.append(f"{prefix}: unexpected or missing integration links ({new_link_ids^consumed_links})")

    normalized["nodes"] = [node for node in normalized.get("nodes", []) if node.get("id") not in consumed_nodes]
    normalized["links"] = [norm_links[entry[0]] for entry in normalized.get("links", []) if entry[0] in norm_links]
    normalized["last_node_id"] = before.get("last_node_id")
    normalized["last_link_id"] = before.get("last_link_id")
    if normalized != before:
        errors.append(f"{prefix}: graph differs from HEAD beyond manifest-authorized integration")

    numeric_nodes = [node_id for node_id in after_ids if isinstance(node_id, int)]
    numeric_links = [link_id_value for link_id_value in after_links if isinstance(link_id_value, int)]
    if consumed_nodes and numeric_nodes and after.get("last_node_id") != max(numeric_nodes):
        errors.append(f"{prefix}: last_node_id is not the exact maximum")
    if consumed_nodes and numeric_links and after.get("last_link_id") != max(numeric_links):
        errors.append(f"{prefix}: last_link_id is not the exact maximum")


_V131_REBUILT: dict[str, Any] = {}


def _v131_rebuilt() -> dict[str, Any]:
    """Builder outputs of the renamed workflows whose content v1.3.1 changes with the rename.

    The builders keep each workflow's identity (id, provenance, subgraph ids) on its v1.3.0 name
    (tools/workflow_names_v131.original_name), so a renamed builder-made workflow stays byte-identical to its baseline.
    Only visible cross references follow the new names: the two Mira-Scene notes name each other."""
    if not _V131_REBUILT:
        try:
            from tools.build_mira_scene_workflows_v129 import build_all as build_mira
        except ModuleNotFoundError:
            from build_mira_scene_workflows_v129 import build_all as build_mira
        _V131_REBUILT.update(build_mira())
    return _V131_REBUILT


def compare_head(path: Path, current: dict[str, Any], errors: list[str], head_path: Path | None = None) -> tuple[int, int]:
    """``path`` is the current file (its key selects the release tables), ``head_path`` its name in the baseline."""
    head_path = head_path or path
    head_raw = git_head_json(head_path)
    if current != head_raw:
        # v1.3.1 repairs (finetunes rebuilt, subgraph device values, shifted widgets, LTX Director 2.x schema) are
        # rebuilt from the baseline graphs, which the v1.3.1 tools address by their v1.3.0 names.
        v131 = v131_fixes.expected(
            _path_key(head_path).removeprefix("workflows/"), head_raw, lambda key: git_ref_json(f"workflows/{key}"))
        if v131 is not None:
            if v131 != current:
                errors.append(f"{path}: differs from deterministic v1.3.1 repair")
            return (
                sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head_raw)),
                sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head_raw)),
            )
        rebuilt = _v131_rebuilt().get(_path_key(path).removeprefix("workflows/"))
        if rebuilt is not None and head_path != path:
            # Renamed builder-made workflows whose notes name other workflows follow the new names.
            if rebuilt != current:
                errors.append(f"{path}: differs from its builder after the v1.3.1 rename")
            return (
                sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head_raw)),
                sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head_raw)),
            )
    if current.get("extra", {}).get("dawasteh_yue2_lora", {}).get("release") == "v1.2.0":
        try:
            from tools.build_yue2_lora_workflows import build_all as build_yue2
        except ModuleNotFoundError:
            from build_yue2_lora_workflows import build_all as build_yue2
        key = _path_key(path).removeprefix("workflows/")
        if build_yue2().get(key) != current:
            errors.append(f"{path}: differs from deterministic v1.2.0 YuE2 reliability update")
        return (
            sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head_raw)),
            sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head_raw)),
        )
    if current.get("extra", {}).get("dawasteh_h3_music_video_v122", {}).get("version") == 1:
        # v1.2.2 replaces the one-node H3 Director graph wholesale with the FastH3 extend pipeline.
        try:
            from tools.build_h3_music_video_v122 import build_all as build_v122
        except ModuleNotFoundError:
            from build_h3_music_video_v122 import build_all as build_v122
        key = _path_key(path).removeprefix("workflows/")
        if build_v122().get(key) != current:
            errors.append(f"{path}: differs from deterministic v1.2.2 FastH3 music-video workflow")
        return (
            sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head_raw)),
            sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head_raw)),
        )
    extra = current.get("extra", {})
    if "dawasteh_qwen_image21" in extra or "dawasteh_qwen_image21_background_removal" in extra:
        # v1.2.10 caps the Qwen Image 2.1 reference loaders at 4 MP; the graphs stay reproducible from their builders.
        try:
            from tools.build_qwen_image21_workflows import build_all as build_v121
            from tools.build_qwen_image21_background_removal_v124 import build_all as build_v124
        except ModuleNotFoundError:
            from build_qwen_image21_workflows import build_all as build_v121
            from build_qwen_image21_background_removal_v124 import build_all as build_v124
        key = _path_key(path).removeprefix("workflows/")
        if {**build_v121(), **build_v124()}.get(key) != current:
            errors.append(f"{path}: differs from deterministic v1.2.10 Qwen Image 2.1 workflow")
        return (
            sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head_raw)),
            sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head_raw)),
        )
    # v1.4.0: new model workflows, consolidated RODENT Kombiworkflows, and LiveAvatar-13 INT8 upgrade.
    v140_key = _path_key(path).removeprefix("workflows/")
    v140_map = _v140_built()
    if v140_key in v140_map:
        if v140_map[v140_key] != current:
            errors.append(f"{path}: differs from deterministic v1.4.0 workflow build")
        return (
            sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head_raw)),
            sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head_raw)),
        )
    # v1.1.1 (RDNA4 performance pass): files carrying the v111 marker are compared against the
    # deterministic, idempotent v111 form of the baseline (see tools/upgrade_v111.py).
    v111_key = _path_key(path).removeprefix("workflows/")
    # v1.1.2 (LoRA trainer memory fix): the v112 marker additionally selects the v112 form on top.
    has_v112 = current.get("extra", {}).get(V112_MARKER_KEY, {}).get("version") == V112_MARKER_VERSION
    # v1.1.3 (MiniMax-H3-Audiofix): the v113 marker selects the v113 form on top of v112.
    has_v113 = current.get("extra", {}).get(V113_MARKER_KEY, {}).get("version") == V113_MARKER_VERSION

    # v1.1.5 (optionale Zweige, Sekundenvorschau) liegt als weitere Schicht darueber.
    has_v115 = current.get("extra", {}).get(V115_MARKER_KEY, {}).get("version") == V115_MARKER_VERSION

    def _v115(graph: dict[str, Any]) -> dict[str, Any]:
        return v115_apply(graph, v111_key) if has_v115 else graph

    def _v113(graph: dict[str, Any]) -> dict[str, Any]:
        return _v115(v113_apply(graph, v111_key) if has_v113 else graph)

    def _v112(graph: dict[str, Any]) -> dict[str, Any]:
        return _v113(v112_apply(graph, v111_key) if has_v112 else graph)

    if current.get("extra", {}).get(V111_MARKER_KEY, {}).get("version") == V111_MARKER_VERSION:
        def _v111(graph: dict[str, Any]) -> dict[str, Any]:
            return _v112(v111_apply(graph, v111_key))
    else:
        def _v111(graph: dict[str, Any]) -> dict[str, Any]:
            return _v112(graph)
    head = _v111(head_raw)
    if "Live Avatar" in path.parts:
        # The user explicitly requires all Live Avatar roots to be timer-free.
        # Normalize only the standalone timer out of the historical baseline;
        # every other node, link and widget still receives the normal HEAD check.
        head = copy.deepcopy(head)
        removed = {node.get("id") for node in head.get("nodes", []) if node.get("type") == "PixaromaRunTimer"}
        head["nodes"] = [node for node in head.get("nodes", []) if node.get("id") not in removed]
        head["links"] = [link for link in head.get("links", []) if link[1] not in removed and link[3] not in removed]
    # Once an authorized Pixaroma integration has been committed, HEAD already
    # contains its marked nodes and links. Treat byte/semantic-equivalent graphs
    # as the baseline instead of trying to apply the integration delta again.
    if current == head:
        return (
            sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head)),
            sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head)),
        )
    key = _path_key(path).removeprefix("workflows/")
    addition = next((item for item in ADDITIONS if item.path == key), None)
    if addition is not None and _v111(migrate_workflow(build_addition(addition), key)) == current:
        # A pinned-template addition that was rebuilt from a newer template
        # (e.g. Workflow 16 in v1.0.0) is reproducible from the template alone.
        return (
            sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head)),
            sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head)),
        )
    if current.get("extra", {}).get("dawasteh_video_upscale_v123", {}).get("version") == 1:
        try:
            from tools.build_video_upscale_v123 import build_all as build_v123
        except ModuleNotFoundError:
            from build_video_upscale_v123 import build_all as build_v123
        if build_v123().get(key) == current:
            return (
                sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head)),
                sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head)),
            )
    if current.get("extra", {}).get(MIGRATION_KEY, {}).get("version") == MIGRATION_VERSION:
        expected = _v111(migrate_workflow(head_raw, key))
        if expected != current:
            errors.append(f"{path}: differs from deterministic v0.9.2 collection migration")
        return (
            sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head)),
            sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head)),
        )
    if current.get("extra", {}).get("dawasteh_h3_turbo_lora", {}).get("version") == 1:
        expected = copy.deepcopy(head_raw)
        if path.name == DIRECTOR_WORKFLOW:
            integrate_director(expected)
        elif path.name in VISIBLE_WORKFLOWS:
            integrate_visible(expected, path.name)
        else:
            errors.append(f"{path}: unexpected H3 Turbo migration target")
        expected = _v111(expected)
        if expected != current:
            errors.append(f"{path}: differs from the deterministic H3 Turbo migration")
        return (
            sum(len(graph.get("nodes", [])) for _, graph in graph_locator(head)),
            sum(len(graph.get("links", {}) or []) for _, graph in graph_locator(head)),
        )
    head_graphs = dict(graph_locator(head))
    current_graphs = dict(graph_locator(current))
    if set(head_graphs) != set(current_graphs):
        errors.append(f"{path}: graph locator set changed")
        return 0, 0
    manifest = _manifest_entries().get(_path_key(path), {"targets": [], "pauses": []})
    if not manifest.get("targets") and not manifest.get("pauses"):
        key = _path_key(path)
        replacements = AUTHORIZED_NODE_REPLACEMENTS.get(key)
        if replacements:
            normalized = copy.deepcopy(current)
            normalized_nodes = {node.get("id"): node for node in normalized.get("nodes", [])}
            head_nodes = {node.get("id"): node for node in head.get("nodes", [])}
            for node_id, expected_hash in replacements.items():
                current_node = normalized_nodes.get(node_id)
                head_node = head_nodes.get(node_id)
                if current_node is None or head_node is None:
                    errors.append(f"{path}: authorized replacement node {node_id} missing")
                    continue
                if _widget_value_hash(current_node) != expected_hash:
                    errors.append(f"{path}: authorized replacement node {node_id} has unexpected content")
                index = normalized["nodes"].index(current_node)
                normalized["nodes"][index] = copy.deepcopy(head_node)
            if normalized != head:
                errors.append(f"{path}: graph differs from HEAD beyond authorized node replacements")
        else:
            allowed = AUTHORIZED_WIDGET_DELTAS.get(key)
            if allowed:
                normalized = copy.deepcopy(current)
                normalized_nodes = {node.get("id"): node for node in normalized.get("nodes", [])}
                head_nodes = {node.get("id"): node for node in head.get("nodes", [])}
                expected_hashes = AUTHORIZED_WIDGET_VALUE_HASHES.get(key, {})
                for node_id, widget_indices in allowed.items():
                    current_node = normalized_nodes.get(node_id)
                    head_node = head_nodes.get(node_id)
                    if current_node is None or head_node is None:
                        errors.append(f"{path}: authorized widget target node {node_id} missing")
                        continue
                    for index in widget_indices:
                        current_values = current_node.get("widgets_values", [])
                        head_values = head_node.get("widgets_values", [])
                        if index >= len(current_values) or index >= len(head_values):
                            errors.append(f"{path}: authorized widget index {node_id}:{index} missing")
                            continue
                        expected_hash = expected_hashes.get(node_id, {}).get(index)
                        if expected_hash is not None and _widget_value_hash(current_values[index]) != expected_hash:
                            errors.append(f"{path}: authorized widget value {node_id}:{index} is not the expected delta")
                        current_values[index] = copy.deepcopy(head_values[index])
                if normalized != head:
                    errors.append(f"{path}: graph differs from HEAD beyond authorized widget changes")
            elif current != head:
                errors.append(f"{path}: historical skip workflow changed without an authorized delta")
        return (
            sum(len(graph.get("nodes", [])) for graph in head_graphs.values()),
            sum(len(graph.get("links", {}) or []) for graph in head_graphs.values()),
        )
    old_nodes = old_links = 0
    for locator, before in head_graphs.items():
        after = current_graphs[locator]
        old_nodes += len(before.get("nodes", []))
        old_links += len(before.get("links", {}) or [])
        if locator == "root":
            validate_integration_delta(path, before, after, manifest, errors)
        elif before != after:
            errors.append(f"{path}:{locator}: subgraph changed")
    return old_nodes, old_links


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--workflows", type=Path, default=Path("workflows"))
    parser.add_argument("--against-head", action="store_true")
    parser.add_argument("--baseline-ref", default="HEAD", help="Git ref used by --against-head (for example v0.9.2 after committing v0.9.3)")
    parser.add_argument("--skip-collection-totals", action="store_true", help="Validate a focused subset without repository-wide count invariants")
    args = parser.parse_args()
    global BASELINE_REF
    BASELINE_REF = args.baseline_ref
    paths = sorted(args.workflows.rglob("*.json"))
    errors: list[str] = []
    v118_additions = {}
    v119_additions = {}
    v121_additions = {}
    v123_additions = {}
    v124_additions = {}
    v126_additions = {}
    v128_additions = {}
    v129_additions = {}
    v130_additions = {}
    v132_additions = {}
    v140_additions = {}
    if args.against_head:
        # Import lazily so historical validators and pure graph tests do not
        # acquire a generator dependency unless checking collection migration.
        v140_additions = _v140_built()
        try:
            from tools.build_workflows_v118 import build_all as build_v118, SCHEMAS as V118_SCHEMAS
        except ModuleNotFoundError:
            from build_workflows_v118 import build_all as build_v118, SCHEMAS as V118_SCHEMAS
        v118_additions = build_v118(json.loads(V118_SCHEMAS.read_text(encoding="utf-8")))
        try:
            from tools.build_yue2_lora_workflows import build_all as build_v119
        except ModuleNotFoundError:
            from build_yue2_lora_workflows import build_all as build_v119
        v119_additions = build_v119()
        try:
            from tools.build_qwen_image21_workflows import build_all as build_v121
        except ModuleNotFoundError:
            from build_qwen_image21_workflows import build_all as build_v121
        v121_additions = build_v121()
        try:
            from tools.build_video_upscale_v123 import build_all as build_v123
        except ModuleNotFoundError:
            from build_video_upscale_v123 import build_all as build_v123
        v123_additions = build_v123()
        try:
            from tools.build_qwen_image21_background_removal_v124 import build_all as build_v124
        except ModuleNotFoundError:
            from build_qwen_image21_background_removal_v124 import build_all as build_v124
        v124_additions = build_v124()
        try:
            from tools.build_video_upscale_wan_v126 import build_all as build_v126
        except ModuleNotFoundError:
            from build_video_upscale_wan_v126 import build_all as build_v126
        v126_additions = build_v126()
        try:
            from tools.build_vision_workflows_v128 import build_all as build_v128
        except ModuleNotFoundError:
            from build_vision_workflows_v128 import build_all as build_v128
        v128_additions = build_v128()
        try:
            from tools.build_ming_image_workflows_v129 import build_all as build_v129
            from tools.build_mira_scene_workflows_v129 import build_all as build_v129_mira
        except ModuleNotFoundError:
            from build_ming_image_workflows_v129 import build_all as build_v129
            from build_mira_scene_workflows_v129 import build_all as build_v129_mira
        v129_additions = {**build_v129(), **build_v129_mira()}
        try:
            from tools.build_prompt_enhancer_v130 import build_all as build_v130
        except ModuleNotFoundError:
            from build_prompt_enhancer_v130 import build_all as build_v130
        v130_additions = build_v130()
        try:
            from tools.build_anyangle_lanpaint_v132 import build_all as build_v132
        except ModuleNotFoundError:
            from build_anyangle_lanpaint_v132 import build_all as build_v132
        v132_additions = build_v132()
    if args.against_head and not args.skip_collection_totals:
        baseline_paths = git_baseline_workflow_paths()
        expected_paths = {
            path for path in baseline_paths
            if not path.startswith("workflows/Dual GPU - R9700 + RX 9070 XT/")
            and path not in {f"workflows/{key}" for key in DELETED_PATHS}
            and path not in {f"workflows/{key}" for key in V093_SOURCE_WORKFLOWS}
            and path not in {f"workflows/{key}" for key in V113_REMOVED_PATHS}
        }
        expected_paths.update(f"workflows/{addition.path}" for addition in ADDITIONS)
        expected_paths.update(f"workflows/{target.path}" for target in V093_TARGET_WORKFLOWS)
        expected_paths.update(f"workflows/{target}" for target in v095_addition_sources())
        expected_paths.update(f"workflows/{key}" for key in V113_ADDED_PATHS)
        expected_paths.update(f"workflows/{key}" for key in v118_additions)
        expected_paths.update(f"workflows/{key}" for key in v119_additions)
        expected_paths.update(f"workflows/{key}" for key in v121_additions)
        expected_paths.update(f"workflows/{key}" for key in v123_additions)
        expected_paths.update(f"workflows/{key}" for key in v124_additions)
        expected_paths.update(f"workflows/{key}" for key in v126_additions)
        expected_paths.update(f"workflows/{key}" for key in v128_additions)
        expected_paths.update(f"workflows/{key}" for key in v129_additions)
        expected_paths.update(f"workflows/{key}" for key in v130_additions)
        # v1.3.1 renames (tools/workflow_renames_v131.json)
        expected_paths = {f"workflows/{v131_fixes.new_key(key.removeprefix('workflows/'))}" for key in expected_paths}
        # v1.3.2 additions already carry names of the v1.3.1 scheme
        expected_paths.update(f"workflows/{key}" for key in v132_additions)
        # v1.4.0 retirement, consolidation, and 6 new 2026 model suites (269 -> 114 workflows)
        mig140 = _v140_migration()
        v140_removed = {f"workflows/{key}" for key in mig140["retired"]} | {
            f"workflows/{src}" for src, dst in mig140["consolidated"].items() if src != dst
        }
        expected_paths -= v140_removed
        expected_paths.update(f"workflows/{key}" for key in v140_additions)
        current_paths = {_path_key(path) for path in paths}
        if current_paths != expected_paths:
            errors.append(
                "collection membership differs from deterministic release migration "
                f"(missing={sorted(expected_paths-current_paths)}, extra={sorted(current_paths-expected_paths)})"
            )
    totals = {"graphs": 0, "nodes": 0, "notes": 0, "links": 0, "timers": 0, "old_nodes": 0, "old_links": 0}
    for path in paths:
        try:
            workflow = load(path)
        except Exception as exc:
            errors.append(f"{path}: JSON error: {exc}")
            continue

        path_errors: list[str] = []
        if workflow.get("version") != 0.4:
            path_errors.append(f"{path}: root version is not 0.4")
        timers = sum(1 for n in workflow.get("nodes", []) if n.get("type") == "PixaromaRunTimer")
        totals["timers"] += timers
        expected_timers = 0 if "Live Avatar" in path.parts or path.name.startswith("LiveAvatar-") else 1
        if timers != expected_timers:
            path_errors.append(f"{path}: root timer count={timers}, expected={expected_timers}")
        raw_lower = path.read_text(encoding="utf-8").lower()
        for token in BLACKLIST:
            if token in raw_lower:
                path_errors.append(f"{path}: RDNA4 blacklist token {token}")
        for locator, graph in graph_locator(workflow):
            totals["graphs"] += 1
            n, notes, links = validate_graph(path, locator, graph, path_errors)
            totals["nodes"] += n; totals["notes"] += notes; totals["links"] += links

        if args.against_head:
            try:
                head_path = baseline_path(path)
                head_workflow = git_head_json(head_path)
                baseline_errors: list[str] = []
                if head_workflow.get("version") != 0.4:
                    baseline_errors.append(f"{path}: root version is not 0.4")
                head_timers = sum(1 for n in head_workflow.get("nodes", []) if n.get("type") == "PixaromaRunTimer")
                if head_timers != 1:
                    baseline_errors.append(f"{path}: root timer count={head_timers}")
                head_raw_lower = json.dumps(head_workflow, ensure_ascii=False).lower()
                for token in BLACKLIST:
                    if token in head_raw_lower:
                        baseline_errors.append(f"{path}: RDNA4 blacklist token {token}")
                for locator, graph in graph_locator(head_workflow):
                    validate_graph(path, locator, graph, baseline_errors)
                baseline_set = set(baseline_errors)
                errors.extend(error for error in path_errors if error not in baseline_set)

                old_nodes, old_links = compare_head(path, workflow, errors, head_path)
                totals["old_nodes"] += old_nodes; totals["old_links"] += old_links
            except subprocess.CalledProcessError:
                key = _path_key(path).removeprefix("workflows/")
                addition = next((item for item in ADDITIONS if item.path == key), None)
                autosongwriter = next((item for item in V093_TARGET_WORKFLOWS if item.path == key), None)
                if key in v140_additions:
                    if v140_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.4.0 workflow build")
                elif key in v132_additions:
                    if v132_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.3.2 LanPaint / AnyAngle workflow")
                elif key in v130_additions:
                    if v130_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.3.0 image prompt enhancer workflow")
                elif key in v129_additions:
                    if v129_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.2.9 Ming Image / Mira-Scene workflow")
                elif key in v128_additions:
                    if v128_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.2.8 inpaint/pose/depth workflow")
                elif key in v126_additions:
                    if v126_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.2.6 WAN video-upscale workflow")
                elif key in v124_additions:
                    if v124_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.2.4 Qwen Image background remover")
                elif key in v123_additions:
                    if v123_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.2.3 video-upscale workflow")
                elif key in v121_additions:
                    if v121_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.2.1 Qwen Image workflow")
                elif key in v119_additions:
                    if v119_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.1.9 YuE2 LoRA workflow")
                elif key in v118_additions:
                    if v118_additions[key] != workflow:
                        errors.append(f"{path}: differs from deterministic v1.1.8 model workflow")
                elif addition is not None:
                    expected = migrate_workflow(build_addition(addition), key)
                    if expected != workflow:
                        errors.append(f"{path}: differs from deterministic pinned-template addition")
                elif autosongwriter is not None:
                    source = git_ref_json(f"workflows/{autosongwriter.source}")
                    expected = consolidate_v093_autosongwriter(source, autosongwriter)
                    if expected != workflow:
                        errors.append(f"{path}: differs from deterministic v0.9.3 AutoSongwriter consolidation")
                    totals["old_nodes"] += sum(
                        len(graph.get("nodes", [])) for _, graph in graph_locator(source)
                    )
                    totals["old_links"] += sum(
                        len(graph.get("links", []) or []) for _, graph in graph_locator(source)
                    )
                else:
                    v095_source = v095_addition_sources().get(key)
                    if v095_source is not None:
                        source = git_ref_json(f"workflows/{v095_source}")
                        expected = migrate_workflow(source, key)
                        if expected != workflow:
                            errors.append(f"{path}: differs from deterministic canonical-source/release migration")
                        totals["old_nodes"] += sum(
                            len(graph.get("nodes", [])) for _, graph in graph_locator(source)
                        )
                        totals["old_links"] += sum(
                            len(graph.get("links", []) or []) for _, graph in graph_locator(source)
                        )
                    elif key == V113_TARGET_PATH:
                        # v1.1.3: aus einer der drei abgeloesten Enhancer-Quellen deterministisch erzeugt
                        source = git_ref_json(f"workflows/{V113_TARGET_SOURCE}")
                        if build_v113_target(source) != workflow:
                            errors.append(f"{path}: differs from deterministic v1.1.3 consolidation")
                        totals["old_nodes"] += sum(
                            len(graph.get("nodes", [])) for _, graph in graph_locator(source)
                        )
                        totals["old_links"] += sum(
                            len(graph.get("links", []) or []) for _, graph in graph_locator(source)
                        )
                    else:
                        errors.append(f"{path}: unexpected workflow absent from {BASELINE_REF}")
                errors.extend(path_errors)
        else:
            errors.extend(path_errors)
    # v1.2.1 adds two flat Qwen Image 2.1 workflows: +65 nodes, +24 notes, +44 links.
    # v1.2.2 replaces the one-node H3 Director graph with the FastH3 extend pipeline: +61 nodes, +24 notes, +57 links.
    # v1.2.3 adds three flat video-upscale workflows (new category): +214 nodes, +94 notes, +187 links.
    # v1.2.4 adds the Qwen Image 2.1 background remover (+37 nodes, +14 notes, +25 links) and links MV 0's
    # model_info into the music-video encoder (+1 link).
    # v1.2.5 replaces the music video's Pixaroma image gate with two MV 5b review nodes (scene 1 and loop), each with its
    # parameter note: +3 nodes, +2 notes, +1 link.
    # v1.2.6 adds the flat WAN 2.2 video-upscale workflow: +1 file, +64 nodes, +27 notes, +52 links, +1 timer.
    # v1.2.7 adds MV 5c to the music video (one upscale switch, two upscale nodes behind the reviews, the UPSCALE note
    # and their parameter notes): +7 nodes, +3 notes, +10 links.
    # v1.2.8 adds five flat workflows (Qwen Image 2.1 mask inpaint; SDPose pose and Depth Anything 3 depth from image
    # and video, new category "Pose & Depth"): +5 files, +157 nodes, +65 notes, +109 links, +5 timers.
    # v1.2.9 adds four flat Ming Image workflows (design text to image, transparent RGBA, image edit, Design-Layer
    # decomposition): +4 files, +170 nodes, +72 notes, +111 links, +4 timers.
    # v1.3.0 adds the flat image prompt enhancer workflow (Qwen3.8 27B writer, optional image, two text views):
    # +1 file, +11 nodes, +2 notes, +4 links, +1 timer.
    # v1.3.1 rebuilds the two finetunes filed as SDXL on their real architecture (Z-Image Turbo, FLUX.1 dev):
    # +12 nodes, +5 notes, +3 links; the FLUX.1 Kontext character-keep negative gets its missing input link back and
    # the Ideogram 4 idea -> JSON -> image writer now feeds the prompt builder (+2 links); the other repairs (the
    # multi-checkpoint chain moves one link) and the renames keep every count.
    # v1.3.2 adds four flat Qwen Image 2.1 workflows (LanPaint mask inpaint; AnyAngle with TripoSplat renders from four
    # cameras, with an own guide image and with the AnyAngle Studio editor): +4 files, +220 nodes, +94 notes, +176 links,
    # +4 timers.
    # v1.3.3 migrates MiniMax_FastH3_INT8-Video-Ultimate-Upscale from PlagueKind's removed MMH3UltimateUpscale to
    # LBH-123-AI's MinimaxH3LatentUpscaler3D + MMH3SplitUpscale: +10 nodes, +5 notes, +6 links.
    # v1.4.0 retires legacy/superseded model eras (SDXL/SD2.1/FLUX.1/FLUX.2-Dev/LTX-2.3/YuE1/etc. + Pixaroma Demos),
    # consolidates same-family workflows into lazy-switched RODENT Kombiworkflows, upgrades LiveAvatar-13 to INT8, and
    # adds 6 new 2026 model suites (ACE Music V1 Flash, RelayVSR 2x/4x, BiRefNet v2 + RMBG 3.0, Ideogram 4.6, Ming 0.2,
    # Comfy Tatami): 114 workflows across 28 categories (97 with PixaromaRunTimer, 17 timer-free Live Avatar roots).
    # v1.4.1 wires the missing mosstts_model link on MossTTSContinueSpeech in the MOSS-TTS Kombiworkflow (+1 link)
    # and fixes Frontend 1.62+ widgets_values_named, comfyui-rmbg 3.6.0, qwen3-tts-comfyui 1.1.0, and AnyAngle defaults.
    expected = {"files": 114, "graphs": 135, "nodes": 6443, "notes": 2961, "links": 4644, "timers": 97}
    actual = {"files": len(paths), **{k: totals[k] for k in ("graphs", "nodes", "notes", "links", "timers")}}
    if not args.skip_collection_totals:
        for key, value in expected.items():
            if actual[key] != value:
                errors.append(f"collection total {key}={actual[key]}, expected {value}")
    if args.against_head and (totals["old_nodes"] == 0 or totals["old_links"] == 0):
        errors.append("HEAD comparison produced no baseline nodes or links")
    print(json.dumps({"actual": actual, "head": {"nodes": totals["old_nodes"], "links": totals["old_links"]}, "errors": len(errors)}, indent=2))
    if errors:
        print("\n".join(errors[:100]), file=sys.stderr)
        if len(errors) > 100: print(f"... {len(errors)-100} more errors", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
