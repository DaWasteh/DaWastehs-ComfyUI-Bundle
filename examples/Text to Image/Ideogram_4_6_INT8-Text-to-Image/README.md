# Ideogram 4.6 Dev (INT8) · Text → Bild + Magic Prompt

**Workflow:** `Text to Image/Ideogram_4_6_INT8-Text-to-Image.json`  
**Eingabe → Ausgabe:** Text → Bild

Nachfolger von Ideogram 4.0 mit schärferer Typografie, präziser Layout-Kontrolle und zuschaltbarer Qwen3-VL-8B-Magic-Prompt-LoRA.

## Modelle

- `qwen3vl_4b_int8_convrot.safetensors` (Text-Encoder / LLM, INT8, 4.52 GiB)
- `flux2-vae.safetensors` (VAE, BF16, 0.31 GiB)
- `qwen3vl_8b_int8_convrot.safetensors` (Text-Encoder / LLM, INT8, 8.71 GiB)
- `ideogram_4.6_int8_convrot.safetensors` (Diffusionsmodell, INT8, 8.93 GiB)
- `qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors` (LoRA, BF16, 0.78 GiB)

> Neu in v1.4.0 – Live-Beispiel-Generierungen folgen nach Abschluss des laufenden GPU-Benchmarks.
