# RelayVSR (INT8) · Video-Upscale 2× & 4× (Kombi)

**Workflow:** `Video Upscaling/RelayVSR_INT8-Video-Upscale-2x-4x.json`  
**Eingabe → Ausgabe:** Video → Video

Neuer nativer Video-Super-Resolution-Kombiworkflow (ComfyUI 0.49.0): schaltet faul zwischen schnellem 2×-LightX2V-Upscale und hochauflösendem 4×-Upscale sowie optionalem Clip-Zuschnitt um.

## Modelle

- `relayvsr_x2_lightx2v_int8_convrot.safetensors` (Diffusionsmodell, INT8, 4.81 GiB)
- `relayvsr_x4_int8_convrot.safetensors` (Diffusionsmodell, INT8, 4.81 GiB)
- `relayvsr_flash_vae_x2_fp32.safetensors` (VAE, FP32, 0.12 GiB)
- `relayvsr_flash_vae_x4_fp32.safetensors` (VAE, FP32, 0.12 GiB)

> Neu in v1.4.0 – Live-Beispiel-Generierungen folgen nach Abschluss des laufenden GPU-Benchmarks.
