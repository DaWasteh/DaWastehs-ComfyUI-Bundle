# Kompatibilitäts- und Skript-Audit · v1.4.0

**Prüfdatum:** 19. Dezember 2026  
**Zielsystem:** Windows 11 · Intel Core Ultra 9 285K (24 Threads) · 48 GB RAM · `gpu:0` AMD Radeon AI PRO R9700 (32 GB, `gfx1201`) · `gpu:1` AMD Radeon RX 9070 XT (16 GB, `gfx1201`)

## Geprüfter Softwarestand (`L:\ComfyUI`)

| Komponente | Installierte Version |
|---|---|
| ComfyUI Core | `0.49.0` (Commit `677c36e22`, lokaler RDNA4-`comfy/samplers.py`-Patch intakt) |
| Python | `3.13.13` (`.venv`) |
| PyTorch / ROCm | `2.13.0+rocm10.1.0a20260822` (HIP `7.16.26332`) |
| `comfy-kitchen` | `0.2.44` (HIP-Backend aktiv) |
| `comfy-aimdo` | `0.6.2` |
| `comfyui-frontend-package` | `1.62.3` |
| `comfyui-workflow-templates` | `0.11.142` |
| `comfyui-manager` | `4.6` |
| `transformers` / `peft` / `diffusers` | `4.57.6` / `0.19.1` / `0.38.0` |
| `onnxruntime-directml` | `1.24.4` (`DmlExecutionProvider` aktiv) |
| `protobuf` / `insightface` | `5.29.6` / `1.0.1` |

## 1. CNR-Custom-Node-Updates & Fix für `ComfyUI-VideoHelperSuite`

ComfyUI Frontend `1.62.3` meldete beim Öffnen von Workflows:
> *Update ComfyUI-VideoHelperSuite — This version of Video Helper Suite can disconnect links in the workflow on screen when an Unbatch node in another open workflow changes type.*

**Ursache & Lösung:**
- `comfyui-videohelpersuite` lag noch auf `1.7.8` (altes V1-`Unbatch`).
- Mit dem neuen Werkzeug [`tools/update_cnr_nodes.py`](../tools/update_cnr_nodes.py) (in [`tools/update-comfyui-rdna4.ps1`](../tools/update-comfyui-rdna4.ps1) unter `-IncludeUpstream` integriert) wurden alle **8 veralteten CNR-Pakete** auf `L:\ComfyUI` mit Backup (`_update_backups\cnr-*`) und ohne ungeprüftes `pip install` aktualisiert:
  - `comfyui-videohelpersuite`: `1.7.8 -> 1.7.11` (`class Unbatch(IO.ComfyNode)` mit V3 `IO.MatchType.Template("type")` verifiziert — Warnung behoben)
  - `comfyui-kjnodes`: `1.5.0 -> 1.5.6` (`ComfyUI-KJNodes-WebcamCaptureCV2-Windows-Backend.patch` automatisch sauber neu eingespielt)
  - `comfyui-rmbg`: `3.1.0 -> 3.6.0`
  - `comfyui-easy-use`: `1.3.6 -> 1.4.2`
  - `comfyui_controlnet_aux`: `1.1.5 -> 1.1.6`
  - `comfyui_layerstyle`: `2.0.40 -> 2.0.44`
  - `qwen3-tts-comfyui`: `1.0.7 -> 1.1.0`
  - `rgthree-comfy`: `1.0.2608210019 -> 1.0.2612152349`
- Laufzeit-Pins nach dem Update geprüft: `DmlExecutionProvider=True`, `protobuf==5.29.6`, `transformers==4.57.6`.

## 2. Eigene Custom Nodes (11 Pakete · 71 Nodes)

- Alle 5 Laufzeit-Patches in `ComfyUI-DaWasteh-MultiGPU-Control`, `h3_highres.py` und `peft_compat.py` bleiben unter ComfyUI `0.49.0` signaturkompatibel.
- **`ComfyUI-DaWasteh-Qwen3TTS-LoRA` (`qwen_tts_compat.py`):** Headless-Guard `getattr(PromptServer, "instance", None)` ergänzt (verhindert `AttributeError` bei Offline-Imports; Regressionstest in `tests/test_qwen_tts_compat_v131.py`).
- **`ComfyUI-DaWasteh-H3-MusicVideo` (`llm_backend.py`):** Eltern-Dateihandle auf `dawasteh_llama_server.log` sofort nach `Popen` geschlossen + kurzer Windows-Handle-Rundown-Wait in `stop()` (behebt sporadisches `WinError 32`).
- **`ComfyUI-DaWasteh-MingImage` (`helpers.py`, `nodes.py`):** Upgrade auf **Ming Image 0.2** mit `is_bbox_layer_spec()`/`bbox_layer_count()` (normalisierte `xyxy`-Bounding-Boxen werden 1:1 durchgereicht) und `task="rigging"` (2D-Charakter-Rigging-Zerlegung).

## 3. Workflows (114 Workflows · 28 Kategorien)

- **6 neue 2026-Modellsuiten** aus den offiziellen ComfyUI-`0.49.0`-Templates & -Schemas (`tools/workflow_templates/v140/`) im RODENT-Layout gebaut: ACE Music V1 Flash INT8, RelayVSR 2×/4× INT8, BiRefNet v2 + RMBG 3.0 INT8, Ideogram 4.6 Dev INT8 (T2I & Edit), Ming Image 0.2 Design & Design-Layer INT8, Comfy Tatami + MiniMax H3 Image 2K PBR.
- **33 konsolidierte RODENT-Kombiworkflows** mit faulen `ComfySwitchNode` + `PrimitiveBoolean`-Schaltern (keine `OUTPUT_NODE`-Lecks vor `ComfySwitchNode`, gültige aktive Beispiel-Dateinamen, große >=14-GB-Encoder sicher auf `gpu:0`).
- **LiveAvatar-13** von 41 GB `qwen_image_edit_2511_bf16.safetensors` auf `qwen_image_edit_2511_int8_convrot.safetensors` (~20,5 GB) umgestellt.
- **Statische Validierung & Testsuite:** `tools/validate_workflows.py --against-head` (**0 Fehler**, 114 Dateien, 135 Graphen, 6 443 Nodes, 2 961 Notes, 4 643 Links, 97 Timer) und `pytest -q` (**100 % grün**).

## 4. Speicherplatz-Bereinigung & Verifikation

- [`tools/cleanup_models_v140.py`](../tools/cleanup_models_v140.py) bereinigte **290 veraltete Dateien (~915 GiB)** auf `L:\ComfyUI\ComfyUI\models` nach strenger Keep-Set-Prüfung (0 Überschneidungen mit aktiven Workflows oder privaten LoRAs).
- [`tools/download_models_v140.py`](../tools/download_models_v140.py) lädt alle fehlenden v1.4.0-Modelle mit HTTP-Range-Resume und SHA-256-Prüfung.
- **Hinweis zur GPU-Live-Ausführung:** Zum Zeitpunkt der Veröffentlichung lief auf dem Host ein mehrstündiger Benchmark (`PandaBench.Cli` / `rustytrace`), der nicht unterbrochen werden durfte. Alle Prüfungen (Schema-Abgleich gegen ComfyUI `0.49.0`, `validate_workflows.py`, `pytest`, CNR-Updates, statische/Live-Browser-Prüfung der `examples/`-Galerie) liefen daher strikt CPU-only (`CUDA_VISIBLE_DEVICES=""`, `HIP_VISIBLE_DEVICES=""`); Live-GPU-Testläufe und Beispiel-Generierungen für die 9 neuen Workflows folgen nach Abschluss des Benchmarks.
