# Live-Avatar-Anleitung

Anleitung für die lokalen Live-Avatar-, Face-Swap- und VRM-Workflows auf Windows mit AMD RDNA4 (R9700 + RX 9070 XT). Alle lokalen Pfade verarbeiten Kamera- und Referenzbilder ausschließlich auf dem eigenen Rechner.

> **Wichtig:** Ein 2D-Bild ist kein geriggter 3D-Avatar. Nur ein VRM0-Modell besitzt Körper-Rig, Finger und Gesichtsmorphs.

## Schnellwahl

| Ziel | Workflow | OBS-Ausgabe |
|---|---|---|
| Geriggter VRM-Avatar (Gesicht, Hände, Körper, adaptiver Bildausschnitt) | **06** | Chrome-Fensteraufnahme |
| 3 Referenzbilder + Prompt → neue VRM-Texturvariante | **08**, dann **06** | Chrome-Fensteraufnahme |
| Transparentes 2D-Bild mit LivePortrait-Gesichtsanimation | **02** → **03** | Spout2 `ComfyLiveAvatar` |
| Schnellerer experimenteller LivePortrait-Dauermodus (nur Gesicht) | **05** | Spout2 `ComfyLiveAvatarFast` |
| Gepufferter KI-Webcam-Charaktertausch (SD1.5-LCM) | **07** / **11** (schneller) | Spout2 `ComfyAICharacterSwapExperimental` |
| Externer DirectML-Face-Swap-Precheck / Bake-off | **12-I** | externer Sender |
| Hochwertigeres LivePortrait-Reenactment mit Metriken | **12-II** | Spout2 `ComfyLiveAvatarQuality` |
| Zuverlässiger geriggter Modus (wie 06) | **12-III** | Chrome-Fensteraufnahme |
| Full-Body-/Turnaround-Referenzansichten erzeugen (`Qwen Edit 2511 INT8`, ab v1.4.0) | **13** | keine Live-Ausgabe |
| Aus 4 Ansichten / A-Pose lokale 3D-Geometrie (GLB) erzeugen | **14** / **15** | statisches GLB (`output/LiveAvatar/`) |
| **Echtes Kamerabild mit getauschtem Gesicht (Live, DirectML)** | **16** | Spout2 `ComfyLiveFaceSwap` |
| **Getauschtes Gesicht + Körper auf Clean Plate + RVC-Stimme** | **17** | Spout2 `ComfyLivePersonSwap` |

> **Hinweis ab v1.4.0:** Die veralteten SDXL-Referenzworkflows **01** und **10** wurden im Zuge der Modell-Entmüllung entfernt (für neue 2D-Avatar-Porträts stattdessen **Qwen Image 2.1**, **Ideogram 4.6** oder **FLUX.2 Klein 9B** verwenden). **Workflow 13** nutzt seit v1.4.0 das kompakte `Qwen\qwen_image_edit_2511_int8_convrot.safetensors` (~20,5 GB statt 41 GB BF16).

## Voraussetzungen

1. ComfyUI läuft lokal auf `http://127.0.0.1:8188/`.
2. `ComfyUI-DaWasteh-LiveAvatar` ist installiert (erfolgt automatisch über `update-comfyui-rdna4.ps1`).
3. VRM0-Presets installieren (für Workflow 06/08):

   ```powershell
   L:/ComfyUI/.venv/Scripts/python.exe tools/install_live_avatar_vrm_models.py --comfy-root L:/ComfyUI/ComfyUI
   ```

4. **OBS Spout2:** Das Plugin liegt unter `C:/ProgramData/obs-studio/plugins/win-spout/`. Nach der Installation OBS neu starten.
5. Nur eigene, lizenzierte oder ausdrücklich freigegebene Bilder und Stimmen verwenden.

### Zusätzliche Modellpakete (Workflow 07 & 08)

Erwartet `models/checkpoints/v1-5-pruned-emaonly-fp16.safetensors` und `models/clip_vision/CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors`. Bei leerer Queue ausführen und danach ComfyUI neu starten:

```powershell
L:/ComfyUI/.venv/Scripts/python.exe tools/install_live_avatar_ai_assets.py --comfy-root L:/ComfyUI/ComfyUI
```

## Live Face Swap & Live Person Swap · Workflow 16 & 17 (DirectML)

- **Workflow 16** behält das echte Kamerabild und tauscht die Gesichtsidentität in Echtzeit: BRIO (DirectShow Index 2, 1280×720) → SCRFD → `hyperswap_1c_256` (`crop_scale` 0,8) → `xseg_3` (Hände/Brillengestell bleiben echt) + BiSeNet (`keep_mouth`) → digitale Rasur (`shave`) → LAB-Farbabgleich → GPEN-BFR-256 → Spout2 `ComfyLiveFaceSwap`.
- **Workflow 17** setzt die Person zusätzlich per MODNet-Matting auf eine leere Hintergrundplatte (`ComfyLivePersonSwap`) und startet den lokalen DirectML-RVC-Stimmdienst mit.
- **GPU-Aufteilung (DirectML-Indizes):** Gerät `1` = R9700 (Swapper, Enhancer, Spout/OBS), Gerät `0` = RX 9070 XT (Occluder, Parser, Matting im Worker-Thread sowie RVC). Gemessen: ~23 KI-FPS an der Kamera (Engine: 42 FPS ohne / 29 FPS mit Matting).

### Ablauf

1. **Zielidentität laden:** Über **Face Swap Identity from Images** (3 vorverdrahtete Eingänge) oder für 5–20 Fotos über **Face Swap Identity from Folder** (`ComfyUI/input/face-swap-identity/`). Frontal, leicht gedreht, lächelnd und ohne Brille ergeben die stabilste Identität.
2. **Erster Run (Vorschau):** **Webcam Snapshot** nimmt nach 3 s dein Testbild auf (`retake` für ein neues). In Workflow 17 nimmt der obere Snapshot-Node nach 8 s die leere Clean Plate auf (kurz aus dem Bild gehen).
3. **Feintuning:** `crop_scale` (`0.8`, bei Bartresten `0.7`), `color_match` (`0.5`), `keep_mouth`, `shave` (`skin`, oder `none` bei Ziel mit Bart), `identity_strength` (`0.85`), `temporal_smoothing` (`0.3`), `mask_feather` (`3`), `lookahead_frames` (`2`), `glasses` (`swap`/`keep`/`remove`). Für Ganzgesicht-Modelle unterstützt der Node auch `dfm/<name>` aus `models/deepfacelive/`.
4. **Live starten:** Bypass am Live-Node aufheben, Spout2-Quelle in OBS wählen, einmal normal **Run** drücken. Beenden ausschließlich mit **Interrupt** (nie `Run (Instant)`).
5. Metriken: `L:/ComfyUI/logs/live-face-swap/metrics.json`. Details, Modell-Hashes und Lizenzen: [`docs/LIVE_PERSON_SWAP_V100.md`](docs/LIVE_PERSON_SWAP_V100.md) und [`docs/LIVE_FACE_SWAP_V099.md`](docs/LIVE_FACE_SWAP_V099.md).

## Geriggter VRM-Avatar im Browser · Workflow 06

1. `LiveAvatar-06-VRM-Full-Body-Hand-Face+Live-Mic.json` öffnen und **einmal normal Run** drücken (nie `Run (Instant)`).
2. In Chrome öffnen: <http://127.0.0.1:8188/dawasteh/vrm-live/>
3. Kamera erlauben, **Kamera starten**, VRM0-Preset oder eigene `.vrm`-Datei wählen, **Neutrale Pose kalibrieren**.
4. **Webcam-Bildausschnitt folgen** aktiviert lassen (passt Zoom und Ausschnitt an sichtbare Anker an), optional **OBS-Chroma-Grün** einschalten und **OBS-Präsentationsmodus** (`P`) drücken.
5. In OBS eine **Fensteraufnahme** für das Chrome-Fenster **„DaWasteh VRM Live Avatar“** anlegen (bei grünem Hintergrund mit Chroma-Key-Filter).

Hinweise:
- Workflow 06 nutzt **keinen** Spout-Sender; Chrome-Fensteraufnahme ist zuverlässiger als eine OBS-Browserquelle.
- Ganzkörpertracking schaltet automatisch zu, sobald Hüften, Knie und Knöchel stabil im Bild sind, und fällt sonst sauber auf den Oberkörper zurück. Verlorene Ziele gleiten sanft in die Ruhepose.

## VRM-Texturvariante aus 3 Bildern · Workflow 08

`LiveAvatar-08-Local-VRM-Texture-Creator-Realistic+Stylized.json` ersetzt die eingebettete Basisfarb-UV-Textur eines vorhandenen VRM0-Basismodells (mit genau einer Basisfarbtextur) lokal per SD1.5-LCM + IPAdapter. Geometrie, Rig, Finger und Morphs bleiben unverändert; für neue 3D-Geometrie Workflow 14/15 verwenden.

1. VRM0-Basismodell sowie drei ähnlich beleuchtete Referenzbilder (Frontal, Dreiviertel, Profil) derselben Person laden.
2. Prompt anpassen und neuen Dateinamen setzen (`allow_overwrite = false`).
3. Der Speichern-Node ist standardmäßig stummgeschaltet: erst normal **Run** drücken und die UV-Vorschau auf Nähte/Artefakte prüfen (sichere Startwerte: IPAdapter `0.35`, Denoise `0.20`, 4 LCM-Schritte).
4. Erst bei sauberer Vorschau den Speichern-Node aktivieren, erneut **Run** drücken und das neue `.vrm` in Workflow 06 über **„Modellliste aktualisieren“** wählen.

## LivePortrait, Buffered AI Mirror & 3D-Turnarounds

- **Workflow 02 → 03 (2D-LivePortrait über Spout):** Hintergrund mit 02 entfernen, PNG in 03 laden, einmal normal **Run**, danach **Run (Instant)**. OBS Spout2-Sender: `ComfyLiveAvatar` (Alpha an).
- **Workflow 05 (Continuous LivePortrait):** Einmal normal **Run** (nie `Run (Instant)`), Stopp über **Interrupt**. Sender: `ComfyLiveAvatarFast`. Animiert nur Gesicht/Kopf.
- **Workflow 07 & 11 (Buffered AI Mirror, experimentell):** SD1.5-LCM + OpenPose + IPAdapter auf Spout2 `ComfyAICharacterSwapExperimental` (`Run (Instant)`). Workflow 11 (`DaWastehCachedOpenPose`, 384×384 ohne Hände) erreicht ca. 1,55 neue KI-Frames/s (~0,65 s/Frame, Workflow 07 ~0,4 FPS). Metriken unter `L:/ComfyUI/logs/live-avatar-07|11/metrics.json`.
- **Workflow 12–15:** Details zur Supervisor-Architektur (12-I/II/III), Turnarounds (13) und lokalen Hunyuan3D-GLB-Pfaden (14/15) stehen in [`docs/LIVE_AVATAR_WORKFLOW_12_13.md`](docs/LIVE_AVATAR_WORKFLOW_12_13.md) und [`docs/live-avatar-local-blender-vrm.md`](docs/live-avatar-local-blender-vrm.md).

## Optional: DirectML-RVC-Stimmwandlung

Workflow 06 liefert nur Video. Die Live-Stimmwandlung läuft getrennt über `Voice Design/RVC_DirectML-Microphone-to-Voice-Swap-Live.json` (oder per Skript) auf der RX 9070 XT:

```powershell
L:/ComfyUI/.venv/Scripts/python.exe tools/install_live_voice_converter.py --destination L:/ComfyUI/voice-changer-dml-b2332
powershell -ExecutionPolicy Bypass -File tools/start_live_voice_converter.ps1 -InstallPath L:/ComfyUI/voice-changer-dml-b2332
```

Eigenes/lizenziertes RVC-Modell verwenden, für OBS-Routing ein separates virtuelles Audiokabel nutzen und das Originalmikrofon im OBS-Mix stummschalten. Details: [`docs/LIVE_VOICE_SWAP_V095.md`](docs/LIVE_VOICE_SWAP_V095.md).

## Fehlerbehebung (OBS & Webcam)

- **Kein Spout-Sender in OBS:** Erst einen erfolgreichen Lauf abwarten, OBS nach Plugin-Installation neu starten, Sendernamen prüfen (`ComfyLiveAvatar`, `ComfyLiveAvatarFast`, `ComfyAICharacterSwapExperimental`, `ComfyLiveFaceSwap`, `ComfyLivePersonSwap`). Workflow 06 nutzt keinen Spout-Sender.
- **Spout-Sender sichtbar, aber schwarz:** OBS und ComfyUI (Port 8188) müssen auf derselben physischen GPU (R9700) laufen → Windows **System → Anzeige → Grafik** prüfen und beide neu starten.
- **Webcam blockiert / `0xC00D3704`:** Browser-Tab von Workflow 06 bzw. OBS-Kameraquellen schließen; bei `WebcamCaptureCV2` kurz `release=true` ausführen; bei Workflow 05/16/17 mit **Interrupt** stoppen. Kameraindizes unterscheiden sich je Backend:
  - **DirectShow:** `0` Elgato Virtual Camera · `1` Facecam Pro · `2` Logitech BRIO · `3` OBS Virtual Camera
  - **Media Foundation:** `0` Logitech BRIO · `1` Elgato Virtual Camera · `2` Facecam Pro
- **Neues `.vrm` fehlt in Workflow 06:** **„Modellliste aktualisieren“** klicken; Dateiendung `.vrm` prüfen; der Importer unterstützt VRM 0.x (keine ungeriggten `.glb` umbenennen).
