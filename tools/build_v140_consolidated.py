#!/usr/bin/env python3
"""Deterministically build the 33 consolidated RODENT Kombiworkflows + LiveAvatar-13 INT8 upgrade for v1.4.0.

Reads baseline v1.3.5 graphs via ``git show v1.3.5:workflows/<path>`` so rebuilds are
100% deterministic before and after committing v1.4.0 (including in CI where L:\\ComfyUI
is absent). Every consolidated workflow uses lazy ``ComfySwitchNode`` + ``PrimitiveBoolean``
switches (and muted ``mode=2`` optional sinks/loaders where appropriate), zero upstream
OUTPUT_NODE leaks on exclusive branches, normalized existing sample inputs, unified
``DaWMultiGPUDeviceControl``, German RODENT layout, and ``PixaromaRunTimer`` (except
``Live Avatar/*``, which remains strictly timer-free).
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import migrate_workflows_v092 as migration
from tools.generate_dual_gpu_workflows import install_run_timer
from tools.refine_workflows import refine_workflow
from tools.rodent_layout import apply_rodent_layout
from tools.upgrade_v097 import _rebuild_link_references

SCHEMAS_PATH = ROOT / "tools" / "workflow_templates" / "v140" / "node-schemas.json"
RELEASE = "v1.4.0"
MARKER = "dawasteh_v140"
BS = "\\"

# Deterministic set of existing media files in L:\ComfyUI\ComfyUI\input\
VALID_INPUT_FILES = {
    "02_Avatar_Transparent_00001_.png",
    "13_mouth_open_different_gaze_00001_.png",
    "13_mouth_open_gaze_closeup_img00031_00001_.png",
    "13_profile_left_00001_.png",
    "13_rmbg_left_img00031_00001_.png",
    "13_rmbg_right_img00031_00001_.png",
    "13_smile_closeup_img00031_00001_.png",
    "13_three_quarter_left_00001_.png",
    "13_three_quarter_right_00001_.png",
    "Acting Out.mp3",
    "All G-Man Speeches (1998 - 2025).mp3",
    "AngelaMerkel_Ref_Audio.mp3",
    "angry_broccoli.png",
    "AttackOnPanda.png",
    "ausflugsziel-schloss-neuschwanstein.webp",
    "clothing_light_blue_denim_shirt.png",
    "ComfyUI-close_up_00001_.png",
    "ComfyUI-wide_shot_00001_.png",
    "cyber_samurai_chainsaw_lunge_video.mp4",
    "dancer.png",
    "DaPanda_00001_.png",
    "DaPanda_00008_.png",
    "DaWasteh-Girl1-Sheet-II.png",
    "dette.jpg",
    "empty_room_assembly.mp4",
    "example.png",
    "flash.png",
    "Flash2.jpg",
    "game_128_00001_.png",
    "GimmeMore_DanceChallenge.mp4",
    "group_photo.png",
    "ideogram__00021.png",
    "ideogram__00044.png",
    "ideogram__00047.png",
    "image4.png",
    "live-avatar-smoke-transparent.png",
    "liveavatar-img-00031.png",
    "LTX_Director_00001_.mp4",
    "man_in_the_rain.mp4",
    "man_playing_violin.mp4",
    "ming_card_making_input.png",
    "mira_test_home_office.png",
    "mira_test_hotel_lobby.png",
    "modern_living_room.png",
    "neon_cyborg_portrait.png",
    "Nerian_Merrow.png",
    "original-face-projection.png",
    "Pandarina.png",
    "pink_hair_mech_arms_ref.png",
    "PNG_00001_.png",
    "PNG_00002_.png",
    "portrait_model_denim.png",
    "retro_futuristic_home.png",
    "robot_hand_back.png",
    "robot_hand_energy.png",
    "street_dance_drive.mp4",
    "SystemTricorder.png",
    "Tanzkurs.jpeg",
    "TaylorSwift_Ref_Audio.mp3",
    "v118_asset.png",
    "viking_wolf_rune_axe.png",
}

OUTPUT_NODE_TYPES = {
    "SaveImage",
    "PreviewImage",
    "PixaromaSaveImage",
    "PixaromaPreview",
    "PixaromaCompare",
    "SaveVideo",
    "VHS_VideoCombine",
    "SaveAudio",
    "SaveAudioMP3",
    "SaveAudioOpus",
    "SaveAudioAdvanced",
    "PreviewAudio",
    "SaveGLB",
    "Save3DAdvanced",
    "Preview3D",
    "Preview3DAdvanced",
    "MaskPreview",
    "PreviewAny",
    "PixaromaShowText",
    "ShowText|pysssss",
    "Display Any (rgthree)",
    "Easy showAnything",
    "Image Comparer (rgthree)",
    "DaWSaveDepth16",
    "SavePoseKpsAsJsonFile",
    "FB_Qwen3TTSSaveVoice",
    "SaveAnimatedWEBP",
    "PixaromaSaveText",
    "DaWVUSaveBlock",
    "DaWVUFinalize",
}

IMAGE_LOADERS = {"LoadImage", "PixaromaLoadImage", "AILab_LoadImage"}
VIDEO_LOADERS = {"LoadVideo", "VHS_LoadVideo", "DaWLoadVideoBatches"}
AUDIO_LOADERS = {"LoadAudio", "VHS_LoadAudioUpload"}

_V135_CACHE: dict[str, dict[str, Any]] = {}


def load_v135(rel: str) -> dict[str, Any]:
    if rel not in _V135_CACHE:
        raw = subprocess.check_output(
            ["git", "show", f"v1.3.5:workflows/{rel}"],
            cwd=str(ROOT),
        )
        _V135_CACHE[rel] = json.loads(raw.decode("utf-8"))
    return copy.deepcopy(_V135_CACHE[rel])


def _max_ids(w: dict[str, Any]) -> tuple[int, int]:
    max_n = max([0] + [int(n["id"]) for n in w.get("nodes", [])])
    max_l = max([0] + [int(l[0]) for l in w.get("links", [])])
    return max_n, max_l


def _remove_nodes(w: dict[str, Any], remove_ids: set[int]) -> None:
    if not remove_ids:
        return
    w["nodes"] = [n for n in w.get("nodes", []) if n["id"] not in remove_ids]
    w["links"] = [
        l for l in w.get("links", []) if l[1] not in remove_ids and l[3] not in remove_ids
    ]
    _rebuild_link_references(w)


def _bypass_single_passthrough(graph: dict[str, Any], node_types: set[str]) -> None:
    """Bypass Select*Device nodes so migration installs a single unified DaWMultiGPUDeviceControl."""
    links = graph.get("links", [])
    is_dict_links = bool(links and isinstance(links[0], dict))
    to_remove: set[int] = set()
    for n in list(graph.get("nodes", [])):
        if n.get("type") not in node_types:
            continue
        in_link_id = n["inputs"][0].get("link") if n.get("inputs") else None
        if is_dict_links:
            in_link = next((l for l in links if l.get("id") == in_link_id), None)
            if in_link is not None:
                src_id, src_slot = in_link["origin_id"], in_link["origin_slot"]
                for l in links:
                    if l.get("origin_id") == n["id"] and l.get("origin_slot") == 0:
                        l["origin_id"] = src_id
                        l["origin_slot"] = src_slot
        else:
            in_link = next((l for l in links if l[0] == in_link_id), None)
            if in_link is not None:
                src_id, src_slot = in_link[1], in_link[2]
                for l in links:
                    if l[1] == n["id"] and l[2] == 0:
                        l[1] = src_id
                        l[2] = src_slot
        to_remove.add(n["id"])
    if to_remove:
        graph["nodes"] = [n for n in graph.get("nodes", []) if n["id"] not in to_remove]
        if is_dict_links:
            graph["links"] = [
                l for l in links
                if l.get("origin_id") not in to_remove and l.get("target_id") not in to_remove
            ]
        else:
            graph["links"] = [
                l for l in links if l[1] not in to_remove and l[3] not in to_remove
            ]


def _rebuild_subgraph_links(g: dict[str, Any]) -> None:
    """Rebuild node input/output link refs and subgraph input/output linkIds for both dict and list links."""
    by_id = {n["id"]: n for n in g.get("nodes", [])}
    for n in g.get("nodes", []):
        for inp in n.get("inputs", []):
            inp["link"] = None
        for out in n.get("outputs", []):
            out["links"] = []
    for item in g.get("inputs", []):
        if isinstance(item, dict):
            item["linkIds"] = []
    for item in g.get("outputs", []):
        if isinstance(item, dict):
            item["linkIds"] = []
    in_id = (g.get("inputNode") or {}).get("id")
    out_id = (g.get("outputNode") or {}).get("id")
    for l in g.get("links", []):
        if isinstance(l, dict):
            lid = l["id"]
            src_id, src_slot = l["origin_id"], l["origin_slot"]
            dst_id, dst_slot = l["target_id"], l["target_slot"]
        else:
            lid, src_id, src_slot, dst_id, dst_slot = l[0], l[1], l[2], l[3], l[4]
        if src_id == in_id and src_slot < len(g.get("inputs", [])):
            g["inputs"][src_slot].setdefault("linkIds", []).append(lid)
        elif src_id in by_id and src_slot < len(by_id[src_id].get("outputs", [])):
            by_id[src_id]["outputs"][src_slot].setdefault("links", []).append(lid)
        if dst_id == out_id and dst_slot < len(g.get("outputs", [])):
            g["outputs"][dst_slot].setdefault("linkIds", []).append(lid)
        elif dst_id in by_id and dst_slot < len(by_id[dst_id].get("inputs", [])):
            by_id[dst_id]["inputs"][dst_slot]["link"] = lid


def _strip_subgraph_device_control(w: dict[str, Any]) -> None:
    """Strip previously injected v0.9.2 daw_*_device ports & inner Select*Device nodes from subgraphs."""
    daw_names = {"daw_model_device", "daw_clip_device", "daw_vae_device"}
    sg_ids = {sg["id"] for sg in w.get("definitions", {}).get("subgraphs", [])}

    def _clean_graph(g: dict[str, Any], is_sub: bool) -> None:
        _bypass_single_passthrough(g, {"SelectModelDevice", "SelectCLIPDevice", "SelectVAEDevice"})
        # Drop any generated explanation notes inside subgraphs
        note_ids = {
            n["id"] for n in g.get("nodes", [])
            if n.get("type") in {"MarkdownNote", "Note"} and str(n.get("title", "")).startswith("Erklärung ·")
        }
        if note_ids:
            g["nodes"] = [n for n in g.get("nodes", []) if n["id"] not in note_ids]
        # Clean daw_*_device inputs on subgraph definition
        if is_sub and g.get("inputs"):
            removed_link_ids: set[int] = set()
            kept_inputs = []
            for item in g["inputs"]:
                if item.get("name") in daw_names:
                    removed_link_ids.update(item.get("linkIds") or [])
                else:
                    kept_inputs.append(item)
            g["inputs"] = kept_inputs
            if removed_link_ids:
                links = g.get("links", [])
                if links and isinstance(links[0], dict):
                    g["links"] = [l for l in links if l.get("id") not in removed_link_ids]
                else:
                    g["links"] = [l for l in links if l[0] not in removed_link_ids]
        # Clean daw_*_device slots on subgraph instance nodes
        for n in g.get("nodes", []):
            if n.get("type") in sg_ids:
                old_ins = n.get("inputs", [])
                removed_count = sum(1 for inp in old_ins if inp.get("name") in daw_names)
                if removed_count:
                    removed_lids = {inp.get("link") for inp in old_ins if inp.get("name") in daw_names and inp.get("link") is not None}
                    n["inputs"] = [inp for inp in old_ins if inp.get("name") not in daw_names]
                    links = g.get("links", [])
                    if links and isinstance(links[0], dict):
                        g["links"] = [l for l in links if l.get("id") not in removed_lids]
                    else:
                        g["links"] = [l for l in links if l[0] not in removed_lids]
                    wv = n.get("widgets_values")
                    if isinstance(wv, list) and len(wv) >= removed_count and all(
                        (isinstance(x, str) and (x.startswith("gpu:") or x == "cpu")) for x in wv[-removed_count:]
                    ):
                        del wv[-removed_count:]
        if is_sub:
            _rebuild_subgraph_links(g)
        for child in g.get("definitions", {}).get("subgraphs", []):
            _clean_graph(child, True)

    _clean_graph(w, False)


def strip_scaffolding(w: dict[str, Any]) -> dict[str, Any]:
    """Remove generated notes, timers, old GPU controls/selectors, and groups before merging."""
    w = copy.deepcopy(w)
    _strip_subgraph_device_control(w)
    remove_ids = {
        n["id"]
        for n in w.get("nodes", [])
        if n.get("type") in {"MarkdownNote", "Note", "PixaromaRunTimer", "DaWMultiGPUDeviceControl", "PixaromaNote", "PixaromaLabel"}
    }
    _remove_nodes(w, remove_ids)
    w["groups"] = []
    extra = w.get("extra")
    if isinstance(extra, dict):
        for k in list(extra.keys()):
            if k.startswith("dawasteh_"):
                extra.pop(k, None)
    return w


def _find_incoming_link(w: dict[str, Any], node_id: int, slot_idx: int = 0) -> list[Any] | None:
    node = next((n for n in w["nodes"] if n["id"] == node_id), None)
    if not node or slot_idx >= len(node.get("inputs", [])):
        return None
    lid = node["inputs"][slot_idx].get("link")
    if lid is None:
        return None
    return next((l for l in w["links"] if l[0] == lid), None)


def _find_input_by_name(node: dict[str, Any], name: str) -> int:
    for idx, inp in enumerate(node.get("inputs", [])):
        if inp.get("name") == name:
            return idx
    raise KeyError(f"Input {name!r} not found on node #{node['id']} ({node['type']})")


def _ancestors_of(w: dict[str, Any], seed_ids: set[int]) -> set[int]:
    link_by_id = {l[0]: l for l in w.get("links", [])}
    by_id = {n["id"]: n for n in w.get("nodes", [])}
    visited: set[int] = set()
    stack = list(seed_ids)
    while stack:
        nid = stack.pop()
        if nid in visited or nid not in by_id:
            continue
        visited.add(nid)
        for inp in by_id[nid].get("inputs", []):
            lid = inp.get("link")
            if lid in link_by_id:
                stack.append(link_by_id[lid][1])
    return visited


def extract_branch(
    rel: str,
    *,
    preferred_outputs: tuple[str, ...],
    output_slot_idx: int = 0,
    input_name: str | None = None,
    prefer_last: bool = False,
) -> tuple[dict[str, Any], tuple[int, int, str], dict[str, Any]]:
    """Load v1.3.5 workflow, capture its primary terminal output producer, and prune all OUTPUT_NODEs."""
    w = strip_scaffolding(load_v135(rel))
    candidates = [
        n for n in w["nodes"]
        if n.get("mode", 0) == 0 and n.get("type") in preferred_outputs
    ]
    if not candidates:
        candidates = [n for n in w["nodes"] if n.get("type") in preferred_outputs]
    if not candidates:
        raise RuntimeError(f"No output node in {preferred_outputs} found in {rel}")
    # Order by preferred_outputs priority
    prio = {t: i for i, t in enumerate(preferred_outputs)}
    candidates.sort(key=lambda n: (prio.get(n["type"], 99), -n["id"] if prefer_last else n["id"]))
    out_node = candidates[0]
    sidx = _find_input_by_name(out_node, input_name) if input_name else output_slot_idx
    link = _find_incoming_link(w, out_node["id"], sidx)
    if link is None:
        raise RuntimeError(f"Primary output #{out_node['id']} ({out_node['type']}) has unlinked slot {sidx} in {rel}")
    src_id, src_slot, slot_type = int(link[1]), int(link[2]), str(link[5])
    out_copy = copy.deepcopy(out_node)
    # Keep ONLY strict ancestors of src_id (automatically drops ALL OUTPUT_NODEs and unconnected previews!)
    keep = _ancestors_of(w, {src_id})
    # Bypass any inline passthrough display nodes (e.g. PixaromaShowText in an LLM->Song chain)
    # so zero OUTPUT_NODEs remain upstream of ComfySwitchNode on exclusive branches.
    passthrough_displays = {
        n["id"] for n in w["nodes"]
        if n["id"] in keep and n["id"] != src_id and n["type"] in {
            "PixaromaShowText", "PreviewAny", "Display Any (rgthree)", "Easy showAnything", "ShowText|pysssss",
        }
    }
    if passthrough_displays:
        _bypass_single_passthrough(
            w,
            {n["type"] for n in w["nodes"] if n["id"] in passthrough_displays},
        )
        _rebuild_link_references(w)
        keep = _ancestors_of(w, {src_id})
    leaked_outputs = {
        n["id"] for n in w["nodes"]
        if n["id"] in keep and n["type"] in OUTPUT_NODE_TYPES and n["id"] != src_id
    }
    if leaked_outputs:
        raise RuntimeError(f"Leaked OUTPUT_NODE in ancestor set of {rel}: {leaked_outputs}")
    drop = {n["id"] for n in w["nodes"] if n["id"] not in keep}
    _remove_nodes(w, drop)
    return w, (src_id, src_slot, slot_type), out_copy


def merge_into(target: dict[str, Any], source: dict[str, Any], label_prefix: str = "") -> dict[int, int]:
    """Merge nodes, links, and subgraphs from ``source`` into ``target`` with fresh disjoint IDs."""
    max_n, max_l = _max_ids(target)
    id_map: dict[int, int] = {}
    for n in source.get("nodes", []):
        max_n += 1
        old_id = int(n["id"])
        id_map[old_id] = max_n
        nc = copy.deepcopy(n)
        nc["id"] = max_n
        nc["order"] = max_n
        if label_prefix and nc.get("type") in (
            "LoadImage", "PixaromaLoadImage", "AILab_LoadImage", "LoadVideo", "VHS_LoadVideo",
            "LoadAudio", "VHS_LoadAudioUpload", "PixaromaPrompt", "CLIPTextEncode",
            "PrimitiveStringMultiline", "PrimitiveString", "PixaromaText",
        ):
            t = nc.get("title") or nc["type"]
            if not t.startswith(label_prefix):
                nc["title"] = f"{label_prefix} · {t}"
        for inp in nc.get("inputs", []):
            inp["link"] = None
        for out in nc.get("outputs", []):
            out["links"] = []
        target["nodes"].append(nc)

    for l in source.get("links", []):
        max_l += 1
        target["links"].append([
            max_l,
            id_map[int(l[1])],
            int(l[2]),
            id_map[int(l[3])],
            int(l[4]),
            l[5],
        ])

    src_sgs = source.get("definitions", {}).get("subgraphs", [])
    if src_sgs:
        tgt_defs = target.setdefault("definitions", {})
        tgt_sgs = tgt_defs.setdefault("subgraphs", [])
        existing_by_id = {sg["id"]: sg for sg in tgt_sgs}
        for sg in src_sgs:
            sg_id = sg["id"]
            if sg_id not in existing_by_id:
                tgt_sgs.append(copy.deepcopy(sg))
                existing_by_id[sg_id] = sg

    _rebuild_link_references(target)
    return id_map


def add_node(
    w: dict[str, Any],
    schemas: dict[str, Any],
    kind: str,
    title: str | None = None,
    *,
    mode: int = 0,
    **values: Any,
) -> dict[str, Any]:
    schema = schemas[kind]
    max_n, _ = _max_ids(w)
    nid = max_n + 1
    n: dict[str, Any] = {
        "id": nid,
        "type": kind,
        "title": title or schema.get("display_name", kind),
        "pos": [0, 0],
        "size": [360, 140],
        "flags": {},
        "order": nid,
        "mode": mode,
        "inputs": [],
        "outputs": [],
        "properties": {"Node name for S&R": kind},
        "widgets_values": [],
    }
    for section in ("required", "optional"):
        for name, spec in schema.get("input", {}).get(section, {}).items():
            typ = spec[0]
            cfg = spec[1] if len(spec) > 1 and isinstance(spec[1], dict) else {}
            is_widget = not cfg.get("forceInput") and (
                isinstance(typ, list)
                or typ in ("COMBO", "STRING", "INT", "FLOAT", "BOOLEAN", "COMFY_DYNAMICCOMBO_V3", "LOAD_3D", "COLOR")
            )
            slot: dict[str, Any] = {
                "name": name,
                "type": "COMBO" if isinstance(typ, list) else typ,
                "link": None,
            }
            if section == "optional":
                slot["shape"] = 7
            if is_widget:
                options = typ if isinstance(typ, list) else cfg.get("options", [])
                default = cfg.get(
                    "default",
                    options[0] if options else {"STRING": "", "INT": 0, "FLOAT": 0.0, "BOOLEAN": False}.get(typ, ""),
                )
                if isinstance(default, dict) and "key" in default:
                    default = default["key"]
                n["widgets_values"].append(values.pop(name, default))
                if cfg.get("control_after_generate"):
                    n["widgets_values"].append(values.pop(f"{name}_control", "fixed"))
                slot["widget"] = {"name": name}
            n["inputs"].append(slot)
    if values:
        raise ValueError(f"Unused widget values for {kind}: {values}")
    outs = schema.get("output", [])
    out_names = schema.get("output_name", outs)
    for idx, otyp in enumerate(outs):
        n["outputs"].append({
            "name": out_names[idx] if idx < len(out_names) else otyp,
            "type": otyp,
            "links": [],
        })
    w["nodes"].append(n)
    return n


def add_link(
    w: dict[str, Any],
    src_id: int,
    src_slot: int,
    dst_id: int,
    dst_slot: int,
    typ: str,
) -> int:
    _, max_l = _max_ids(w)
    lid = max_l + 1
    # Remove any previous link on (dst_id, dst_slot)
    w["links"] = [l for l in w["links"] if not (l[3] == dst_id and l[4] == dst_slot)]
    w["links"].append([lid, src_id, src_slot, dst_id, dst_slot, typ])
    _rebuild_link_references(w)
    return lid


def add_switch(
    w: dict[str, Any],
    schemas: dict[str, Any],
    switch_bool_id: int,
    on_false: tuple[int, int, str],
    on_true: tuple[int, int, str],
    title: str,
    typ: str | None = None,
) -> tuple[int, int, str]:
    sw = add_node(w, schemas, "ComfySwitchNode", title)
    resolved_type = typ or on_false[2] or on_true[2] or "*"
    sw["inputs"][1]["type"] = resolved_type
    sw["inputs"][2]["type"] = resolved_type
    sw["outputs"][0]["type"] = resolved_type
    add_link(w, switch_bool_id, 0, sw["id"], 0, "BOOLEAN")
    add_link(w, on_false[0], on_false[1], sw["id"], 1, resolved_type)
    add_link(w, on_true[0], on_true[1], sw["id"], 2, resolved_type)
    return (sw["id"], 0, resolved_type)


def replace_model_strings(w: dict[str, Any], replacements: dict[str, str]) -> None:
    def _walk(obj: Any) -> Any:
        if isinstance(obj, str):
            for old, new in replacements.items():
                if obj == old:
                    return new
            return obj
        if isinstance(obj, list):
            return [_walk(x) for x in obj]
        if isinstance(obj, dict):
            return {k: _walk(v) for k, v in obj.items()}
        return obj

    for n in w.get("nodes", []):
        if "widgets_values" in n:
            n["widgets_values"] = _walk(n["widgets_values"])
    for sg in w.get("definitions", {}).get("subgraphs", []):
        for n in sg.get("nodes", []):
            if "widgets_values" in n:
                n["widgets_values"] = _walk(n["widgets_values"])


def normalize_active_inputs(w: dict[str, Any]) -> None:
    """Guarantee every active media loader references an existing file in L:\\ComfyUI\\ComfyUI\\input\\."""
    def _fix_nodes(nodes_list: list[dict[str, Any]]) -> None:
        for n in nodes_list:
            if n.get("mode", 0) != 0:
                continue
            t = n.get("type")
            wv = n.get("widgets_values")
            if t in IMAGE_LOADERS:
                if t == "AILab_LoadImage" and isinstance(wv, list) and len(wv) >= 2:
                    if wv[1] not in VALID_INPUT_FILES:
                        wv[1] = "example.png"
                elif isinstance(wv, list) and wv and isinstance(wv[0], str):
                    if wv[0] not in VALID_INPUT_FILES:
                        wv[0] = "example.png"
            elif t in VIDEO_LOADERS:
                if isinstance(wv, list) and wv and isinstance(wv[0], str):
                    if wv[0] not in VALID_INPUT_FILES:
                        wv[0] = "cyber_samurai_chainsaw_lunge_video.mp4"
                elif isinstance(wv, dict) and "video" in wv and isinstance(wv["video"], str):
                    if wv["video"] not in VALID_INPUT_FILES:
                        wv["video"] = "cyber_samurai_chainsaw_lunge_video.mp4"
            elif t in AUDIO_LOADERS:
                if isinstance(wv, list) and wv and isinstance(wv[0], str):
                    if wv[0] not in VALID_INPUT_FILES:
                        wv[0] = "TaylorSwift_Ref_Audio.mp3"
                elif isinstance(wv, dict) and "audio" in wv and isinstance(wv["audio"], str):
                    if wv["audio"] not in VALID_INPUT_FILES:
                        wv["audio"] = "TaylorSwift_Ref_Audio.mp3"

    _fix_nodes(w.get("nodes", []))
    for sg in w.get("definitions", {}).get("subgraphs", []):
        _fix_nodes(sg.get("nodes", []))


def _force_large_clip_gpu0(w: dict[str, Any]) -> None:
    """Large >=14 GB CLIP/LLM encoders must never default clip_device to gpu:1 (16 GB)."""
    raw = json.dumps(w, ensure_ascii=False).lower()
    if any(tok in raw for tok in ("qwen3vl_32b", "gemma4-12b", "gemma_3_12b", "ming_image_0.2_ling_mini_2.0")):
        for n in w.get("nodes", []):
            if n.get("type") == "DaWMultiGPUDeviceControl":
                wv = n.get("widgets_values")
                if isinstance(wv, list) and len(wv) >= 3:
                    wv[1] = "gpu:0"


def normalize_cnr_widget_schemas(w: dict[str, Any]) -> None:
    """Keep CNR node widgets_values aligned with updated upstream schemas (v1.4.1 live audit).

    - comfyui-rmbg 3.6.0 inserted ``unload_model`` (BOOLEAN) at index 7 before ``background``.
    - qwen3-tts-comfyui 1.1.0 inserted ``instruct`` (STRING) at index 14 before ``attention``.
    - FB_Qwen3TTSLoadSpeaker must never ship personal ``Basti_Ref_Audio.wav`` references.
    """
    def _fix(nodes_list: list[dict[str, Any]]) -> None:
        for n in nodes_list:
            t = n.get("type")
            wv = n.get("widgets_values")
            if not isinstance(wv, list):
                continue
            if t == "RMBG" and len(wv) == 9 and wv[7] in ("Alpha", "Color"):
                wv.insert(7, False)
            elif t == "FB_Qwen3TTSVoiceClone" and len(wv) == 17 and wv[14] in ("auto", "sage_attn", "flash_attn", "sdpa", "eager"):
                wv.insert(14, "")
            elif t == "FB_Qwen3TTSLoadSpeaker" and wv and wv[0] == "Basti_Ref_Audio.wav":
                wv[0] = "Male.wav" if n.get("id") == 26 else "Female.wav"

    _fix(w.get("nodes", []))
    for sg in (w.get("definitions") or {}).get("subgraphs") or []:
        _fix(sg.get("nodes", []))


def finalize_workflow(
    w: dict[str, Any],
    rel: str,
    banner_title: str,
    banner_markdown: str,
    *,
    schemas: dict[str, Any] | None = None,
    with_timer: bool = True,
    force_all_gpu0: bool = False,
) -> dict[str, Any]:
    """Run standard RODENT + Dual-GPU + Refine + Timer pipeline on a built workflow."""
    sc = schemas if schemas is not None else json.loads(SCHEMAS_PATH.read_text(encoding="utf-8"))
    # ComfyUI Frontend 1.62+ prefers stale widgets_values_named over widgets_values when loading; drop it everywhere.
    for n in w.get("nodes", []):
        n.pop("widgets_values_named", None)
    for sg in (w.get("definitions") or {}).get("subgraphs") or []:
        for n in sg.get("nodes", []):
            n.pop("widgets_values_named", None)
    normalize_cnr_widget_schemas(w)
    normalize_active_inputs(w)
    _rebuild_link_references(w)

    # Prepend banner MarkdownNote
    max_n, _ = _max_ids(w)
    note = {
        "id": max_n + 1,
        "type": "MarkdownNote",
        "title": f"START HIER · {banner_title}",
        "pos": [0, 0],
        "size": [680, 360],
        "flags": {},
        "order": 0,
        "mode": 0,
        "inputs": [],
        "outputs": [],
        "properties": {"Node name for S&R": "MarkdownNote"},
        "widgets_values": [banner_markdown],
    }
    w["nodes"].append(note)

    if with_timer:
        install_run_timer(w)
    w["id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"dawasteh-v140:{rel}"))
    w["revision"] = 0
    extra = w.setdefault("extra", {})
    extra[MARKER] = {"version": 1, "release": RELEASE, "workflow": rel, "consolidated": True}

    _rebuild_link_references(w)
    refine_workflow(w, sc)
    before = copy.deepcopy(migration.OBJECT_INFO)
    try:
        migration.OBJECT_INFO.update(sc)
        result = migration.migrate_workflow(w, rel)
    finally:
        migration.OBJECT_INFO.clear()
        migration.OBJECT_INFO.update(before)

    if force_all_gpu0:
        for n in result.get("nodes", []):
            if n.get("type") == "DaWMultiGPUDeviceControl":
                n["widgets_values"] = ["gpu:0", "gpu:0", "gpu:0"]
            elif n.get("type") in ("SelectModelDevice", "SelectCLIPDevice", "SelectVAEDevice"):
                n["widgets_values"] = ["gpu:0"]
    _force_large_clip_gpu0(result)
    for n in result.get("nodes", []):
        if n.get("type") == "MarkdownNote" and str(n.get("title", "")).startswith("START HIER"):
            text = (n.get("widgets_values") or [""])[0]
            lines = sum(max(1, (len(line) + 79) // 80) for line in str(text).splitlines())
            n["size"] = [680, max(320, 140 + lines * 22)]

    apply_rodent_layout(result, rel)
    _rebuild_link_references(result)
    result["last_node_id"] = max([int(result.get("last_node_id", 0))] + [int(n["id"]) for n in result.get("nodes", [])])
    result["last_link_id"] = max([int(result.get("last_link_id", 0))] + [int(l[0]) for l in result.get("links", [])])
    return result


def switch_merge_variants(
    rel: str,
    schemas: dict[str, Any],
    variants: list[tuple[str, str, tuple[str, ...]]],
    switch_titles: list[tuple[str, bool]],
    banner_title: str,
    banner_md: str,
    *,
    out_node_type: str | None = None,
    out_node_title: str | None = None,
    out_node_kwargs: dict[str, Any] | None = None,
    model_replacements: dict[str, str] | None = None,
    force_all_gpu0: bool = False,
    switch_type_override: str | None = None,
    post_merge_hook: Any | None = None,
) -> dict[str, Any]:
    """Generic lazy-switched N-way merger for variants producing the same primary output type.

    variants: [(branch_label, v135_rel_path, preferred_output_types), ...]
    switch_titles: len == len(variants) - 1, each (bool_switch_title, default_bool)
    """
    assert len(variants) >= 2
    assert len(switch_titles) == len(variants) - 1

    base: dict[str, Any] = {
        "nodes": [],
        "links": [],
        "groups": [],
        "config": {},
        "extra": {},
        "version": 0.4,
    }
    branch_outs: list[tuple[int, int, str]] = []
    first_out_template: dict[str, Any] | None = None

    for idx, (label, src_rel, pref_outs) in enumerate(variants):
        bw, (sid, sslot, styp), out_tpl = extract_branch(src_rel, preferred_outputs=pref_outs)
        if model_replacements:
            replace_model_strings(bw, model_replacements)
        id_map = merge_into(base, bw, label_prefix=label)
        branch_outs.append((id_map[sid], sslot, switch_type_override or styp))
        if idx == 0:
            first_out_template = out_tpl

    current = branch_outs[0]
    for i, (sw_title, sw_default) in enumerate(switch_titles):
        bnode = add_node(base, schemas, "PrimitiveBoolean", sw_title, value=sw_default)
        nxt = branch_outs[i + 1]
        current = add_switch(
            base,
            schemas,
            bnode["id"],
            current,
            nxt,
            f"MODUS-WEICHE {i + 1} · {variants[i][0]} / {variants[i + 1][0]}",
            typ=switch_type_override or current[2],
        )

    # Attach single terminal output node downstream of final switch
    if out_node_type == "PixaromaSaveImage":
        kw = dict(out_node_kwargs or {})
        pattern = kw.pop("filename_prefix", "DaWasteh_Kombi")
        out_n = add_node(base, schemas, "PixaromaSaveImage", out_node_title or "PixaromaSaveImage", **kw)
        out_n["properties"]["saveImageState"] = json.dumps({
            "version": 1, "folder": "", "pattern": pattern, "format": "png", "quality": 100,
            "embedWorkflow": True, "civitaiMeta": False, "saveOnRun": True, "counterDigits": 5,
        })
        out_n["size"] = [500, 760]
        add_link(base, current[0], current[1], out_n["id"], 0, current[2])
    elif out_node_type:
        out_n = add_node(base, schemas, out_node_type, out_node_title or out_node_type, **(out_node_kwargs or {}))
        add_link(base, current[0], current[1], out_n["id"], 0, current[2])
    else:
        assert first_out_template is not None
        max_n, _ = _max_ids(base)
        out_n = copy.deepcopy(first_out_template)
        out_n["id"] = max_n + 1
        out_n["order"] = out_n["id"]
        out_n["mode"] = 0
        for inp in out_n.get("inputs", []):
            inp["link"] = None
        for out in out_n.get("outputs", []):
            out["links"] = []
        base["nodes"].append(out_n)
        add_link(base, current[0], current[1], out_n["id"], 0, current[2])

    if post_merge_hook is not None:
        post_merge_hook(base)

    return finalize_workflow(base, rel, banner_title, banner_md, force_all_gpu0=force_all_gpu0)


# ---------------------------------------------------------------------------
# Dedicated builders for all 33 consolidated workflows + LiveAvatar-13
# ---------------------------------------------------------------------------

def build_01_scail2(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Character Animation/WAN21_SCAIL2_14B_FP8-Character-Animation+Replacement.json"
    repl = {f"SCALE2{BS}sam3.1_multiplex_fp16.safetensors": f"SAM3{BS}sam3.1_multiplex_fp16.safetensors"}

    # Branch 1: Character Animation (IMAGE -> CreateVideo -> VIDEO)
    b1, (s1, sl1, _), _ = extract_branch(
        "Character Animation/WAN21_SCAIL2_14B_FP8-Image+Video-to-Video-Character-Animation.json",
        preferred_outputs=("VHS_VideoCombine",),
    )
    replace_model_strings(b1, repl)
    # Branch 2: Character Replacement (IMAGE -> CreateVideo -> VIDEO)
    b2, (s2, sl2, _), _ = extract_branch(
        "Character Animation/WAN21_SCAIL2_14B_FP8-Image+Video-to-Video-Character-Replacement.json",
        preferred_outputs=("VHS_VideoCombine",),
    )
    replace_model_strings(b2, repl)
    # Branch 3: DPO Long-Video Replacement (already VIDEO)
    b3, (s3, sl3, _), _ = extract_branch(
        "Character Animation/WAN21_SCAIL2_14B_FP8+DPO-Image+Video-to-Long-Video-Character-Replacement.json",
        preferred_outputs=("SaveVideo",),
    )
    replace_model_strings(b3, repl)

    w: dict[str, Any] = {"nodes": [], "links": [], "groups": [], "config": {}, "extra": {}, "version": 0.4}
    m1 = merge_into(w, b1, label_prefix="ANIMATION")
    cv1 = add_node(w, sc, "CreateVideo", "ANIMATION · Frames zu Video (16 FPS)", fps=16.0)
    add_link(w, m1[s1], sl1, cv1["id"], 0, "IMAGE")

    m2 = merge_into(w, b2, label_prefix="REPLACE")
    cv2 = add_node(w, sc, "CreateVideo", "REPLACE · Frames zu Video (16 FPS)", fps=16.0)
    add_link(w, m2[s2], sl2, cv2["id"], 0, "IMAGE")

    m3 = merge_into(w, b3, label_prefix="LONG-DPO")

    sw_b1 = add_node(
        w, sc, "PrimitiveBoolean",
        "SCHALTER 1 · MODUS · False = Character Animation | True = Character Replacement",
        value=False,
    )
    sw1 = add_switch(w, sc, sw_b1["id"], (cv1["id"], 0, "VIDEO"), (cv2["id"], 0, "VIDEO"), "WEICHE 1 · Animation / Replacement", typ="VIDEO")

    sw_b2 = add_node(
        w, sc, "PrimitiveBoolean",
        "SCHALTER 2 · LANGVIDEO · False = Standard-Clip | True = DPO Long-Video Replacement",
        value=False,
    )
    sw2 = add_switch(w, sc, sw_b2["id"], sw1, (m3[s3], sl3, "VIDEO"), "WEICHE 2 · Standard / DPO Long-Video", typ="VIDEO")

    out = add_node(w, sc, "SaveVideo", "AUSGABE · SCAIL2 Video speichern", filename_prefix="video/WAN21_SCAIL2_Kombi", format="auto", codec="auto")
    add_link(w, sw2[0], 0, out["id"], 0, "VIDEO")

    return finalize_workflow(
        w, rel,
        "WAN 2.1 SCAIL2 14B · Character Animation & Replacement (Kombi)",
        "### Kombiworkflow: Character Animation · Replacement · DPO Long-Video\n"
        "- **SCHALTER 1 (`False`/`True`)**: Wechselt faul (lazy) zwischen **Character Animation** und **Character Replacement**.\n"
        "- **SCHALTER 2 (`True`)**: Aktiviert **DPO Long-Video Replacement** für längere Clips.\n"
        "- **SAM3-Pfad bereinigt**: Nutzt direkt `SAM3\\sam3.1_multiplex_fp16.safetensors`.\n"
        "- Inaktive Zweige werden dank `ComfySwitchNode` nicht berechnet.",
    )


def _build_pbr_mesh_switch(
    rel: str,
    sc: dict[str, Any],
    base_rel: str,
    title: str,
    banner_md: str,
    save_prefix: str,
) -> dict[str, Any]:
    """Share the entire 3D mesh/collision pipeline; lazy-switch Base-Mesh vs PBR-Textured-Mesh before Save3DAdvanced."""
    w = strip_scaffolding(load_v135(base_rel))
    # Find ApplyTextureToMesh -> MeshSmoothNormals -> Save3DAdvanced (textured mesh)
    apply_tex = next(n for n in w["nodes"] if n["type"] == "ApplyTextureToMesh")
    # Input 0 of ApplyTextureToMesh is the UV-unwrapped base mesh; find upstream DecimateMesh or MeshSmoothNormals
    base_mesh_link = _find_incoming_link(w, apply_tex["id"], 0)
    assert base_mesh_link is not None
    # Remove intermediate texture PreviewImage nodes so PBR stage stays 100% lazy when False!
    # Keep only Save3DAdvanced nodes (and PreviewAny report); drop PreviewImage/MaskPreview on PBR branch
    tex_ancestors = _ancestors_of(w, {apply_tex["id"]})
    base_ancestors = _ancestors_of(w, {int(base_mesh_link[1])})
    pbr_only_nodes = tex_ancestors - base_ancestors
    # Also find any PreviewImage / Preview3DAdvanced whose source is in pbr_only_nodes (or any PreviewImage fed by Bake*/VaeDecodeTexture*)
    lmap = {l[0]: l for l in w["links"]}
    drop_previews: set[int] = set()
    for n in w["nodes"]:
        if n["type"] in ("PreviewImage", "Preview3DAdvanced"):
            for inp in n.get("inputs", []):
                if inp.get("link") in lmap:
                    src = lmap[inp["link"]][1]
                    if src in pbr_only_nodes or src == apply_tex["id"]:
                        drop_previews.add(n["id"])
    # Find Save3DAdvanced fed by ApplyTextureToMesh (via MeshSmoothNormals -> MeshToFile3D -> Save3DAdvanced)
    save_nodes = [n for n in w["nodes"] if n["type"] == "Save3DAdvanced"]
    pbr_save = None
    for sn in save_nodes:
        anc = _ancestors_of(w, {sn["id"]})
        if apply_tex["id"] in anc:
            pbr_save = sn
            break
    assert pbr_save is not None
    save_in_link = _find_incoming_link(w, pbr_save["id"], 0)
    assert save_in_link is not None
    # Upstream of Save3DAdvanced is MeshToFile3D (takes MESH, outputs FILE_3D_GLB)
    exporter = next(n for n in w["nodes"] if n["id"] == int(save_in_link[1]))
    assert exporter["type"] == "MeshToFile3D", f"Expected MeshToFile3D, got {exporter['type']}"
    pbr_mesh_link = _find_incoming_link(w, exporter["id"], 0)
    assert pbr_mesh_link is not None
    pbr_src = (int(pbr_mesh_link[1]), int(pbr_mesh_link[2]), "MESH")

    # Remove previews attached downstream of pbr_src or exporter too
    for n in w["nodes"]:
        if n["type"] in ("PreviewImage", "Preview3DAdvanced"):
            for inp in n.get("inputs", []):
                if inp.get("link") in lmap and lmap[inp["link"]][1] in (pbr_src[0], exporter["id"]):
                    drop_previews.add(n["id"])
    _remove_nodes(w, drop_previews)

    raw_src = (int(base_mesh_link[1]), int(base_mesh_link[2]), "MESH")
    sw_b = add_node(
        w, sc, "PrimitiveBoolean",
        "SCHALTER · PBR-TEXTUREN · True = Komplettes PBR-Mesh (Albedo/Normal/Rough/AO) | False = Nur Basis-Mesh (schnell)",
        value=True,
    )
    sw = add_switch(w, sc, sw_b["id"], raw_src, pbr_src, "WEICHE · Basis-Mesh / PBR-Mesh", typ="MESH")
    add_link(w, sw[0], 0, exporter["id"], 0, "MESH")
    if isinstance(pbr_save.get("widgets_values"), list) and pbr_save["widgets_values"]:
        pbr_save["widgets_values"][0] = save_prefix

    return finalize_workflow(w, rel, title, banner_md)


def build_02_pixal3d(sc: dict[str, Any]) -> dict[str, Any]:
    return _build_pbr_mesh_switch(
        "Game Development/Pixal3D_INT8-Image-to-PBR-Mesh+Collision-Godot.json",
        sc,
        "Game Development/Pixal3D_INT8-Image-to-PBR-Mesh+Collision.json",
        "Pixal3D INT8 · PBR-Mesh + Collision + Godot-Presets (Kombi)",
        "### Kombiworkflow: Pixal3D Basis-Mesh · PBR-Texturierung · Collision Proxy · Godot\n"
        "- **SCHALTER · PBR-TEXTUREN (`True`/`False`)**: `True` bäckt volle PBR-Maps (Albedo, Normal, Metallic, Roughness, AO); `False` überspringt die Textur-Stage komplett (schnelles Basis-Mesh).\n"
        "- **Collision-Proxy** (`DaWCollisionProxy`) läuft automatisch für Godot/Unity mit.\n"
        "- **Godot-Empfehlungen** im `DecimateMesh`-Node: Gebäude/Props ~12.000–25.000 Faces, Charaktere ~25.000–40.000 Faces.",
        "Pixal3D/godot_pbr_asset",
    )


def build_03_trellis2(sc: dict[str, Any]) -> dict[str, Any]:
    return _build_pbr_mesh_switch(
        "Game Development/TRELLIS2_INT8-Image-to-PBR-Mesh+Collision.json",
        sc,
        "Game Development/TRELLIS2_INT8-Image-to-PBR-Mesh+Collision.json",
        "TRELLIS 2 INT8 · Basis-Mesh & PBR-Mesh + Collision (Kombi)",
        "### Kombiworkflow: TRELLIS 2 Basis-Mesh · PBR-Texturierung · Collision Proxy\n"
        "- **SCHALTER · PBR-TEXTUREN (`True`/`False`)**: `True` = komplettes PBR-GLB; `False` = schnelles un-texturiertes Basis-Mesh + Collision-Proxy.\n"
        "- Bei `False` wird die komplette TRELLIS2-Texture-Stage faul übersprungen.",
        "TRELLIS2/pbr_asset",
    )


def build_04_flux2_klein_9b_multi_edit(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image Editing/FLUX2_Klein_9B_KV_FP8-Multi-Image-Edit.json"
    w = strip_scaffolding(load_v135("Image Editing/FLUX2_Klein_9B_KV_FP8-Four-Image-Edit.json"))
    # Four-Image-Edit chain:
    # Ref1: #204 (pos), #205 (neg)
    # Ref2: #210 (pos), #209 (neg) — input 0 comes from #204 / #205
    # Ref3: #217 (pos), #218 (neg) — input 0 comes from #210 / #209
    # Ref4: #226 (pos), #227 (neg) — input 0 comes from #217 / #218
    # Insert lazy ComfySwitchNodes on Ref 2, Ref 3, Ref 4 (all default False => 1-Image Edit out of the box!)
    def _gate_ref_pair(prev_pos: int, prev_neg: int, cur_pos: int, cur_neg: int, label: str) -> tuple[int, int]:
        # Capture downstream consumers of cur_pos and cur_neg BEFORE wiring switch
        pos_consumers = [(l[3], l[4]) for l in w["links"] if l[1] == cur_pos and l[2] == 0]
        neg_consumers = [(l[3], l[4]) for l in w["links"] if l[1] == cur_neg and l[2] == 0]
        sw_b = add_node(w, sc, "PrimitiveBoolean", f"SCHALTER · {label} · False = Aus | True = Einbeziehen", value=False)
        sw_p = add_switch(w, sc, sw_b["id"], (prev_pos, 0, "CONDITIONING"), (cur_pos, 0, "CONDITIONING"), f"WEICHE · {label} (Pos)", typ="CONDITIONING")
        sw_n = add_switch(w, sc, sw_b["id"], (prev_neg, 0, "CONDITIONING"), (cur_neg, 0, "CONDITIONING"), f"WEICHE · {label} (Neg)", typ="CONDITIONING")
        for dst_id, dst_slot in pos_consumers:
            add_link(w, sw_p[0], 0, dst_id, dst_slot, "CONDITIONING")
        for dst_id, dst_slot in neg_consumers:
            add_link(w, sw_n[0], 0, dst_id, dst_slot, "CONDITIONING")
        # Also update next pair's input 0 so switches cascade cleanly!
        return sw_p[0], sw_n[0]

    p2, n2 = _gate_ref_pair(204, 205, 210, 209, "REFERENZBILD 2")
    # Ensure Ref3 reads from (p2, n2)
    add_link(w, p2, 0, 217, 0, "CONDITIONING")
    add_link(w, n2, 0, 218, 0, "CONDITIONING")
    p3, n3 = _gate_ref_pair(p2, n2, 217, 218, "REFERENZBILD 3")
    add_link(w, p3, 0, 226, 0, "CONDITIONING")
    add_link(w, n3, 0, 227, 0, "CONDITIONING")
    _gate_ref_pair(p3, n3, 226, 227, "REFERENZBILD 4")

    # Add optional lazy Qwen3.5 4B Image-to-Prompt Enhancer feeding CLIPTextEncode #6
    enh_b, (es_id, es_sl, _), _ = extract_branch(
        "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Image-to-Prompt.json",
        preferred_outputs=("PixaromaShowText", "PreviewAny"),
    )
    em = merge_into(w, enh_b, label_prefix="PROMPT-ENHANCER")
    # Connect prompt node #260 (direct prompt) vs enhancer output via ComfySwitchNode into CLIPTextEncode #6
    sw_enh_b = add_node(
        w, sc, "PrimitiveBoolean",
        "SCHALTER · PROMPT-ENHANCER · False = Direkter Edit-Prompt | True = Qwen3.5 4B Bild-zu-Prompt",
        value=False,
    )
    sw_enh = add_switch(w, sc, sw_enh_b["id"], (260, 0, "STRING"), (em[es_id], es_sl, "STRING"), "WEICHE · Direkter Prompt / Qwen3.5 Enhancer", typ="STRING")
    add_link(w, sw_enh[0], 0, 6, 1, "STRING")

    # Label the 4 LoadImage nodes clearly
    titles = {198: "1 · HAUPTBILD (immer aktiv)", 213: "2 · REFERENZBILD 2 (aktiv bei Schalter 2)", 219: "3 · REFERENZBILD 3 (aktiv bei Schalter 3)", 225: "4 · REFERENZBILD 4 (aktiv bei Schalter 4)"}
    for n in w["nodes"]:
        if n["id"] in titles:
            n["title"] = titles[n["id"]]

    return finalize_workflow(
        w, rel,
        "FLUX.2 Klein 9B KV FP8 · Multi-Image Edit (1–4 Bilder + Prompt-Enhancer)",
        "### Kombiworkflow: 1–4 Bilder Editing · Blend · Optionaler Qwen3.5 4B Prompt-Enhancer\n"
        "- **Standard**: 1-Bild-Bearbeitung (alle Zusatz-Schalter auf `False`, minimale VRAM-Last).\n"
        "- **SCHALTER REFERENZBILD 2 / 3 / 4**: Schaltet bis zu 4 Referenzbilder per `ComfySwitchNode` faul dazu (ersetzt 1-, 2-, 3-, 4-Image-Edit & Blend).\n"
        "- **SCHALTER PROMPT-ENHANCER**: Aktiviert optional lokale Qwen3.5 4B Bild-zu-Prompt-Erstellung.",
    )


def build_05_flux2_klein_9b_pixaroma_canvas(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-Canvas-to-Image.json"
    # All 3 Pixaroma Canvas workflows use identical FLUX.2 Klein 9B KV FP8 backbone;
    # start from Sketch (PixaromaPaint) and merge ONLY PixaromaComposer & Pixaroma3D + 2 lazy switches!
    w = strip_scaffolding(load_v135("Image Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-Sketch-to-Image.json"))
    paint_node = next(n for n in w["nodes"] if n["type"] == "PixaromaPaint")
    # Capture all consumers of paint_node output 0
    paint_consumers = [(l[3], l[4], l[5]) for l in w["links"] if l[1] == paint_node["id"] and l[2] == 0]

    comp_w = strip_scaffolding(load_v135("Image Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-Composition-to-Image.json"))
    comp_node = next(n for n in comp_w["nodes"] if n["type"] == "PixaromaImageComposition")
    comp_anc = _ancestors_of(comp_w, {comp_node["id"]})
    _remove_nodes(comp_w, {n["id"] for n in comp_w["nodes"] if n["id"] not in comp_anc})
    cm = merge_into(w, comp_w, label_prefix="COMPOSER")

    d3_w = strip_scaffolding(load_v135("Image Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-3D-Scene-to-Image.json"))
    d3_node = next(n for n in d3_w["nodes"] if n["type"] == "Pixaroma3D")
    d3_anc = _ancestors_of(d3_w, {d3_node["id"]})
    _remove_nodes(d3_w, {n["id"] for n in d3_w["nodes"] if n["id"] not in d3_anc})
    dm = merge_into(w, d3_w, label_prefix="3D-BUILDER")

    sw_b1 = add_node(w, sc, "PrimitiveBoolean", "SCHALTER 1 · 2D-CANVAS · False = Sketch/Paint | True = Image Composer", value=False)
    sw1 = add_switch(w, sc, sw_b1["id"], (paint_node["id"], 0, "IMAGE"), (cm[comp_node["id"]], 0, "IMAGE"), "WEICHE 1 · Paint / Composer", typ="IMAGE")

    sw_b2 = add_node(w, sc, "PrimitiveBoolean", "SCHALTER 2 · 3D-SZENE · False = 2D Canvas | True = 3D Scene Builder", value=False)
    sw2 = add_switch(w, sc, sw_b2["id"], sw1, (dm[d3_node["id"]], 0, "IMAGE"), "WEICHE 2 · 2D / 3D Builder", typ="IMAGE")

    for dst_id, dst_slot, typ in paint_consumers:
        add_link(w, sw2[0], 0, dst_id, dst_slot, typ)

    return finalize_workflow(
        w, rel,
        "FLUX.2 Klein 9B KV FP8 · Pixaroma Canvas Studio (Paint · Composer · 3D-Builder)",
        "### Kombiworkflow: Interaktive Pixaroma-Canvas-Suite (ersetzt Pixaroma Node Demos)\n"
        "- **SCHALTER 1 (`False`/`True`)**: Wechselt zwischen **Pixaroma Paint (Sketch)** und **Pixaroma Image Composer**.\n"
        "- **SCHALTER 2 (`True`)**: Aktiviert den interaktiven **Pixaroma 3D Scene Builder**.\n"
        "- Alle drei Canvas-Modi teilen sich eine einzige FLUX.2 Klein 9B KV FP8 Pipeline.",
    )


def build_06_qwen21_anyangle(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image Editing/Qwen_Image_2_1_BF16+AnyAngle-Image-to-Camera-Angle.json"

    def _mute_studio(w: dict[str, Any]) -> None:
        # AnyAngleStudioT8.VALIDATE_INPUTS rejects an empty snapshot even when behind an inactive ComfySwitchNode;
        # mute it by default so Guide-LoRA runs out of the box and Studio T8 is one Ctrl+M + Apply away.
        for n in w.get("nodes", []):
            if n.get("type") == "AnyAngleStudioT8":
                n["mode"] = 2
                n["title"] = "STUDIO-T8 · AnyAngle Studio (Strg+M aktivieren → Open Studio → Apply)"

    return switch_merge_variants(
        rel, sc,
        variants=[
            ("STUDIO-T8", "Image Editing/Qwen_Image_2_1_BF16+AnyAngle_Studio_T8-Image-to-Camera-Angle.json", ("PixaromaSaveImage", "SaveImage")),
            ("GUIDE-LORA", "Image Editing/Qwen_Image_2_1_BF16+AnyAngle_LoRA-Image+Guide-to-Camera-Angle.json", ("PixaromaSaveImage", "SaveImage")),
        ],
        switch_titles=[("SCHALTER · ANYANGLE · False = Interaktives Studio T8 | True = LoRA + Kamera-Guide-Bild", True)],
        banner_title="Qwen Image 2.1 · AnyAngle Kamera-Perspektive (Kombi)",
        banner_md="### Kombiworkflow: AnyAngle LoRA + Guide-Bild & Interaktives Studio T8\n"
                  "- **Standard (`SCHALTER = True`)**: Sofort lauffähiges **AnyAngle LoRA + Kamera-Guide-Bild** für exakte Winkelvorgaben.\n"
                  "- **Interaktives 3D-Studio (`SCHALTER = False`)**: Zuerst den stummgeschalteten Node `AnyAngleStudioT8` per **`Strg+M`** aktivieren, dort **Open AnyAngle Studio → Kamera einstellen → Apply** klicken und dann `SCHALTER = False` setzen.",
        out_node_type="PixaromaSaveImage",
        out_node_title="AUSGABE · Kamera-Ansicht speichern",
        out_node_kwargs={"filename_prefix": "Qwen21_AnyAngle"},
        post_merge_hook=_mute_studio,
    )


def build_07_flux2_klein_9b_inpaint(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image Inpainting/FLUX2_Klein_9B_KV_FP8-Image+Mask-Inpaint.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("STANDARD-MASK", "Image Inpainting/FLUX2_Klein_9B_KV_FP8-Image+Mask-Inpaint.json", ("SaveImage", "PreviewImage")),
            ("PIXAROMA-PAINT", "Image Inpainting/FLUX2_Klein_9B_KV_FP8-Image+Mask-Pixaroma-Inpaint.json", ("PreviewImage", "SaveImage")),
        ],
        switch_titles=[("SCHALTER · INPAINT · False = Standard MaskEditor | True = Pixaroma Paint Inpaint", False)],
        banner_title="FLUX.2 Klein 9B KV FP8 · Inpainting (MaskEditor & Pixaroma Paint)",
        banner_md="### Kombiworkflow: FLUX.2 Klein 9B KV FP8 Inpainting\n"
                  "- **SCHALTER (`False`)**: Klassisches Masken-Inpainting über ComfyUI MaskEditor.\n"
                  "- **SCHALTER (`True`)**: Interaktives **Pixaroma Paint** Inpainting direkt auf der Canvas.",
        out_node_type="SaveImage",
        out_node_title="AUSGABE · Inpaint-Bild speichern",
        out_node_kwargs={"filename_prefix": "FLUX2_Klein9B_Inpaint"},
    )


def build_08_qwen21_inpaint(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image Inpainting/Qwen_Image_2_1_BF16-Image+Mask-Inpaint.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("STANDARD", "Image Inpainting/Qwen_Image_2_1_BF16-Image+Mask-Inpaint.json", ("PixaromaSaveImage", "SaveImage")),
            ("LANPAINT", "Image Inpainting/Qwen_Image_2_1_BF16+LanPaint-Image+Mask-Inpaint.json", ("PixaromaSaveImage", "SaveImage")),
        ],
        switch_titles=[("SCHALTER · SAMPLER · False = Standard Differential-Inpaint | True = LanPaint High-Coherence", False)],
        banner_title="Qwen Image 2.1 BF16 · Inpainting (Standard & LanPaint)",
        banner_md="### Kombiworkflow: Qwen Image 2.1 Inpainting (Standard & LanPaint)\n"
                  "- **SCHALTER (`False`)**: Schnelles Standard-Inpainting mit Crop & Stitch.\n"
                  "- **SCHALTER (`True`)**: **LanPaint** für nahtlose Übergänge bei komplexen Licht-/Strukturkanten.",
        out_node_type="PixaromaSaveImage",
        out_node_title="AUSGABE · Qwen2.1 Inpaint speichern",
        out_node_kwargs={"filename_prefix": "Qwen21_Inpaint"},
    )


def build_09_nmkd_bicubic_upscale(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image Upscaling/NMKD_Siax_4x+Bicubic-Image-Upscale.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("NMKD-4X", "Image Upscaling/NMKD_Siax_4x-Image-Upscale.json", ("SaveImage",)),
            ("BICUBIC", "Image Upscaling/Bicubic-Image-Upscale.json", ("SaveImage",)),
        ],
        switch_titles=[("SCHALTER · UPSCALER · False = NMKD Siax 4x (KI-Schärfe) | True = Bicubic (blitzschnell)", False)],
        banner_title="Bild-Upscaling · NMKD Siax 4x & Bicubic (Kombi)",
        banner_md="### Kombiworkflow: KI-Upscaler NMKD Siax 4x & klassisches Bicubic\n"
                  "- **SCHALTER (`False`)**: KI-Detail-Upscaling mit `4x_NMKD-Siax_200k.pth`.\n"
                  "- **SCHALTER (`True`)**: Sofortige Bicubic-Skalierung ohne Modell-Load.",
        out_node_type="SaveImage",
        out_node_title="AUSGABE · Skaliertes Bild speichern",
        out_node_kwargs={"filename_prefix": "Upscale_Kombi"},
    )


def build_10_image_combiner(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image Utilities/Image-Combiner.json"
    w = strip_scaffolding(load_v135("Image Utilities/Image-Combiner.json"))
    # Nodes: #24 Foreground AILab_LoadImage, #25 Background AILab_LoadImage, #18 RMBG (RMBG-2.0), #21 AILab_ImageCombiner, #23 SaveImage
    # Add native BiRefNet v2 cutout branch (replaces retired SDMatte!)
    bg_loader = add_node(w, sc, "LoadBackgroundRemovalModel", "BiRefNet v2 · Modell laden", bg_removal_name="birefnet_v2_dis5k_bf16.safetensors")
    biref = add_node(w, sc, "RemoveBackground", "BiRefNet v2 · Feines Alpha-Freistellen (ersetzt SDMatte)")
    add_link(w, bg_loader["id"], 0, biref["id"], 0, "BACKGROUND_REMOVAL")
    add_link(w, 24, 0, biref["id"], 1, "IMAGE")

    sw_b = add_node(
        w, sc, "PrimitiveBoolean",
        "SCHALTER · FREISTELLUNG · False = RMBG-2.0 (Standard) | True = BiRefNet v2 (Glas/Haare/feine Kanten)",
        value=False,
    )
    sw_img = add_switch(w, sc, sw_b["id"], (18, 0, "IMAGE"), (24, 0, "IMAGE"), "WEICHE · Vordergrund-Bild", typ="IMAGE")
    sw_msk = add_switch(w, sc, sw_b["id"], (18, 1, "MASK"), (biref["id"], 0, "MASK"), "WEICHE · Vordergrund-Maske", typ="MASK")
    add_link(w, sw_img[0], 0, 21, 0, "IMAGE")
    add_link(w, sw_msk[0], 0, 21, 2, "MASK")

    return finalize_workflow(
        w, rel,
        "Image Combiner · RMBG-2.0 & BiRefNet v2 (Kombi)",
        "### Kombiworkflow: Vordergrund + Hintergrund kombinieren (Standard & Feines Alpha)\n"
        "- **SCHALTER (`False`)**: Standard-Freistellung mit `RMBG-2.0`.\n"
        "- **SCHALTER (`True`)**: Native **BiRefNet v2** Alpha-Freistellung (ersetzt das alte SDMatte ohne Zusatz-Download).\n"
        "- Dank `ComfySwitchNode` wird immer nur der gewählte Freisteller geladen.",
    )


def build_11_image_filters(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image Utilities/Image-Filters.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("EXAMPLE-CHAIN", "Image Utilities/Image-Filters-Example.json", ("PreviewImage",)),
            ("CATALOG-PRESET", "Image Utilities/Image-Filters-Catalog.json", ("PreviewImage",)),
        ],
        switch_titles=[("SCHALTER · FILTER · False = Standard-Filterkette | True = Filter-Katalog-Preset", False)],
        banner_title="Image Filters · Filterkette & Katalog (Kombi)",
        banner_md="### Kombiworkflow: Bildfilter & Farb-Lookups\n"
                  "- **SCHALTER (`False`)**: Fertige Standard-Filterkette (`Image-Filters-Example`).\n"
                  "- **SCHALTER (`True`)**: Aktiv-Preset aus dem Filter-Katalog (`Image-Filters-Catalog`).",
        out_node_type="SaveImage",
        out_node_title="AUSGABE · Gefiltertes Bild speichern",
        out_node_kwargs={"filename_prefix": "ImageFilters"},
    )


def build_12_mira_scene(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Image to 3D-Mesh/Mira_Scene+TRELLIS2_INT8-Image-to-3D-Scene.json"
    w = strip_scaffolding(load_v135("Image to 3D-Mesh/Mira_Scene+TRELLIS2_INT8-Image-to-3D-Scene.json"))
    # #24 = DaWMiraAssembleScene (with TRELLIS2 meshes #22), #25 = Save3DAdvanced, #27 = SaveGLB (optional)
    assemble_full = next(n for n in w["nodes"] if n["type"] == "DaWMiraAssembleScene")
    save3d = next(n for n in w["nodes"] if n["type"] == "Save3DAdvanced")
    # Mute SaveGLB (#27) as optional so when Full TRELLIS2 is OFF it never forces DaWMiraTrellisObjects to execute!
    for n in w["nodes"]:
        if n["type"] == "SaveGLB":
            n["mode"] = 2
            n["title"] = "OPTIONAL · EINZELOBJEKTE ALS GLB SPEICHERN · AUS · Strg+M schaltet ein"
    # Drop any PreviewImage fed ONLY by TRELLIS2 branch so TRELLIS2 stays 100% lazy
    trellis_node = next(n for n in w["nodes"] if n["type"] == "DaWMiraTrellisObjects")
    # Create a second DaWMiraAssembleScene WITHOUT meshes (fast layout preview!) sharing #14 (mira_ccm), #12 (moge), #9 (floor)
    assemble_layout = copy.deepcopy(assemble_full)
    max_n, _ = _max_ids(w)
    assemble_layout["id"] = max_n + 1
    assemble_layout["order"] = assemble_layout["id"]
    assemble_layout["title"] = "LAYOUT-PREVIEW · Schnelle 3D-Raumvorschau (ohne TRELLIS2)"
    for inp in assemble_layout["inputs"]:
        inp["link"] = None
    for out in assemble_layout["outputs"]:
        out["links"] = []
    w["nodes"].append(assemble_layout)
    # Replicate all inputs of assemble_full EXCEPT 'meshes' (slot 7)
    for idx, inp in enumerate(assemble_full["inputs"]):
        if inp["name"] == "meshes":
            continue
        lk = _find_incoming_link(w, assemble_full["id"], idx)
        if lk is not None:
            add_link(w, lk[1], lk[2], assemble_layout["id"], idx, lk[5])

    sw_b = add_node(
        w, sc, "PrimitiveBoolean",
        "SCHALTER · 3D-SZENE · True = Komplette TRELLIS2-Objekte | False = Nur schnelle Layout-Vorschau",
        value=True,
    )
    sw_glb = add_switch(
        w, sc, sw_b["id"],
        (assemble_layout["id"], 0, "FILE_3D_GLB"),
        (assemble_full["id"], 0, "FILE_3D_GLB"),
        "WEICHE · Layout-Preview / Volle TRELLIS2-Szene",
        typ="FILE_3D_GLB",
    )
    add_link(w, sw_glb[0], 0, save3d["id"], 0, "FILE_3D_GLB")
    # Also switch the report string feeding PreviewAny
    prev_any = next((n for n in w["nodes"] if n["type"] == "PreviewAny"), None)
    if prev_any is not None:
        sw_rep = add_switch(
            w, sc, sw_b["id"],
            (assemble_layout["id"], 1, "STRING"),
            (assemble_full["id"], 1, "STRING"),
            "WEICHE · Szenen-Report",
            typ="STRING",
        )
        add_link(w, sw_rep[0], 0, prev_any["id"], 0, "STRING")

    return finalize_workflow(
        w, rel,
        "Mira Scene + TRELLIS 2 INT8 · 3D-Szene & Layout-Preview (Kombi)",
        "### Kombiworkflow: Schnelle 3D-Layout-Vorschau & volle TRELLIS 2 3D-Szene\n"
        "- **SCHALTER (`False`)**: Erzeugt blitzschnell die 3D-Raum-Layout-Vorschau (TRELLIS 2 wird gar nicht geladen).\n"
        "- **SCHALTER (`True`)**: Generiert alle segmentierten Objekte voll in 3D via **TRELLIS 2 INT8**.\n"
        "- **Einzelobjekt-Export (`SaveGLB`)**: Optional per `Strg+M` aktivierbar.",
    )


def build_13_ace_step15(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Music Generation/ACE_Step1_5_XL_SFT_BF16-Tags+Lyrics-to-Song.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("DIREKT-BF16", "Music Generation/ACE_Step1_5_XL_SFT_BF16-Tags+Lyrics-to-Song.json", ("SaveAudioMP3",)),
            ("AUTO-LYRICS-GEMMA4", "Music Generation/ACE_Step1_5_XL_SFT_BF16+Gemma4_E4B-Idea-to-Lyrics-to-Song.json", ("SaveAudioMP3",)),
            ("VOICE-LORA", "Music Generation/ACE_Step1_5_XL_SFT_BF16+LoRA-Tags+Lyrics-to-Song.json", ("SaveAudioMP3",)),
            ("REFERENCE-SONG", "Music Generation/ACE_Step1_5_XL_SFT_BF16-Reference-Song+Lyrics-to-Song.json", ("SaveAudioMP3",)),
        ],
        switch_titles=[
            ("SCHALTER 1 · AUTO-SONGWRITER · False = Eigene Tags+Lyrics | True = Gemma4 schreibt Lyrics", False),
            ("SCHALTER 2 · VOICE-LORA · False = Ohne LoRA | True = Eigene ACE-Step Voice-LoRA", False),
            ("SCHALTER 3 · REFERENZ-SONG · False = Kein Audio-Ref | True = Timbre aus Referenz-Song", False),
        ],
        banner_title="ACE-Step 1.5 XL SFT BF16 · Komplett-Kombiworkflow",
        banner_md="### Kombiworkflow: ACE-Step 1.5 (Direkt · Auto-Songwriter · Voice-LoRA · Referenz-Song)\n"
                  "- **Standard (alle Schalter `False`)**: Direktes Generieren mit eigenen Tags & Lyrics (`acestep_v1.5_xl_sft_bf16`).\n"
                  "- **SCHALTER 1 (`True`)**: Lokaler **Gemma 4 E4B Auto-Songwriter** schreibt Stil-Tags & Lyrics aus einer Idee.\n"
                  "- **SCHALTER 2 (`True`)**: Aktiviert deine eigene **ACE-Step-1.5 Voice-LoRA**.\n"
                  "- **SCHALTER 3 (`True`)**: Übernimmt Stimmfarbe/Timbre aus einem **Referenz-Song**.\n"
                  "- *Hinweis*: Für ultraschnelle neue Songs siehe auch **ACE Music V1 Flash INT8**!",
        out_node_type="SaveAudioMP3",
        out_node_title="AUSGABE · ACE-Step 1.5 Song speichern (MP3)",
        out_node_kwargs={"filename_prefix": "audio/ACE_Step15_Kombi"},
    )


def build_14_heartmula(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Music Generation/HeartMuLa_3B_HappyNewYear-Tags+Lyrics-to-Song.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("DIREKT", "Music Generation/HeartMuLa_3B_HappyNewYear-Tags+Lyrics-to-Song.json", ("SaveAudioMP3",)),
            ("GEMMA4-LYRICS", "Music Generation/HeartMuLa_3B_HappyNewYear+Gemma4_E4B-Idea-to-Lyrics-to-Song.json", ("SaveAudioMP3",)),
            ("QWEN35-LYRICS", "Music Generation/HeartMuLa_3B_HappyNewYear+Qwen3_5_4B-Idea-to-Lyrics-to-Song.json", ("SaveAudioMP3",)),
        ],
        switch_titles=[
            ("SCHALTER 1 · AUTO-LYRICS · False = Eigene Tags+Lyrics | True = Gemma4 E4B Auto-Songwriter", False),
            ("SCHALTER 2 · LLM-WAHL · False = Vorherige Wahl | True = Qwen3.5 4B Auto-Songwriter", False),
        ],
        banner_title="HeartMuLa 3B · Musik-Kombiworkflow (Direkt & Auto-Songwriter)",
        banner_md="### Kombiworkflow: HeartMuLa 3B HappyNewYear\n"
                  "- **Standard**: Direkte Eingabe von Tags & Lyrics.\n"
                  "- **SCHALTER 1 (`True`)**: Lokaler **Gemma 4 E4B** schreibt Songtext & Tags aus einer kurzen Idee.\n"
                  "- **SCHALTER 2 (`True`)**: Alternativ lokaler **Qwen3.5 4B** Auto-Songwriter.",
        out_node_type="SaveAudioMP3",
        out_node_title="AUSGABE · HeartMuLa Song speichern (MP3)",
        out_node_kwargs={"filename_prefix": "audio/HeartMuLa_Kombi"},
    )


def build_15_stable_audio3(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Music Generation/StableAudio3_Medium_INT8-Text-or-Image-to-Audio.json"
    repl = {
        f"StableAudio{BS}stable_audio_3_medium.safetensors": f"StableAudio{BS}stable_audio_3_medium_int8_convrot.safetensors",
    }
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("INT8-TEXT", "Music Generation/StableAudio3_Medium_INT8+Qwen3_5_2B-Text-to-Audio.json", ("SaveAudioMP3",)),
            ("GEMMA4-MUSIC", "Music Generation/StableAudio3_Medium_FP32+Gemma4_E4B-Text-to-Music.json", ("SaveAudioMP3",)),
            ("GEMMA4-SFX", "Music Generation/StableAudio3_Medium_FP32+Gemma4_E4B-Text-to-Sound.json", ("SaveAudioMP3",)),
            ("GEMMA4-IMG2MUSIC", "Music Generation/StableAudio3_Medium_FP32+Gemma4_E4B-Image-to-Music.json", ("SaveAudioMP3",)),
        ],
        switch_titles=[
            ("SCHALTER 1 · GEMMA4 MUSIK · False = Direkter INT8-Text | True = Gemma4 Text-zu-Musik", False),
            ("SCHALTER 2 · SOUND-FX · False = Vorherige Wahl | True = Gemma4 Text-zu-Soundeffekt (SFX)", False),
            ("SCHALTER 3 · BILD-ZU-MUSIK · False = Text-Modus | True = Gemma4 Bild-zu-Musik", False),
        ],
        banner_title="Stable Audio 3 Medium INT8 · Text, SFX & Bild-zu-Audio (Kombi)",
        banner_md="### Kombiworkflow: Stable Audio 3 Medium INT8 (Text · Musik · SFX · Bild-zu-Musik)\n"
                  "- Alle 4 Modi nutzen einheitlich das kompakte **`stable_audio_3_medium_int8_convrot.safetensors`** (altes FP32 entfällt).\n"
                  "- **Standard**: Direkter Text-zu-Audio mit Qwen3.5 2B Prompt-Ausbau.\n"
                  "- **SCHALTER 1 / 2 / 3**: Schalten faul auf Gemma 4 Text-zu-Musik, Soundeffekte (SFX) oder Bild-zu-Musik um.",
        out_node_type="SaveAudioMP3",
        out_node_title="AUSGABE · Stable Audio 3 speichern (MP3)",
        out_node_kwargs={"filename_prefix": "audio/StableAudio3_INT8_Kombi"},
        model_replacements=repl,
    )


def build_16_yue2_int8(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Music Generation/YuE2_3B_INT8-PRIVATE-Tags-ABC-Cover-to-Song.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("TAGS+LYRICS", "Music Generation/YuE2_3B_INT8-PRIVATE-Tags+Lyrics-to-Song.json", ("SaveAudioAdvanced", "SaveAudioMP3")),
            ("ABC+LYRICS", "Music Generation/YuE2_3B_INT8-PRIVATE-ABC+Lyrics-to-Song.json", ("SaveAudioAdvanced", "SaveAudioMP3")),
            ("COVER-SONG", "Music Generation/YuE2_3B_INT8-PRIVATE-Song+Lyrics-to-Cover-Song.json", ("SaveAudioAdvanced", "SaveAudioMP3")),
        ],
        switch_titles=[
            ("SCHALTER 1 · ABC-NOTEN · False = Tags + Lyrics | True = ABC-Notation + Lyrics", False),
            ("SCHALTER 2 · COVER-SONG · False = Vorherige Wahl | True = Referenz-Song -> SheetSage2 ABC Cover", False),
        ],
        banner_title="YuE2 3B INT8 (PRIVAT) · Tags, ABC-Noten & Cover-Song (Kombi)",
        banner_md="### Kombiworkflow: YuE2 3B INT8 (NON-COMMERCIAL / PRIVAT)\n"
                  "- **Standard**: Tags + Lyrics -> Song.\n"
                  "- **SCHALTER 1 (`True`)**: Eigene **ABC-Notation** + Lyrics.\n"
                  "- **SCHALTER 2 (`True`)**: **Cover-Song-Modus** extrahiert Melodie per SheetSage2 aus einem Referenz-Song.\n"
                  "- Alle 3 Modi nutzen das bereits geladene `yue2_3b_int8_convrot.safetensors`.",
        out_node_type="SaveAudioAdvanced",
        out_node_title="AUSGABE · YuE2 Song speichern",
        out_node_kwargs={"filename_prefix": "audio/YuE2_INT8_Kombi"},
    )


def _build_image_or_video_vision(
    rel: str,
    sc: dict[str, Any],
    img_rel: str,
    vid_rel: str,
    banner_title: str,
    banner_md: str,
    save_prefix: str,
) -> dict[str, Any]:
    """Merge single-image and video vision workflows via lazy ComfySwitchNode on IMAGE + optional Video export."""
    b_img, (si, sli, _), _ = extract_branch(img_rel, preferred_outputs=("PixaromaSaveImage", "SaveImage", "PreviewImage"))
    b_vid, (sv, slv, _), _ = extract_branch(vid_rel, preferred_outputs=("VHS_VideoCombine",))

    w: dict[str, Any] = {"nodes": [], "links": [], "groups": [], "config": {}, "extra": {}, "version": 0.4}
    mi = merge_into(w, b_img, label_prefix="BILD")
    mv = merge_into(w, b_vid, label_prefix="VIDEO")

    sw_b = add_node(w, sc, "PrimitiveBoolean", "SCHALTER · QUELLE · False = Einzelbild | True = Video-Sequenz", value=False)
    sw = add_switch(w, sc, sw_b["id"], (mi[si], sli, "IMAGE"), (mv[sv], slv, "IMAGE"), "WEICHE · Bild / Video-Frames", typ="IMAGE")

    out_img = add_node(w, sc, "PixaromaSaveImage", "AUSGABE · Bild / Frames speichern")
    out_img["properties"]["saveImageState"] = json.dumps({
        "version": 1, "folder": "", "pattern": save_prefix, "format": "png", "quality": 100,
        "embedWorkflow": True, "civitaiMeta": False, "saveOnRun": True, "counterDigits": 5,
    })
    out_img["size"] = [500, 760]
    add_link(w, sw[0], 0, out_img["id"], 0, "IMAGE")

    # Optional muted Video export node (Strg+M turns on when saving video sequence as MP4)
    cv = add_node(w, sc, "CreateVideo", "OPTIONAL · VIDEO-EXPORT (Strg+M zusammen mit SaveVideo aktivieren)", mode=2, fps=24.0)
    add_link(w, sw[0], 0, cv["id"], 0, "IMAGE")
    sv_out = add_node(w, sc, "SaveVideo", "OPTIONAL · MP4 SPEICHERN · AUS · Strg+M schaltet ein", mode=2, filename_prefix=f"video/{save_prefix}", format="auto", codec="auto")
    add_link(w, cv["id"], 0, sv_out["id"], 0, "VIDEO")

    return finalize_workflow(w, rel, banner_title, banner_md)


def build_17_depth_anything3(sc: dict[str, Any]) -> dict[str, Any]:
    return _build_image_or_video_vision(
        "Pose & Depth/DepthAnything3_Large_FP32-Image-or-Video-to-Depth.json",
        sc,
        "Pose & Depth/DepthAnything3_Large_FP32-Image-to-Depth.json",
        "Pose & Depth/DepthAnything3_Large_FP32-Video-to-Depth-Video.json",
        "DepthAnything 3 Large · Bild oder Video zu Tiefenkarte (Kombi)",
        "### Kombiworkflow: DepthAnything 3 Large (Einzelbild & Video)\n"
        "- **SCHALTER (`False`)**: Einzelbild -> Tiefenkarte.\n"
        "- **SCHALTER (`True`)**: Video -> Tiefenkarten-Sequenz (für MP4-Ausgabe die optionalen Video-Export-Nodes per `Strg+M` aktivieren).",
        "DepthAnything3_Kombi",
    )


def build_18_sdpose(sc: dict[str, Any]) -> dict[str, Any]:
    return _build_image_or_video_vision(
        "Pose & Depth/SDPose_WholeBody_FP16-Image-or-Video-to-Pose.json",
        sc,
        "Pose & Depth/SDPose_WholeBody_FP16-Image-to-Pose.json",
        "Pose & Depth/SDPose_WholeBody_FP16-Video-to-Pose-Video.json",
        "SDPose WholeBody FP16 · Bild oder Video zu Pose (Kombi)",
        "### Kombiworkflow: SDPose WholeBody (Einzelbild & Video)\n"
        "- **SCHALTER (`False`)**: Einzelbild -> Ganzkörper-Pose.\n"
        "- **SCHALTER (`True`)**: Video -> Pose-Sequenz (für MP4-Export die optionalen Video-Nodes per `Strg+M` einschalten).",
        "SDPose_Kombi",
    )


def build_19_gemma4_multimodal(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Multimodal-to-Prompt.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("IDEE", "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Idea-to-Prompt.json", ("PreviewAny", "PixaromaShowText")),
            ("BILD", "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Image-to-Prompt.json", ("PixaromaShowText", "PreviewAny")),
            ("VIDEO-PROMPT", "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Video-to-Prompt.json", ("PixaromaShowText", "PreviewAny")),
            ("VIDEO-BESCHREIBUNG", "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Video-to-Description.json", ("PixaromaShowText", "PreviewAny")),
            ("AUDIO", "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Audio-to-Text.json", ("PixaromaShowText", "PreviewAny")),
        ],
        switch_titles=[
            ("SCHALTER 1 · BILD · False = Text-Idee | True = Bild-zu-Prompt", False),
            ("SCHALTER 2 · VIDEO-PROMPT · False = Vorherige Wahl | True = Video-zu-Prompt", False),
            ("SCHALTER 3 · VIDEO-TEXT · False = Vorherige Wahl | True = Video-Beschreibung", False),
            ("SCHALTER 4 · AUDIO · False = Vorherige Wahl | True = Audio-Transkription/Analyse", False),
        ],
        banner_title="Gemma 4 E4B FP8 · Multimodal-Prompt-Studio (Text · Bild · Video · Audio)",
        banner_md="### Kombiworkflow: Gemma 4 E4B Multimodal (5 Modi in einem Workflow)\n"
                  "- **Standard**: Text-Idee -> ausgearbeiteter Prompt.\n"
                  "- **SCHALTER 1–4**: Schalten faul auf **Bild-zu-Prompt**, **Video-zu-Prompt**, **Video-Beschreibung** oder **Audio-zu-Text** um.\n"
                  "- Alle 5 Modi nutzen `Gemma\\gemma4_e4b_it_fp8_scaled.safetensors`.",
        out_node_type="PixaromaShowText",
        out_node_title="AUSGABE · Gemma 4 Ergebnis",
        switch_type_override="STRING",
    )


def build_20_qwen35_h3_music3(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-MiniMax-H3-or-Music3-Prompt.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("H3-REF2VA", "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-H3-Ref2VA-Prompt.json", ("PixaromaShowText",)),
            ("H3-FL2VA", "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-H3-FL2VA-Prompt.json", ("PixaromaShowText",)),
            ("MUSIC3", "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-Music3-Caption.json", ("PixaromaShowText",)),
        ],
        switch_titles=[
            ("SCHALTER 1 · H3-MODUS · False = MiniMax H3 Ref2VA | True = MiniMax H3 First+Last-Frame", False),
            ("SCHALTER 2 · MUSIC3 · False = H3 Video-Prompt | True = MiniMax Music 3 Caption", False),
        ],
        banner_title="Qwen3.5 4B · MiniMax H3 & Music 3 Prompt-Generator (Kombi)",
        banner_md="### Kombiworkflow: Spezial-Prompts für MiniMax H3 & MiniMax Music 3\n"
                  "- **SCHALTER 1 (`False`/`True`)**: Wechselt zwischen **H3 Ref2VA** und **H3 FL2VA (First+Last-Frame)**.\n"
                  "- **SCHALTER 2 (`True`)**: Erzeugt strukturierte **MiniMax Music 3** Captions.",
        out_node_type="PixaromaShowText",
        out_node_title="AUSGABE · MiniMax Prompt / Caption",
        switch_type_override="STRING",
    )


def build_21_qwen35_text_or_image(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Text-or-Image-to-Prompt.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("TEXT-TO-PROMPT", "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Text-to-Prompt.json", ("PixaromaShowText",)),
            ("IMAGE-TO-PROMPT", "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Image-to-Prompt.json", ("PixaromaShowText",)),
        ],
        switch_titles=[("SCHALTER · MODUS · False = Text-zu-Prompt | True = Bild-zu-Prompt", False)],
        banner_title="Qwen3.5 4B BF16 · Text- oder Bild-zu-Prompt (Kombi)",
        banner_md="### Kombiworkflow: Qwen3.5 4B Text- & Bild-zu-Prompt\n"
                  "- **SCHALTER (`False`)**: Erweitert eine kurze Text-Idee zum detaillierten Bild-/Video-Prompt.\n"
                  "- **SCHALTER (`True`)**: Analysiert ein Bild und beschreibt es als reproduzierbaren Prompt.",
        out_node_type="PixaromaShowText",
        out_node_title="AUSGABE · Generierter Prompt",
        switch_type_override="STRING",
    )


def build_22_pixaroma_prompt_multi(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Prompt Tools/Pixaroma-Prompt-Multi.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("FROM-LIST", "Prompt Tools/Pixaroma-Prompt-Multi-From-List.json", ("PixaromaShowText",)),
            ("QUEUE-TEXT", "Prompt Tools/Pixaroma-Prompt-Multi-Queue-Text.json", ("PixaromaShowText",)),
        ],
        switch_titles=[("SCHALTER · QUELLE · False = Prompt-Liste (From-List) | True = Warteschlangen-Text (Queue-Text)", False)],
        banner_title="Pixaroma Prompt Multi · Liste & Warteschlange (Kombi)",
        banner_md="### Kombiworkflow: Pixaroma Prompt Multi\n"
                  "- **SCHALTER (`False`)**: Wählt Prompts aus einer strukturierten Liste (`From-List`).\n"
                  "- **SCHALTER (`True`)**: Arbeitet zeilenweise Queue-Texte ab (`Queue-Text`).",
        out_node_type="PixaromaShowText",
        out_node_title="AUSGABE · Aktiver Multi-Prompt",
        switch_type_override="STRING",
    )


def build_23_pixaroma_prompt_pack(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Prompt Tools/Pixaroma-Prompt-Pack.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("LINE", "Prompt Tools/Pixaroma-Prompt-Pack-Line.json", ("PixaromaShowText",)),
            ("PARAGRAPH", "Prompt Tools/Pixaroma-Prompt-Pack-Paragraph.json", ("PixaromaShowText",)),
        ],
        switch_titles=[("SCHALTER · TRENNUNG · False = Zeilenweise (Line) | True = Absatzweise (Paragraph)", False)],
        banner_title="Pixaroma Prompt Pack · Zeile & Absatz (Kombi)",
        banner_md="### Kombiworkflow: Pixaroma Prompt Pack\n"
                  "- **SCHALTER (`False`)**: Liest Prompts zeilenweise (`Line`).\n"
                  "- **SCHALTER (`True`)**: Liest mehrzeilige Absatz-Prompts (`Paragraph`).",
        out_node_type="PixaromaShowText",
        out_node_title="AUSGABE · Geladener Prompt",
        switch_type_override="STRING",
    )


def build_24_minimax_h3_ref2va(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Reference to Video/MiniMax_H3_Ref2VA_INT8-Image+Video-to-Video.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("GEN-AUDIO", "Reference to Video/MiniMax_H3_Ref2VA_INT8-Image+Video-to-Video.json", ("SaveVideo",)),
            ("KEEP-SOUND", "Reference to Video/MiniMax_H3_Ref2VA_INT8-Image+Video-to-Video-Keep-Sound.json", ("SaveVideo",)),
        ],
        switch_titles=[("SCHALTER · TONSPUR · False = MiniMax H3 generiert Ton | True = Originalton aus Referenz-Video behalten", False)],
        banner_title="MiniMax H3 Ref2VA INT8 · Bild+Video zu Video (Ton generieren / behalten)",
        banner_md="### Kombiworkflow: MiniMax H3 Ref2VA (Neuer Ton & Originalton)\n"
                  "- **SCHALTER (`False`)**: MiniMax H3 erzeugt passendes neues Audio zum Video.\n"
                  "- **SCHALTER (`True`)**: Übernimmt den Originalton des Referenz-Videos synchron.\n"
                  "- **VRAM-Hinweis**: `qwen3vl_32b_minimax_h3_int8_convrot` bleibt sicher auf `gpu:0` (R9700 32 GB).",
        out_node_type="SaveVideo",
        out_node_title="AUSGABE · MiniMax H3 Video speichern",
        out_node_kwargs={"filename_prefix": "video/MiniMax_H3_Ref2VA", "format": "auto", "codec": "auto"},
        force_all_gpu0=True,
    )


def build_25_flux2_klein_4b_t2i(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Text to Image/FLUX2_Klein_4B_BF16-Text-to-Image.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("DISTILLED-4STEP", "Text to Image/FLUX2_Klein_4B_BF16-Text-to-Image.json", ("SaveImage",)),
            ("BASE-CFG", "Text to Image/FLUX2_Klein_Base_4B_BF16-Text-to-Image.json", ("SaveImage",)),
        ],
        switch_titles=[("SCHALTER · MODELL · False = Klein 4B Distilled (4 Steps) | True = Klein Base 4B (volle CFG-Kontrolle)", False)],
        banner_title="FLUX.2 Klein 4B BF16 · Distilled & Base (Kombi)",
        banner_md="### Kombiworkflow: FLUX.2 Klein 4B (Schnell-Distilled & Base)\n"
                  "- **SCHALTER (`False`)**: Ultraschneller 4-Step Distilled-Modus.\n"
                  "- **SCHALTER (`True`)**: Volles **Base 4B** Modell mit Negativ-Prompt & klassischem CFG.",
        out_node_type="SaveImage",
        out_node_title="AUSGABE · FLUX.2 Klein 4B Bild speichern",
        out_node_kwargs={"filename_prefix": "FLUX2_Klein4B"},
    )


def build_26_flux2_klein_9b_t2i(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Text to Image/FLUX2_Klein_9B_KV_FP8-Text-to-Image.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("DIREKT", "Text to Image/FLUX2_Klein_9B_KV_FP8-Text-to-Image.json", ("SaveImage",)),
            ("QWEN35-ENHANCER", "Text to Image/FLUX2_Klein_9B_KV_FP8+Qwen3_5_4B-Idea-to-Prompt-to-Image.json", ("PixaromaPreview", "SaveImage")),
        ],
        switch_titles=[("SCHALTER · PROMPT-ENHANCER · False = Direkter Prompt | True = Qwen3.5 4B Idee-zu-Prompt", False)],
        banner_title="FLUX.2 Klein 9B KV FP8 · Text-to-Image + Prompt-Enhancer (Kombi)",
        banner_md="### Kombiworkflow: FLUX.2 Klein 9B KV FP8 Text-to-Image\n"
                  "- **SCHALTER (`False`)**: Direkte Generierung ohne LLM-Overhead.\n"
                  "- **SCHALTER (`True`)**: Lokales **Qwen3.5 4B** baut eine kurze Idee zum Detail-Prompt aus.",
        out_node_type="SaveImage",
        out_node_title="AUSGABE · FLUX.2 Klein 9B Bild speichern",
        out_node_kwargs={"filename_prefix": "FLUX2_Klein9B"},
    )


def build_27_krea2_turbo(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Text to Image/Krea2_Turbo_FP8-Text-to-Image.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("FAST-1PASS", "Text to Image/Krea2_Turbo_FP8-Text-to-Image-Low-VRAM.json", ("PixaromaPreview", "SaveImage")),
            ("EXTRA-PASS", "Text to Image/Krea2_Turbo_FP8-Text-to-Image-Extra-Pass.json", ("PixaromaPreview", "SaveImage")),
            ("LLM-2K", "Text to Image/Krea2_Turbo_FP8-Idea-to-Prompt-to-2K-Image.json", ("PixaromaPreview", "SaveImage")),
        ],
        switch_titles=[
            ("SCHALTER 1 · DETAIL-PASS · False = Schnell (1-Pass) | True = Extra-Pass (mehr Details)", False),
            ("SCHALTER 2 · 2K + ENHANCER · False = Direkter Prompt | True = Idee-zu-Prompt + 2K-Bild", False),
        ],
        banner_title="Krea-2 Turbo FP8 · 1-Pass, Extra-Pass & 2K-Enhancer (Kombi)",
        banner_md="### Kombiworkflow: Krea-2 Turbo FP8 (ersetzt alle 6 Krea-2-Varianten)\n"
                  "- Nutzt einheitlich `Krea-2\\krea2_turbo_fp8_scaled.safetensors` + `Qwen\\qwen3vl_4b_fp8_scaled.safetensors` (Krea-2 Raw BF16 entfällt).\n"
                  "- **Standard**: Schneller 1-Pass-Modus.\n"
                  "- **SCHALTER 1 (`True`)**: Zweiter Detail-Pass (`Extra-Pass`).\n"
                  "- **SCHALTER 2 (`True`)**: Lokaler Prompt-Enhancer + native 2K-Auflösung.",
        out_node_type="SaveImage",
        out_node_title="AUSGABE · Krea-2 Turbo Bild speichern",
        out_node_kwargs={"filename_prefix": "Krea2_Turbo_Kombi"},
    )


def build_28_zimage(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Text to Image/ZImage_BF16-Text-to-Image.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("TURBO", "Text to Image/ZImage_Turbo_BF16-Text-to-Image.json", ("SaveImage",)),
            ("BASE", "Text to Image/ZImage_Base_BF16-Text-to-Image.json", ("SaveImage",)),
        ],
        switch_titles=[("SCHALTER · Z-IMAGE · False = Z-Image Turbo (schnell) | True = Z-Image Base (volle Qualität & CFG)", False)],
        banner_title="Z-Image BF16 · Turbo & Base (Kombi)",
        banner_md="### Kombiworkflow: Z-Image Turbo & Base BF16\n"
                  "- **SCHALTER (`False`)**: Schnelles `z_image_turbo_bf16.safetensors`.\n"
                  "- **SCHALTER (`True`)**: Volles `z_image_bf16.safetensors` für maximale Qualität & LoRA-Treue.",
        out_node_type="SaveImage",
        out_node_title="AUSGABE · Z-Image Bild speichern",
        out_node_kwargs={"filename_prefix": "ZImage_Kombi"},
    )


def build_29_ltx25_i2v_fl2v(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Text+Image to Video/LTX25_22B_INT8-Image-or-First+Last-Frame-to-Video.json"
    return switch_merge_variants(
        rel, sc,
        variants=[
            ("STARTBILD", "Text+Image to Video/LTX25_22B_INT8-Text+Image-to-Video.json", ("SaveVideo",)),
            ("FIRST+LAST", "Text+Image to Video/LTX25_22B_INT8-First+Last-Frame-to-Video.json", ("SaveVideo",)),
        ],
        switch_titles=[("SCHALTER · FRAMES · False = Einzelnes Startbild (I2V) | True = Start- + Endbild (First+Last Frame)", False)],
        banner_title="LTX-2.5 22B INT8 · Image-to-Video & First+Last-Frame (Kombi)",
        banner_md="### Kombiworkflow: LTX-2.5 22B INT8 (I2V & First+Last-Frame)\n"
                  "- **SCHALTER (`False`)**: Klassisches Image-to-Video ab einem Startbild.\n"
                  "- **SCHALTER (`True`)**: Kontrollierter Übergang zwischen **Startbild** und **Endbild**.\n"
                  "- Beide Subgraphen bleiben durch `ComfySwitchNode` streng faul — es läuft immer nur der gewählte Zweig.",
        out_node_type="SaveVideo",
        out_node_title="AUSGABE · LTX-2.5 Video speichern",
        out_node_kwargs={"filename_prefix": "video/LTX25_Kombi", "format": "auto", "codec": "auto"},
    )


def build_30_minimax_fasth3_upscale(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Video Upscaling/MiniMax_FastH3_INT8-Video-Upscale.json"
    # Latent-Upscale and Ultimate-Upscale share the exact same 40-node block-loop architecture;
    # only the two sampler blocks differ (BasicGuider+SamplerCustomAdvanced vs MMH3SplitUpscale)!
    # Merge cleanly by starting from Ultimate-Upscale (which has MMH3SplitUpscale in Block 1 (#21) and Loop (#32))
    # and splicing BasicGuider+SamplerCustomAdvanced from Latent-Upscale with a single lazy PrimitiveBoolean switch!
    w = strip_scaffolding(load_v135("Video Upscaling/MiniMax_FastH3_INT8-Video-Ultimate-Upscale.json"))
    lat = strip_scaffolding(load_v135("Video Upscaling/MiniMax_FastH3_INT8-Video-Latent-Upscale.json"))

    # Find MMH3SplitUpscale nodes in w (Block 1 and Loop)
    split_nodes = sorted([n for n in w["nodes"] if n["type"] == "MMH3SplitUpscale"], key=lambda n: n["id"])
    # Find SamplerCustomAdvanced + BasicGuider pairs in lat
    samplers = sorted([n for n in lat["nodes"] if n["type"] == "SamplerCustomAdvanced"], key=lambda n: n["id"])
    guiders = sorted([n for n in lat["nodes"] if n["type"] == "BasicGuider"], key=lambda n: n["id"])
    assert len(split_nodes) == 2 and len(samplers) == 2 and len(guiders) == 2

    sw_b = add_node(
        w, sc, "PrimitiveBoolean",
        "SCHALTER · UPSCALE-MODUS · False = Schnell (Latent Upscale) | True = Ultimate (Räumlich/Zeitlich gekachelt)",
        value=True,
    )

    for idx in range(2):
        sp = split_nodes[idx]
        sm_tpl = samplers[idx]
        gd_tpl = guiders[idx]
        # Capture consumer(s) of sp output 0 (VAEDecode -> images)
        sp_consumers = [(l[3], l[4], l[5]) for l in w["links"] if l[1] == sp["id"] and l[2] == 0]
        # Extract incoming links on sp: model, positive/cond, noise, sigmas, latent
        sp_in = {inp["name"]: _find_incoming_link(w, sp["id"], i) for i, inp in enumerate(sp["inputs"])}

        # Add fresh BasicGuider + SamplerCustomAdvanced cloned from lat
        max_n, _ = _max_ids(w)
        gd = copy.deepcopy(gd_tpl)
        gd["id"] = max_n + 1
        gd["order"] = gd["id"]
        for inp in gd["inputs"]: inp["link"] = None
        for out in gd["outputs"]: out["links"] = []
        w["nodes"].append(gd)

        sm = copy.deepcopy(sm_tpl)
        sm["id"] = max_n + 2
        sm["order"] = sm["id"]
        for inp in sm["inputs"]: inp["link"] = None
        for out in sm["outputs"]: out["links"] = []
        w["nodes"].append(sm)

        # Wire gd: model, conditioning from sp_in (names may be 'model', 'conditioning' / 'positive')
        model_lk = sp_in.get("model")
        cond_lk = sp_in.get("conditioning") or sp_in.get("positive")
        noise_lk = sp_in.get("noise")
        sigmas_lk = sp_in.get("sigmas")
        sampler_lk = sp_in.get("sampler")
        latent_lk = sp_in.get("latent_image") or sp_in.get("latent") or sp_in.get("samples")

        # Fallback: inspect lat's own SamplerCustomAdvanced/BasicGuider inputs by matching node types in w
        if not (model_lk and cond_lk and noise_lk and sigmas_lk and sampler_lk and latent_lk):
            # Look up by matching node IDs directly since Latent-Upscale and Ultimate-Upscale share IDs 1..36!
            w_by_id = {n["id"]: n for n in w["nodes"]}
            for i, inp in enumerate(gd_tpl["inputs"]):
                lk = _find_incoming_link(lat, gd_tpl["id"], i)
                if lk and lk[1] in w_by_id:
                    add_link(w, lk[1], lk[2], gd["id"], i, lk[5])
            for i, inp in enumerate(sm_tpl["inputs"]):
                if inp["name"] == "guider":
                    add_link(w, gd["id"], 0, sm["id"], i, "GUIDER")
                else:
                    lk = _find_incoming_link(lat, sm_tpl["id"], i)
                    if lk and lk[1] in w_by_id:
                        add_link(w, lk[1], lk[2], sm["id"], i, lk[5])
        else:
            add_link(w, model_lk[1], model_lk[2], gd["id"], _find_input_by_name(gd, "model"), model_lk[5])
            add_link(w, cond_lk[1], cond_lk[2], gd["id"], _find_input_by_name(gd, "conditioning"), cond_lk[5])
            add_link(w, noise_lk[1], noise_lk[2], sm["id"], _find_input_by_name(sm, "noise"), noise_lk[5])
            add_link(w, gd["id"], 0, sm["id"], _find_input_by_name(sm, "guider"), "GUIDER")
            add_link(w, sampler_lk[1], sampler_lk[2], sm["id"], _find_input_by_name(sm, "sampler"), sampler_lk[5])
            add_link(w, sigmas_lk[1], sigmas_lk[2], sm["id"], _find_input_by_name(sm, "sigmas"), sigmas_lk[5])
            add_link(w, latent_lk[1], latent_lk[2], sm["id"], _find_input_by_name(sm, "latent_image"), latent_lk[5])

        sw = add_switch(
            w, sc, sw_b["id"],
            (sm["id"], 0, "LATENT"),
            (sp["id"], 0, "LATENT"),
            f"WEICHE · BLOCK {idx + 1} · Latent / Ultimate",
            typ="LATENT",
        )
        for dst_id, dst_slot, typ in sp_consumers:
            add_link(w, sw[0], 0, dst_id, dst_slot, typ)

    return finalize_workflow(
        w, rel,
        "MiniMax FastH3 INT8 · Video Upscale (Latent & Ultimate Kachel-Modus)",
        "### Kombiworkflow: MiniMax FastH3 Video-Upscaling (Latent & Ultimate)\n"
        "- **SCHALTER (`False`)**: Schnelles **Latent-Upscaling** (volle Bildfläche in einem Pass).\n"
        "- **SCHALTER (`True`)**: **Ultimate Split-Upscale** mit räumlichen & zeitlichen Kacheln für höchste Schärfe bei 4K/Langvideos.\n"
        "- Block-Loop, Freigabe-Pause und Originalton-Erhalt sind in beiden Modi identisch.",
        force_all_gpu0=True,
    )


def build_31_moss_tts(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Voice Design/MOSS_TTS_V1_5_BF16-Text+Voice-to-Speech.json"
    w = strip_scaffolding(load_v135("Voice Design/MOSS_TTS_V1_5_BF16-Text+Voice-to-Speech.json"))
    cont_w = strip_scaffolding(load_v135("Voice Design/MOSS_TTS_V1_5_BF16-Voice+Transcript-to-Speech-Continuation.json"))
    # Share MossTTSModelLoader (#1) and LoadAudio (#2)!
    clone_n = next(n for n in w["nodes"] if n["type"] == "MossTTSVoiceClone")
    save_n = next(n for n in w["nodes"] if n["type"] == "SaveAudioAdvanced")
    cont_src = next(n for n in cont_w["nodes"] if n["type"] == "MossTTSContinueSpeech")
    # Clone cont_src into w and wire its model & reference_audio inputs to #1 and #2
    max_n, _ = _max_ids(w)
    cont_n = copy.deepcopy(cont_src)
    cont_n["id"] = max_n + 1
    cont_n["order"] = cont_n["id"]
    for inp in cont_n["inputs"]: inp["link"] = None
    for out in cont_n["outputs"]: out["links"] = []
    w["nodes"].append(cont_n)
    # Match input connections from clone_n
    for i, inp in enumerate(cont_n["inputs"]):
        if inp["type"] in ("MOSSTTS_MODEL", "MOSS_TTS_MODEL", "MODEL"):
            add_link(w, 1, 0, cont_n["id"], i, inp["type"])
        elif inp["type"] == "AUDIO":
            add_link(w, 2, 0, cont_n["id"], i, "AUDIO")

    sw_b = add_node(
        w, sc, "PrimitiveBoolean",
        "SCHALTER · MODUS · False = Voice Clone (nur Referenz-Audio) | True = Nahtlose Fortsetzung (+ Transkript)",
        value=False,
    )
    sw = add_switch(w, sc, sw_b["id"], (clone_n["id"], 0, "AUDIO"), (cont_n["id"], 0, "AUDIO"), "WEICHE · Voice Clone / Continuation", typ="AUDIO")
    add_link(w, sw[0], 0, save_n["id"], 0, "AUDIO")

    return finalize_workflow(
        w, rel,
        "MOSS-TTS v1.5 BF16 · Voice Clone & Nahtlose Sprach-Fortsetzung (Kombi)",
        "### Kombiworkflow: MOSS-TTS v1.5 (Zero-Shot Voice Clone & Continuation)\n"
        "- **SCHALTER (`False`)**: Klont die Stimme direkt aus dem Referenz-Audio und spricht neuen Text.\n"
        "- **SCHALTER (`True`)**: Nahtlose Fortsetzung mit exaktem Transkript der Vorlage.\n"
        "- Modell-Loader & Audio-Vorlage werden geteilt — kein doppeltes Laden.",
    )


def build_32_qwen3_tts_voiceclone(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Voice Design/Qwen3_TTS_1_7B_Base_BF16-VoiceClone-Text-to-Speech.json"
    w = switch_merge_variants(
        rel, sc,
        variants=[
            ("AUDIO-REF", "Voice Design/Qwen3_TTS_1_7B_Base_BF16-Voice+Text-to-Speech.json", ("SaveAudioMP3", "SaveAudio")),
            ("SAVED-VOICE", "Voice Design/Qwen3_TTS_1_7B_Base_BF16-Saved-Voice+Text-to-Speech.json", ("SaveAudioMP3", "SaveAudio")),
            ("CREATE+SAVE", "Voice Design/Qwen3_TTS_1_7B_Base_BF16-Voice-to-Saved-Voice.json", ("SaveAudioMP3", "SaveAudio")),
        ],
        switch_titles=[
            ("SCHALTER 1 · QUELLE · False = Direktes Referenz-Audio | True = Gespeicherte Stimme laden", False),
            ("SCHALTER 2 · PROFIL · False = Nur sprechen | True = Neues Stimmprofil erstellen", False),
        ],
        banner_title="Qwen3-TTS 1.7B Base · Voice Clone & Stimmprofil (Kombi)",
        banner_md="### Kombiworkflow: Qwen3-TTS 1.7B Base Voice Cloning\n"
                  "- **Standard**: Direkter Voice Clone aus Referenz-Audio.\n"
                  "- **SCHALTER 1 (`True`)**: Nutzt eine bereits gespeicherte Stimme (`Saved Voice`).\n"
                  "- **SCHALTER 2 (`True`)**: Erstellt ein neues Stimmprofil aus Referenz-Audio (zum dauerhaften Speichern `FB_Qwen3TTSSaveVoice` per `Strg+M` aktivieren).",
        out_node_type="SaveAudioMP3",
        out_node_title="AUSGABE · Gesprochenes Audio speichern (MP3)",
        out_node_kwargs={"filename_prefix": "audio/Qwen3TTS_VoiceClone"},
    )
    return w


def build_33_qwen3_tts_voicedesign(sc: dict[str, Any]) -> dict[str, Any]:
    rel = "Voice Design/Qwen3_TTS_1_7B_VoiceDesign_BF16-Description+Text-to-Speech.json"
    # Start from Description-to-Saved-Voice (has both VoiceDesign audio + SaveVoice) and mute FB_Qwen3TTSSaveVoice as optional!
    w = strip_scaffolding(load_v135("Voice Design/Qwen3_TTS_1_7B_VoiceDesign_BF16-Description-to-Saved-Voice.json"))
    for n in w["nodes"]:
        if n["type"] == "FB_Qwen3TTSSaveVoice":
            n["mode"] = 2
            n["title"] = "OPTIONAL · DESIGNTE STIMME SPEICHERN · AUS · Strg+M schaltet ein"
    return finalize_workflow(
        w, rel,
        "Qwen3-TTS 1.7B VoiceDesign · Beschreibung zu Sprache & Stimmprofil (Kombi)",
        "### Kombiworkflow: Qwen3-TTS 1.7B VoiceDesign\n"
        "- **Standard**: Generiert eine neue Stimme rein aus Textbeschreibung und spricht deinen Text als MP3.\n"
        "- **Stimme dauerhaft speichern**: Den optionalen Node `FB_Qwen3TTSSaveVoice` per `Strg+M` einschalten.",
    )


def build_liveavatar_13() -> dict[str, Any]:
    """Upgrade LiveAvatar-13 from 41 GB Qwen Edit 2511 BF16 -> 20.5 GB INT8 ConvRot (timer-free, exact subgraph contracts)."""
    w = load_v135("Live Avatar/LiveAvatar-13-Synthetic-Character-Sheet.json")
    replace_model_strings(
        w,
        {
            f"Qwen{BS}qwen_image_edit_2511_bf16.safetensors": f"Qwen{BS}qwen_image_edit_2511_int8_convrot.safetensors",
        },
    )
    # Also update MarkdownNote mentions of bf16 -> int8_convrot if any
    for n in w.get("nodes", []):
        if n.get("type") == "MarkdownNote" and isinstance(n.get("widgets_values"), list):
            n["widgets_values"] = [
                v.replace("qwen_image_edit_2511_bf16.safetensors", "qwen_image_edit_2511_int8_convrot.safetensors")
                if isinstance(v, str) else v
                for v in n["widgets_values"]
            ]
    for sg in w.get("definitions", {}).get("subgraphs", []):
        for n in sg.get("nodes", []):
            if n.get("type") == "MarkdownNote" and isinstance(n.get("widgets_values"), list):
                n["widgets_values"] = [
                    v.replace("qwen_image_edit_2511_bf16.safetensors", "qwen_image_edit_2511_int8_convrot.safetensors")
                    if isinstance(v, str) else v
                    for v in n["widgets_values"]
                ]
            props = n.get("properties")
            if isinstance(props, dict) and isinstance(props.get("models"), list):
                for m in props["models"]:
                    if isinstance(m, dict) and m.get("name") == "qwen_image_edit_2511_bf16.safetensors":
                        m["name"] = "qwen_image_edit_2511_int8_convrot.safetensors"
                        if isinstance(m.get("url"), str):
                            m["url"] = m["url"].replace("qwen_image_edit_2511_bf16.safetensors", "qwen_image_edit_2511_int8_convrot.safetensors")
    _rebuild_link_references(w)
    apply_rodent_layout(w, "Live Avatar/LiveAvatar-13-Synthetic-Character-Sheet.json")
    return w


def build_consolidated_workflows(schemas: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    sc = schemas if schemas is not None else json.loads(SCHEMAS_PATH.read_text(encoding="utf-8"))
    return {
        "Character Animation/WAN21_SCAIL2_14B_FP8-Character-Animation+Replacement.json": build_01_scail2(sc),
        "Game Development/Pixal3D_INT8-Image-to-PBR-Mesh+Collision-Godot.json": build_02_pixal3d(sc),
        "Game Development/TRELLIS2_INT8-Image-to-PBR-Mesh+Collision.json": build_03_trellis2(sc),
        "Image Editing/FLUX2_Klein_9B_KV_FP8-Multi-Image-Edit.json": build_04_flux2_klein_9b_multi_edit(sc),
        "Image Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-Canvas-to-Image.json": build_05_flux2_klein_9b_pixaroma_canvas(sc),
        "Image Editing/Qwen_Image_2_1_BF16+AnyAngle-Image-to-Camera-Angle.json": build_06_qwen21_anyangle(sc),
        "Image Inpainting/FLUX2_Klein_9B_KV_FP8-Image+Mask-Inpaint.json": build_07_flux2_klein_9b_inpaint(sc),
        "Image Inpainting/Qwen_Image_2_1_BF16-Image+Mask-Inpaint.json": build_08_qwen21_inpaint(sc),
        "Image Upscaling/NMKD_Siax_4x+Bicubic-Image-Upscale.json": build_09_nmkd_bicubic_upscale(sc),
        "Image Utilities/Image-Combiner.json": build_10_image_combiner(sc),
        "Image Utilities/Image-Filters.json": build_11_image_filters(sc),
        "Image to 3D-Mesh/Mira_Scene+TRELLIS2_INT8-Image-to-3D-Scene.json": build_12_mira_scene(sc),
        "Music Generation/ACE_Step1_5_XL_SFT_BF16-Tags+Lyrics-to-Song.json": build_13_ace_step15(sc),
        "Music Generation/HeartMuLa_3B_HappyNewYear-Tags+Lyrics-to-Song.json": build_14_heartmula(sc),
        "Music Generation/StableAudio3_Medium_INT8-Text-or-Image-to-Audio.json": build_15_stable_audio3(sc),
        "Music Generation/YuE2_3B_INT8-PRIVATE-Tags-ABC-Cover-to-Song.json": build_16_yue2_int8(sc),
        "Pose & Depth/DepthAnything3_Large_FP32-Image-or-Video-to-Depth.json": build_17_depth_anything3(sc),
        "Pose & Depth/SDPose_WholeBody_FP16-Image-or-Video-to-Pose.json": build_18_sdpose(sc),
        "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Multimodal-to-Prompt.json": build_19_gemma4_multimodal(sc),
        "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-MiniMax-H3-or-Music3-Prompt.json": build_20_qwen35_h3_music3(sc),
        "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Text-or-Image-to-Prompt.json": build_21_qwen35_text_or_image(sc),
        "Prompt Tools/Pixaroma-Prompt-Multi.json": build_22_pixaroma_prompt_multi(sc),
        "Prompt Tools/Pixaroma-Prompt-Pack.json": build_23_pixaroma_prompt_pack(sc),
        "Reference to Video/MiniMax_H3_Ref2VA_INT8-Image+Video-to-Video.json": build_24_minimax_h3_ref2va(sc),
        "Text to Image/FLUX2_Klein_4B_BF16-Text-to-Image.json": build_25_flux2_klein_4b_t2i(sc),
        "Text to Image/FLUX2_Klein_9B_KV_FP8-Text-to-Image.json": build_26_flux2_klein_9b_t2i(sc),
        "Text to Image/Krea2_Turbo_FP8-Text-to-Image.json": build_27_krea2_turbo(sc),
        "Text to Image/ZImage_BF16-Text-to-Image.json": build_28_zimage(sc),
        "Text+Image to Video/LTX25_22B_INT8-Image-or-First+Last-Frame-to-Video.json": build_29_ltx25_i2v_fl2v(sc),
        "Video Upscaling/MiniMax_FastH3_INT8-Video-Upscale.json": build_30_minimax_fasth3_upscale(sc),
        "Voice Design/MOSS_TTS_V1_5_BF16-Text+Voice-to-Speech.json": build_31_moss_tts(sc),
        "Voice Design/Qwen3_TTS_1_7B_Base_BF16-VoiceClone-Text-to-Speech.json": build_32_qwen3_tts_voiceclone(sc),
        "Voice Design/Qwen3_TTS_1_7B_VoiceDesign_BF16-Description+Text-to-Speech.json": build_33_qwen3_tts_voicedesign(sc),
        "Live Avatar/LiveAvatar-13-Synthetic-Character-Sheet.json": build_liveavatar_13(),
    }


if __name__ == "__main__":
    from tools.validate_workflows import BLACKLIST, graph_locator, validate_graph

    built = build_consolidated_workflows()
    errs: list[str] = []
    for rel, wf in built.items():
        raw_low = json.dumps(wf, ensure_ascii=False).lower()
        for tok in BLACKLIST:
            if tok in raw_low:
                errs.append(f"{rel}: blacklist token {tok}")
        for loc, g in graph_locator(wf):
            validate_graph(Path(rel), loc, g, errs)
        sw_count = sum(1 for n in wf["nodes"] if n["type"] == "ComfySwitchNode")
        print(f"OK {rel:74s} | nodes={len(wf['nodes']):3d} links={len(wf['links']):3d} sw={sw_count}")
    if errs:
        print(f"\nERRORS ({len(errs)}):")
        print("\n".join(errs[:50]))
        raise SystemExit(1)
    print(f"\nAll {len(built)} consolidated v1.4.0 workflows passed structural & RODENT validation with 0 errors!")
