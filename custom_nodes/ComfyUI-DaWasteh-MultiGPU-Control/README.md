# DaWasteh Multi-GPU Device Control

Provides one central ComfyUI node (`DaWMultiGPUDeviceControl`) with three linkable device dropdowns (`model_device`, `clip_device`, `vae_device`) that delegate to ComfyUI's core `Select Model Device`, `Select CLIP Device`, and `Select VAE Device` nodes (including inside subgraphs).

## Defaults (R9700 + RX 9070 XT)

```text
model_device = gpu:0  # AMD Radeon AI PRO R9700 · 32 GB
clip_device  = gpu:1  # AMD Radeon RX 9070 XT · 16 GB
vae_device   = gpu:1  # AMD Radeon RX 9070 XT · 16 GB
```

`default` restores the loader's original placement; `cpu` is available for MODEL and CLIP diagnostics (intentionally omitted for VAE to match ComfyUI's core selector). This node does not pool VRAM and does not run graph branches in parallel.

## Startup Runtime Patches (Windows / ROCm)

All eight patches activate automatically on startup and can be disabled individually via environment variables:

| Module | What it fixes | Disable / Tune |
|---|---|---|
| `vram_guard.py` | Caps the HIP caching allocator per GPU to `free_vram - 3 GiB` (`set_per_process_memory_fraction`), converting silent Windows/WDDM host-RAM spill freezes into normal `OutOfMemoryError`. | `DAWASTEH_VRAM_GUARD=0`, `DAWASTEH_VRAM_GUARD_RESERVE_GIB` |
| `readonly_load.py` | Routes `comfy.utils.load_torch_file` for `.safetensors` >= 1 GiB through `mmap.ACCESS_READ` (identical sorted tensors, avoids Windows copy-on-write commit charge; falls back on any error). | `DAWASTEH_READONLY_SAFETENSORS=0`, `DAWASTEH_READONLY_SAFETENSORS_MIN_GIB` |
| `compute_dtype.py` | Keeps a model's `supported_inference_dtypes` after `Select Model Device` instead of forcing FP16 on FP8 models like Qwen Image Edit ([ComfyUI #16682](https://github.com/Comfy-Org/ComfyUI/issues/16682)). | `DAWASTEH_COMPUTE_DTYPE_FIX=0` |
| `sam3_reload.py` | Collects SAM3/SAM 3.1 text-encoder weights from the checkpoint during `Select CLIP Device` reloads ([ComfyUI #16675](https://github.com/Comfy-Org/ComfyUI/issues/16675)). | `DAWASTEH_SAM3_RELOAD_FIX=0` |
| `splat_inverse.py` | Chunks batched `torch.linalg.inv`/`eigh`/`det` in ComfyUI's gaussian-splat nodes (`RenderSplat`, `SplatToMesh`, `TransformSplat`) into batches of 32 768 on ROCm (avoids `hipErrorInvalidConfiguration` above 65 535 matrices). | `DAWASTEH_SPLAT_LINALG_FIX=0`, `DAWASTEH_SPLAT_LINALG_CHUNK` |
| `seedvr_rocm.py` | Disables ComfyUI 0.49+ SeedVR2 VAE's CUDA/cuDNN-only `channels_last_3d` `_ck_eligible` path on ROCm/HIP so `VAEDecodeTiled` uses `memory_limit_conv` chunking instead of unchunked MIOpen 3D convs (~18.8 GiB OOM). | `DAWASTEH_SEEDVR_ROCM_FIX=0` |
| `comfy_kitchen_rocm.py` | Activates `torch.cuda.device(operand.device)` around cross-GPU `comfy_kitchen` HIP ops (`backends.hip`, `int8_decode`, `sage_attention`) and `ModelPatcher.{load,patch_weight_to_device}`, fixing `BufferError: Can't export tensors on a different CUDA device index` and `amdhip64_7.dll` cross-GPU launch crashes (e.g. Ideogram 4.6 INT8 ConvRot CLIP + Magic Prompt LoRA on `gpu:1`). | `DAWASTEH_CK_ROCM_DEVICE_FIX=0` |
| `clip_multigpu.py` | Keeps `CLIP.cond_stage_model` synced with `CLIP.patcher.model` after `SelectCLIPDevice` (so CLIP LoRAs and `CLIP.generate` / `encode_from_tokens` run on the retargeted GPU model) and constructs CLIP `deepclone_multigpu` copies on `offload_device` to prevent duplicate `cuda:0` loads and orphaned `LoadedModel` leak warnings. | `DAWASTEH_CLIP_MULTIGPU_FIX=0` |

## Adaptive Load Image / Load Video

Also includes **Adaptive Load Image · Model Resolution** and **Adaptive Load Video · Model Resolution**. The bundled browser extension (`web/adaptive_media.js`) follows downstream graph connections to pick the matching model resolution profile (SD 1.5, SDXL/FLUX, Qwen Image, Wan 2.x / Wan Animate 2, LTX Video, Hunyuan Video, SCAIL 2, MiniMax H3) with optional 75%/50%/35% draft scaling, preserving aspect ratio without cropping.

Verified with ComfyUI `0.49.0` (PyTorch `2.13.0+rocm10.1`, HIP `7.16`, `comfy-kitchen 0.2.44`). Uses ComfyUI's V3 `comfy_api.latest` interface and is updated via the bundle updater.
