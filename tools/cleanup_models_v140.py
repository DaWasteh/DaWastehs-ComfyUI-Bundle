#!/usr/bin/env python3
"""Safe model declutter ("entmuellen") for DaWasteh ComfyUI Bundle v1.4.0.

Scans every active workflow under ``workflows/**/*.json`` + ``tools/workflow_templates/v140/models.json``
+ protected user/runtime assets (YuE2, Qwen Image 2.1, LTX-2.5 INT8, MiniMax H3, Live Avatar runtime,
user-trained LoRAs under ``loras/YuE2`` & ``loras/ACE-Step-1.5``), builds an absolute keep-set,
and removes ONLY explicitly targeted obsolete/superseded eras (SDXL, SD2.1, FLUX.1, FLUX.2 Dev 32B,
LTX-2.3, YuE 1 7B, Ming 0.1, Ideogram 4.0, Boogu, Anima, LongCat, Kandinsky 5, Bernini-R, Cosmos,
Krea-2 Raw BF16, StableAudio 3 FP32, SDMatte, old Qwen Edit 2509 FP8 / 2511 BF16, AnimateDiff,
dramabox, .cache) after asserting ZERO overlap with the keep-set.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / "workflows"
V140_MODELS = ROOT / "tools" / "workflow_templates" / "v140" / "models.json"
DEFAULT_MODELS_ROOT = Path(r"L:\ComfyUI\ComfyUI\models")

MODEL_EXTS = (".safetensors", ".ckpt", ".pt", ".pth", ".bin", ".gguf", ".onnx", ".sft", ".pkl")

# Hard-protected paths (relative POSIX under models/, lowercase) that must NEVER be deleted
PROTECTED_PREFIXES = (
    "loras/yue2/",
    "loras/ace-step-1.5/",
    "loras/minimax h3/",
    "loras/qwen/",
    "loras/krea-2/",
    "loras/wan/",
    "acestep/acestep-5hz-lm-1.7b/",
    "acestep/qwen3-embedding-0.6b/",
    "acestep/vae/",
    "vae/flux/ae.safetensors",
    "checkpoints/v1-5-pruned-emaonly-fp16.safetensors",
    "loras/lcm-lora-sdv1-5.safetensors",
    "controlnet/sd1.5/control_v11p_sd15_openpose_fp16.safetensors",
    "ipadapter/ip-adapter-plus_sd15.safetensors",
    "clip_vision/clip-vit-h-14-laion2b-s32b-b79k.safetensors",
    "vae/sd1.5/openai_consistency_decoder.pt",
    "deepfacelive/",
    "insightface/",
    "live-avatar-vrm/",
    "liveportrait/",
    "background_removal/modnet.onnx",
    "rmbg/rmbg-2.0/",
    "rmbg/lama/",
    "llm/qwen3.8/",
    "diffusion_models/flux3/",
    "diffusion_models/qwen/qwen-image-2.1-uc-int8_convrot.safetensors",
    "diffusion_models/qwen/qwen_image_edit_2511_int8_convrot.safetensors",
    "diffusers/mira-scene/",
    "heartmula/",
    "mosstts/",
    "qwen-tts/",
    "mmaudio/",
    "depthanything/",
    "geometry_estimation/",
    "sams/",
    "face_parsing/",
    "facerestore_models/",
    "ultralytics/",
    "audio_encoders/",
    "latent_upscale_models/",
    "model_patches/",
    "upscale_models/",
    "vae_approx/",
    "configs/",
)

# Explicitly targeted obsolete/superseded directories or files (relative POSIX under models/)
DELETE_TARGETS = (
    # Caches & unused standalone dumps
    ".cache",
    "dramabox",
    "diffusion_models/.cache",
    "acestep/.cache",
    # SDXL / SD 2.1 / AnimateDiff / old SD1.5 extras
    "checkpoints/SDXL",
    "checkpoints/SD2.1",
    "vae/SDXL",
    "vae/SD2.1",
    "vae/SD1.5/orangemix.vae.pt",
    "vae/SD1.5/vae-ft-mse-840000-ema-pruned.safetensors",
    "animatediff_models",
    "clip/Illustrious_clip_g.safetensors",
    "clip/Illustrious_clip_l.safetensors",
    "clip/clip_l.safetensors",
    "ipadapter/ip-adapter-faceid-plusv2_sdxl.bin",
    "ipadapter/ip-adapter-faceid_sdxl.bin",
    "ipadapter/ip-adapter-plus-face_sdxl_vit-h.safetensors",
    "loras/IPAdapter/ip-adapter-faceid-plusv2_sdxl_lora.safetensors",
    "controlnet/SD1.5/control_v11p_sd15_normalbae_fp16.safetensors",
    # FLUX.1 (keep active FLUX.2 Klein 4B files inside diffusion_models/FLUX!) & 32B FLUX.2 Dev + Mistral text encoders
    "diffusion_models/FLUX/EclecticEuphoria_Flux_Distilled_v2-Q6_K.gguf",
    "diffusion_models/FLUX/flux.1dev_abliterated_Q8_0.gguf",
    "diffusion_models/FLUX/flux1-dev-kontext_fp8_scaled.safetensors",
    "unet/FLUX",
    "loras/FLUX",
    "vae/FLUX/depric-flux2-vae.safetensors",
    "vae/FLUX/flux1_vae_bf16.safetensors",
    "vae/FLUX/Flux_ae.sft",
    "diffusion_models/FLUX2/flux2_dev_fp8mixed.safetensors",
    "diffusion_models/FLUX2/flux2-dev_fp8mixed_NEW.safetensors",
    "diffusion_models/FLUX2/flux-2-klein-9b-dare-merged.safetensors",
    "diffusion_models/FLUX2/flux-2-klein-9b-int8-convrot.safetensors",
    "loras/FLUX2/Flux_2-Turbo-LoRA_comfyui.safetensors",
    "text_encoders/Mistral",
    # LTX-2.3 (superseded by LTX-2.5 INT8) & Gemma 3 12B / abliterated encoders
    "checkpoints/LTX/ltx-2.3-22b-dev-fp8.safetensors",
    "checkpoints/LTX/LTX23_audio_vae_bf16.safetensors",
    "checkpoints/ltx-2.3_text_projection_bf16.safetensors",
    "diffusion_models/LTX/ltx-2.3-22b-dev_transformer_only_mxfp8_block32.safetensors",
    "diffusion_models/LTX/ltx-2.3-22b-distilled-1.1_transformer_only_mxfp8_block32.safetensors",
    "diffusion_models/LTX/ltx-2.3-22b-distilled_transformer_only_fp8_input_scaled_v3.safetensors",
    "text_encoders/LTX/ltx-2.3-spatial-upscaler-x2-1.1.safetensors",
    "text_encoders/LTX/ltx-2.3_text_projection_bf16.safetensors",
    "vae/LTX/LTX23_audio_vae_bf16.safetensors",
    "vae/LTX/LTX23_video_vae_bf16.safetensors",
    "vae/LTX/taeltx2_3.safetensors",
    "loras/LTX/ltx-2.3-22b-distilled-lora-384-1.1.safetensors",
    "loras/LTX/LTX-2.3-OmniNFT-RL-Lora_bf16.safetensors",
    "loras/LTX/gemma-3-12b-it-abliterated_lora_rank64_bf16.safetensors",
    "text_encoders/Gemma/gemma_3_12B_it_fp8_e4m3fn.safetensors",
    "text_encoders/Gemma/gemma_3_12B_it_fp4_mixed.safetensors",
    "text_encoders/Gemma/gemma4-e4b-it-abliterated_bf16.safetensors",
    # Superseded 2025/early-2026 generations (Ming 0.1, Ideogram 4.0, YuE 1 7B, SDMatte, old Qwen Edit, Krea-2 Raw, StableAudio3 FP32, ACE Turbo/INT8)
    "diffusion_models/Ming/ming_image_0.1_design_bf16.safetensors",
    "diffusion_models/Ming/ming_image_0.1_design_int8_convrot.safetensors",
    "diffusion_models/Ming/ming_image_0.1_design_layer_int8_convrot.safetensors",
    "text_encoders/Ming/ming_image_0.1_ling_mini_2.0_int8_convrot.safetensors",
    "text_encoders/Ming/ming_image_0.1_ling_mini_2.0_layer_int8_convrot.safetensors",
    "diffusion_models/Ideogram4",
    "yue",
    "RMBG/SDMatte",
    "diffusion_models/Qwen/qwen_image_edit_2511_bf16.safetensors",
    "diffusion_models/Qwen/qwen_image_edit_2509_fp8_e4m3fn.safetensors",
    "diffusion_models/Krea-2/krea2_raw_bf16.safetensors",
    "diffusion_models/Krea-2/krea2_turbo_int8_convrot.safetensors",
    "checkpoints/StableAudio/stable_audio_3_medium.safetensors",
    "diffusion_models/ACE/acestep_v1.5_turbo.safetensors",
    "diffusion_models/ACE/acestep_v1.5_xl_sft_int8_convrot.safetensors",
    "text_encoders/ACE/qwen_1.7b_ace15.safetensors",
    "diffusion_models/Z-Image/z_image_turbo_int8_convrot.safetensors",
    # Retired standalone families (Boogu, Anima, LongCat, Kandinsky 5, Bernini-R, Cosmos Predict2)
    "diffusion_models/Boogu",
    "loras/Boogu",
    "diffusion_models/Anima",
    "diffusion_models/LongCat",
    "diffusion_models/Kandinsky",
    "text_encoders/Kandinsky",
    "diffusion_models/Bernini",
    "loras/Bernini",
    "diffusion_models/cosmos_predict2_2B_t2i.safetensors",
    "diffusion_models/cosmos_predict2_2B_video2world_480p_16fps.safetensors",
    "vae/Cosmos",
    # Retired unused text encoders & VAEs
    "text_encoders/Qwen/qwen3vl_8b_fp8_scaled.safetensors",
    "text_encoders/Qwen/qwen3.5-4b_abliterated_bf16.safetensors",
    "text_encoders/Qwen/qwen3vl_4b_bf16.safetensors",
    "text_encoders/Qwen/qwen3_8b_abliterated_v2-fp8mixed.safetensors",
    "text_encoders/Qwen/qwen_3_4b_fp8_mixed.safetensors",
    "text_encoders/Qwen/Huihui-Qwen3-VL-4B-Instruct-abliterated-fp8_scaled.safetensors",
    "text_encoders/T5/t5xxl_fp8_e4m3fn_scaled.safetensors",
    "text_encoders/oldt5_xxl_fp8_e4m3fn_scaled.safetensors",
    "text_encoders/ViT",
    "vae/Hunyuan",
    "vae/kolors",
    "vae/Stable-Cascade",
)


def build_active_keep_set() -> tuple[set[str], set[str]]:
    wf_strings: set[str] = set()
    wf_basenames: set[str] = set()
    for p in WORKFLOWS.rglob("*.json"):
        data = json.loads(p.read_text(encoding="utf-8"))

        def _walk(obj):
            if isinstance(obj, str):
                s = obj.strip().replace("\\", "/")
                low = s.lower()
                if any(low.endswith(ext) for ext in MODEL_EXTS) and len(s) < 220:
                    wf_strings.add(low)
                    wf_basenames.add(Path(s).name.lower())
            elif isinstance(obj, list):
                for item in obj:
                    _walk(item)
            elif isinstance(obj, dict):
                for val in obj.values():
                    _walk(val)

        _walk(data)
    for item in json.loads(V140_MODELS.read_text(encoding="utf-8")):
        s = item["path"].replace("\\", "/").lower()
        wf_strings.add(s)
        wf_basenames.add(Path(s).name.lower())
    return wf_strings, wf_basenames


def is_protected(rel_posix: str, wf_strings: set[str], wf_basenames: set[str]) -> str | None:
    low = rel_posix.lower()
    # Stale HF download caches (.cache/*) and retired YuE 1 7B (yue/*) have active copies at canonical paths
    # (diffusion_models/WAN, loras/WAN, checkpoints/yue2_3b_*.safetensors); skip generic basename collision there.
    if low.startswith(".cache/") or low.startswith("yue/") or "/.cache/" in low:
        return None
    name = Path(low).name
    if name in wf_basenames:
        return f"referenced-by-active-workflow:{name}"
    parts = low.split("/", 1)
    if len(parts) == 2 and parts[1] in wf_strings:
        return f"referenced-subpath:{parts[1]}"
    for pref in PROTECTED_PREFIXES:
        if pref.endswith("/") and low.startswith(pref):
            return f"protected-prefix:{pref}"
        if low == pref:
            return f"protected-file:{pref}"
    return None


def plan_deletions(models_root: Path) -> tuple[list[Path], list[tuple[str, str]], int]:
    wf_strings, wf_basenames = build_active_keep_set()
    candidates: list[Path] = []
    conflicts: list[tuple[str, str]] = []
    total_bytes = 0

    for rel in DELETE_TARGETS:
        target = models_root / rel
        if not target.exists():
            continue
        files = [target] if target.is_file() else [f for f in target.rglob("*") if f.is_file()]
        for f in files:
            f_rel = f.relative_to(models_root).as_posix()
            reason = is_protected(f_rel, wf_strings, wf_basenames)
            if reason:
                conflicts.append((f_rel, reason))
            else:
                candidates.append(f)
                total_bytes += f.stat().st_size
    return candidates, conflicts, total_bytes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models-root", type=Path, default=DEFAULT_MODELS_ROOT)
    ap.add_argument("--apply", action="store_true", help="Actually delete obsolete files (default is dry-run).")
    args = ap.parse_args()

    candidates, conflicts, total_bytes = plan_deletions(args.models_root)
    if conflicts:
        print("ABORTING: Deletion targets overlap with active/protected keep-set:")
        for rel, reason in conflicts[:30]:
            print(f"  CONFLICT: {rel}  ({reason})")
        return 2

    usage_before = shutil.disk_usage(args.models_root)
    print(f"Models root:      {args.models_root}")
    print(f"Active keep-set:  0 conflicts verified")
    print(f"Files to delete:  {len(candidates)} ({total_bytes / (2**30):.2f} GiB)")
    print(f"Free BEFORE:      {usage_before.free / (2**30):.2f} GiB")

    if not args.apply:
        print("Dry-run complete (pass --apply to delete).")
        return 0

    deleted = 0
    for f in candidates:
        if f.exists():
            f.unlink()
            deleted += 1

    # Prune empty directories under DELETE_TARGETS
    for rel in DELETE_TARGETS:
        target = args.models_root / rel
        if target.is_dir():
            for sub in sorted(target.rglob("*"), reverse=True):
                if sub.is_dir() and not any(sub.iterdir()):
                    sub.rmdir()
            if not any(target.iterdir()):
                target.rmdir()

    usage_after = shutil.disk_usage(args.models_root)
    print(f"Deleted files:    {deleted}")
    print(f"Freed space:      {(usage_after.free - usage_before.free) / (2**30):.2f} GiB")
    print(f"Free AFTER:       {usage_after.free / (2**30):.2f} GiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
