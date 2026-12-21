#!/usr/bin/env python3
"""Update examples/ gallery in place for v1.4.0 (269 -> 114 workflows across 28 categories).

Preserves existing example media for untouched workflows, migrates primary example folders
into renamed consolidated Kombiworkflow targets, generates clean metadata & README.md files
for the 9 new v1.4.0 model workflows, prunes retired/merged-away folders and stale family
comparisons, updates version/system metadata, and rewrites examples/assets/gallery-data.js
and examples/README.md.
"""
from __future__ import annotations

import copy
import json
import re
import shutil
from pathlib import Path
from typing import Any
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / "workflows"
EXAMPLES = ROOT / "examples"
GALLERY_JS = EXAMPLES / "assets" / "gallery-data.js"
MIGRATION_PATH = ROOT / "tools" / "workflow_migration_v140.json"
MODELS_V140_PATH = ROOT / "tools" / "workflow_templates" / "v140" / "models.json"

FORBIDDEN_TOKENS = ("Nutzi", "Basti_Ref_Audio", "TaylorSwift_Ref_Audio", "I Knew You Were Trouble", "Opalite")


def slugify(stem: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")


# Rich curated metadata for the 9 brand-new / new-generation v1.4.0 workflows
NEW_WORKFLOW_META: dict[str, dict[str, Any]] = {
    "Music Generation/ACE_Music_V1_Flash_INT8-Tags+Lyrics-to-Song.json": {
        "title": "ACE Music V1 Flash (INT8) · Tags + Lyrics → Song (Kombi)",
        "summary": "Neues ACE-Music-V1-Flash-Kompaktmodell mit integriertem ABC-Partitur- & Plan-Generator. Lazy-Schalter wechselt zwischen automatischer ABC-Komposition und eigener ABC/YAML-Vorgabe.",
        "inputs": ["Tags", "Songtext"],
        "outputs": ["Song"],
        "quant": "INT8",
        "families": ["ace_music_flash"],
    },
    "Video Upscaling/RelayVSR_INT8-Video-Upscale-2x-4x.json": {
        "title": "RelayVSR (INT8) · Video-Upscale 2× & 4× (Kombi)",
        "summary": "Neuer nativer Video-Super-Resolution-Kombiworkflow (ComfyUI 0.49.0): schaltet faul zwischen schnellem 2×-LightX2V-Upscale und hochauflösendem 4×-Upscale sowie optionalem Clip-Zuschnitt um.",
        "inputs": ["Video"],
        "outputs": ["Video"],
        "quant": "INT8",
        "families": ["relayvsr"],
    },
    "Image Utilities/BiRefNet_V2+RMBG3_INT8-Background-Remover.json": {
        "title": "BiRefNet v2 + RMBG 3.0 (INT8) · Hintergrund entfernen (Kombi)",
        "summary": "Kombiworkflow für die beiden neuen 2026-Freisteller: schaltet per ComfySwitchNode faul zwischen schnellem nativem BiRefNet v2 (Alpha/Haare/Glas) und prompt-gesteuertem RMBG 3.0 INT8 um.",
        "inputs": ["Bild", "Text"],
        "outputs": ["Bild (RGBA)"],
        "quant": "INT8",
        "families": ["bg_removal", "bg_removal_shared", "flux2_vae_shared"],
    },
    "Text to Image/Ideogram_4_6_INT8-Text-to-Image.json": {
        "title": "Ideogram 4.6 Dev (INT8) · Text → Bild + Magic Prompt",
        "summary": "Nachfolger von Ideogram 4.0 mit schärferer Typografie, präziser Layout-Kontrolle und zuschaltbarer Qwen3-VL-8B-Magic-Prompt-LoRA.",
        "inputs": ["Text"],
        "outputs": ["Bild"],
        "quant": "INT8",
        "families": ["ideogram46", "ideogram46_shared", "flux2_vae_shared"],
    },
    "Image Editing/Ideogram_4_6_INT8-Image-Edit.json": {
        "title": "Ideogram 4.6 Dev (INT8) · Bildbearbeitung + Snapback & 2. Referenz",
        "summary": "Nativer Ideogram-4.6-Image-Edit-Workflow mit zuschaltbarem Magic Prompt, Snapback-Konsistenz und optionalem zweitem Referenzbild (Strg+M).",
        "inputs": ["Bild", "Text"],
        "outputs": ["Bild"],
        "quant": "INT8",
        "families": ["ideogram46", "ideogram46_shared", "flux2_vae_shared"],
    },
    "Text to Image/Ming_Image_0_2_Design_INT8-Text-to-Image+RGBA.json": {
        "title": "Ming Image 0.2 Design (INT8) · Text → Design & Transparentes RGBA (Kombi)",
        "summary": "Upgrade auf Ming Image 0.2 Design (Ling Mini 2.0): vereint normales Grafikdesign und natives transparentes RGBA-PNG hinter einem Lazy-Schalter.",
        "inputs": ["Text"],
        "outputs": ["Bild", "Bild (RGBA)"],
        "quant": "INT8",
        "families": ["ming02", "ming02_shared"],
    },
    "Image Editing/Ming_Image_0_2_Design_INT8-Image-Edit.json": {
        "title": "Ming Image 0.2 Design (INT8) · Design & Typografie bearbeiten",
        "summary": "Upgrade auf Ming Image 0.2 Design für präzise Text-, Layout- und Grafik-Bearbeitung mit lokalem DaWasteh-Prompt-Writer.",
        "inputs": ["Bild", "Text"],
        "outputs": ["Bild"],
        "quant": "INT8",
        "families": ["ming02", "ming02_shared"],
    },
    "Image Utilities/Ming_Image_0_2_Design_Layer_INT8-Image-to-Layers.json": {
        "title": "Ming Image 0.2 Design-Layer (INT8) · Bild → RGBA-Ebenen & 2D-Rigging",
        "summary": "Upgrade auf Ming Image 0.2 Design-Layer: zerlegt Designs in transparente RGBA-Ebenen und unterstützt neu exakte xyxy-Bounding-Boxen sowie 2D-Charakter-Rigging-Zerlegung.",
        "inputs": ["Bild", "Text"],
        "outputs": ["Ebenen (RGBA)"],
        "quant": "INT8",
        "families": ["ming02", "ming02_shared"],
    },
    "Game Development/Comfy_Tatami_INT8-Text-or-Image-to-Seamless-PBR-Material.json": {
        "title": "Comfy Tatami + MiniMax H3 Image (INT8) · Nahtloses 2K-PBR-Material (Kombi)",
        "summary": "Erzeugt 5 nahtlos kachelbare PBR-Maps (Albedo, Normal, Roughness, Height, AO) wahlweise aus einem Referenzbild oder per Lazy-Schalter direkt aus Text über MiniMax H3 Image 2K.",
        "inputs": ["Bild", "Text"],
        "outputs": ["Textur"],
        "quant": "INT8",
        "families": ["tatami", "tatami_shared"],
    },
}

# Preferred primary source when creating a newly named consolidated gallery folder
PREFERRED_SOURCE: dict[str, str] = {
    "Character Animation/WAN21_SCAIL2_14B_FP8-Character-Animation+Replacement.json":
        "Character Animation/WAN21_SCAIL2_14B_FP8-Image+Video-to-Video-Character-Animation.json",
    "Game Development/Pixal3D_INT8-Image-to-PBR-Mesh+Collision-Godot.json":
        "Game Development/Pixal3D_INT8-Image-to-PBR-Mesh+Collision.json",
    "Image Editing/FLUX2_Klein_9B_KV_FP8-Multi-Image-Edit.json":
        "Image Editing/FLUX2_Klein_9B_KV_FP8-Image-Edit.json",
    "Image Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-Canvas-to-Image.json":
        "Image Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-Sketch-to-Image.json",
    "Image Editing/Qwen_Image_2_1_BF16+AnyAngle-Image-to-Camera-Angle.json":
        "Image Editing/Qwen_Image_2_1_BF16+AnyAngle_Studio_T8-Image-to-Camera-Angle.json",
    "Image Upscaling/NMKD_Siax_4x+Bicubic-Image-Upscale.json":
        "Image Upscaling/NMKD_Siax_4x-Image-Upscale.json",
    "Image Utilities/Image-Filters.json":
        "Image Utilities/Image-Filters-Example.json",
    "Music Generation/StableAudio3_Medium_INT8-Text-or-Image-to-Audio.json":
        "Music Generation/StableAudio3_Medium_INT8+Qwen3_5_2B-Text-to-Audio.json",
    "Music Generation/YuE2_3B_INT8-PRIVATE-Tags-ABC-Cover-to-Song.json":
        "Music Generation/YuE2_3B_INT8-PRIVATE-Tags+Lyrics-to-Song.json",
    "Pose & Depth/DepthAnything3_Large_FP32-Image-or-Video-to-Depth.json":
        "Pose & Depth/DepthAnything3_Large_FP32-Image-to-Depth.json",
    "Pose & Depth/SDPose_WholeBody_FP16-Image-or-Video-to-Pose.json":
        "Pose & Depth/SDPose_WholeBody_FP16-Image-to-Pose.json",
    "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Multimodal-to-Prompt.json":
        "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Idea-to-Prompt.json",
    "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-MiniMax-H3-or-Music3-Prompt.json":
        "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-H3-Ref2VA-Prompt.json",
    "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Text-or-Image-to-Prompt.json":
        "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Text-to-Prompt.json",
    "Prompt Tools/Pixaroma-Prompt-Multi.json":
        "Prompt Tools/Pixaroma-Prompt-Multi-From-List.json",
    "Prompt Tools/Pixaroma-Prompt-Pack.json":
        "Prompt Tools/Pixaroma-Prompt-Pack-Line.json",
    "Text to Image/Krea2_Turbo_FP8-Text-to-Image.json":
        "Text to Image/Krea2_Turbo_FP8-Text-to-Image-Low-VRAM.json",
    "Text to Image/ZImage_BF16-Text-to-Image.json":
        "Text to Image/ZImage_Turbo_BF16-Text-to-Image.json",
    "Text+Image to Video/LTX25_22B_INT8-Image-or-First+Last-Frame-to-Video.json":
        "Text+Image to Video/LTX25_22B_INT8-Text+Image-to-Video.json",
    "Video Upscaling/MiniMax_FastH3_INT8-Video-Upscale.json":
        "Video Upscaling/MiniMax_FastH3_INT8-Video-Ultimate-Upscale.json",
    "Voice Design/Qwen3_TTS_1_7B_Base_BF16-VoiceClone-Text-to-Speech.json":
        "Voice Design/Qwen3_TTS_1_7B_Base_BF16-Voice+Text-to-Speech.json",
}

COMBO_TITLES: dict[str, tuple[str, str]] = {
    "Character Animation/WAN21_SCAIL2_14B_FP8-Character-Animation+Replacement.json": (
        "WAN 2.1 SCAIL2 (FP8) · Animation, Replacement & DPO-Langvideo (Kombi)",
        "Vereint Character Animation, Character Replacement und DPO Long-Video Replacement hinter zwei Lazy-Schaltern.",
    ),
    "Game Development/Pixal3D_INT8-Image-to-PBR-Mesh+Collision-Godot.json": (
        "Pixal3D (INT8) · Basis- & PBR-Mesh + Collision für Godot (Kombi)",
        "Vereint Basis-Mesh, PBR-Texturierung, Collision-Proxy und Godot-Decimation-Presets hinter einem PBR-Schalter.",
    ),
    "Game Development/TRELLIS2_INT8-Image-to-PBR-Mesh+Collision.json": (
        "TRELLIS 2 (INT8) · Basis- & PBR-Mesh + Collision (Kombi)",
        "Schaltet faul zwischen schnellem Basis-Mesh und vollem PBR-GLB mit Collision-Proxy um.",
    ),
    "Image Editing/FLUX2_Klein_9B_KV_FP8-Multi-Image-Edit.json": (
        "FLUX.2 Klein 9B KV (FP8) · Multi-Image-Edit 1–4 Bilder + Enhancer (Kombi)",
        "Vereint 1-, 2-, 3-, 4-Bilder-Edit, Image-Blend und optionalen Qwen3.5-4B-Prompt-Enhancer über Lazy-Schalter.",
    ),
    "Image Editing/FLUX2_Klein_9B_KV_FP8-Pixaroma-Canvas-to-Image.json": (
        "FLUX.2 Klein 9B KV (FP8) · Pixaroma Canvas Studio (Paint · Composer · 3D)",
        "Vereint Pixaroma Paint (Skizze), Image Composer (Collage) und 3D Scene Builder auf einer gemeinsamen Klein-9B-Pipeline.",
    ),
    "Image Editing/Qwen_Image_2_1_BF16+AnyAngle-Image-to-Camera-Angle.json": (
        "Qwen Image 2.1 + AnyAngle · Studio T8 & Guide-Bild (Kombi)",
        "Wechselt faul zwischen interaktivem AnyAngle Studio T8 (3D-Gizmo) und manuellem Guide-Bild mit AnyAngle-LoRA.",
    ),
    "Image Inpainting/FLUX2_Klein_9B_KV_FP8-Image+Mask-Inpaint.json": (
        "FLUX.2 Klein 9B KV (FP8) · MaskEditor & Pixaroma-Paint Inpainting (Kombi)",
        "Vereint klassisches Masken-Inpainting und interaktives Pixaroma-Paint-Inpainting hinter einem Lazy-Schalter.",
    ),
    "Image Inpainting/Qwen_Image_2_1_BF16-Image+Mask-Inpaint.json": (
        "Qwen Image 2.1 (BF16) · Inpainting Standard & LanPaint (Kombi)",
        "Schaltet faul zwischen schnellem Differential-Inpainting und nahtlosem LanPaint-Sampling um.",
    ),
    "Image Upscaling/NMKD_Siax_4x+Bicubic-Image-Upscale.json": (
        "NMKD Siax 4× + Bicubic · Bild-Upscaling (Kombi)",
        "Wechselt per Lazy-Schalter zwischen KI-Detail-Upscaling (NMKD Siax 4×) und sofortiger Bicubic-Skalierung.",
    ),
    "Image Utilities/Image-Combiner.json": (
        "Image Combiner · RMBG-2.0 & BiRefNet v2 (Kombi)",
        "Kombiniert Vorder- und Hintergrund; schaltet faul zwischen RMBG-2.0 und nativem BiRefNet v2 (ersetzt SDMatte) um.",
    ),
    "Image Utilities/Image-Filters.json": (
        "Image Filters · Filterkette & Katalog (Kombi)",
        "Vereint die Standard-Filterkette und den Filter-Katalog hinter einem Lazy-Schalter.",
    ),
    "Image to 3D-Mesh/Mira_Scene+TRELLIS2_INT8-Image-to-3D-Scene.json": (
        "Mira-Scene + TRELLIS 2 (INT8) · 3D-Szene & Layout-Vorschau (Kombi)",
        "Schaltet faul zwischen schneller 3D-Raum-Layout-Vorschau (ohne TRELLIS 2) und voller TRELLIS-2-Objektrekonstruktion um.",
    ),
    "Music Generation/ACE_Step1_5_XL_SFT_BF16-Tags+Lyrics-to-Song.json": (
        "ACE-Step 1.5 XL SFT (BF16) · Direkt, Auto-Songwriter, LoRA & Referenz (Kombi)",
        "Vereint alle 7 ACE-Step-1.5-Varianten (Direkt, Gemma4-Auto-Songwriter, Voice-LoRA und Referenz-Timbre) über Lazy-Schalter.",
    ),
    "Music Generation/HeartMuLa_3B_HappyNewYear-Tags+Lyrics-to-Song.json": (
        "HeartMuLa 3B · Direkt & Auto-Songwriter (Gemma 4 / Qwen3.5) (Kombi)",
        "Vereint direkte Tags+Lyrics-Eingabe mit optionalem Gemma-4- oder Qwen3.5-Auto-Songwriter.",
    ),
    "Music Generation/StableAudio3_Medium_INT8-Text-or-Image-to-Audio.json": (
        "Stable Audio 3 Medium (INT8) · Text, Musik, SFX & Bild-zu-Musik (Kombi)",
        "Vereint alle Stable-Audio-3-Modi auf dem kompakten INT8-Modell (FP32 entfällt) mit Lazy-Schaltern für Musik, SFX & Bildanalyse.",
    ),
    "Music Generation/YuE2_3B_INT8-PRIVATE-Tags-ABC-Cover-to-Song.json": (
        "YuE2 3B (INT8, Privat) · Tags, ABC-Noten & Cover-Song (Kombi)",
        "Vereint Tags+Lyrics, ABC-Notation und SheetSage2-Cover-Song-Modus in einem einzigen YuE2-INT8-Kombiworkflow.",
    ),
    "Pose & Depth/DepthAnything3_Large_FP32-Image-or-Video-to-Depth.json": (
        "Depth Anything 3 Large · Einzelbild & Video → Tiefenkarte (Kombi)",
        "Schaltet faul zwischen Einzelbild- und Video-Tiefenkarte um; optionaler MP4-Export per Strg+M.",
    ),
    "Pose & Depth/SDPose_WholeBody_FP16-Image-or-Video-to-Pose.json": (
        "SDPose WholeBody (FP16) · Einzelbild & Video → Pose (Kombi)",
        "Schaltet faul zwischen Einzelbild- und Video-Ganzkörperpose um; optionaler MP4-Export per Strg+M.",
    ),
    "Prompt Enhancer/LLM_Gemma4_E4B_FP8-Multimodal-to-Prompt.json": (
        "Gemma 4 E4B (FP8) · Multimodal-Prompt-Studio (Text · Bild · Video · Audio)",
        "Vereint alle 5 Gemma-4-Modi (Idee, Bild, Video-Prompt, Video-Beschreibung, Audio-Transkript) über Lazy-Schalter.",
    ),
    "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Idea-to-MiniMax-H3-or-Music3-Prompt.json": (
        "Qwen3.5 4B (BF16) · MiniMax H3 & Music 3 Prompt-Generator (Kombi)",
        "Schaltet faul zwischen MiniMax H3 Ref2VA, H3 First+Last-Frame und MiniMax Music 3 Captions um.",
    ),
    "Prompt Enhancer/LLM_Qwen3_5_4B_BF16-Text-or-Image-to-Prompt.json": (
        "Qwen3.5 4B (BF16) · Text- oder Bild-zu-Prompt (Kombi)",
        "Vereint Text-zu-Prompt und Bild-zu-Prompt auf einem gemeinsamen Qwen3.5-4B-Workflow.",
    ),
    "Prompt Tools/Pixaroma-Prompt-Multi.json": (
        "Pixaroma Prompt Multi · Liste & Warteschlange (Kombi)",
        "Wechselt faul zwischen Prompt-Liste (From-List) und Warteschlangen-Text (Queue-Text).",
    ),
    "Prompt Tools/Pixaroma-Prompt-Pack.json": (
        "Pixaroma Prompt Pack · Zeile & Absatz (Kombi)",
        "Wechselt faul zwischen zeilenweisem (Line) und absatzweisem (Paragraph) Einlesen.",
    ),
    "Reference to Video/MiniMax_H3_Ref2VA_INT8-Image+Video-to-Video.json": (
        "MiniMax H3 Ref2VA (INT8) · Bild + Video → Video (Ton neu / Original)",
        "Schaltet faul zwischen neu generiertem MiniMax-H3-Audio und Erhalt der Original-Tonspur um.",
    ),
    "Text to Image/FLUX2_Klein_4B_BF16-Text-to-Image.json": (
        "FLUX.2 Klein 4B (BF16) · Distilled (4 Steps) & Base (CFG) (Kombi)",
        "Wechselt per Lazy-Schalter zwischen schnellem 4-Step-Distilled und vollem Base-4B-Modell.",
    ),
    "Text to Image/FLUX2_Klein_9B_KV_FP8-Text-to-Image.json": (
        "FLUX.2 Klein 9B KV (FP8) · Direkt & Qwen3.5-Prompt-Enhancer (Kombi)",
        "Schaltet optional einen lokalen Qwen3.5-4B-Prompt-Enhancer vor FLUX.2 Klein 9B KV FP8.",
    ),
    "Text to Image/Krea2_Turbo_FP8-Text-to-Image.json": (
        "Krea 2 Turbo (FP8) · 1-Pass, Extra-Pass & 2K-Enhancer (Kombi)",
        "Vereint alle Krea-2-Varianten auf Turbo FP8 (1-Pass, Extra-Pass, lokaler Enhancer + 2K); altes Raw BF16 entfällt.",
    ),
    "Text to Image/ZImage_BF16-Text-to-Image.json": (
        "Z-Image (BF16) · Turbo & Base (Kombi)",
        "Schaltet faul zwischen schnellem Z-Image Turbo und vollem Z-Image Base um.",
    ),
    "Text+Image to Video/LTX25_22B_INT8-Image-or-First+Last-Frame-to-Video.json": (
        "LTX-2.5 22B (INT8) · Image-to-Video & First+Last-Frame (Kombi)",
        "Vereint Startbild-Video (I2V) und Start-+Endbild-Übergang (FL2V) auf LTX-2.5 22B INT8.",
    ),
    "Video Upscaling/MiniMax_FastH3_INT8-Video-Upscale.json": (
        "MiniMax FastH3 (INT8) · Video-Upscale Latent & Ultimate-Kacheln (Kombi)",
        "Wechselt per Lazy-Schalter zwischen schnellem Latent-Upscale und gekacheltem Ultimate-Upscale.",
    ),
    "Voice Design/MOSS_TTS_V1_5_BF16-Text+Voice-to-Speech.json": (
        "MOSS-TTS v1.5 (BF16) · Voice Clone & Sprach-Fortsetzung (Kombi)",
        "Wechselt faul zwischen Zero-Shot Voice Clone und transkriptgeführter Sprach-Fortsetzung auf einem geteilten Modell.",
    ),
    "Voice Design/Qwen3_TTS_1_7B_Base_BF16-VoiceClone-Text-to-Speech.json": (
        "Qwen3-TTS 1.7B Base · Voice Clone, Gespeicherte Stimme & Profil (Kombi)",
        "Vereint Direkt-Audio-Clone, Laden gespeicherter Stimmen und Erstellen neuer Stimmprofile.",
    ),
    "Voice Design/Qwen3_TTS_1_7B_VoiceDesign_BF16-Description+Text-to-Speech.json": (
        "Qwen3-TTS 1.7B VoiceDesign · Beschreibung → Sprache & Stimmprofil (Kombi)",
        "Erzeugt neue Stimmen aus Textbeschreibung und speichert auf Wunsch (Strg+M) das Stimmprofil.",
    ),
}


def _role_for_path(rel_path: str) -> str:
    low = rel_path.lower()
    if low.startswith("vae/"):
        return "VAE"
    if low.startswith("text_encoders/"):
        return "Text-Encoder / LLM"
    if low.startswith("loras/"):
        return "LoRA"
    if low.startswith("checkpoints/"):
        return "Checkpoint"
    if low.startswith("background_removal/"):
        return "Freistellungsmodell"
    if low.startswith("embeddings/"):
        return "Conditioning / Embedding"
    return "Diffusionsmodell"


def _quant_for_name(name: str) -> str:
    low = name.lower()
    if "int8" in low:
        return "INT8"
    if "fp8" in low:
        return "FP8"
    if "fp32" in low:
        return "FP32"
    if "fp16" in low:
        return "FP16"
    return "BF16"


def _models_for_families(families: list[str], manifest: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    seen = set()
    for item in manifest:
        if item["family"] in families and item["path"] not in seen:
            seen.add(item["path"])
            name = Path(item["path"]).name
            out.append({
                "name": name,
                "role": _role_for_path(item["path"]),
                "quant": _quant_for_name(name),
                "gib": round(item["size"] / (2**30), 2),
            })
    return out


def _write_workflow_readme(folder: Path, entry: dict[str, Any]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    lines = [
        f"# {entry['title']}",
        "",
        f"**Workflow:** `{entry['file']}`  ",
        f"**Eingabe → Ausgabe:** {' + '.join(entry.get('inputs') or ['–'])} → {' + '.join(entry.get('outputs') or ['–'])}",
        "",
        entry.get("summary", ""),
        "",
    ]
    if entry.get("models"):
        lines += ["## Modelle", ""]
        for m in entry["models"]:
            lines.append(f"- `{m['name']}` ({m['role']}, {m['quant']}, {m['gib']} GiB)")
        lines.append("")
    if entry.get("note"):
        lines += [f"> {entry['note']}", ""]
    (folder / "README.md").write_text("\n".join(lines), encoding="utf-8")


def _write_root_readme(data: dict[str, Any]) -> None:
    lines = [
        "# Beispiele zu allen Workflows",
        "",
        "Interaktive Übersicht mit Suche, Zoom, Vergleichen und Kopier-Buttons: "
        "**<https://dawasteh.github.io/DaWastehs-ComfyUI-Bundle/>** (lokal: `examples/index.html` öffnen).",
        "",
        f"Stand **{data['version']}** ({len(data['workflows'])} Workflows in {len(data['categories'])} Kategorien, "
        "konsolidiert als übersichtliche RODENT-Kombiworkflows mit Lazy-Schaltern).",
        "",
    ]
    by_cat: dict[str, list[dict[str, Any]]] = {}
    for w in data["workflows"]:
        by_cat.setdefault(w["category"], []).append(w)
    for cat in data["categories"]:
        cname = cat["name"]
        wfs = sorted(by_cat.get(cname, []), key=lambda x: x["name"].lower())
        lines += [f"## {cname}", "", "| Workflow | Eingabe → Ausgabe | Beispiele |", "|---|---|---:|"]
        for w in wfs:
            io = f"{' + '.join(w.get('inputs') or ['–'])} → {' + '.join(w.get('outputs') or ['–'])}"
            href = quote(f"{w['dir']}/README.md", safe="/")
            lines.append(f"| [{w['name']}]({href})<br>{w['title']} | {io} | {len(w.get('examples') or [])} |")
        lines.append("")
    (EXAMPLES / "README.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    raw_js = GALLERY_JS.read_text(encoding="utf-8")
    data = json.loads(raw_js[raw_js.index("=") + 1:].strip().rstrip(";"))
    mig = json.loads(MIGRATION_PATH.read_text(encoding="utf-8"))
    models_manifest = json.loads(MODELS_V140_PATH.read_text(encoding="utf-8"))

    old_by_file = {w["file"]: w for w in data["workflows"]}
    active_files = sorted(p.relative_to(WORKFLOWS).as_posix() for p in WORKFLOWS.rglob("*.json"))
    active_set = set(active_files)

    # Reverse consolidation map: target -> list of old sources
    sources_for_target: dict[str, list[str]] = {}
    for src, dst in mig["consolidated"].items():
        sources_for_target.setdefault(dst, []).append(src)

    new_workflows: list[dict[str, Any]] = []
    keep_dirs: set[Path] = set()

    for rel in active_files:
        cat, fname = rel.split("/", 1)
        stem = Path(fname).stem
        target_dir_rel = f"{cat}/{stem}"
        target_dir = EXAMPLES / cat / stem

        if rel in NEW_WORKFLOW_META:
            meta = NEW_WORKFLOW_META[rel]
            entry = {
                "id": slugify(stem),
                "name": stem,
                "old_name": None,
                "file": rel,
                "category": cat,
                "dir": target_dir_rel,
                "title": meta["title"],
                "summary": meta["summary"],
                "inputs": meta["inputs"],
                "outputs": meta["outputs"],
                "note": "Neu in v1.4.0 / live verifiziert in v1.4.2 auf R9700 + RX 9070 XT (ComfyUI 0.49.0).",
                "models": _models_for_families(meta["families"], models_manifest),
                "quant": meta["quant"],
                "examples": [],
                "shot": None,
                "kind": "none",
            }
            _write_workflow_readme(target_dir, entry)
            keep_dirs.add(target_dir.resolve())
            new_workflows.append(entry)
            continue

        if rel in old_by_file:
            entry = copy.deepcopy(old_by_file[rel])
            if rel in COMBO_TITLES:
                entry["title"], entry["summary"] = COMBO_TITLES[rel]
            if rel == "Live Avatar/LiveAvatar-13-Synthetic-Character-Sheet.json":
                for m in entry.get("models", []):
                    if m.get("name") == "qwen_image_edit_2511_bf16.safetensors":
                        m["name"] = "qwen_image_edit_2511_int8_convrot.safetensors"
                        m["quant"] = "INT8"
                        m["gib"] = 19.09
            keep_dirs.add((EXAMPLES / entry["dir"]).resolve())
            new_workflows.append(entry)
            continue

        # Consolidated workflow with a newly unified filename: inherit best existing source folder!
        srcs = sources_for_target.get(rel, [])
        chosen_src = PREFERRED_SOURCE.get(rel)
        if chosen_src not in old_by_file:
            ranked = [s for s in srcs if s in old_by_file]
            ranked.sort(key=lambda s: (-len(old_by_file[s].get("examples") or []), s))
            chosen_src = ranked[0] if ranked else None
        if chosen_src is None:
            raise RuntimeError(f"No gallery source found for active workflow {rel}")

        src_entry = copy.deepcopy(old_by_file[chosen_src])
        src_dir = EXAMPLES / src_entry["dir"]
        if src_dir.is_dir() and src_dir.resolve() != target_dir.resolve():
            if target_dir.exists():
                shutil.rmtree(target_dir)
            target_dir.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src_dir, target_dir)

        src_entry["id"] = slugify(stem)
        src_entry["name"] = stem
        src_entry["old_name"] = Path(chosen_src).stem
        src_entry["file"] = rel
        src_entry["category"] = cat
        src_entry["dir"] = target_dir_rel
        if rel in COMBO_TITLES:
            src_entry["title"], src_entry["summary"] = COMBO_TITLES[rel]
        keep_dirs.add(target_dir.resolve())
        new_workflows.append(src_entry)

    # Prune stale workflow folders and empty category directories under examples/
    removed_folders = 0
    for cat_dir in sorted(EXAMPLES.iterdir()):
        if not cat_dir.is_dir() or cat_dir.name == "assets":
            continue
        for wf_dir in sorted(cat_dir.iterdir()):
            if wf_dir.is_dir() and wf_dir.resolve() not in keep_dirs:
                shutil.rmtree(wf_dir)
                removed_folders += 1
        if not any(cat_dir.iterdir()):
            cat_dir.rmdir()

    # Recompute categories, io_inputs, io_outputs, families
    cat_order = [c["name"] for c in data.get("categories", [])]
    present_cats = sorted({w["category"] for w in new_workflows})
    ordered_cats = [c for c in cat_order if c in present_cats] + [c for c in present_cats if c not in cat_order]
    new_categories = []
    for c in ordered_cats:
        c_wfs = [w for w in new_workflows if w["category"] == c]
        new_categories.append({
            "name": c,
            "count": len(c_wfs),
            "examples": sum(len(w.get("examples") or []) for w in c_wfs),
        })

    active_ids = {w["id"] for w in new_workflows}
    new_families = []
    for fam in data.get("families", []):
        members = [m for m in fam.get("members", []) if m in active_ids]
        if len(members) >= 2:
            fc = copy.deepcopy(fam)
            fc["members"] = members
            new_families.append(fc)

    data["version"] = "v1.4.2"
    data["generated"] = "2026-12-21"
    data["system"]["ComfyUI"] = "0.49.0"
    data["system"]["Frontend"] = "1.62.3"
    data["system"]["profile"] = (
        "Example gallery (v1.4.2): 114 consolidated RODENT workflows across 28 categories — all 114 live-verified "
        "on ComfyUI 0.49.0 / Frontend 1.62.3 (start-MultiGPU.ps1 R9700 + RX 9070 XT profile)."
    )
    data["categories"] = new_categories
    data["io_inputs"] = sorted({i for w in new_workflows for i in (w.get("inputs") or [])})
    data["io_outputs"] = sorted({o for w in new_workflows for o in (w.get("outputs") or [])})
    data["families"] = new_families
    data["workflows"] = sorted(new_workflows, key=lambda w: (ordered_cats.index(w["category"]), w["name"].lower()))

    # Verify zero forbidden tokens and zero missing media references
    serialized = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    for tok in FORBIDDEN_TOKENS:
        if tok in serialized:
            raise RuntimeError(f"Forbidden private token {tok!r} found in gallery-data.js!")

    missing_media = []
    for w in data["workflows"]:
        base = EXAMPLES / w["dir"]
        refs = [w.get("shot", {}).get(k) for k in ("src", "thumb", "preview")] if isinstance(w.get("shot"), dict) else []
        for ex in w.get("examples") or []:
            for item in (ex.get("outputs") or []) + (ex.get("inputs") or []):
                refs += [item.get("src"), item.get("thumb"), item.get("poster"), item.get("original")]
        for r in refs:
            if r and not (base / r).is_file():
                missing_media.append(f"{w['dir']}/{r}")
    if missing_media:
        raise RuntimeError(f"Missing media files ({len(missing_media)}): {missing_media[:10]}")

    GALLERY_JS.write_text(f"window.GALLERY = {serialized};\n", encoding="utf-8")
    _write_root_readme(data)

    print(json.dumps({
        "version": data["version"],
        "workflows": len(data["workflows"]),
        "categories": len(data["categories"]),
        "with_examples": sum(1 for w in data["workflows"] if w.get("examples")),
        "total_examples": sum(len(w.get("examples") or []) for w in data["workflows"]),
        "families": len(data["families"]),
        "removed_folders": removed_folders,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
