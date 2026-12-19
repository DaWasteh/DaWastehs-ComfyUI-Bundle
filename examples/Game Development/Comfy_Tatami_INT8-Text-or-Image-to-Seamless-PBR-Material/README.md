# Comfy Tatami + MiniMax H3 Image (INT8) · Nahtloses 2K-PBR-Material (Kombi)

**Workflow:** `Game Development/Comfy_Tatami_INT8-Text-or-Image-to-Seamless-PBR-Material.json`  
**Eingabe → Ausgabe:** Bild + Text → Textur

Erzeugt 5 nahtlos kachelbare PBR-Maps (Albedo, Normal, Roughness, Height, AO) wahlweise aus einem Referenzbild oder per Lazy-Schalter direkt aus Text über MiniMax H3 Image 2K.

## Modelle

- `qwen_image_edit_2509_int8_convrot.safetensors` (Diffusionsmodell, INT8, 19.09 GiB)
- `comfy_tatami_basecolor.safetensors` (LoRA, BF16, 1.59 GiB)
- `comfy_tatami_normal.safetensors` (LoRA, BF16, 1.59 GiB)
- `comfy_tatami_height.safetensors` (LoRA, BF16, 1.59 GiB)
- `comfy_tatami_roughness.safetensors` (LoRA, BF16, 1.59 GiB)
- `comfy_tatami_ao.safetensors` (LoRA, BF16, 1.59 GiB)
- `marigold_v2_albedo_conditioning.safetensors` (Conditioning / Embedding, BF16, 0.0 GiB)
- `marigold_v2_depth_conditioning.safetensors` (Conditioning / Embedding, BF16, 0.0 GiB)
- `marigold_v2_normals_conditioning.safetensors` (Conditioning / Embedding, BF16, 0.0 GiB)
- `marigold_v2_albedo_vae.safetensors` (VAE, BF16, 0.24 GiB)
- `marigold_v2_depth_log_stage2_vae.safetensors` (VAE, BF16, 0.24 GiB)
- `marigold_v2_normals_vae.safetensors` (VAE, BF16, 0.24 GiB)
- `minimax_h3_image_pruned_int8_convrot.safetensors` (Diffusionsmodell, INT8, 19.54 GiB)
- `minimax_h3_image_vae_fp16.safetensors` (VAE, FP16, 1.09 GiB)
- `qwen3vl_32b_minimax_h3_int8_convrot.safetensors` (Text-Encoder / LLM, INT8, 25.28 GiB)

> Neu in v1.4.0 – Live-Beispiel-Generierungen folgen nach Abschluss des laufenden GPU-Benchmarks.
