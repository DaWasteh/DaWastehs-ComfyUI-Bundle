#!/usr/bin/env python3
"""Deterministically build the 9 new v1.4.0 RODENT workflows from pinned ComfyUI 0.49.0 templates & schemas.

Covers all 6 new 2026 model suites requested for v1.4.0:
  1. ACE Music V1 Flash (Text/Lyrics -> Song, with Auto-ABC vs Custom-ABC switch)
  2. RelayVSR 2x & 4x Video Upscale Kombiworkflow (lazy 2x/4x switch + clip-slice switch)
  3. BiRefNet v2 + RMBG 3.0 Background Remover Kombiworkflow (lazy BiRefNet v2 vs RMBG 3.0 + subject-hint switch)
  4. Ideogram 4.6 Dev INT8 Text-to-Image (Magic Prompt switch) & Image Edit (Magic Prompt + Snapback + optional ref 2)
  5. Ming Image 0.2 Design Text-to-Image+RGBA Kombiworkflow, Image Edit, and Design-Layer (incl. Rigging & xyxy BBox)
  6. Comfy Tatami PBR Material Kombiworkflow (Image or MiniMax H3 Image 2K Text -> 5 seamless PBR maps)
"""
from __future__ import annotations

import copy
import json
import uuid
from pathlib import Path
from typing import Any

try:
    from tools.build_workflows_v118 import Graph
    from tools import migrate_workflows_v092 as migration
    from tools.generate_dual_gpu_workflows import install_run_timer
    from tools.refine_workflows import refine_workflow
    from tools.rodent_layout import apply_rodent_layout
    from tools.upgrade_v097 import _rebuild_link_references
except ModuleNotFoundError:
    from build_workflows_v118 import Graph
    import migrate_workflows_v092 as migration
    from generate_dual_gpu_workflows import install_run_timer
    from refine_workflows import refine_workflow
    from rodent_layout import apply_rodent_layout
    from upgrade_v097 import _rebuild_link_references

ROOT = Path(__file__).resolve().parents[1]
V140_DIR = ROOT / "tools" / "workflow_templates" / "v140"
OFFICIAL_DIR = V140_DIR / "official"
SCHEMAS_PATH = V140_DIR / "node-schemas.json"
MODELS_PATH = V140_DIR / "models.json"
RELEASE = "v1.4.0"
MARKER = "dawasteh_v140"
BS = "\\"

# Model paths matching L:\ComfyUI\ComfyUI\models\<category>\...
M_ACE_FLASH = "ACE V1 Flash" + BS + "ace_music_v1_flash_int8_convrot.safetensors"
M_VSR_X2 = "RelayVSR" + BS + "relayvsr_x2_lightx2v_int8_convrot.safetensors"
M_VSR_X4 = "RelayVSR" + BS + "relayvsr_x4_int8_convrot.safetensors"
M_VSR_VAE_X2 = "RelayVSR" + BS + "relayvsr_flash_vae_x2_fp32.safetensors"
M_VSR_VAE_X4 = "RelayVSR" + BS + "relayvsr_flash_vae_x4_fp32.safetensors"
M_BIREFNET_V2 = "birefnet_v2_dis5k_bf16.safetensors"
M_RMBG3_UNET = "RMBG3" + BS + "rmbg3_int8_convrot.safetensors"
M_QWEN3VL_4B = "Qwen" + BS + "qwen3vl_4b_int8_convrot.safetensors"
M_QWEN3VL_8B = "Qwen" + BS + "qwen3vl_8b_int8_convrot.safetensors"
M_FLUX2_VAE = "FLUX2" + BS + "flux2-vae.safetensors"
M_IDEO46_UNET = "Ideogram" + BS + "ideogram_4.6_int8_convrot.safetensors"
M_IDEO46_LORA = "Ideogram" + BS + "qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors"
M_MING02_UNET = "Ming" + BS + "ming_image_0.2_design_int8_convrot.safetensors"
M_MING02_LAYER_UNET = "Ming" + BS + "ming_image_0.2_design_layer_int8_convrot.safetensors"
M_MING02_CLIP = "Ming" + BS + "ming_image_0.2_ling_mini_2.0_int8_convrot.safetensors"
M_MING02_LAYER_CLIP = "Ming" + BS + "ming_image_0.2_ling_mini_2.0_layer_int8_convrot.safetensors"
M_MING_VAE = "Ming" + BS + "ming_image_vae_bf16.safetensors"
M_TATAMI_UNET = "Qwen" + BS + "qwen_image_edit_2509_int8_convrot.safetensors"
M_H3_IMG_UNET = "MiniMax H3" + BS + "minimax_h3_image_pruned_int8_convrot.safetensors"
M_H3_CLIP = "MiniMax H3" + BS + "qwen3vl_32b_minimax_h3_int8_convrot.safetensors"
M_H3_IMG_VAE = "MiniMax H3" + BS + "minimax_h3_image_vae_fp16.safetensors"
M_TATAMI_LORAS = {
    "basecolor": "Tatami" + BS + "comfy_tatami_basecolor.safetensors",
    "roughness": "Tatami" + BS + "comfy_tatami_roughness.safetensors",
    "ao": "Tatami" + BS + "comfy_tatami_ao.safetensors",
    "height": "Tatami" + BS + "comfy_tatami_height.safetensors",
    "normal": "Tatami" + BS + "comfy_tatami_normal.safetensors",
}
M_TATAMI_CONDS = {
    "albedo": "Tatami" + BS + "marigold_v2_albedo_conditioning.safetensors",
    "depth": "Tatami" + BS + "marigold_v2_depth_conditioning.safetensors",
    "normals": "Tatami" + BS + "marigold_v2_normals_conditioning.safetensors",
}
M_TATAMI_VAES = {
    "albedo": "Tatami" + BS + "marigold_v2_albedo_vae.safetensors",
    "depth": "Tatami" + BS + "marigold_v2_depth_log_stage2_vae.safetensors",
    "normals": "Tatami" + BS + "marigold_v2_normals_vae.safetensors",
}

NEW_PATHS = {
    "ace_flash": "Music Generation/ACE_Music_V1_Flash_INT8-Tags+Lyrics-to-Song.json",
    "relayvsr": "Video Upscaling/RelayVSR_INT8-Video-Upscale-2x-4x.json",
    "bg_remover": "Image Utilities/BiRefNet_V2+RMBG3_INT8-Background-Remover.json",
    "ideogram46_t2i": "Text to Image/Ideogram_4_6_INT8-Text-to-Image.json",
    "ideogram46_edit": "Image Editing/Ideogram_4_6_INT8-Image-Edit.json",
    "ming02_t2i": "Text to Image/Ming_Image_0_2_Design_INT8-Text-to-Image+RGBA.json",
    "ming02_edit": "Image Editing/Ming_Image_0_2_Design_INT8-Image-Edit.json",
    "ming02_layers": "Image Utilities/Ming_Image_0_2_Design_Layer_INT8-Image-to-Layers.json",
    "tatami": "Game Development/Comfy_Tatami_INT8-Text-or-Image-to-Seamless-PBR-Material.json",
}


def _load_official(name: str) -> dict[str, Any]:
    return json.loads((OFFICIAL_DIR / name).read_text(encoding="utf-8"))


def _official_node(template_name: str, node_id: int, subgraph_index: int | None = None) -> dict[str, Any]:
    tpl = _load_official(template_name)
    src = tpl if subgraph_index is None else tpl["definitions"]["subgraphs"][subgraph_index]
    node = copy.deepcopy(next(n for n in src["nodes"] if n["id"] == node_id))
    # Clear links so Graph.connect wires clean fresh IDs.
    for inp in node.get("inputs") or []:
        inp["link"] = None
    for out in node.get("outputs") or []:
        out["links"] = []
    node["pos"] = [0, 0]
    node["mode"] = 0
    node.pop("widgets_values_named", None)
    return node


def _add_proto(g: Graph, proto: dict[str, Any], title: str | None = None, widgets: list | None = None) -> dict[str, Any]:
    node = copy.deepcopy(proto)
    node.pop("widgets_values_named", None)
    nid = max([0] + [int(n["id"]) for n in g.w["nodes"]]) + 1
    node["id"] = nid
    node["order"] = nid
    if title is not None:
        node["title"] = title
    if widgets is not None:
        node["widgets_values"] = copy.deepcopy(widgets)
    g.w["nodes"].append(node)
    return node


def _switch_node(g: Graph, title: str, data_type: str, default: bool = False) -> dict[str, Any]:
    """Create a native lazy ComfySwitchNode typed explicitly to `data_type` so validator link types match."""
    nid = max([0] + [int(n["id"]) for n in g.w["nodes"]]) + 1
    node = {
        "id": nid,
        "type": "ComfySwitchNode",
        "title": title,
        "pos": [0, 0],
        "size": [340, 130],
        "flags": {},
        "order": nid,
        "mode": 0,
        "inputs": [
            {"name": "switch", "type": "BOOLEAN", "widget": {"name": "switch"}, "link": None},
            {"name": "on_false", "type": data_type, "shape": 7, "link": None},
            {"name": "on_true", "type": data_type, "shape": 7, "link": None},
        ],
        "outputs": [{"name": "output", "type": data_type, "links": []}],
        "properties": {"Node name for S&R": "ComfySwitchNode"},
        "widgets_values": [bool(default)],
    }
    g.w["nodes"].append(node)
    return node


def _bool_switch(g: Graph, title: str, value: bool) -> dict[str, Any]:
    node = g.add("PrimitiveBoolean", title, value=bool(value))
    node["size"] = [420, 100]
    return node


def _pixaroma_load(g: Graph, title: str, image: str = "example.png", *, mode: int = 0) -> dict[str, Any]:
    load = g.add("PixaromaLoadImage", title, image=image)
    load["properties"]["loadImagePixState"] = json.dumps({"version": 1, "mode": "off", "snap": 0})
    load["size"] = [480, 620]
    load["mode"] = mode
    return load


def _pixaroma_save(g: Graph, title: str, pattern: str) -> dict[str, Any]:
    save = g.add("PixaromaSaveImage", title)
    save["properties"]["saveImageState"] = json.dumps({
        "version": 1, "folder": "", "pattern": pattern, "format": "png", "quality": 100,
        "embedWorkflow": True, "civitaiMeta": False, "saveOnRun": True, "counterDigits": 5,
    })
    save["size"] = [500, 760]
    return save


def _pixaroma_compare(g: Graph, title: str, before: tuple[dict, int], after: tuple[dict, int]) -> dict[str, Any]:
    cmp = g.add("PixaromaCompare", title)
    cmp["size"] = [540, 620]
    g.connect(before[0], before[1], cmp, "image1")
    g.connect(after[0], after[1], cmp, "image2")
    return cmp


def _pixaroma_resolution(g: Graph, title: str, size: int) -> dict[str, Any]:
    res = g.add("PixaromaResolution", title)
    res["properties"]["resolutionState"] = json.dumps({
        "mode": "preset", "ratio": "1:1", "w": size, "h": size,
        "custom_w": size, "custom_h": size, "custom_ratio_w": 1, "custom_ratio_h": 1, "snap": 32,
    })
    res["size"] = [460, 380]
    return res


def _model_notes(families: list[str]) -> str:
    entries = json.loads(MODELS_PATH.read_text(encoding="utf-8"))
    lines = ["# Benötigte Modelle & Zielordner", ""]
    seen = set()
    for e in entries:
        if e["family"] not in families or e["path"] in seen:
            continue
        seen.add(e["path"])
        gib = e["size"] / (2**30)
        name = Path(e["path"]).name
        extra_link = f" (Mirror: [Hugging Face]({e['hf_url']}), Gated)" if e.get("hf_url") else ""
        lines.append(f"- [{name}]({e['url']}) → `ComfyUI/models/{e['path']}` ({gib:.2f} GiB){extra_link}")
    lines += [
        "",
        "Alle Modelle lassen sich automatisch mit `python tools/download_models_v140.py --apply` laden und per SHA-256 prüfen.",
    ]
    return "\n".join(lines)


def _set_devices(wf: dict[str, Any], model_dev: str, clip_dev: str, vae_dev: str) -> None:
    for node in wf.get("nodes", []):
        t = node.get("type")
        if t == "DaWMultiGPUDeviceControl":
            node["widgets_values"] = [model_dev, clip_dev, vae_dev]
        elif t == "SelectModelDevice":
            node["widgets_values"] = [model_dev]
        elif t == "SelectCLIPDevice":
            node["widgets_values"] = [clip_dev]
        elif t == "SelectVAEDevice":
            node["widgets_values"] = [vae_dev]


def _finish(
    g: Graph,
    key: str,
    *,
    devices: tuple[str, str, str] = ("gpu:0", "gpu:0", "gpu:0"),
) -> dict[str, Any]:
    path = NEW_PATHS[key]
    install_run_timer(g.w)
    g.w["id"] = str(uuid.uuid5(uuid.NAMESPACE_URL, f"dawasteh-v140:{path}"))
    g.w["revision"] = 0
    g.w.setdefault("extra", {})[MARKER] = {
        "version": 1,
        "release": RELEASE,
        "kind": key,
        "model_manifest": "tools/workflow_templates/v140/models.json",
    }
    _rebuild_link_references(g.w)
    refine_workflow(g.w, g.schemas)
    before = copy.deepcopy(migration.OBJECT_INFO)
    try:
        migration.OBJECT_INFO.update(g.schemas)
        result = migration.migrate_workflow(g.w, path)
    finally:
        migration.OBJECT_INFO.clear()
        migration.OBJECT_INFO.update(before)
    _set_devices(result, *devices)
    for node in result["nodes"]:
        if node["type"] == "MarkdownNote":
            text = (node.get("widgets_values") or [""])[0]
            lines = sum(max(1, (len(line) + 79) // 80) for line in str(text).splitlines())
            node["size"] = [680, max(360, 140 + lines * 22)]
    apply_rodent_layout(result, path)
    return result


# ---------------------------------------------------------------------------------------------------------------------
# 1. ACE Music V1 Flash
# ---------------------------------------------------------------------------------------------------------------------
def build_ace_music_flash(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    t = "audio_ace_music_flash.json"
    ckpt = _add_proto(g, _official_node(t, 1), "ACE MUSIC V1 FLASH · INT8 ConvRot (6,9 GB)", [M_ACE_FLASH])
    caption = g.prompt(
        "1 · STIL & INSTRUMENTE (Genre, Stimmung, BPM, Tonart, Stimme, Sprache)",
        "Modern melodic indie pop rock song, 124 BPM, 4/4, G major, warm clear female vocals in English. "
        "Clean shimmer electric guitars, punchy live drums, warm analog synth pads, melodic bassline, "
        "anthemic stacked chorus harmonies, crisp studio mix.",
    )
    lyrics = g.prompt(
        "2 · SONGTEXT (mit [Intro], [Verse], [Chorus] — leer lassen für Instrumental)",
        "[Intro]\n(clean guitar arpeggio)\n\n[Verse 1]\nNeon lights across the rain\n"
        "Every street recalls your name\nRunning fast into the night\nChasing down the morning light\n\n"
        "[Chorus]\nTurn the signal up to gold\nEvery story left untold\n"
        "We are louder than the storm\nKeeping every ember warm\n\n[Outro]\n(fading synth pad)",
    )
    duration = _add_proto(g, _official_node(t, 4), "3 · DAUER IN SEKUNDEN (bis 600 s)", [60.0])
    seed = _add_proto(g, _official_node(t, 5), "4 · SEED (Partitur + Audio gekoppelt)", [42, "fixed"])
    sw_plan = _bool_switch(
        g,
        "SCHALTER · PARTITUR · True = ABC & Plan automatisch schreiben | False = Eigene ABC/YAML-Vorgabe nutzen",
        True,
    )
    custom_abc = g.add(
        "PrimitiveStringMultiline",
        "OPTIONAL · EIGENE ABC-PARTITUR (nur aktiv wenn SCHALTER = False)",
        value="",
    )
    custom_plan = g.add(
        "PrimitiveStringMultiline",
        "OPTIONAL · EIGENER YAML-PLAN (nur aktiv wenn SCHALTER = False)",
        value="",
    )

    gen_abc = _add_proto(g, _official_node(t, 6), "SCORE-PLANER · ACE Music Flash Generate ABC")
    g.connect(ckpt, 1, gen_abc, "clip")
    g.connect(caption, 0, gen_abc, "caption")
    g.connect(lyrics, 0, gen_abc, "lyrics")
    g.connect(duration, 0, gen_abc, "duration")
    g.connect(seed, 0, gen_abc, "seed")

    sw_abc = _switch_node(g, "WEICHE · ABC-Partitur (Auto vs. Eigen)", "STRING", default=True)
    g.connect(sw_plan, 0, sw_abc, "switch")
    g.connect(custom_abc, 0, sw_abc, "on_false")
    g.connect(gen_abc, 0, sw_abc, "on_true")

    sw_yaml = _switch_node(g, "WEICHE · YAML-Plan (Auto vs. Eigen)", "STRING", default=True)
    g.connect(sw_plan, 0, sw_yaml, "switch")
    g.connect(custom_plan, 0, sw_yaml, "on_false")
    g.connect(gen_abc, 1, sw_yaml, "on_true")

    prev_abc = g.add("PreviewAny", "KONTROLLE · Aktive ABC-Partitur")
    g.connect(sw_abc, 0, prev_abc, "source")
    prev_plan = g.add("PreviewAny", "KONTROLLE · Aktiver YAML-Plan")
    g.connect(sw_yaml, 0, prev_plan, "source")

    enc = _add_proto(g, _official_node(t, 7), "ENCODE · TextEncodeAceMusicFlash (48 kHz Stereo)")
    g.connect(ckpt, 1, enc, "clip")
    g.connect(caption, 0, enc, "caption")
    g.connect(lyrics, 0, enc, "lyrics")
    g.connect(duration, 0, enc, "duration")
    g.connect(seed, 0, enc, "seed")
    g.connect(sw_yaml, 0, enc, "plan_mode.plan")
    g.connect(sw_abc, 0, enc, "abc")

    latent = _add_proto(g, _official_node(t, 8), "LATENT · EmptyAceMusicFlashLatentAudio")
    g.connect(enc, 1, latent, "seconds")
    neg = _add_proto(g, _official_node(t, 9), "NEGATIV · ConditioningZeroOut (CFG 1)")
    g.connect(enc, 0, neg, "conditioning")

    sampler = _add_proto(g, _official_node(t, 10), "SAMPLER · 15 Schritte / CFG 1 / ab3 / simple")
    g.connect(ckpt, 0, sampler, "model")
    g.connect(seed, 0, sampler, "seed")
    g.connect(enc, 0, sampler, "positive")
    g.connect(neg, 0, sampler, "negative")
    g.connect(latent, 0, sampler, "latent_image")

    decode = _add_proto(g, _official_node(t, 11), "AUDIO-DECODE · VAEDecodeAudio (48 kHz)")
    g.connect(sampler, 0, decode, "samples")
    g.connect(ckpt, 2, decode, "vae")

    save = _add_proto(
        g, _official_node(t, 13), "5 · SPEICHERN · MP3 V0 (48 kHz Stereo)", ["audio/ACE_Music_V1_Flash", "mp3", "V0"]
    )
    g.connect(decode, 0, save, "audio")

    g.note(
        f"START HIER · ACE Music V1 Flash · {RELEASE}",
        "# ACE Music V1 Flash (INT8 ConvRot)\n\n"
        "Kompletter Song bis **600 s** in **48 kHz Stereo** (30 Sprachen oder Instrumental) in einem Durchlauf.\n\n"
        "- **1 · Stil & Instrumente:** Genre, Stimmung, Tempo (BPM), Tonart, Stimme und Mix beschreiben.\n"
        "- **2 · Songtext:** Strukturtags wie `[Verse]`, `[Chorus]`, `[Bridge]` auf eigene Zeilen; leer lassen für reines Instrumental.\n"
        "- **SCHALTER · PARTITUR:** `True` plant automatisch ABC-Noten & YAML-Plan (in den beiden Kontroll-Boxen einsehbar). "
        "`False` nutzt deine bearbeitete ABC-Partitur und deinen YAML-Plan direkt, ohne den Planer neu laufen zu lassen.\n"
        "- **Sampler-Standard:** 15 Schritte, CFG 1, `ab3`, `simple` (offizielles Flash-Profil).",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["ace_music_flash"]))
    return _finish(g, "ace_flash", devices=("gpu:0", "gpu:0", "gpu:0"))


# ---------------------------------------------------------------------------------------------------------------------
# 2. RelayVSR 2x & 4x Video Upscale Kombiworkflow
# ---------------------------------------------------------------------------------------------------------------------
def build_relayvsr(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    t = "utility_relayvsr_video_x2_upscale.json"
    load_v = _add_proto(
        g, _official_node(t, 1), "1 · QUELLVIDEO LADEN", ["cyber_samurai_chainsaw_lunge_video.mp4", "image"]
    )
    sw_slice = _bool_switch(
        g,
        "SCHALTER 1 · CLIP-TRIM · True = Abschnitt schneiden (Video Slice gegen RAM-Spitzen) | False = Ganzes Video",
        True,
    )
    vslice = _add_proto(g, _official_node(t, 202), "ABSCHNITT · Start & Dauer in Sekunden (Standard 0–5 s)", [0, 5, False])
    g.connect(load_v, 0, vslice, "video")

    sw_video = _switch_node(g, "WEICHE · Video (Ganz vs. Geschnitten)", "VIDEO", default=True)
    g.connect(sw_slice, 0, sw_video, "switch")
    g.connect(load_v, 0, sw_video, "on_false")
    g.connect(vslice, 0, sw_video, "on_true")

    sw_scale = _bool_switch(
        g,
        "SCHALTER 2 · FAKTOR · False = 2× RelayVSR (HD→2K, schnell) | True = 4× RelayVSR (Low-Res→4K)",
        False,
    )
    unet_2x = _add_proto(g, _official_node(t, 4, 0), "RELAYVSR 2× · LightX2V INT8 (lädt nur bei False)", [M_VSR_X2, "default"])
    unet_4x = _add_proto(g, _official_node(t, 4, 0), "RELAYVSR 4× · INT8 ConvRot (lädt nur bei True)", [M_VSR_X4, "default"])
    vae_2x = _add_proto(g, _official_node(t, 7, 0), "FLASH VAE 2× · FP32 (lädt nur bei False)", [M_VSR_VAE_X2])
    vae_4x = _add_proto(g, _official_node(t, 7, 0), "FLASH VAE 4× · FP32 (lädt nur bei True)", [M_VSR_VAE_X4])

    # Clear subgraph-internal widget links on cloned UNETLoader/VAELoader so they use widgets_values directly.
    for ldr in (unet_2x, unet_4x, vae_2x, vae_4x):
        ldr["inputs"] = []

    sw_model = _switch_node(g, "WEICHE · RelayVSR Modell (2× vs. 4×, lazy)", "MODEL", default=False)
    g.connect(sw_scale, 0, sw_model, "switch")
    g.connect(unet_2x, 0, sw_model, "on_false")
    g.connect(unet_4x, 0, sw_model, "on_true")

    sw_vae = _switch_node(g, "WEICHE · RelayVSR Flash VAE (2× vs. 4×, lazy)", "VAE", default=False)
    g.connect(sw_scale, 0, sw_vae, "switch")
    g.connect(vae_2x, 0, sw_vae, "on_false")
    g.connect(vae_4x, 0, sw_vae, "on_true")

    comps = _add_proto(g, _official_node(t, 2, 0), "VIDEO ZERLEGEN · Frames, Original-Audio & FPS")
    g.connect(sw_video, 0, comps, "video")

    cond = _add_proto(g, _official_node(t, 5, 0), "CONDITIONING · RelayVSR Keyframes (jeder 15. Frame)")
    g.connect(sw_model, 0, cond, "model")
    g.connect(comps, 0, cond, "images")

    sampler = _add_proto(
        g, _official_node(t, 6, 0), "SAMPLER · 1 Schritt / CFG 1 / Euler / Simple (offiziell)",
        [42, "fixed", 1, 1.0, "euler", "simple", 1.0],
    )
    # Keep only standard non-widget inputs on KSampler (model, positive, negative, latent_image)
    sampler["inputs"] = [i for i in sampler["inputs"] if i["name"] in ("model", "positive", "negative", "latent_image")]
    g.connect(sw_model, 0, sampler, "model")
    g.connect(cond, 0, sampler, "positive")
    g.connect(cond, 0, sampler, "negative")
    g.connect(cond, 1, sampler, "latent_image")

    decode = _add_proto(g, _official_node(t, 104, 0), "DECODE · VSR Flash Decode (detail 0..1)", [1.0])
    g.connect(sw_vae, 0, decode, "vae")
    g.connect(sampler, 0, decode, "samples")
    g.connect(comps, 0, decode, "images")

    create_v = _add_proto(g, _official_node(t, 105, 0), "VIDEO ZUSAMMENBAUEN · Original-FPS & Original-Ton")
    create_v["inputs"] = [i for i in create_v["inputs"] if i["name"] in ("images", "audio", "fps")]
    g.connect(decode, 0, create_v, "images")
    g.connect(comps, 1, create_v, "audio")
    g.connect(comps, 2, create_v, "fps")

    save_v = _add_proto(g, _official_node(t, 106), "2 · SPEICHERN · Hochskaliertes MP4 mit Ton", ["video/RelayVSR", "auto", "auto", "auto"])
    g.connect(create_v, 0, save_v, "video")

    g.note(
        f"START HIER · RelayVSR 2× & 4× Video-Upscaler · {RELEASE}",
        "# RelayVSR · 1-Schritt Video-Upscaling (2× & 4× Kombiworkflow)\n\n"
        "- **SCHALTER 2 · FAKTOR:** `False` = **2×** (ideal für HD → 2K), `True` = **4×** (ideal für niedrige KI-Auflösung → 4K). "
        "Durch lazy `ComfySwitchNode` wird immer nur das gewählte Modell + Flash-VAE geladen.\n"
        "- **SCHALTER 1 · CLIP-TRIM:** Lange Clips bei 48 GB RAM besser in 5–10-Sekunden-Abschnitten hochskalieren (`True`) "
        "und bei kurzen Clips auf `False` stellen.\n"
        "- **Detail-Regler** im Node `VSR Decode`: `1.0` = volle Modellschärfe, niedrigere Werte mischen näher ans Original.\n"
        "- **FPS & Original-Ton** werden verlustfrei durchgereicht.",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["relayvsr"]))
    return _finish(g, "relayvsr", devices=("gpu:0", "gpu:0", "gpu:0"))


# ---------------------------------------------------------------------------------------------------------------------
# 3. BiRefNet v2 + RMBG 3.0 Background Remover Kombiworkflow
# ---------------------------------------------------------------------------------------------------------------------
def build_bg_remover(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    tb = "utility_birefnet_v2_remove_background.json"
    tr = "utility_rmbg3_remove_background.json"

    img = _pixaroma_load(g, "1 · BILD LADEN", "example.png")
    sw_mode = _bool_switch(
        g,
        "SCHALTER 1 · MODELL · False = BiRefNet v2 (<1 s, Haare/Kanten) | True = RMBG 3.0 INT8 (weiche Alpha-Matte: Glas/Schleier/Rauch)",
        False,
    )
    sw_hint = _bool_switch(
        g,
        "SCHALTER 2 · RMBG-3-MOTIVHINWEIS · False = Standard-Matte | True = Qwen3-VL wertet Motiv-Hinweis aus",
        False,
    )
    hint_text = g.prompt(
        "OPTIONAL · MOTIV-HINWEIS FÜR RMBG 3.0 (z. B. 'transparentes Weinglas mit Flüssigkeit' — nur bei SCHALTER 1+2 = True)",
        "",
    )
    sw_thresh = _bool_switch(
        g,
        "SCHALTER 3 · RMBG-3-HARTKANTE · False = weiche Graustufen-Matte (Standard) | True = harter Schwellenwert",
        False,
    )

    # Branch False: BiRefNet v2 (lazy)
    b_loader = _add_proto(g, _official_node(tb, 14, 0), "BIREFNET V2 · Modell (DIS5K / HRSOD / COD / Lite)", [M_BIREFNET_V2])
    b_loader["inputs"] = []
    b_rem = _add_proto(g, _official_node(tb, 13, 0), "BIREFNET V2 · Freistellen (1024 px)", [1024])
    g.connect(b_loader, 0, b_rem, "bg_removal_model")
    g.connect(img, 0, b_rem, "image")
    b_grow = _add_proto(g, _official_node(tb, 25, 0), "BIREFNET V2 · Maske erweitern/schrumpfen", [0, True])
    b_grow["inputs"] = [i for i in b_grow["inputs"] if i["name"] == "mask"]
    g.connect(b_rem, 0, b_grow, "mask")
    b_inv = _add_proto(g, _official_node(tb, 15, 0), "BIREFNET V2 · Alpha invertieren")
    g.connect(b_grow, 0, b_inv, "mask")
    b_rgba = _add_proto(g, _official_node(tb, 16, 0), "BIREFNET V2 · RGBA zusammensetzen")
    g.connect(img, 0, b_rgba, "image")
    g.connect(b_inv, 0, b_rgba, "alpha")

    # Branch True: RMBG 3.0 INT8 (lazy)
    r_unet = _add_proto(g, _official_node(tr, 1, 0), "RMBG 3.0 · UNET INT8 ConvRot (lädt nur bei SCHALTER 1 = True)", [M_RMBG3_UNET, "default"])
    r_clip = _add_proto(g, _official_node(tr, 2, 0), "RMBG 3.0 · Text-Encoder Qwen3-VL 4B (fibo2)", [M_QWEN3VL_4B, "fibo2", "default"])
    r_vae = _add_proto(g, _official_node(tr, 3, 0), "RMBG 3.0 · VAE (flux2-vae)", [M_FLUX2_VAE])
    r_vlm = _add_proto(g, _official_node(tr, 156, 0), "RMBG 3.0 · VLM für Motiv-Hinweis (Qwen3-VL 4B)", [M_QWEN3VL_4B, "stable_diffusion", "default"])
    for ldr in (r_unet, r_clip, r_vae, r_vlm):
        ldr["inputs"] = []

    r_sys = _add_proto(g, _official_node(tr, 157, 0), "RMBG 3.0 · Systemprompt für Motiv-Hinweis")
    r_def_prompt = _add_proto(g, _official_node(tr, 177, 0), "RMBG 3.0 · Standard-Matte-Anweisung (JSON)")
    r_fmt = _add_proto(g, _official_node(tr, 178, 0), "RMBG 3.0 · Motiv-Hinweis formatieren")
    g.connect(hint_text, 0, r_fmt, "values.a")

    r_tgen = _add_proto(g, _official_node(tr, 158, 0), "RMBG 3.0 · VLM Matte-Anweisung schreiben (lazy)")
    g.connect(r_vlm, 0, r_tgen, "clip")
    g.connect(img, 0, r_tgen, "images.image1")
    g.connect(r_sys, 0, r_tgen, "system_prompt")
    g.connect(r_fmt, 0, r_tgen, "prompt")

    sw_rmbg_prompt = _switch_node(g, "WEICHE · RMBG-3-Anweisung (Standard vs. VLM)", "STRING", default=False)
    g.connect(sw_hint, 0, sw_rmbg_prompt, "switch")
    g.connect(r_def_prompt, 0, sw_rmbg_prompt, "on_false")
    g.connect(r_tgen, 0, sw_rmbg_prompt, "on_true")

    r_enc = _add_proto(g, _official_node(tr, 4, 0), "RMBG 3.0 · TextEncodeFibo2")
    g.connect(r_clip, 0, r_enc, "clip")
    g.connect(img, 0, r_enc, "images.image_1")
    g.connect(r_vae, 0, r_enc, "vae")
    g.connect(sw_rmbg_prompt, 0, r_enc, "prompt")

    r_samp = _add_proto(g, _official_node(tr, 5, 0), "RMBG 3.0 · Sampler (4 Schritte / CFG 1 / Euler)", [42, "fixed", 4, 1.0, "euler", "simple", 1.0])
    r_samp["inputs"] = [i for i in r_samp["inputs"] if i["name"] in ("model", "positive", "negative", "latent_image")]
    g.connect(r_unet, 0, r_samp, "model")
    g.connect(r_enc, 0, r_samp, "positive")
    g.connect(r_enc, 1, r_samp, "negative")
    g.connect(r_enc, 2, r_samp, "latent_image")

    r_dec = _add_proto(g, _official_node(tr, 6, 0), "RMBG 3.0 · Matte dekodieren")
    g.connect(r_samp, 0, r_dec, "samples")
    g.connect(r_vae, 0, r_dec, "vae")

    r_bri = _add_proto(g, _official_node(tr, 160, 0), "RMBG 3.0 · Helligkeit (Matte-Feintuning)", [1.0])
    r_bri["inputs"] = [i for i in r_bri["inputs"] if i["name"] == "images"]
    g.connect(r_dec, 0, r_bri, "images")
    r_con = _add_proto(g, _official_node(tr, 161, 0), "RMBG 3.0 · Kontrast (Matte-Feintuning)", [1.0])
    r_con["inputs"] = [i for i in r_con["inputs"] if i["name"] == "images"]
    g.connect(r_bri, 0, r_con, "images")

    r_mask = _add_proto(g, _official_node(tr, 35, 0), "RMBG 3.0 · Graustufen-Bild → Alpha-Maske", ["red"])
    g.connect(r_con, 0, r_mask, "image")
    r_thr = _add_proto(g, _official_node(tr, 162, 0), "RMBG 3.0 · Optionaler Schwellenwert", [0.5])
    r_thr["inputs"] = [i for i in r_thr["inputs"] if i["name"] == "mask"]
    g.connect(r_mask, 0, r_thr, "mask")

    sw_rmbg_mask = _switch_node(g, "WEICHE · Matte (Weich vs. Hartkante)", "MASK", default=False)
    g.connect(sw_thresh, 0, sw_rmbg_mask, "switch")
    g.connect(r_mask, 0, sw_rmbg_mask, "on_false")
    g.connect(r_thr, 0, sw_rmbg_mask, "on_true")

    r_grow = _add_proto(g, _official_node(tr, 148, 0), "RMBG 3.0 · Maske erweitern/schrumpfen", [0, True])
    r_grow["inputs"] = [i for i in r_grow["inputs"] if i["name"] == "mask"]
    g.connect(sw_rmbg_mask, 0, r_grow, "mask")
    r_inv = _add_proto(g, _official_node(tr, 36, 0), "RMBG 3.0 · Alpha invertieren")
    g.connect(r_grow, 0, r_inv, "mask")
    r_rgba = _add_proto(g, _official_node(tr, 34, 0), "RMBG 3.0 · RGBA zusammensetzen")
    g.connect(img, 0, r_rgba, "image")
    g.connect(r_inv, 0, r_rgba, "alpha")

    # Shared terminal switches (strictly lazy!)
    sw_out_img = _switch_node(g, "WEICHE · Freisteller RGBA (BiRefNet v2 vs. RMBG 3.0)", "IMAGE", default=False)
    g.connect(sw_mode, 0, sw_out_img, "switch")
    g.connect(b_rgba, 0, sw_out_img, "on_false")
    g.connect(r_rgba, 0, sw_out_img, "on_true")

    sw_out_mask = _switch_node(g, "WEICHE · Maske (BiRefNet v2 vs. RMBG 3.0)", "MASK", default=False)
    g.connect(sw_mode, 0, sw_out_mask, "switch")
    g.connect(b_grow, 0, sw_out_mask, "on_false")
    g.connect(r_grow, 0, sw_out_mask, "on_true")

    board = g.add("DaWMingCheckerboard", "KONTROLLE · Transparenz auf Schachbrett")
    g.connect(sw_out_img, 0, board, "images")
    _pixaroma_compare(g, "KONTROLLE · Original vs. Freisteller (Schachbrett)", (img, 0), (board, 0))
    mprev = _add_proto(g, _official_node(tb, 20), "KONTROLLE · Alpha-Maske")
    g.connect(sw_out_mask, 0, mprev, "mask")
    save = _pixaroma_save(g, "2 · SPEICHERN · Transparenter RGBA-Freisteller (PNG)", "Background_Remover/Cutout_%counter%")
    g.connect(sw_out_img, 0, save, "images")

    g.note(
        f"START HIER · BiRefNet v2 & RMBG 3.0 Freisteller · {RELEASE}",
        "# Hintergrund entfernen · Kombiworkflow (BiRefNet v2 + RMBG 3.0)\n\n"
        "- **SCHALTER 1 · MODELL:**\n"
        "  - `False` (**BiRefNet v2**, Standard): sofort (<1 s), extrem scharfe Haare/Kanten; im Loader wählbar zwischen "
        "`birefnet_v2_dis5k_bf16`, `birefnet_v2_hrsod_bf16`, `birefnet_v2_cod_bf16`, `birefnet_v2_lite_dis5k_bf16` und `birefnet`.\n"
        "  - `True` (**RMBG 3.0 INT8**): 4-Schritt-Diffusions-Matting mit echten Graustufen-Halbtransparenzen für Glas, "
        "Schleier, Rauch, Flüssigkeit und feines Fell.\n"
        "- **SCHALTER 2 (nur RMBG 3.0):** `True` lässt Qwen3-VL-4B deinen Motiv-Hinweis gezielt in die Matte-Anweisung einbauen.\n"
        "- **Lazy-Weiche:** Im BiRefNet-v2-Modus wird RMBG 3.0 gar nicht erst geladen.",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["bg_removal", "bg_removal_shared", "flux2_vae_shared"]))
    return _finish(g, "bg_remover", devices=("gpu:0", "gpu:1", "gpu:0"))


# ---------------------------------------------------------------------------------------------------------------------
# 4a. Ideogram 4.6 Dev INT8 — Text to Image
# ---------------------------------------------------------------------------------------------------------------------
def build_ideogram46_t2i(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    t = "image_ideogram_4_6_text_to_image.json"

    unet = _add_proto(g, _official_node(t, 1), "IDEOGRAM 4.6 DEV · INT8 ConvRot", [M_IDEO46_UNET, "default"])
    clip = _add_proto(g, _official_node(t, 2), "TEXTENCODER · Qwen3-VL 8B INT8 (ideogram4)", [M_QWEN3VL_8B, "ideogram4", "default"])
    vae = _add_proto(g, _official_node(t, 3), "VAE · FLUX.2 VAE", [M_FLUX2_VAE])
    lora = _add_proto(g, _official_node(t, 4), "MAGIC-PROMPT LoRA · strength_model=0 / strength_clip=1", [M_IDEO46_LORA, 0.0, 1.0])
    g.connect(unet, 0, lora, "model")
    g.connect(clip, 0, lora, "clip")

    prompt = g.prompt(
        "1 · PROMPT (Texte in Anführungszeichen + Hex-Farben wie #D6402C funktionieren besonders stark)",
        'Editorial music festival poster. Bold clean typography at the top reads "SONIC HORIZON 2026" in warm cream #F2EFE9 '
        'over a deep twilight indigo #161A2E sky, silhouette of an analog modular synthesizer glowing with amber #F26B1D LEDs '
        'in the foreground, crisp subtitle at bottom "BERLIN · 18 JULY", minimalist Swiss graphic layout, subtle paper grain.',
    )
    sw_magic = _bool_switch(
        g,
        "SCHALTER · MAGIC PROMPT · True = Qwen3-VL + Magic-Prompt-LoRA erweitert Entwurf | False = Exakter Prompt / JSON direkt",
        True,
    )
    res = _add_proto(g, _official_node(t, 16), "2 · FORMAT & AUFLÖSUNG (bis 4 MP scharfe Schrift)", ["2:3 (Portrait Photo)", 2, 32])

    magic = _add_proto(g, _official_node(t, 7), "MAGIC PROMPT · Ideogram 4.6 Prompt-Expansion (lazy)")
    g.connect(lora, 1, magic, "clip")
    g.connect(prompt, 0, magic, "prompt")
    g.connect(res, 0, magic, "width")
    g.connect(res, 1, magic, "height")

    sw_prompt = _switch_node(g, "WEICHE · Prompt (Direkt vs. Magic Prompt)", "STRING", default=True)
    g.connect(sw_magic, 0, sw_prompt, "switch")
    g.connect(prompt, 0, sw_prompt, "on_false")
    g.connect(magic, 0, sw_prompt, "on_true")

    prev = g.add("PreviewAny", "KONTROLLE · Aktiver Prompt an Ideogram 4.6")
    g.connect(sw_prompt, 0, prev, "source")

    enc = _add_proto(g, _official_node(t, 9), "ENCODE · CLIPTextEncode (Basis-CLIP ohne Magic-LoRA)")
    g.connect(clip, 0, enc, "clip")
    g.connect(sw_prompt, 0, enc, "text")

    latent = _add_proto(g, _official_node(t, 17), "LEERES LATENT · EmptyFlux2LatentImage")
    g.connect(res, 0, latent, "width")
    g.connect(res, 1, latent, "height")

    sched = _add_proto(g, _official_node(t, 15), "SCHEDULER · Ideogram 4.6 (12 Schritte, mu 1.25, sigma 2.25, alpha 0.25)")
    g.connect(res, 0, sched, "width")
    g.connect(res, 1, sched, "height")

    ksel = _add_proto(g, _official_node(t, 10), "SAMPLER-TYP · Euler")
    noise = _add_proto(g, _official_node(t, 11), "3 · SEED · RandomNoise", [42, "fixed"])
    guider = _add_proto(g, _official_node(t, 12), "GUIDER · BasicGuider")
    g.connect(unet, 0, guider, "model")
    g.connect(enc, 0, guider, "conditioning")

    samp = _add_proto(g, _official_node(t, 13), "SAMPLER · SamplerCustomAdvanced (12 Schritte)")
    g.connect(noise, 0, samp, "noise")
    g.connect(guider, 0, samp, "guider")
    g.connect(ksel, 0, samp, "sampler")
    g.connect(sched, 0, samp, "sigmas")
    g.connect(latent, 0, samp, "latent_image")

    dec = _add_proto(g, _official_node(t, 14), "DECODE · VAEDecode")
    g.connect(samp, 0, dec, "samples")
    g.connect(vae, 0, dec, "vae")

    save = _pixaroma_save(g, "4 · SPEICHERN · PNG + Workflow", "Ideogram_4_6/T2I_%counter%")
    g.connect(dec, 0, save, "images")

    g.note(
        f"START HIER · Ideogram 4.6 Dev · Text → Bild · {RELEASE}",
        "# Ideogram 4.6 Dev (INT8 ConvRot · Text → Bild)\n\n"
        "- **SCHALTER · MAGIC PROMPT:** `True` erweitert kurze Ideen über die offizielle Magic-Prompt-LoRA auf Qwen3-VL 8B; "
        "`False` sendet deinen Text / dein JSON exakt wortwörtlich.\n"
        "- **Auflösung:** `ResolutionSelector` steuert Latent, Scheduler und Magic Prompt synchron (2 MP Standard, bis 4 MP knackscharfe Schrift).\n"
        "- **Profil:** 12 Schritte, `euler`, `Ideogram4Scheduler (mu=1.25, sigma=2.25, alpha=0.25)`.\n"
        "- **Lizenz:** Ideogram 4.6 Dev Non-Commercial License.",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["ideogram46", "ideogram46_shared", "flux2_vae_shared"]))
    return _finish(g, "ideogram46_t2i", devices=("gpu:0", "gpu:1", "gpu:0"))


# ---------------------------------------------------------------------------------------------------------------------
# 4b. Ideogram 4.6 Dev INT8 — Image Edit (+ Multi-Ref + Snapback Switch)
# ---------------------------------------------------------------------------------------------------------------------
def build_ideogram46_edit(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    t = "image_ideogram_4_6_image_edit.json"

    unet = _add_proto(g, _official_node(t, 1), "IDEOGRAM 4.6 DEV · INT8 ConvRot", [M_IDEO46_UNET, "default"])
    clip = _add_proto(g, _official_node(t, 2), "TEXTENCODER · Qwen3-VL 8B INT8 (ideogram4)", [M_QWEN3VL_8B, "ideogram4", "default"])
    vae = _add_proto(g, _official_node(t, 3), "VAE · FLUX.2 VAE", [M_FLUX2_VAE])
    lora = _add_proto(g, _official_node(t, 4), "MAGIC-PROMPT LoRA · strength_model=0 / strength_clip=1", [M_IDEO46_LORA, 0.0, 1.0])
    g.connect(unet, 0, lora, "model")
    g.connect(clip, 0, lora, "clip")

    img1 = _pixaroma_load(g, "1 · HAUPTBILD LADEN (wird bearbeitet)", "example.png")
    img2 = _pixaroma_load(g, "OPTIONAL · REFERENZBILD 2 · AUS · Strg+M schaltet ein", "example.png", mode=2)
    prompt = g.prompt(
        "2 · EDIT-ANWEISUNG (z. B. Hintergrund, Kleidung, Licht oder Text ändern)",
        "Change the background scene to a warm sunlit bookstore with wooden shelves, adjust the ambient lighting naturally while keeping the subject identical.",
    )
    sw_magic = _bool_switch(
        g,
        "SCHALTER 1 · MAGIC PROMPT · True = Qwen3-VL schreibt präzise Edit-Spezifikation | False = Prompt direkt",
        True,
    )
    sw_snapback = _bool_switch(
        g,
        "SCHALTER 2 · SNAPBACK · True = Unveränderte Originalpixel zurückkopieren (kein Multi-Turn-Drift) | False = Roh-Decode",
        True,
    )

    resize1 = _add_proto(g, _official_node(t, 56), "RASTER · 32-px-Vielfaches (Lanczos)")
    g.connect(img1, 0, resize1, "input")
    gsize = _add_proto(g, _official_node(t, 60), "GRÖSSE · Zielbreite & -höhe")
    g.connect(resize1, 0, gsize, "image")

    magic = _add_proto(g, _official_node(t, 7), "MAGIC PROMPT · Edit-Instruktion (sieht Referenzbilder)")
    g.connect(lora, 1, magic, "clip")
    g.connect(prompt, 0, magic, "prompt")
    g.connect(gsize, 0, magic, "width")
    g.connect(gsize, 1, magic, "height")
    g.connect(img1, 0, magic, "images.image1")
    g.connect(img2, 0, magic, "images.image2")

    sw_prompt = _switch_node(g, "WEICHE · Prompt (Direkt vs. Magic Prompt)", "STRING", default=True)
    g.connect(sw_magic, 0, sw_prompt, "switch")
    g.connect(prompt, 0, sw_prompt, "on_false")
    g.connect(magic, 0, sw_prompt, "on_true")

    prev = g.add("PreviewAny", "KONTROLLE · Aktive Edit-Spezifikation")
    g.connect(sw_prompt, 0, prev, "source")

    enc = _add_proto(g, _official_node(t, 9), "ENCODE · CLIPTextEncode (Basis-CLIP)")
    g.connect(clip, 0, enc, "clip")
    g.connect(sw_prompt, 0, enc, "text")

    ref_lat = _add_proto(g, _official_node(t, 59), "REFERENZ-LATENT · ReferenceMultiLatent (keep resolution)")
    g.connect(enc, 0, ref_lat, "positive")
    g.connect(vae, 0, ref_lat, "vae")
    g.connect(resize1, 0, ref_lat, "images.image0")
    g.connect(img2, 0, ref_lat, "images.image1")

    sched = _add_proto(g, _official_node(t, 15), "SCHEDULER · Ideogram 4.6 (12 Schritte)")
    g.connect(gsize, 0, sched, "width")
    g.connect(gsize, 1, sched, "height")

    ksel = _add_proto(g, _official_node(t, 10), "SAMPLER-TYP · Euler")
    noise = _add_proto(g, _official_node(t, 11), "3 · SEED · RandomNoise", [42, "fixed"])
    guider = _add_proto(g, _official_node(t, 12), "GUIDER · BasicGuider")
    g.connect(unet, 0, guider, "model")
    g.connect(ref_lat, 0, guider, "conditioning")

    samp = _add_proto(g, _official_node(t, 13), "SAMPLER · SamplerCustomAdvanced (12 Schritte)")
    g.connect(noise, 0, samp, "noise")
    g.connect(guider, 0, samp, "guider")
    g.connect(ksel, 0, samp, "sampler")
    g.connect(sched, 0, samp, "sigmas")
    g.connect(ref_lat, 2, samp, "latent_image")

    dec = _add_proto(g, _official_node(t, 14), "DECODE · VAEDecode")
    g.connect(samp, 0, dec, "samples")
    g.connect(vae, 0, dec, "vae")

    snap = _add_proto(g, _official_node(t, 61), "SNAPBACK · Originalpixel in unveränderten Bereichen erhalten")
    g.connect(dec, 0, snap, "image")
    g.connect(img1, 0, snap, "reference")

    sw_out = _switch_node(g, "WEICHE · Ausgabe (Roh-Decode vs. Snapback)", "IMAGE", default=True)
    g.connect(sw_snapback, 0, sw_out, "switch")
    g.connect(dec, 0, sw_out, "on_false")
    g.connect(snap, 0, sw_out, "on_true")

    _pixaroma_compare(g, "KONTROLLE · Vorher vs. Nachher", (resize1, 0), (sw_out, 0))
    save = _pixaroma_save(g, "4 · SPEICHERN · Bearbeitetes PNG + Workflow", "Ideogram_4_6/Edit_%counter%")
    g.connect(sw_out, 0, save, "images")

    g.note(
        f"START HIER · Ideogram 4.6 Dev · Bildbearbeitung + Snapback · {RELEASE}",
        "# Ideogram 4.6 Dev (INT8 ConvRot · Bildbearbeitung)\n\n"
        "- **SCHALTER 1 · MAGIC PROMPT:** `True` analysiert dein Bild + Edit-Wunsch über Qwen3-VL 8B und erstellt den strukturierten Edit-Plan.\n"
        "- **SCHALTER 2 · SNAPBACK:** `True` kopiert unveränderte Pixel direkt vom Quellbild zurück — verhindert Qualitätsverlust bei mehreren Edit-Runden.\n"
        "- **Multi-Referenz:** Für ein zweites Referenzbild (z. B. Kleidungsstück/Objekt aus Bild 2) den stummgeschalteten Loader "
        "`OPTIONAL · REFERENZBILD 2` markieren und mit **Strg+M** einschalten.",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["ideogram46", "ideogram46_shared", "flux2_vae_shared"]))
    return _finish(g, "ideogram46_edit", devices=("gpu:0", "gpu:1", "gpu:0"))


# ---------------------------------------------------------------------------------------------------------------------
# 5. Ming Image 0.2 Design (T2I + RGBA Kombi, Image Edit, Design-Layer incl. Rigging & BBox)
# ---------------------------------------------------------------------------------------------------------------------
def _ming02_models(g: Graph, layer: bool) -> tuple[dict, dict, dict]:
    unet = g.add(
        "DaWVUReadOnlyUNETLoader",
        "MING IMAGE 0.2 DESIGN-LAYER · INT8 ConvRot · RAM-schonend"
        if layer else "MING IMAGE 0.2 DESIGN · INT8 ConvRot · RAM-schonend",
        unet_name=M_MING02_LAYER_UNET if layer else M_MING02_UNET,
    )
    shift = g.add("ModelSamplingAuraFlow", "SHIFT 3.86 · offizieller Zeitplan (mu 1,35 ab 1024 px)", shift=3.86)
    g.connect(unet, 0, shift, "model")
    clip = g.add(
        "DaWVUReadOnlyCLIPLoader",
        "TEXTENCODER · Ming 0.2 Ling-mini-2.0 Layer · INT8"
        if layer else "TEXTENCODER · Ming 0.2 Ling-mini-2.0 · INT8",
        clip_name=M_MING02_LAYER_CLIP if layer else M_MING02_CLIP,
        type="qwen_image",
        device="default",
    )
    vae = g.add("VAELoader", "VAE · Ming Image · RGBA", vae_name=M_MING_VAE)
    return shift, clip, vae


def build_ming02_t2i(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    model, clip, vae = _ming02_models(g, layer=False)
    text = g.prompt(
        "1 · PROMPT · Design, UI, Poster oder Sticker (Texte in Anführungszeichen)",
        'Poster für ein Sommerfest am See: großer Titel "SEEFEST 2026", darunter "Samstag, 18. Juli · ab 16 Uhr", '
        "Live-Musik, Food-Trucks, Sonnenuntergang über dem Wasser, moderne flache Vektor-Illustration.",
    )
    res = _pixaroma_resolution(g, "2 · FORMAT · 1024² schnell / 2048² Poster · 32-px-Raster", 1024)
    sw_rgba = _bool_switch(
        g,
        "SCHALTER · TRANSPARENZ · False = Volles RGB-Design (Poster/UI) | True = Transparenter RGBA-Freisteller (BiRefNet-v2-Fallback)",
        False,
    )

    w_design = g.add(
        "DaWMingPromptWriter",
        "PROMPT-WRITER (RGB) · Qwen3.8 27B Design-JSON (lazy)",
        task="design", enhance=True, layers=4, seed=0, max_tokens=4096,
    )
    g.connect(text, 0, w_design, "text")
    g.connect(res, 0, w_design, "width")
    g.connect(res, 1, w_design, "height")

    w_alpha = g.add(
        "DaWMingPromptWriter",
        "PROMPT-WRITER (RGBA) · Qwen3.8 27B + Transparenz-Präfix (lazy)",
        task="transparent", enhance=True, layers=4, seed=0, max_tokens=4096,
    )
    g.connect(text, 0, w_alpha, "text")
    g.connect(res, 0, w_alpha, "width")
    g.connect(res, 1, w_alpha, "height")

    sw_prompt = _switch_node(g, "WEICHE · Prompt (RGB vs. RGBA)", "STRING", default=False)
    g.connect(sw_rgba, 0, sw_prompt, "switch")
    g.connect(w_design, 0, sw_prompt, "on_false")
    g.connect(w_alpha, 0, sw_prompt, "on_true")

    show = g.add("PreviewAny", "KONTROLLE · Finaler Prompt an Ming 0.2")
    g.connect(sw_prompt, 0, show, "source")

    enc = g.add("CLIPTextEncode", "MING 0.2 · Prompt kodieren")
    g.connect(clip, 0, enc, "clip")
    g.connect(sw_prompt, 0, enc, "text")

    empty = g.add("EmptyLatentImage", "LEERES LATENT · Ausgabeformat", width=1024, height=1024, batch_size=1)
    g.connect(res, 0, empty, "width")
    g.connect(res, 1, empty, "height")

    neg = g.add("ConditioningZeroOut", "NEGATIV · genullt (CFG 1)")
    g.connect(enc, 0, neg, "conditioning")

    samp = g.add("KSampler", "SAMPLER · 12 Schritte / CFG 1 / Euler / Simple",
                 seed=0, steps=12, cfg=1.0, sampler_name="euler", scheduler="simple", denoise=1.0)
    g.connect(model, 0, samp, "model")
    g.connect(enc, 0, samp, "positive")
    g.connect(neg, 0, samp, "negative")
    g.connect(empty, 0, samp, "latent_image")

    dec = g.add("VAEDecode", "DECODE · Ming-VAE (RGBA)")
    g.connect(samp, 0, dec, "samples")
    g.connect(vae, 0, dec, "vae")

    rgb_only = g.add("SplitImageWithAlpha", "RGB · Alpha im Design-Modus verwerfen")
    g.connect(dec, 0, rgb_only, "image")

    # Transparent branch (lazy BiRefNet v2 fallback if Ming returns opaque pixels)
    bg_model = g.add("LoadBackgroundRemovalModel", "FALLBACK-FREISTELLER · BiRefNet v2 (nur bei Bedarf)", bg_removal_name=M_BIREFNET_V2)
    mask = g.add("RemoveBackground", "FALLBACK-MASKE · BiRefNet v2", resolution=1024)
    g.connect(bg_model, 0, mask, "bg_removal_model")
    g.connect(rgb_only, 0, mask, "image")
    alpha = g.add("DaWMingAlphaFallback", "ALPHA · Mings eigenes Alpha, sonst BiRefNet v2", min_share=0.02)
    g.connect(dec, 0, alpha, "images")
    g.connect(mask, 0, alpha, "mask")

    sw_img = _switch_node(g, "WEICHE · Ausgabe (RGB-Design vs. RGBA-Freisteller)", "IMAGE", default=False)
    g.connect(sw_rgba, 0, sw_img, "switch")
    g.connect(rgb_only, 0, sw_img, "on_false")
    g.connect(alpha, 0, sw_img, "on_true")

    board = g.add("DaWMingCheckerboard", "KONTROLLE · Vorschau (Schachbrett bei RGBA)")
    g.connect(sw_img, 0, board, "images")
    prev_img = g.add("PreviewImage", "KONTROLLE · Ergebnisvorschau")
    g.connect(board, 0, prev_img, "images")
    save = _pixaroma_save(g, "3 · SPEICHERN · PNG (RGB oder RGBA + Workflow)", "Ming_Image_0_2/Design_%counter%")
    g.connect(sw_img, 0, save, "images")

    g.note(
        f"START HIER · Ming Image 0.2 Design · Text → Bild & RGBA · {RELEASE}",
        "# Ming Image 0.2 Design (INT8 ConvRot · Kombiworkflow)\n\n"
        "Nachfolger von Ming 0.1 mit verbesserter Komposition, Beleuchtung, UI-/E-Commerce-Layouts und Schriftqualität.\n\n"
        "- **SCHALTER · TRANSPARENZ:** `False` = volles RGB-Design/Poster/UI; `True` = transparenter RGBA-Freisteller "
        "(nutzt Mings natives Alpha und fällt bei undurchsichtigen Ausgaben automatisch lazy auf **BiRefNet v2** zurück).\n"
        "- **Prompt-Writer:** Qwen3.8 27B GGUF auf der RX 9070 XT wandelt kurze Ideen ins offizielle Ming-JSON um (`enhance = False` sendet deinen Text direkt).",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["ming02", "ming02_shared", "bg_removal"]))
    return _finish(g, "ming02_t2i", devices=("gpu:0", "gpu:0", "gpu:0"))


def build_ming02_edit(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    model, clip, vae = _ming02_models(g, layer=False)
    ref1 = _pixaroma_load(g, "1 · BILD LADEN (Vorlage)", "example.png")
    ref2 = _pixaroma_load(g, "OPTIONAL · BILD 2 · AUS · Strg+M schaltet ein", "example.png", mode=2)
    prompt = g.prompt(
        "2 · ÄNDERUNG (z. B. Text, Farben, Layout oder Elemente anpassen)",
        'Change the headline text to "SUMMER 2026" in clean white sans-serif typography and keep the rest of the layout unchanged.',
    )
    sized1 = g.add("DaWMingReferenceSize", "ARBEITSGRÖSSE · Ming-Bucket (1024)", bucket="1024")
    g.connect(ref1, 0, sized1, "image")

    enc = g.add("TextEncodeMingImageEdit", "MING 0.2 EDIT · Text + Referenzbild(er) kodieren")
    enc["inputs"] = [s for s in enc["inputs"] if s["name"] != "images"]
    enc["inputs"] += [
        {"name": "images.image_1", "type": "IMAGE", "link": None},
        {"name": "images.image_2", "type": "IMAGE", "shape": 7, "link": None},
    ]
    g.connect(clip, 0, enc, "clip")
    g.connect(vae, 0, enc, "vae")
    g.connect(prompt, 0, enc, "prompt")
    g.connect(sized1, 0, enc, "images.image_1")
    g.connect(ref2, 0, enc, "images.image_2")

    empty = g.add("EmptyLatentImage", "LEERES LATENT · wie Vorlage", width=1024, height=1024, batch_size=1)
    g.connect(sized1, 1, empty, "width")
    g.connect(sized1, 2, empty, "height")

    neg = g.add("ConditioningZeroOut", "NEGATIV · genullt (CFG 1)")
    g.connect(enc, 0, neg, "conditioning")
    samp = g.add("KSampler", "SAMPLER · 12 Schritte / CFG 1 / Euler / Simple",
                 seed=0, steps=12, cfg=1.0, sampler_name="euler", scheduler="simple", denoise=1.0)
    g.connect(model, 0, samp, "model")
    g.connect(enc, 0, samp, "positive")
    g.connect(neg, 0, samp, "negative")
    g.connect(empty, 0, samp, "latent_image")

    dec = g.add("VAEDecode", "DECODE · Ming-VAE")
    g.connect(samp, 0, dec, "samples")
    g.connect(vae, 0, dec, "vae")
    rgb = g.add("SplitImageWithAlpha", "RGB · Ausgabe")
    g.connect(dec, 0, rgb, "image")

    _pixaroma_compare(g, "KONTROLLE · Vorher vs. Nachher", (sized1, 0), (rgb, 0))
    save = _pixaroma_save(g, "3 · SPEICHERN · Bearbeitetes PNG + Workflow", "Ming_Image_0_2/Edit_%counter%")
    g.connect(rgb, 0, save, "images")

    g.note(
        f"START HIER · Ming Image 0.2 Design · Bildbearbeitung · {RELEASE}",
        "# Ming Image 0.2 Design · Bild- & Text-Bearbeitung\n\n"
        "- Lädt ein Design/Poster/UI-Bild im offiziellen 1024-Bucket (ohne Beschnitt).\n"
        "- Für ein zweites Referenzbild den Node `OPTIONAL · BILD 2` markieren und mit **Strg+M** aktivieren.",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["ming02", "ming02_shared"]))
    return _finish(g, "ming02_edit", devices=("gpu:0", "gpu:0", "gpu:0"))


def build_ming02_layers(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    model, clip, vae = _ming02_models(g, layer=True)
    ref = _pixaroma_load(g, "1 · BILD LADEN (Design, Poster oder 2D-Charakter)", "example.png")
    plan = g.prompt(
        "2 · EBENENPLAN, CHARACTER-RIGGING ODER XYXY-BOUNDING-BOXEN (leer = automatische Aufteilung)",
        "Layer 1: main title text\nLayer 2: foreground character or object\nLayer 3: secondary graphic accents\nLayer 4: background",
    )
    sized = g.add("DaWMingReferenceSize", "ARBEITSGRÖSSE · Ming-Bucket (1024 Qualität / 512 schnell)", bucket="1024")
    g.connect(ref, 0, sized, "image")

    writer = g.add(
        "DaWMingPromptWriter",
        "PROMPT-WRITER · task='layers' (Design) | 'rigging' (2D-Charakterteile) | xyxy-Boxen direkt",
        task="layers", enhance=True, layers=4, seed=0, max_tokens=4096,
    )
    g.connect(plan, 0, writer, "text")
    g.connect(sized, 0, writer, "image")
    show = g.add("PreviewAny", "KONTROLLE · Ebenen-Spezifikation an Ming 0.2")
    g.connect(writer, 0, show, "source")

    enc = g.add("TextEncodeMingImageEdit", "MING 0.2 LAYER · Bild + Ebenenplan kodieren")
    enc["inputs"] = [s for s in enc["inputs"] if s["name"] != "images"]
    enc["inputs"] += [{"name": "images.image_1", "type": "IMAGE", "link": None}]
    g.connect(clip, 0, enc, "clip")
    g.connect(vae, 0, enc, "vae")
    g.connect(writer, 0, enc, "prompt")
    g.connect(sized, 0, enc, "images.image_1")

    empty = g.add("EmptyQwenImageLayeredLatentImage", "EBENEN-LATENT · Komposit + N Ebenen", width=1024, height=1024, layers=4, batch_size=1)
    g.connect(sized, 1, empty, "width")
    g.connect(sized, 2, empty, "height")
    g.connect(writer, 1, empty, "layers")

    neg = g.add("ConditioningZeroOut", "NEGATIV · genullt (CFG 2)")
    g.connect(enc, 0, neg, "conditioning")
    samp = g.add("KSampler", "SAMPLER · 12 Schritte / CFG 2 / Euler / Simple",
                 seed=0, steps=12, cfg=2.0, sampler_name="euler", scheduler="simple", denoise=1.0)
    g.connect(model, 0, samp, "model")
    g.connect(enc, 0, samp, "positive")
    g.connect(neg, 0, samp, "negative")
    g.connect(empty, 0, samp, "latent_image")

    cut = g.add("LatentCutToBatch", "FRAMES TRENNEN · je 1 Frame pro Ebene", dim="t", slice_size=1)
    g.connect(samp, 0, cut, "samples")
    dec = g.add("VAEDecode", "DECODE · Ming-VAE (RGBA je Ebene)")
    g.connect(cut, 0, dec, "samples")
    g.connect(vae, 0, dec, "vae")

    split = g.add("DaWMingLayerSplit", "EBENEN TEILEN · RGBA-Ebenen + Vorschau-Bogen + Re-Komposit")
    g.connect(dec, 0, split, "frames")

    save = _pixaroma_save(g, "3 · SPEICHERN · Alle transparenten RGBA-Ebenen (PNG)", "Ming_Image_0_2/Layer_%counter%")
    g.connect(split, 0, save, "images")
    prev_sheet = g.add("PreviewImage", "KONTROLLE · Übersicht aller Ebenen auf Schachbrett")
    g.connect(split, 3, prev_sheet, "images")
    _pixaroma_compare(g, "KONTROLLE · Original vs. wieder zusammengesetzte Ebenen", (sized, 0), (split, 2))

    g.note(
        f"START HIER · Ming Image 0.2 Design-Layer · Ebenen, Rigging & BBox · {RELEASE}",
        "# Ming Image 0.2 Design-Layer (INT8 ConvRot)\n\n"
        "Zerlegt fertige Grafiken, Poster oder 2D-Charaktere in einzelne transparente RGBA-Ebenen (von vorne nach hinten).\n\n"
        "- **Standard-Ebenen (`task = layers`):** Grober Plan oder leer lassen → Qwen3.8 erstellt den Ebenenplan.\n"
        "- **NEU in 0.2 · 2D-Character-Rigging (`task = rigging`):** Zerlegt 2D-Charakter-Illustrationen in semantische, "
        "okklusionsgeordnete Körper- und Kleidungsteile für Animation/Rigging.\n"
        "- **NEU in 0.2 · Bounding-Box-Extraktion:** Normierte `[x1, y1, x2, y2]`-Boxen (z. B. `Layer 1: [0.10, 0.15, 0.45, 0.50]`) "
        "werden ohne LLM-Umschreiben direkt an Ming 0.2 weitergegeben.",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["ming02", "ming02_shared"]))
    return _finish(g, "ming02_layers", devices=("gpu:0", "gpu:0", "gpu:0"))


# ---------------------------------------------------------------------------------------------------------------------
# 6. Comfy Tatami PBR Material Kombiworkflow (Image OR Text -> 5 Seamless PBR Maps)
# ---------------------------------------------------------------------------------------------------------------------
def build_comfy_tatami(schemas: dict) -> dict[str, Any]:
    g = Graph(schemas)
    tt = "image_tatami_t2mat.json"

    sw_src = _bool_switch(
        g,
        "SCHALTER · QUELLE · False = Eigenes Texturbild → 5 PBR-Maps | True = Text-Prompt → MiniMax H3 Image 2K nahtlose Textur → 5 PBR-Maps",
        False,
    )
    tex_in = _pixaroma_load(g, "1A · TEXTURBILD LADEN (aktiv wenn SCHALTER = False)", "example.png")
    tex_prompt = g.prompt(
        "1B · TEXTUR-PROMPT (aktiv wenn SCHALTER = True — MiniMax H3 Image erzeugt 2048² nahtlose Textur)",
        "Seamless tileable texture, flat top-down orthographic view of weathered sandstone pavers with fine moss in the crevices, "
        "even diffuse lighting, no perspective, no vignette, photorealistic surface detail.",
    )

    # True branch: MiniMax H3 Image seamless texture generator (lazy!)
    h3_unet = g.add("DaWVUReadOnlyUNETLoader", "MINIMAX H3 IMAGE · INT8 ConvRot (lädt nur bei SCHALTER = True)", unet_name=M_H3_IMG_UNET)
    h3_tile = _add_proto(g, _official_node(tt, 116), "SEAMLESS TILING · MiniMax H3 Modell", [True, True])
    g.connect(h3_unet, 0, h3_tile, "model")

    h3_clip = g.add("DaWVUReadOnlyCLIPLoader", "TEXTENCODER · MiniMax H3 Qwen3-VL 32B INT8 (lazy)", clip_name=M_H3_CLIP, type="minimax", device="default")
    h3_vae = _add_proto(g, _official_node(tt, 118), "VAE · MiniMax H3 Image FP16 (lazy)", [M_H3_IMG_VAE])
    h3_vae_tile = _add_proto(g, _official_node(tt, 123), "SEAMLESS TILING · MiniMax H3 VAE", [True, True])
    g.connect(h3_vae, 0, h3_vae_tile, "vae")

    h3_cond = _add_proto(g, _official_node(tt, 115), "CONDITIONING · MiniMax H3 Image (2048 × 2048)")
    # Wire prompt into widget input slot cleanly
    if not any(i["name"] == "prompt" for i in h3_cond["inputs"]):
        h3_cond["inputs"].append({"name": "prompt", "type": "STRING", "widget": {"name": "prompt"}, "link": None})
    h3_cond["widgets_values"] = ["", 2048, 2048]
    g.connect(h3_clip, 0, h3_cond, "clip")
    g.connect(tex_prompt, 0, h3_cond, "prompt")

    h3_neg = _add_proto(g, _official_node(tt, 119), "NEGATIV · genullt (CFG 1)")
    g.connect(h3_cond, 0, h3_neg, "conditioning")
    h3_samp = _add_proto(g, _official_node(tt, 117), "SAMPLER · MiniMax H3 Image (6 Schritte / CFG 1)", [42, "fixed", 6, 1.0, "euler", "simple", 1.0])
    g.connect(h3_tile, 0, h3_samp, "model")
    g.connect(h3_cond, 0, h3_samp, "positive")
    g.connect(h3_neg, 0, h3_samp, "negative")
    g.connect(h3_cond, 1, h3_samp, "latent_image")

    h3_dec = _add_proto(g, _official_node(tt, 124), "DECODE · Nahtlose 2K Textur")
    g.connect(h3_samp, 0, h3_dec, "samples")
    g.connect(h3_vae_tile, 0, h3_dec, "vae")
    h3_off = _add_proto(g, _official_node(tt, 120), "NAHT-TEST · 50%/50% Offset-Wrap", ["percent", 50, 50, 1, 1])
    g.connect(h3_dec, 0, h3_off, "image")

    # Lazy texture source switch -> shared Tatami PBR estimation!
    sw_tex = _switch_node(g, "WEICHE · Ausgangstextur (Eigenes Bild vs. H3 Text-zu-Textur)", "IMAGE", default=False)
    g.connect(sw_src, 0, sw_tex, "switch")
    g.connect(tex_in, 0, sw_tex, "on_false")
    g.connect(h3_off, 0, sw_tex, "on_true")

    save_tex = _add_proto(g, _official_node(tt, 121), "2 · SPEICHERN · Eingangs-/Basistextur", ["tatami/base_texture"])
    g.connect(sw_tex, 0, save_tex, "images")

    # Shared Comfy Tatami backbone (Qwen-Image-Edit-2509 INT8 + SeamlessTiling + AuraFlow img_to_img_velocity)
    t_unet = g.add("DaWVUReadOnlyUNETLoader", "COMFY TATAMI BACKBONE · Qwen-Image-Edit-2509 INT8", unet_name=M_TATAMI_UNET)
    t_tile = _add_proto(g, _official_node(tt, 54), "SEAMLESS TILING · Tatami Modell", [True, True])
    g.connect(t_unet, 0, t_tile, "model")
    t_shift = _add_proto(g, _official_node(tt, 53), "AURAFLOW · shift 1.73 / img_to_img_velocity", [1.73, "img_to_img_velocity"])
    g.connect(t_tile, 0, t_shift, "model")

    t_noise = _add_proto(g, _official_node(tt, 57), "NOISE · DisableNoise (deterministisch)")
    t_ksel = _add_proto(g, _official_node(tt, 58), "SAMPLER-TYP · Euler")
    t_sig = _add_proto(g, _official_node(tt, 60), "SIGMAS · 1 Schritt (0.5, 0)", ["0.5, 0"])

    # Shared Marigold V2 Conditionings + Seamless VAEs + Encodes
    c_alb = _add_proto(g, _official_node(tt, 50), "COND · Marigold V2 Albedo", [M_TATAMI_CONDS["albedo"]])
    v_alb = _add_proto(g, _official_node(tt, 51), "VAE · Marigold V2 Albedo", [M_TATAMI_VAES["albedo"]])
    vt_alb = _add_proto(g, _official_node(tt, 100), "SEAMLESS VAE · Albedo", [True, True])
    g.connect(v_alb, 0, vt_alb, "vae")
    enc_alb = _add_proto(g, _official_node(tt, 101), "ENCODE · Albedo-Latent (Basecolor & Roughness)")
    g.connect(save_tex, 0, enc_alb, "pixels")
    g.connect(vt_alb, 0, enc_alb, "vae")

    c_dep = _add_proto(g, _official_node(tt, 71), "COND · Marigold V2 Depth", [M_TATAMI_CONDS["depth"]])
    v_dep = _add_proto(g, _official_node(tt, 72), "VAE · Marigold V2 Depth Stage 2", [M_TATAMI_VAES["depth"]])
    vt_dep = _add_proto(g, _official_node(tt, 104), "SEAMLESS VAE · Depth", [True, True])
    g.connect(v_dep, 0, vt_dep, "vae")
    enc_dep = _add_proto(g, _official_node(tt, 105), "ENCODE · Depth-Latent (Height & AO)")
    g.connect(save_tex, 0, enc_dep, "pixels")
    g.connect(vt_dep, 0, enc_dep, "vae")

    c_nrm = _add_proto(g, _official_node(tt, 84), "COND · Marigold V2 Normals", [M_TATAMI_CONDS["normals"]])
    v_nrm = _add_proto(g, _official_node(tt, 85), "VAE · Marigold V2 Normals", [M_TATAMI_VAES["normals"]])
    vt_nrm = _add_proto(g, _official_node(tt, 108), "SEAMLESS VAE · Normals", [True, True])
    g.connect(v_nrm, 0, vt_nrm, "vae")
    enc_nrm = _add_proto(g, _official_node(tt, 109), "ENCODE · Normals-Latent")
    g.connect(save_tex, 0, enc_nrm, "pixels")
    g.connect(vt_nrm, 0, enc_nrm, "vae")

    def add_pbr_map(label: str, lora_key: str, cond_node: dict, enc_node: dict, vae_node: dict,
                    post_mode: str | None, save_proto_id: int, save_prefix: str):
        lora = _add_proto(g, _official_node(tt, 49), f"TATAMI LoRA · {label}", [M_TATAMI_LORAS[lora_key], 1.0])
        g.connect(t_shift, 0, lora, "model")
        guider = _add_proto(g, _official_node(tt, 59), f"GUIDER · {label}")
        g.connect(lora, 0, guider, "model")
        g.connect(cond_node, 0, guider, "conditioning")
        samp = _add_proto(g, _official_node(tt, 63), f"SAMPLER · {label}")
        g.connect(t_noise, 0, samp, "noise")
        g.connect(guider, 0, samp, "guider")
        g.connect(t_ksel, 0, samp, "sampler")
        g.connect(t_sig, 0, samp, "sigmas")
        g.connect(enc_node, 0, samp, "latent_image")
        dec = _add_proto(g, _official_node(tt, 102), f"DECODE · {label}")
        g.connect(samp, 0, dec, "samples")
        g.connect(vae_node, 0, dec, "vae")
        out_img = dec
        if post_mode:
            post = _add_proto(g, _official_node(tt, 67), f"POSTPROCESS · Marigold V2 ({post_mode})", [post_mode])
            g.connect(dec, 0, post, "image")
            out_img = post
        save_proto = _official_node(tt, save_proto_id)
        save_proto["widgets_values"][0] = save_prefix
        save = _add_proto(g, save_proto, f"PBR-MAP SPEICHERN · {label}")
        g.connect(out_img, 0, save, "images")

    add_pbr_map("Base Color (Albedo)", "basecolor", c_alb, enc_alb, vt_alb, "albedo", 69, "tatami/basecolor")
    add_pbr_map("Roughness (8-bit Gray)", "roughness", c_alb, enc_alb, vt_alb, None, 66, "tatami/roughness")
    add_pbr_map("Ambient Occlusion (8-bit Gray)", "ao", c_dep, enc_dep, vt_dep, None, 79, "tatami/ao")
    add_pbr_map("Height / Displacement (16-bit Gray)", "height", c_dep, enc_dep, vt_dep, "depth", 82, "tatami/height")
    add_pbr_map("Normal Map (DirectX)", "normal", c_nrm, enc_nrm, vt_nrm, "normals", 91, "tatami/normal")

    g.note(
        f"START HIER · Comfy Tatami · Nahtlose PBR-Materialien · {RELEASE}",
        "# Comfy Tatami (Apache-2.0 · Text oder Bild → 5 nahtlose PBR-Maps)\n\n"
        "Erzeugt alle 5 Standard-PBR-Maps für Blender, Godot, Unreal Engine und Unity:\n"
        "1. **Base Color** (8-bit PNG, ohne Schatten/Licht)\n"
        "2. **Normal Map** (DirectX, 8-bit PNG)\n"
        "3. **Height / Displacement** (16-bit Graustufen-PNG)\n"
        "4. **Roughness** (8-bit Graustufen-PNG)\n"
        "5. **Ambient Occlusion** (8-bit Graustufen-PNG)\n\n"
        "- **SCHALTER · QUELLE:** `False` nutzt dein eigenes Texturbild (MiniMax H3 Image wird dank lazy Switch nicht geladen). "
        "`True` generiert zuerst per **MiniMax H3 Image (INT8)** eine 2048² nahtlos kachelbare Textur aus dem Prompt und schätzt daraus alle 5 PBR-Maps.",
    )
    g.note("DOWNLOADS · Modelle / Zielordner", _model_notes(["tatami", "tatami_shared"]))
    return _finish(g, "tatami", devices=("gpu:0", "gpu:0", "gpu:0"))


def build_new_workflows(schemas: dict | None = None) -> dict[str, dict[str, Any]]:
    sc = schemas if schemas is not None else json.loads(SCHEMAS_PATH.read_text(encoding="utf-8"))
    return {
        NEW_PATHS["ace_flash"]: build_ace_music_flash(sc),
        NEW_PATHS["relayvsr"]: build_relayvsr(sc),
        NEW_PATHS["bg_remover"]: build_bg_remover(sc),
        NEW_PATHS["ideogram46_t2i"]: build_ideogram46_t2i(sc),
        NEW_PATHS["ideogram46_edit"]: build_ideogram46_edit(sc),
        NEW_PATHS["ming02_t2i"]: build_ming02_t2i(sc),
        NEW_PATHS["ming02_edit"]: build_ming02_edit(sc),
        NEW_PATHS["ming02_layers"]: build_ming02_layers(sc),
        NEW_PATHS["tatami"]: build_comfy_tatami(sc),
    }


if __name__ == "__main__":
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools.validate_workflows import validate_graph, graph_locator, BLACKLIST
    built = build_new_workflows()
    errs = []
    for rel, wf in built.items():
        raw_low = json.dumps(wf, ensure_ascii=False).lower()
        for tok in BLACKLIST:
            if tok in raw_low:
                errs.append(f"{rel}: blacklist token {tok}")
        for loc, g in graph_locator(wf):
            validate_graph(Path(rel), loc, g, errs)
        print(f"OK {rel:74s} | nodes={len(wf['nodes']):3d} links={len(wf['links']):3d}")
    if errs:
        print("ERRORS:", "\n".join(errs))
        raise SystemExit(1)
    print(f"All {len(built)} new v1.4.0 workflows passed structural & RODENT validation with 0 errors!")
