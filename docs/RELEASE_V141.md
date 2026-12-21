# Release v1.4.1 – Vollständige Live-Verifikation aller 114 Workflows & ComfyUI 0.49.0 / CNR / ROCm-Fixes

Dieses Wartungs-Release bringt die Ergebnisse der **vollständigen Live-Verifikation aller 114 Workflows** auf dem echten RDNA-4-Dual-GPU-System (`AMD Radeon AI PRO R9700 32 GB` + `AMD Radeon RX 9070 XT 16 GB`, ComfyUI `0.49.0`, Frontend `1.62.3`, PyTorch `2.13.0+rocm10.1`, HIP `7.16`) zurück ins Bundle.

## Live-Verifikation auf einen Blick

- **Graph- & Schalter-Audit im Live-Frontend `1.62.3`:** `114 / 114` Workflows geladen (`0` `IMPORT FAILED` Custom Nodes, `0` `VideoHelperSuite`-Warnungen), alle `61` `PrimitiveBoolean`-Schalterzweige geprüft.
- **9 neue v1.4.0-Workflows (alle 17 Schalter-Branches):** `17 / 17` live grün (`ACE Music V1 Flash`, `RelayVSR 2×/4×`, `BiRefNet v2 + RMBG 3.0`, `Ideogram 4.6 T2I & Edit`, `Ming Image 0.2 Design / RGBA / Edit / Layers`, `Comfy Tatami PBR`).
- **34 konsolidierte RODENT-Kombiworkflows + `LiveAvatar-13 INT8` (alle 53 Branches):** `53 / 53` live grün.
- **59 weitere ausführbare Workflows:** `59 / 59` live grün (inkl. Video-Upscaling, LoRA-Trainings, 3D-Meshes, Music Video MV 2 mit `WAN 2.2`-Upscale, Talking Video, TTS-Dialoge).
- **12 Hardware-/Webcam-/Mikrofon-/Cloud-Workflows (`LiveAvatar` / `RVC`):** Dual-GPU-Komponenten-Smoke-Test `3 / 3` grün (`FaceSwapEngine` DirectML parallel auf `R9700` + `RX 9070 XT` in `185–193 ms`, `LivePortrait FP16` auf `R9700`, `RVC`/Preflight mit `DmlExecutionProvider`).
- **Gesamt:** **`129 / 129` Live-Workflow-Läufe + `3 / 3` Hardware-Komponententests ohne Fehler bestanden.**

## 7 live gefundene & behobene Bugs

1. **ComfyUI Frontend `1.62.3` `widgets_values_named`-Override (9 Workflows):**
   ComfyUI Frontend `1.62+` bevorzugt ein veraltetes `widgets_values_named`-Feld gegenüber `widgets_values`, wodurch Modell-Unterordner auf 6 neuen v1.4.0-Workflows verloren gingen und `TRELLIS2_INT8` sowie `Pixal3D_MultiView_INT8` still falsche Checkpoints luden. `widgets_values_named` wird nun in allen Buildern und in `tools/migrate_workflows_v092.py` deterministisch entfernt (`tests/test_v140_bundle.py` schützt vor Regressionen).
2. **`comfyui-rmbg 3.6.0` `RMBG`-Widget-Shift (`9 → 10`, 4 Workflows):**
   Upstream fügte `unload_model` (`BOOLEAN`, Standard `False`) an Index `7` direkt vor `background` (`Alpha` / `Color`) ein, wodurch `#222222` ins `background`-Dropdown rutschte. Behoben in `Image-Combiner`, `Image-Blend`, `LiveAvatar-02-RMBG-Transparency` und `LiveAvatar-15-Local-High-Realism-VRM` (inkl. Release-Template).
3. **`qwen3-tts-comfyui 1.1.0` `FB_Qwen3TTSVoiceClone`-Widget-Shift (`17 → 18`) & Speaker-Defaults:**
   Upstream fügte `instruct` (`STRING`, Standard `""`) an Index `14` vor `attention` ein; außerdem referenzierten `FB_Qwen3TTSLoadSpeaker`-Nodes noch `Basti_Ref_Audio.wav`. Behoben in `Qwen3_TTS_1_7B_Base_BF16-VoiceClone-Text-to-Speech.json` und `Qwen3_TTS_1_7B_Base_BF16-Voices+Script-to-Dialogue.json` (`Male.wav` / `Female.wav`).
4. **`Qwen_Image_2_1_BF16+AnyAngle-Image-to-Camera-Angle.json` Out-of-the-Box-Validierung:**
   `AnyAngleStudioT8.VALIDATE_INPUTS` blockierte die Ausführung auch im inaktiven Switch-Zweig ohne vorheriges Studio-Snapshot. Der Kombiworkflow startet nun standardmäßig mit `SCHALTER = True` (`GUIDE-LORA`) und stummgeschaltetem `AnyAngleStudioT8` (`mode = 2`, per `Strg+M` + *Open Studio → Apply* aktivierbar); beide Modi wurden live verifiziert.
5. **`MOSS_TTS_V1_5_BF16-Text+Voice-to-Speech.json` fehlender Modell-Link (+1 Link):**
   `MossTTSContinueSpeech` verwendet den Port-Typ `MOSSTTS_MODEL` (ohne Unterstrich), weshalb `mosstts_model` beim Konsolidieren unverdrahtet blieb. In `tools/build_v140_consolidated.py` korrigiert (`4643 → 4644` Links); beide Zweige (`Voice Clone` & `Continue Speech`) live verifiziert.
6. **`WAN22_I2V_14B_FP8+LightX2V-Text+Image-to-Video.json` `VAEDecode` → `VAEDecodeTiled`:**
   Bei `1280×720×81` lief das ungekachelte `VAEDecode[15]` neben dem residenten 14B-UNET in den VRAM-Guard (`28,69 GiB`). Analog zu `WAN22 5B` (`v1.3.1`) dekodiert Node `15` nun mit `VAEDecodeTiled` (`[512, 64, 64, 8]`) und läuft sauber durch (`159,7 s`).
7. **ComfyUI `0.49.0` ROCm-Regression in `comfy.ldm.seedvr.vae._ck_eligible` (`seedvr_rocm.py`):**
   ComfyUI `0.49.0` aktivierte für `x.is_cuda` (unter ROCm ebenfalls `True`) den CUDA/cuDNN-`channels_last_3d`-Pfad `_ck_buffered`, der `memory_limit_conv` umgeht und unter MIOpen `18,83 GiB` am Stück für eine einzige 3D-Faltung anforderte (OOM auf `SeedVR2`). Das neue Startup-Modul `custom_nodes/ComfyUI-DaWasteh-MultiGPU-Control/seedvr_rocm.py` (abschaltbar via `DAWASTEH_SEEDVR_ROCM_FIX=0`) deaktiviert `_ck_eligible` auf HIP/ROCm und stellt das reguläre `memory_limit_conv`-Chunking wieder her — `SeedVR2_3B_INT8-Video-Upscale.json` lief danach in **`7,2 s`** ohne OOM durch.

## Code-Hygiene (`fallow`)

- `.fallowrc.json` mit den realen ComfyUI-Web-/Frontend-/Galerie-Entrypoints sowie Ausschluss kompilierter/vendorter Bundles (`web/vrm-app/**`, `examples/assets/vendor/**`, `examples/assets/gallery-data.js`) angelegt und `.fallow/` in `.gitignore` ergänzt.
- Top-Komplexitäts-Hotspot `draw()` in `examples/assets/app.js` sauber in kleine Render-Helfer zerlegt.
- Ergebnis `fallow`: **`0,0 %` Dead Files, `0,0 %` Dead Exports, `0` ungelöste Imports, `0` Duplikate, Maintainability Index `88,0` (vorher `59,9`)**.
