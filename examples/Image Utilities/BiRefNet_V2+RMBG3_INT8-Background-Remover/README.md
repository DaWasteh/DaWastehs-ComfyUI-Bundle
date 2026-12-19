# BiRefNet v2 + RMBG 3.0 (INT8) · Hintergrund entfernen (Kombi)

**Workflow:** `Image Utilities/BiRefNet_V2+RMBG3_INT8-Background-Remover.json`  
**Eingabe → Ausgabe:** Bild + Text → Bild (RGBA)

Kombiworkflow für die beiden neuen 2026-Freisteller: schaltet per ComfySwitchNode faul zwischen schnellem nativem BiRefNet v2 (Alpha/Haare/Glas) und prompt-gesteuertem RMBG 3.0 INT8 um.

## Modelle

- `birefnet_v2_dis5k_bf16.safetensors` (Freistellungsmodell, BF16, 0.58 GiB)
- `birefnet_v2_hrsod_bf16.safetensors` (Freistellungsmodell, BF16, 0.58 GiB)
- `birefnet_v2_cod_bf16.safetensors` (Freistellungsmodell, BF16, 0.58 GiB)
- `birefnet_v2_lite_dis5k_bf16.safetensors` (Freistellungsmodell, BF16, 0.07 GiB)
- `rmbg3_int8_convrot.safetensors` (Diffusionsmodell, INT8, 7.83 GiB)
- `qwen3vl_4b_int8_convrot.safetensors` (Text-Encoder / LLM, INT8, 4.52 GiB)
- `flux2-vae.safetensors` (VAE, BF16, 0.31 GiB)

> Neu in v1.4.0 – Live-Beispiel-Generierungen folgen nach Abschluss des laufenden GPU-Benchmarks.
