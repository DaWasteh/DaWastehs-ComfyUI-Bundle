# Kompatibilitäts- und Skript-Audit · v1.3.5

**Prüfdatum:** 3. Dezember 2026  
**Zielsystem:** Windows 11 · Intel Core Ultra 9 285K (24 Threads) · 48 GB RAM · `gpu:0` AMD Radeon AI PRO R9700 (32 GB, `gfx1201`) · `gpu:1` AMD Radeon RX 9070 XT (16 GB, `gfx1201`)

## Geprüfter Softwarestand (`L:\ComfyUI`)

| Komponente | Installierte Version |
|---|---|
| ComfyUI Core | `0.47.0` (Commit `82994d9cb`, `origin/master` aktuell) |
| Python | `3.13.13` (`.venv`) |
| PyTorch / ROCm | `2.13.0+rocm10.1.0a20260822` (HIP `7.16.26332`) |
| `comfy-kitchen` | `0.2.42` (HIP-Backend aktiv) |
| `comfy-aimdo` | `0.6.0` |
| `comfyui-frontend-package` | `1.60.3` |
| `comfyui-workflow-templates` | `0.11.124` |
| `comfyui-manager` | `4.5` |
| `transformers` / `peft` / `diffusers` | `4.57.6` / `0.19.1` / `0.38.0` |
| `onnxruntime-directml` | `1.24.4` (`DmlExecutionProvider` aktiv) |
| `av` / `protobuf` | `17.1.0` / `5.29.6` |

Der lokale Core-Patch `L:\ComfyUI\multigpu-rdna4-samplers.patch` (`comfy/samplers.py`) greift weiterhin sauber unter ComfyUI `0.47.0`.

## 1. Custom Nodes (11 Pakete · 71 Nodes)

Alle 11 eigenen Custom-Node-Packs wurden gegen eine isolierte ComfyUI-`0.47.0`-Instanz (echtes Dual-GPU-Startprofil, Port 8198, eigene DB/User/Temp/Output; startbereit in 14,1 s) live geladen und über `/object_info` verifiziert:

- **11/11 Pakete ohne Import- oder Registrierungsfehler geladen** (71 registrierte DaWasteh-Nodes; insgesamt 2 925 Nodes, 0 `IMPORT FAILED`).
- **Alle 5 Laufzeit-Patches in `ComfyUI-DaWasteh-MultiGPU-Control` aktiv und signaturkompatibel:**
  - `vram_guard.py`: R9700 auf 28,69 / 31,86 GiB und RX 9070 XT auf 12,77 / 15,92 GiB begrenzt (3 GiB Reserve).
  - `compute_dtype.py`: Upstream-Issue [#16682](https://github.com/Comfy-Org/ComfyUI/issues/16682) weiterhin offen; Patch greift sauber auf `SelectModelDeviceNode._force_supported_compute_dtype`.
  - `readonly_load.py`: `comfy.utils.load_torch_file`, `_TYPES`, `DISABLE_MMAP`, `comfy.memory_management.aimdo_enabled` und `comfy.storage.annotate_state_dict` unverändert; 3 Referenzen gepatcht.
  - `sam3_reload.py`: Upstream-Issue [#16675](https://github.com/Comfy-Org/ComfyUI/issues/16675) weiterhin offen; `SAM3.process_clip_state_dict` unverändert und sauber gepatcht.
  - `splat_inverse.py`: `RenderSplat` / `SplatToMesh` / `TransformSplat` auf ROCm weiter in 32 768er-Chunks.
- **`ComfyUI-DaWasteh-H3-MusicVideo` (`h3_highres.py`):** `install_patches()` gibt `True` zurück (`comfy.ldm.minimax.model` unverändert).
- **`ComfyUI-DaWasteh-Qwen3TTS-LoRA`:** `peft_compat.py` greift sauber (`torchao < 0.16`); `qwen_tts_compat.py` unverändert.

## 2. Workflows (269 Workflows · 33 Kategorien)

- Live-Abgleich aller **269 Workflows** (322 Graphen, 12 153 Nodes, 8 446 Links) gegen `/object_info` von ComfyUI `0.47.0`: **0 fehlende Node-Klassen, 0 Ausgangs- oder Eingangs-Inkompatibilitäten**.
- ComfyUI-`0.47.0`-Änderungen geprüft:
  - `RemoveBackground` (8 Workflows): neues optionales Feld `resolution` (default `None` → native Modellauflösung) ist vollständig rückwärtskompatibel und korrigiert BiRefNet-Normalisierung/Auflösung.
  - `LoadImage`: EXIF-Orientierung korrigiert, rückwärtskompatibel.
  - `ComfyUI-Pixaroma` (`v1.4.267`) und `Comfyui-PlagueKind-Nodes` (`v1.6.10`): keine Schema-Brüche bei den genutzten Nodes.
- Statische Validierung (`tools/validate_workflows.py --against-head`): **0 Fehler**.
- Hinweis aus `v1.3.3`: `MiniMax_FastH3_INT8-Video-Ultimate-Upscale.json` und `MV 5c` (`ULTIMATE`) nutzen seit v1.3.3 `MMH3SplitUpscale` + `MinimaxH3LatentUpscaler3D` aus `Comfyui_Minimax_h3_latent_Upscaler` (Ersatz für das in PlagueKind v1.6.0 entfernte `MMH3UltimateUpscale`).

## 3. Start-, Stop- und Update-Skripte (`L:\ComfyUI`)

| Skript | Prüfung gegen ComfyUI `0.47.0` | Optimierung in v1.3.4 |
|---|---|---|
| `start-MultiGPU.ps1` / `.bat` | `-CheckOnly` bestanden (CLI-Parser + beide HIP-GPUs in richtiger Reihenfolge); automatische `llama-server`-Erkennung findet `b12900_hip_llama.cpp` | Banner auf `v1.3.4`, Kopfkommentare auf `0.47.0` / Frontend `1.60.3` aktualisiert; Performance-Defaults unverändert |
| `start-R9700.ps1` / `start-R9700AIPro.bat` | `-CheckOnly` bestanden; GPU `0` = R9700 | Torch-Preflight prüft gezielt `R9700`, nutzt `-B` und bricht bei `-CheckOnly` sauber mit Fehler statt `pause` ab (Solo-Profil unverändert) |
| `start-9070XT.ps1` / `start-RX9070XT.bat` | `-CheckOnly` bestanden; GPU `0` (HIP `1`) = RX 9070 XT | Torch-Preflight prüft gezielt `9070 XT`, nutzt `-B` und bricht bei `-CheckOnly` sauber mit Fehler statt `pause` ab (Solo-Profil unverändert) |
| `stop-R9700.ps1/.bat`, `stop-9070XT.ps1/.bat` | Prozessprüfung passt exakt zum `windows_comfy_launcher.py`-Kommando | keine Änderung nötig |
| `scripts/windows_comfy_launcher.py` | Isoliertes `--temp-directory` und `SIGBREAK`-Bootstrap intakt | räumt den selbst angelegten `tmp/comfyui-<port>-<pid>`-Ordner beim Beenden automatisch auf (verhindert das Ansammeln leerer Temp-Ordner) |
| `update-comfyui-rdna4.ps1` / `.bat` | `pip check` zeigt nur die zwei dokumentierten Absichts-Pins (`onnxruntime-directml` statt `onnxruntime`, `protobuf 5.29.6` für `insightface`/`onnx`) | 1) NTFS-Case-Only-Renames (z. B. 7 kleingeschriebene `FLUX*`-Dateien) werden jetzt per Zwei-Schritt-Rename exakt umbenannt; 2) `git cat-file --batch` im Sync und Validator statt ~1 200 einzelner `git`-Prozesse; 3) Migrationsbericht prüft exakt case-sensitiv und loggt nur tatsächlich noch vorhandene Altdateien statt 422 Zeilen Log-Spam |

Hinweis zu `--disable-dynamic-vram` und A/B-Messung (`v1.3.5`, 3. Dezember 2026): Der A/B-Test gegen `comfy-aimdo 0.6.0` (inkl. Auto-`fast_disk=True`) unter ComfyUI `0.47.0` bestätigt das statische Profil `v0.9.8` klar: DynamicVRAM verliert bei Z-Image Turbo kalt (`42,1 s -> 116,0–121,8 s`, davon `62–70 s` in `Model Initializing`) und ACE-Step warm (`40,6 s -> 146,7 s`) massiv und läuft mit Pinned Memory + `--async-offload 2` bei ACE-Step/WAN 2.2 in Timeouts. Natives `MultiGPU CFG Split` (`MultiGPU_WorkUnits`, 2 GPUs mit `multigpu-rdna4-samplers.patch`) funktioniert stabil und beschleunigt kompakte CFG>1-Workflows (SDXL warm `8,44 s -> 6,98 s`, −17,3 %).

### Änderungen in `v1.3.5`
- **`tools/update-comfyui-rdna4.ps1`:** Behebt einen .NET-Framework-/PowerShell-5.1-Bug unter `chcp 65001` (gesetzt durch `update-comfyui-rdna4.bat`), bei dem `Process.Start` über `Console.InputEncoding` eine UTF-8-BOM (`EF BB BF`) in `git cat-file --batch` schrieb und das erste Objekt als `missing` fehlschlagen ließ (inkl. Regressionstest in `tests/test_incremental_update_runtime.py`). Ergänzt außerdem `-c core.quotepath=false` beim `git ls-tree` im Python-Validator.
- **FLUX.1-Workflows (9 Dateien + `examples/` + Builder):** Konsistent von unskaliertem `T5/t5xxl_fp8_e4m3fn.safetensors` auf das skalierte `T5/t5xxl_fp8_e4m3fn_scaled.safetensors` umgestellt.
