# Ming Image 0.2 Design-Layer (INT8) · Bild → RGBA-Ebenen & 2D-Rigging

**Workflow:** `Image Utilities/Ming_Image_0_2_Design_Layer_INT8-Image-to-Layers.json`  
**Eingabe → Ausgabe:** Bild + Text → Ebenen (RGBA)

Upgrade auf Ming Image 0.2 Design-Layer: zerlegt Designs in transparente RGBA-Ebenen und unterstützt neu exakte xyxy-Bounding-Boxen sowie 2D-Charakter-Rigging-Zerlegung.

## Modelle

- `ming_image_0.2_design_int8_convrot.safetensors` (Diffusionsmodell, INT8, 5.75 GiB)
- `ming_image_0.2_design_layer_int8_convrot.safetensors` (Diffusionsmodell, INT8, 5.75 GiB)
- `ming_image_0.2_ling_mini_2.0_int8_convrot.safetensors` (Text-Encoder / LLM, INT8, 18.17 GiB)
- `ming_image_0.2_ling_mini_2.0_layer_int8_convrot.safetensors` (Text-Encoder / LLM, INT8, 18.17 GiB)
- `ming_image_vae_bf16.safetensors` (VAE, BF16, 0.24 GiB)

> Neu in v1.4.0 – Live-Beispiel-Generierungen folgen nach Abschluss des laufenden GPU-Benchmarks.
