# Ideogram 4.6 Dev (INT8) · Bildbearbeitung + Snapback & 2. Referenz

**Workflow:** `Image Editing/Ideogram_4_6_INT8-Image-Edit.json`  
**Eingabe → Ausgabe:** Bild + Text → Bild

Nativer Ideogram-4.6-Image-Edit-Workflow mit zuschaltbarem Magic Prompt, Snapback-Konsistenz und optionalem zweitem Referenzbild (Strg+M).

## Modelle

- `qwen3vl_4b_int8_convrot.safetensors` (Text-Encoder / LLM, INT8, 4.52 GiB)
- `flux2-vae.safetensors` (VAE, BF16, 0.31 GiB)
- `qwen3vl_8b_int8_convrot.safetensors` (Text-Encoder / LLM, INT8, 8.71 GiB)
- `ideogram_4.6_int8_convrot.safetensors` (Diffusionsmodell, INT8, 8.93 GiB)
- `qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors` (LoRA, BF16, 0.78 GiB)

> Neu in v1.4.0 – Live-Beispiel-Generierungen folgen nach Abschluss des laufenden GPU-Benchmarks.
