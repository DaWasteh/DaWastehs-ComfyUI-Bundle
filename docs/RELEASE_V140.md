# DaWastehs ComfyUI-Bundle · Release `v1.4.0`

Großes Qualitäts-, Konsolidierungs- und 2026-Modell-Release für Windows 11 + AMD RDNA4 (**R9700 32 GB + RX 9070 XT 16 GB**) unter **ComfyUI `0.49.0`** und **Frontend `1.62.3`**.

---

## 1. Sechs neue 2026-Modellsuiten (RODENT-Kombiworkflows)

1. **ACE Music V1 Flash (INT8)** — `Music Generation/ACE_Music_V1_Flash_INT8-Tags+Lyrics-to-Song.json`
   - Kompaktes 6,9-GB-All-in-One-Musikmodell (`ACE V1 Flash\ace_music_v1_flash_int8_convrot.safetensors`) mit Lazy-Schalter zwischen automatischer ABC-Partitur/Planung (`AceMusicFlashGenerateABC`) und eigener ABC/YAML-Vorgabe.
2. **Video Upscale RelayVSR 2× & 4× (INT8)** — `Video Upscaling/RelayVSR_INT8-Video-Upscale-2x-4x.json`
   - Vereint schnelles `RelayVSR 2× LightX2V` und hochauflösendes `RelayVSR 4×` sowie optionalen Clip-Zuschnitt hinter faulen `ComfySwitchNode`-Schaltern.
3. **Neue Background Remover: BiRefNet v2 + RMBG 3.0 (INT8)** — `Image Utilities/BiRefNet_V2+RMBG3_INT8-Background-Remover.json`
   - Schaltet faul zwischen nativem **BiRefNet v2** (feine Kanten, Haare, Glas — ersetzt auch `SDMatte` im `Image-Combiner`) und prompt-gesteuertem **RMBG 3.0 INT8** (mit optionalem Subject-Hint) um.
4. **Ideogram 4.6 Dev (INT8)** — `Text to Image/Ideogram_4_6_INT8-Text-to-Image.json` & `Image Editing/Ideogram_4_6_INT8-Image-Edit.json`
   - Löst Ideogram 4.0 ab: scharfe Typografie, Layout-Kontrolle, zuschaltbare `Qwen3-VL-8B` Magic-Prompt-LoRA (`gpu:1`), Snapback-Schalter und optionales zweites Referenzbild (`Strg+M`).
5. **Ming Image 0.2 Design & Design-Layer (INT8)** — `Text to Image/Ming_Image_0_2_Design_INT8-Text-to-Image+RGBA.json`, `Image Editing/Ming_Image_0_2_Design_INT8-Image-Edit.json`, `Image Utilities/Ming_Image_0_2_Design_Layer_INT8-Image-to-Layers.json`
   - Upgrade von Ming 0.1 auf **Ming Image 0.2** (Text-to-Design + transparentes RGBA im Kombiworkflow; `ComfyUI-DaWasteh-MingImage` unterstützt neu normalisierte `xyxy`-Bounding-Boxen ohne LLM-Umschreibung sowie `task="rigging"` für 2D-Charakter-Rigging).
6. **Comfy Tatami + MiniMax H3 Image 2K (INT8)** — `Game Development/Comfy_Tatami_INT8-Text-or-Image-to-Seamless-PBR-Material.json`
   - Erzeugt 5 nahtlos kachelbare PBR-Maps (`Albedo`, `Normal`, `Roughness`, `Height`, `AO`) per Lazy-Schalter wahlweise direkt aus einem Referenzbild oder aus Text über `MiniMax H3 Image 2K`.

---

## 2. Übersichtliche Workflow-Sammlung (`269 → 114` Workflows · `28` Kategorien)

- **33 neue RODENT-Kombiworkflows mit Lazy-Schaltern (`ComfySwitchNode` + `PrimitiveBoolean`):**
  - Mehrere Einzelworkflows derselben Modellfamilie wurden sauber zusammengefasst — inaktive Zweige werden nicht berechnet und belasten weder Zeit noch VRAM:
    - **Musik:** `YuE2 3B INT8` (Tags / ABC / Cover), `ACE-Step 1.5 XL SFT` (Direkt / Auto-Songwriter / Voice-LoRA / Referenz-Song), `HeartMuLa 3B` (Direkt / Gemma 4 / Qwen3.5), `Stable Audio 3 INT8` (Text / Musik / SFX / Bild-zu-Musik)
    - **Bild & Editing:** `FLUX.2 Klein 9B` Multi-Image Edit (1–4 Bilder + Enhancer) & **Pixaroma Canvas Studio** (Paint · Composer · 3D-Builder), `FLUX.2 Klein 4B` (Distilled & Base), `Krea 2 Turbo FP8` (1-Pass / Extra-Pass / 2K-Enhancer), `Z-Image` (Turbo & Base), `Qwen Image 2.1` (AnyAngle Kombi & Inpaint + LanPaint), `FLUX.2 Klein 9B Inpaint`, `NMKD Siax 4× + Bicubic`, `Image Combiner` (RMBG-2.0 + BiRefNet v2), `Image Filters`
    - **Video & Vision:** `LTX-2.5 22B INT8` (I2V + First+Last-Frame), `MiniMax H3 Ref2VA` (Ton generieren / behalten), `MiniMax FastH3` Video-Upscale (Latent + Ultimate), `WAN 2.1 SCAIL2` (Animation / Replacement / DPO-Langvideo, SAM3-Pfad bereinigt), `Depth Anything 3` & `SDPose WholeBody` (Bild + Video)
    - **3D, Prompts & Sprache:** `Pixal3D` & `TRELLIS 2` (Basis-Mesh & PBR + Collision), `Mira-Scene` (Layout-Preview + TRELLIS 2), `Gemma 4 E4B` Multimodal (5-in-1), `Qwen3.5 4B` (Text/Bild & MiniMax H3/Music 3), `Pixaroma Prompt Multi & Pack`, `MOSS-TTS v1.5`, `Qwen3-TTS 1.7B` (VoiceClone & VoiceDesign)
- **`Pixaroma Node Demos` entfernt:** Die nützlichen interaktiven Canvas-Widgets (Paint, Composer, 3D-Builder) sind gezielt im neuen `FLUX2_Klein_9B_KV_FP8-Pixaroma-Canvas-to-Image.json` gebündelt.
- **`LiveAvatar-13` Speicher-Upgrade:** Umgestellt von 41 GB BF16 auf `Qwen\qwen_image_edit_2511_int8_convrot.safetensors` (~20,5 GB).

---

## 3. Modell-Entmüllung (~915 GiB freigeräumt) & Downloads

- **Entmüllt (`tools/cleanup_models_v140.py`):** Veraltete SDXL-/SD2.1-/SD1.5-Standalone-Modelle, FLUX.1, FLUX.2 Dev 32B + Mistral, LTX-2.3, YuE 1 7B, Ming 0.1, Ideogram 4.0, Boogu, Anima, LongCat, Kandinsky 5, Bernini-R, Cosmos Predict2, Krea-2 Raw BF16, Stable Audio 3 FP32, SDMatte, alte Qwen-Edit-2509-FP8/2511-BF16 sowie `.cache` und `dramabox` entfernt (**290 Dateien / ~915 GiB freigegeben**, bei **0 Konflikten** mit aktiven Workflows oder geschützten privaten LoRAs).
- **Geschützt erhalten:** `YuE2`, `Qwen Image 2.1`, `LTX-2.5 INT8`, `MiniMax H3`, alle Live-Avatar-Laufzeitmodelle sowie eigene LoRAs (`loras/YuE2/**`, `loras/ACE-Step-1.5/**`).
- **Automatischer SHA-256-Downloader (`tools/download_models_v140.py`):** Lädt alle 35 gepinnten v1.4.0-Modelldateien (`tools/workflow_templates/v140/models.json`, inkl. offiziellem ModelScope-Mirror für das auf Hugging Face gated Ideogram 4.6) mit Range-Resume und SHA-256-Prüfung.

---

## 4. ComfyUI `0.49.0`, `VideoHelperSuite`-Fix & Custom-Node-Pflege

- **Frontend-Warnung *„Update ComfyUI-VideoHelperSuite“* behoben:** Neues [`tools/update_cnr_nodes.py`](../tools/update_cnr_nodes.py) (in `update-comfyui-rdna4.ps1` integriert) aktualisierte alle 8 veralteten CNR-Pakete inkl. **`comfyui-videohelpersuite 1.7.8 → 1.7.11`** (V3 `Unbatch(IO.ComfyNode)` mit `MatchType.Template`), `comfyui-kjnodes 1.5.0 → 1.5.6` (inkl. automatischem Windows-Backend-Re-Patch), `comfyui-rmbg 3.6.0`, `comfyui-easy-use 1.4.2`, `comfyui_layerstyle 2.0.44`, `qwen3-tts-comfyui 1.1.0` und `rgthree-comfy`.
- **Eigene Node-Verbesserungen:**
  - `ComfyUI-DaWasteh-Qwen3TTS-LoRA`: Headless-Schutz in `qwen_tts_compat.py` gegen `AttributeError: PromptServer.instance`.
  - `ComfyUI-DaWasteh-H3-MusicVideo`: Sofortiges Schließen des Eltern-Logfile-Handles + Windows-Rundown-Wait in `llm_backend.py` gegen sporadisches `WinError 32`.
  - `ComfyUI-DaWasteh-MingImage`: Ming 0.2 `xyxy`-Bounding-Box-Bypass & `rigging`-Modus.
- **Updater (`update-comfyui-rdna4.ps1`):** `$WorkflowMigrationMap` auf 305 durchgekettete Einträge erweitert (alte v1.1.3-/v1.3.1-/v1.3.5-Dateien werden sauber bereinigt und auf die neuen Kombiworkflows abgebildet).
- **Beispielgalerie (`examples/`):** Auf `v1.4.0` (114 Workflows, 28 Kategorien, 83 mit erhaltenen Beispielmedien + 9 neue v1.4.0-Einträge) aktualisiert.

> **Hinweis zur Live-GPU-Verifikation:** Während der Erstellung dieses Releases lief auf dem Entwicklungsrechner ein ununterbrechbarer GPU-Benchmark (`PandaBench.Cli` / `rustytrace`). Alle statischen Prüfungen (`tools/validate_workflows.py --against-head` mit 0 Fehlern, komplette `pytest`-Testsuite, Schema-Extraktion gegen ComfyUI `0.49.0`, SHA-256-Modellprüfung und Live-Browser-Verifikation der Beispielgalerie) sind abgeschlossen; Live-GPU-Beispielgenerierungen der 9 neuen Workflows folgen separat nach dem Benchmark.
