# DaWastehs ComfyUI-Bundle · v1.4.2

Kuratierte, lokal getestete ComfyUI-Workflows, Custom Nodes und RDNA4-Start-/Update-Skripte für Windows 11 mit **AMD Radeon AI PRO R9700 (32 GB)** und **AMD Radeon RX 9070 XT (16 GB)** unter PyTorch/ROCm.

**Beispielgalerie (GitHub Pages):** <https://dawasteh.github.io/DaWastehs-ComfyUI-Bundle/> — Quellen unter [`examples/`](examples/README.md) (114 konsolidierte RODENT-Workflows in 28 Kategorien mit Beispielen, kopierbaren Prompts, Laufzeiten und RAM-/VRAM-Werten).

## Geprüfter Stand · v1.4.2

- **ComfyUI Core:** `0.49.0` (Commit `677c36e22`, lokaler RDNA4-`comfy/samplers.py`-Patch intakt)
- **Stack:** Python `3.13.13`, PyTorch `2.13.0+rocm10.1.0a20260822` (HIP `7.16.26332`), `comfy-kitchen 0.2.44`, `comfy-aimdo 0.6.2`, Frontend `1.62.3`, `comfyui-workflow-templates 0.11.142`, `comfyui-manager 4.6`
- **6 neue 2026-Modellsuiten:**
  1. **ACE Music V1 Flash (INT8)** — `Music Generation/ACE_Music_V1_Flash_INT8-Tags+Lyrics-to-Song.json` (Auto-ABC vs. eigene Partitur per Lazy-Schalter)
  2. **RelayVSR 2× & 4× (INT8)** — `Video Upscaling/RelayVSR_INT8-Video-Upscale-2x-4x.json` (nativer 2×-LightX2V / 4×-Video-Upscale + Clip-Zuschnitt per Lazy-Schalter)
  3. **BiRefNet v2 + RMBG 3.0 (INT8)** — `Image Utilities/BiRefNet_V2+RMBG3_INT8-Background-Remover.json` (Alpha-Freisteller & prompt-gesteuertes RMBG 3.0 per Lazy-Schalter)
  4. **Ideogram 4.6 Dev (INT8)** — `Text to Image/Ideogram_4_6_INT8-Text-to-Image.json` & `Image Editing/Ideogram_4_6_INT8-Image-Edit.json` (inkl. Magic-Prompt-LoRA- & Snapback-Schalter)
  5. **Ming Image 0.2 Design & Design-Layer (INT8)** — `Text to Image/Ming_Image_0_2_Design_INT8-Text-to-Image+RGBA.json`, `Image Editing/Ming_Image_0_2_Design_INT8-Image-Edit.json`, `Image Utilities/Ming_Image_0_2_Design_Layer_INT8-Image-to-Layers.json` (inkl. `xyxy`-BBox-Bypass & 2D-Rigging-Zerlegung in `ComfyUI-DaWasteh-MingImage`)
  6. **Comfy Tatami + MiniMax H3 Image 2K (INT8)** — `Game Development/Comfy_Tatami_INT8-Text-or-Image-to-Seamless-PBR-Material.json` (5 nahtlose PBR-Maps aus Bild oder Text)
- **Konsolidierung & Entmüllung (`269 -> 114` Workflows in `28` Kategorien):**
  - Veraltete Modellgenerationen (SDXL/SD2.1/SD1.5-Standalone, FLUX.1, FLUX.2 Dev 32B, LTX-2.3, YuE 1 7B, Ming 0.1, Ideogram 4.0, Boogu, Anima, LongCat, Kandinsky 5, Bernini-R, Cosmos Predict2, Krea-2 Raw BF16, Stable Audio 3 FP32, SDMatte, alte Qwen-Edit-2509-FP8/2511-BF16) sowie `Pixaroma Node Demos` entfernt; **~915 GiB** Speicherplatz auf `L:\ComfyUI\ComfyUI\models` freigeräumt (`tools/cleanup_models_v140.py`).
  - Gleichartige Modell-Workflows wurden zu **33 übersichtlichen RODENT-Kombiworkflows** mit faulen `ComfySwitchNode`-Schaltern vereint (u. a. YuE2 INT8, Qwen Image 2.1, LTX-2.5 INT8, FLUX.2 Klein 9B Multi-Edit & Pixaroma Canvas Studio, ACE-Step 1.5, HeartMuLa, Stable Audio 3 INT8, Krea-2 Turbo, Z-Image, MiniMax H3 & FastH3, Pixal3D, TRELLIS 2, Mira-Scene, Gemma 4 Multimodal, Qwen3-TTS, MOSS-TTS).
  - `LiveAvatar-13` wurde von 41 GB BF16 auf `Qwen\qwen_image_edit_2511_int8_convrot.safetensors` (~20,5 GB) umgestellt.
- **Custom Nodes & `VideoHelperSuite`-Fix:**
  - `tools/update_cnr_nodes.py` aktualisiert Comfy-Registry-Packs (CNR) inkl. Backup und automatischem Re-Patching (`ComfyUI-KJNodes`); in `tools/update-comfyui-rdna4.ps1` integriert.
  - `ComfyUI-VideoHelperSuite` auf **`1.7.11`** aktualisiert (V3 `Unbatch(IO.ComfyNode)` mit `IO.MatchType.Template` — behebt die Frontend-Warnung *„Update ComfyUI-VideoHelperSuite“*).
  - Eigene Fixes in `ComfyUI-DaWasteh-Qwen3TTS-LoRA` (Headless-`PromptServer.instance`-Guard), `ComfyUI-DaWasteh-H3-MusicVideo` (Windows-Logfile-Handle-Cleanup gegen `WinError 32`) und `ComfyUI-DaWasteh-MingImage` (Ming 0.2 `xyxy` + `rigging`).
- **Release Notes & Audit:** [`docs/RELEASE_V142.md`](docs/RELEASE_V142.md) · [`docs/RELEASE_V141.md`](docs/RELEASE_V141.md) · [`docs/RELEASE_V140.md`](docs/RELEASE_V140.md) · [`docs/COMPATIBILITY_AUDIT.md`](docs/COMPATIBILITY_AUDIT.md).

## Start & Update (`L:\ComfyUI`)

Die versionierten Skripte liegen unter `tools/` und werden vom Updater mit Hash-Prüfung, Backup und Schutz eigener Änderungen nach `L:\ComfyUI\` verteilt:

```powershell
# Starten (Dual-GPU: gpu:0 = R9700, gpu:1 = RX 9070 XT, Port 8188)
L:\ComfyUI\start-MultiGPU.bat
L:\ComfyUI\start-MultiGPU.ps1 -CheckOnly        # CLI- & GPU-Preflight ohne Serverstart

# Update (ComfyUI-Core, externe GitHub- & CNR-Nodes, Bundle-Workflows/-Nodes/-Launcher, pip/ROCm)
L:\ComfyUI\update-comfyui-rdna4.bat
L:\ComfyUI\update-comfyui-rdna4.ps1 -DryRun
L:\ComfyUI\update-comfyui-rdna4.ps1 -SkipUpstream -SkipDependencies
L:\ComfyUI\update-comfyui-rdna4.ps1 -RestoreFrom "L:\ComfyUI\_update_backups\<Zeitstempel>"

# Neue v1.4.0-Modelle laden & per SHA-256 pruefen / alte Modelle sicher bereinigen
L:\ComfyUI\.venv\Scripts\python.exe -B tools/cleanup_models_v140.py           # Trockenlauf
L:\ComfyUI\.venv\Scripts\python.exe -B tools/download_models_v140.py --apply  # 35 SHA-256-gepinnte Modelle
```

**Aktives RDNA4-Profil (`start-MultiGPU.ps1`, Performance-Profil v0.9.8):**

- `HIP_VISIBLE_DEVICES=0,1` + `CUDA_VISIBLE_DEVICES=0,1` + `--default-device 0` (verhindert Single-GPU-Zwang unter Windows)
- `TORCH_BLAS_PREFER_HIPBLASLT=1`, `--use-pytorch-cross-attention` (AOTriton SDPA), `--cache-ram`, `--reserve-vram 4`
- `--disable-dynamic-vram`, `--disable-async-offload`, `--disable-pinned-memory` (statischer Loader; schützt den 48-GB-Host vor Paging/Hängern)
- **VRAM-Guard aktiv** (`DAWASTEH_VRAM_GUARD=1`, 3 GiB Reserve je GPU): verhindert stilles Windows/WDDM-Spilling in den Host-RAM und erzwingt sauberes `torch.OutOfMemoryError`
- **Externer Prompt-LLM (`Qwen3.8 27B IQ4_XS`):** `start-MultiGPU.ps1` findet automatisch das neueste `b<Build>_hip_llama.cpp\build\bin\llama-server.exe` unter `L:\LAB\ai-local` und startet den Server auf `gpu:1` nur während des Schreibens (genutzt von MV 2, Ming Image 0.2 und dem Bild-Prompt-Enhancer).

Vor echten Updates alle ComfyUI-Instanzen sauber beenden (`Strg+C` oder `stop-R9700.bat` / `stop-9070XT.bat`). Details zu Flags, Solo-Startern und Dual-GPU-Platzierung: [`docs/DUAL_GPU_WORKFLOWS.md`](docs/DUAL_GPU_WORKFLOWS.md) und [`docs/COMPATIBILITY_AUDIT.md`](docs/COMPATIBILITY_AUDIT.md).

## Eigene Custom Nodes (11 Pakete · 71 Nodes)

| Paket | Zweck | Dokumentation |
|---|---|---|
| `ComfyUI-DaWasteh-MultiGPU-Control` | Zentrale GPU-Dropdowns (`DaWMultiGPUDeviceControl`), Adaptive Load Image/Video sowie 8 RDNA4-/Core-Laufzeit-Fixes (VRAM-Guard, Read-only-Safetensors, `SelectModelDevice`-Compute-Dtype [#16682](https://github.com/Comfy-Org/ComfyUI/issues/16682), SAM3-Reload [#16675](https://github.com/Comfy-Org/ComfyUI/issues/16675), Render-Splat-Chunking, SeedVR2-VAE-ROCm-Fix, `comfy-kitchen` Cross-GPU-HIP-Gerätekontext, `SelectCLIPDevice`-Sync & Leak-Fix) | [README](custom_nodes/ComfyUI-DaWasteh-MultiGPU-Control/README.md) |
| `ComfyUI-DaWasteh-H3-MusicVideo` | FastH3 Song → Musikvideo (Planer, Whisper-Timing, Qwen3.8-Prompt-Writer, Szenen-Prüfung MV 5b, optionaler Upscale MV 5c) + Video-Upscaling-Rahmen (VU 1–4, MultiDiffusion-Kacheln, Read-only-Loader) | [README](custom_nodes/ComfyUI-DaWasteh-H3-MusicVideo/README.md) |
| `ComfyUI-DaWasteh-H3-AutoLength` | Audio-/Referenzvideo-Längenberechnung auf das MiniMax-H3-Raster (`17k+5`) und verlustfreies Original-Audio-Muxing | [README](custom_nodes/ComfyUI-DaWasteh-H3-AutoLength/README.md) |
| `ComfyUI-DaWasteh-LiveAvatar` | Browser-VRM-Full-Body-Avatar, DirectML-Live-Face-/Person-Swap (Spout/OBS), Cached OpenPose, RVC-Live-Voice-Launcher, VRM-Texture-Creator | [README](custom_nodes/ComfyUI-DaWasteh-LiveAvatar/README.md) · [Anleitung](LIVE_AVATAR_ANLEITUNG.md) |
| `ComfyUI-DaWasteh-MingImage` | Ming Image 0.2 Design & Design-Layer: offizielle Buckets, Qwen3.8-Prompt-Rewriter (inkl. `xyxy`-BBox-Bypass & `rigging`), Layer-Split, Alpha-Fallback | [README](custom_nodes/ComfyUI-DaWasteh-MingImage/README.md) |
| `ComfyUI-DaWasteh-MiraScene` | Foto → bearbeitbare 3D-Szene (SAM3-Masken, Mira-CCM, objektweises TRELLIS.2, Boden-/Schwerkraft-Platzierung, GLB-Export) | [README](custom_nodes/ComfyUI-DaWasteh-MiraScene/README.md) |
| `ComfyUI-DaWasteh-PromptEnhancer` | Entwurf → fertiger Bild-Prompt via Qwen3.8 27B (Fließtext, Text im Bild, Tags, Bearbeiten, optionales Bild) | [README](custom_nodes/ComfyUI-DaWasteh-PromptEnhancer/README.md) |
| `ComfyUI-DaWasteh-VisionTools` | SDPose-3:4-Personenrahmen, robuster Video-Batch-Loader, Masken-Wächter (`DaWRequireMask`), 16-Bit-Tiefenexport | [README](custom_nodes/ComfyUI-DaWasteh-VisionTools/README.md) |
| `ComfyUI-DaWasteh-GamePhysics` | CPU-Collision-Proxy (`ConvexPolygonShape3D` für Godot) und Frame-only-Video-Adapter | [README](custom_nodes/ComfyUI-DaWasteh-GamePhysics/README.md) |
| `ComfyUI-DaWasteh-AutoSongwriter` | Genre-Selector-Profile (BPM, Tonart, Sprache, Stilrichtung) für ACE-Step / HeartMuLa | [README](custom_nodes/ComfyUI-DaWasteh-AutoSongwriter/README.md) |
| `ComfyUI-DaWasteh-Qwen3TTS-LoRA` | PEFT-Voice-LoRA-Training & Inferenz für Qwen3-TTS sowie `peft_compat` / `qwen_tts_compat` | [README](custom_nodes/ComfyUI-DaWasteh-Qwen3TTS-LoRA/README.md) |

## Workflow-Übersicht (114 Workflows · 28 Kategorien)

| Kategorie | Anzahl | Schwerpunkt |
|---|---:|---|
| `Live Avatar` | 17 | Browser-VRM (06), DirectML Live Face/Person Swap (16/17), LivePortrait/Spout (03–05, 12), Buffered AI Mirror (07/11), VRM-Creator & INT8-Turnaround (08–09, 13–15) |
| `Image Utilities` | 10 | **BiRefNet v2 + RMBG 3.0 INT8 (Kombi)**, **Ming Image 0.2 Design-Layer**, Image Combiner (RMBG-2.0 & BiRefNet v2), Image Filters (Kombi), LaMa, Blend, Compare, Scale, Stitch, Transform |
| `Image Editing` | 8 | **Ideogram 4.6 Dev Edit**, **Ming Image 0.2 Design Edit**, Qwen Image 2.1 (Multi-Image Edit, Background Remover, AnyAngle Kombi & 4-Winkel), FLUX.2 Klein 9B (Multi-Image Edit 1–4 & Pixaroma Canvas Studio) |
| `Voice Design` | 8 | Qwen3-TTS (VoiceClone Kombi, VoiceDesign Kombi, CustomVoice, Dialoge, LoRA-Live), MOSS-TTS v1.5 (Kombi), DirectML-RVC Live-Mikrofon |
| `Music Generation` | 7 | **ACE Music V1 Flash INT8**, ACE-Step 1.5 XL SFT (Kombi), HeartMuLa 3B (Kombi), MiniMax Music 3, Stable Audio 3 INT8 (Kombi), YuE2 3B INT8 (Kombi, privat) & YuE2 BF16+LoRA |
| `Prompt Tools` | 7 | Pixaroma Prompt Multi & Pack (Kombi), Prompt Stack, Find & Replace, Read Prompt, Text Overlay, XY-Plot |
| `Text to Image` | 7 | **Ideogram 4.6 Dev INT8**, **Ming Image 0.2 Design & RGBA (Kombi)**, Qwen Image 2.1, FLUX.2 Klein 9B & 4B (Kombi), Krea 2 Turbo FP8 (Kombi), Z-Image BF16 (Kombi) |
| `Game Development` | 6 | **Comfy Tatami + MiniMax H3 Image PBR (Kombi)**, Pixal3D & TRELLIS 2 PBR+Collision (Kombi), Pixal3D MultiView, Hunyuan3D Low-Poly, FLUX.2 PS1-Texturen |
| `LoRA Generation` | 5 | Bild-LoRAs (Z-Image Base, FLUX.2 Klein Base 4B), ACE-Step 1.5 Voice-LoRA, Qwen3-TTS Voice-LoRA, YuE2 Stil-LoRA (privat) |
| `Reference to Video` | 5 | FastH3 Song → Musikvideo (One-Click mit Review & Upscale), MiniMax H3 FL2VA, Ref2VA All-Refs, Image+Audio, Image+Video (Ton neu/Original Kombi) |
| `Prompt Enhancer` | 4 | Qwen3.8 27B Bild-Prompt-Enhancer, Gemma 4 E4B Multimodal (5-in-1 Kombi), Qwen3.5 4B Text/Bild (Kombi) & MiniMax H3/Music 3 (Kombi) |
| `Video Upscaling` | 4 | **RelayVSR 2× & 4× INT8 (Kombi)**, MiniMax FastH3 Latent & Ultimate (Kombi), SeedVR2 3B INT8, WAN 2.2 Low-Noise |
| `Text+Image to Video` | 3 | LTX-2.5 22B INT8 (I2V & First+Last-Frame Kombi), WAN 2.2 I2V 14B FP8+LightX2V, WAN 2.2 TI2V 5B |
| `Zweier-Kategorien (8 × 2)` | 16 | Audio to Video (2), Batch Processing (2), Character Animation (WAN 2.1 SCAIL2 Kombi + WanAnimate2), Image Inpainting (Qwen 2.1 + FLUX.2 Klein 9B Kombi), Image Upscaling (NMKD+Bicubic Kombi + Z-Image Tiled), Image to 3D-Mesh (Mira-Scene Kombi + Hunyuan3D), Pose & Depth (DepthAnything 3 + SDPose Kombi), Text to Video (LTX-2.5 + WAN 2.2) |
| `Einzelkategorien (7 × 1)` | 7 | Audio to Image, Controlled Video (WAN 2.2 Fun Control), Image Fusion (Krea 2), Image Outpainting (FLUX.2 Klein 9B), Talking Video (InfiniteTalk), Video to Audio (MMAudio), Vocal Separation (MelBand-RoFormer) |

## Benennung & Migration

Alle Modell-Workflows folgen dem Schema `<Modell>[_<Variante>]_<Quant>[+<Hilfsmodell>]-<Eingabe>-to-<Ausgabe>[-<Zweck>].json`.
Die vollständige Zuordnung aller Konsolidierungen und entfernten Altdateien steht in [`tools/workflow_migration_v140.json`](tools/workflow_migration_v140.json) (historische v1.3.1-Renames in [`tools/workflow_renames_v131.json`](tools/workflow_renames_v131.json)) und wird vom Updater automatisch bereinigt bzw. durchgekettet.

## Lokale Patches & Umgebungshinweise

- **ComfyUI-Core (`L:\ComfyUI\multigpu-rdna4-samplers.patch`):** Konservative HIP-Synchronisierung in `comfy/samplers.py` für nicht-NVIDIA-MultiGPU-Samplings; `git pull --ff-only --autostash` erhält den Patch bei Core-Updates.
- **CNR-Custom-Node-Updater (`tools/update_cnr_nodes.py`):** Aktualisiert Comfy-Registry-Pakete automatisch auf den neuesten Stand (inkl. Backup unter `_update_backups\cnr-*` und automatischem Re-Apply von `ComfyUI-KJNodes-WebcamCaptureCV2-Windows-Backend.patch`).
- **YuE & HeartMuLa (`tools/patches/`):**
  - `ComfyUI_YuE-Windows-RDNA4-longform-ICL.patch` (SDPA statt Flash-Attention, 5–600 s Tokenplanung)
  - `ComfyUI_YuE-Windows-long-genre-filenames.patch` (kürzt lange Genre-Dateinamen auf 60 Zeichen gegen Windows `OSError 22`)
  - `ComfyUI-HeartMuLa-600s-context.patch` (600 s Kontextplanung)
- **LivePortrait & KJNodes (`tools/patches/`):**
  - `ComfyUI-LivePortraitKJ-PyTorch-2.6-verified-landmark-load.patch` (SHA-256-geprüftes TorchScript-Landmark-Modell für PyTorch 2.6+)
  - `ComfyUI-KJNodes-WebcamCaptureCV2-Windows-Backend.patch` (explizite DirectShow-/MSMF-Wahl)
- **Abhängigkeits-Pins im Updater:** `qwen3-tts-constraints.txt` (`transformers==4.57.6`, `huggingface-hub==0.36.2`), danach `onnxruntime-directml>=1.24.4` (Last Writer Wins für `DmlExecutionProvider`), zuletzt `protobuf==5.29.6`, `ml_dtypes==0.6.0`, `insightface==1.0.1` (`--no-deps`).
- **Pixaroma Prompt-Bibliothek:** `prompt-libraries/DaWasteh-Pixaroma-Prompt-Library.json` (Import im Pixaroma-Tags-Editor oder via `python tools/install_pixaroma_prompt_library.py`).

## Dokumentation

Vollständiger Index aller Guides und Referenzen: [`docs/README.md`](docs/README.md).

- **Release & Audit:** [`docs/RELEASE_V140.md`](docs/RELEASE_V140.md) · [`docs/COMPATIBILITY_AUDIT.md`](docs/COMPATIBILITY_AUDIT.md) · [`docs/DUAL_GPU_WORKFLOWS.md`](docs/DUAL_GPU_WORKFLOWS.md) · [`docs/EXAMPLES_GALLERY_V131.md`](docs/EXAMPLES_GALLERY_V131.md) · [`performance/rdna4/REPORT.md`](performance/rdna4/REPORT.md)
- **Bild & Editing:** [`docs/ANYANGLE_LANPAINT_V132.md`](docs/ANYANGLE_LANPAINT_V132.md) · [`docs/PROMPT_ENHANCER_V130.md`](docs/PROMPT_ENHANCER_V130.md) · [`docs/MING_IMAGE_V129.md`](docs/MING_IMAGE_V129.md) · [`docs/QWEN_IMAGE21_V121.md`](docs/QWEN_IMAGE21_V121.md) · [`docs/QWEN_IMAGE21_INPAINT_V128.md`](docs/QWEN_IMAGE21_INPAINT_V128.md) · [`docs/POSE_DEPTH_V128.md`](docs/POSE_DEPTH_V128.md)
- **Video, Musikvideo & Upscaling:** [`docs/H3_MUSIC_VIDEO_V122.md`](docs/H3_MUSIC_VIDEO_V122.md) · [`docs/VIDEO_UPSCALE_V123.md`](docs/VIDEO_UPSCALE_V123.md) · [`docs/VIDEO_UPSCALE_WAN_V126.md`](docs/VIDEO_UPSCALE_WAN_V126.md) · [`docs/MINIMAX_H3_AUDIO_V113.md`](docs/MINIMAX_H3_AUDIO_V113.md)
- **3D & Game Assets:** [`docs/MIRA_SCENE_V129.md`](docs/MIRA_SCENE_V129.md) · [`docs/PIXAL3D_GAME_ASSETS_V097.md`](docs/PIXAL3D_GAME_ASSETS_V097.md) · [`docs/GODOT_GAME_ASSET_START.md`](docs/GODOT_GAME_ASSET_START.md) · [`docs/MODEL_WORKFLOWS_V118.md`](docs/MODEL_WORKFLOWS_V118.md)
- **Musik & Stimme:** [`docs/MINIMAX_MUSIC3.md`](docs/MINIMAX_MUSIC3.md) · [`docs/YUE2_LORA_V119.md`](docs/YUE2_LORA_V119.md) · [`docs/YUE2_RELIABILITY_V120.md`](docs/YUE2_RELIABILITY_V120.md) · [`docs/LIVE_VOICE_SWAP_V095.md`](docs/LIVE_VOICE_SWAP_V095.md)
- **Live Avatar:** [`LIVE_AVATAR_ANLEITUNG.md`](LIVE_AVATAR_ANLEITUNG.md) · [`docs/LIVE_PERSON_SWAP_V100.md`](docs/LIVE_PERSON_SWAP_V100.md) · [`docs/LIVE_FACE_SWAP_V099.md`](docs/LIVE_FACE_SWAP_V099.md)

## Prüfung & Tests

```powershell
L:\ComfyUI\.venv\Scripts\python.exe -B tools/validate_workflows.py --against-head
L:\ComfyUI\.venv\Scripts\python.exe -B -m pytest -q
L:\ComfyUI\start-MultiGPU.ps1 -CheckOnly
```
