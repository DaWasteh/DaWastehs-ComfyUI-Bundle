# Start-/Update-Audit · Sync- und Sicherheitsarchitektur (v1.1.7)

> **Aktueller Stand (`v1.3.4`, ComfyUI `0.47.0`):** [`COMPATIBILITY_AUDIT.md`](COMPATIBILITY_AUDIT.md). Dieses Dokument beschreibt die in `v1.1.7` eingeführte Sicherheits- und Sync-Architektur von Starter und Updater.

## Grundlagen des RDNA4-Profils (`start-MultiGPU.ps1`)

Basis: Windows 11, Intel Core Ultra 9 285K (24 Threads), 48 GB Host-RAM, `gpu:0` AMD Radeon AI PRO R9700 (32 GB, `gfx1201`), `gpu:1` AMD Radeon RX 9070 XT (16 GB, `gfx1201`). Historische A/B-Messwerte: [`performance/rdna4/REPORT.md`](../performance/rdna4/REPORT.md).

| Einstellung | Grund |
|---|---|
| Beide HIP-Geräte, `--default-device 0` | Verhindert den Windows-Single-GPU-Zwang von ComfyUI; GPU-Reihenfolge wird beim Start geprüft. |
| hipBLASLt, `--use-pytorch-cross-attention` | Schneller als klassisches hipBLAS; AOTriton SDPA läuft nativ ohne externes FlashAttention/Triton. |
| `--cache-ram`, Smart Memory an | Klassisches Caching erhöhte bei WAN den Host-RAM-Druck. |
| `--reserve-vram 4`, VRAM-Guard (3 GiB Reserve) | Verhindert stilles Windows/WDDM-Spilling in den Host-RAM und System-Freezes. |
| DynamicVRAM, Async Offload, Pinned Memory aus | Statischer Loader; vermeidet Hänger und Paging auf dem 48-GB-Host. |
| CK-Attention, `--fast fp8_matrix_mult` | Bewusst Opt-in (Numerik-/Qualitätsabwägung). |

Der CLI-Preflight prüft die Flag-Kombination vor jedem Start gegen `comfy.cli_args`, damit ein künftiger Upstream-Wegfall (z. B. `--disable-dynamic-vram`) sauber abbricht statt still Flags zu verwerfen.

## Sicherheits- und Sync-Architektur (`update-comfyui-rdna4.ps1`)

1. **Allowlist-basierte Launcher-Verteilung:** Synchronisiert nur `tools/start-MultiGPU.ps1`, `tools/start-MultiGPU.bat` und `tools/scripts/windows_comfy_launcher.py` (nie den gesamten `tools/`-Ordner) mit Hash-Prüfung, Backup und Manifest.
2. **Schutz lokaler Änderungen:** Unveränderte historische Launcher-Stände werden auch bei CRLF/BOM erkannt. Persönliche Änderungen bleiben ohne `-Force` unangetastet; im Manifest wird ihr Hash separat als `preserved_sha256` geprüft.
3. **Echte Opt-out-Schalter:** `-SkipUpstream` lässt Git-Pulls aus, `-SkipDependencies` überspringt sämtliche `pip`-Schritte inkl. Qwen3-TTS-, DirectML- und `insightface`-Pins.
4. **Requirements-Retry:** Die `requirements.txt` aller eigenen Custom Nodes werden ohne pauschales `--upgrade` geprüft, damit fehlende Pakete nach abgebrochenen Läufen nachgezogen werden.
5. **Echter Trockenlauf (`-DryRun`):** Keine Logdateien, keine Zielordner, keine Paketinstallationen, kein Entfernen alter Klone und keine Manipulation des Manifests.
6. **Startfenster-Schutz:** Blockiert Updates auch dann, wenn ein Starter bereits läuft, ComfyUI den Port aber noch nicht gebunden hat.
7. **Lokale Branches ohne Upstream:** Liefert den lokalen `HEAD` aus, ohne unter PowerShell 5.1 an Git-`stderr` abzubrechen.
8. **Wiederherstellung (`-RestoreFrom`):** Stellt gesicherte Bundle-Dateien anhand von `restore-map.json` wieder her (keine frühere Torch-/pip-Umgebung und keinen früheren ComfyUI-Core-Commit).

## Bedienung

```powershell
L:\ComfyUI\start-MultiGPU.ps1 -CheckOnly
L:\ComfyUI\update-comfyui-rdna4.ps1 -DryRun
L:\ComfyUI\update-comfyui-rdna4.ps1 -SkipUpstream -SkipDependencies
```

Vor echten Updates alle ComfyUI-Instanzen sauber beenden. Die maschinenlokalen Solo-Starter (`start-R9700.ps1`, `start-9070XT.ps1`) sind kein Teil der automatischen Dual-GPU-Verteilung.
