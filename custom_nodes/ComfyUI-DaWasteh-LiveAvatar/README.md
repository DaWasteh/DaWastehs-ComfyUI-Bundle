# ComfyUI-DaWasteh-LiveAvatar

Custom nodes for local Windows/RDNA4 live avatar, face/person swap, VRM rendering, and voice-converter workflows. Full German user guide: [`LIVE_AVATAR_ANLEITUNG.md`](../../LIVE_AVATAR_ANLEITUNG.md).

## Supported Paths

| Path | Workflows | Transport | Summary |
|---|---|---|---|
| **DirectML Live Face / Person Swap** | `16`, `17` | Spout2 (`ComfyLiveFaceSwap`, `ComfyLivePersonSwap`) | Real-time webcam face swap (`hyperswap_1c_256` or `.dfm`, `xseg_3`, BiSeNet mouth preservation, digital shave, LAB color match, GPEN-BFR-256). Workflow 17 adds MODNet clean-plate compositing and RVC voice service. |
| **Browser VRM Full-Body Avatar** | `06`, `12-III` | Chrome window capture (`/dawasteh/vrm-live/`) | Local MediaPipe Holistic in-browser tracking driving a VRM 0.x renderer (face, gaze, blink, visemes, hands, torso, legs, adaptive webcam framing). No frames leave the browser. |
| **Local VRM Texture Creator** | `08` | `.vrm` export (`models/live-avatar-vrm/`) | SD1.5-LCM + IPAdapter UV texture variant on an existing single-texture VRM0 base (preserves rig/mesh/morphs). |
| **LivePortrait over Spout** | `03`–`05`, `12-II` | Spout2 (`ComfyLiveAvatar*`) | Persistent latest-frame Spout (`03`/`04`) or blocking continuous face-only mode (`05`/`12-II`). |
| **Buffered AI Mirror (experimental)** | `07`, `11` | Spout2 (`ComfyAICharacterSwapExperimental`) | SD1.5-LCM + OpenPose + IPAdapter (`11` uses `DaWastehCachedOpenPose`, ~1.55 new frames/s on R9700). |
| **DirectML RVC Voice Companion** | `Voice Design/RVC_DirectML-...` | Local HTTP/DirectML service | `DaWastehLiveVoiceSwapLauncher` validates and controls the pinned DirectML RVC `b2332` service (speech-to-speech, not TTS). |
| **Workflow 12 Preflight & 3D Output** | `12-I`, `14` | Precheck / GLB | `DaWastehWorkflow12Preflight` (fail-closed consent/hash/DXGI verification) and `DaWastehLatestLiveAvatarOutput`. |

## Setup

Install audited CC0 VRM0 presets into ComfyUI's model root:

```powershell
L:/ComfyUI/.venv/Scripts/python.exe tools/install_live_avatar_vrm_models.py --comfy-root L:/ComfyUI/ComfyUI
```

For Workflows 07 and 08 (requires SD1.5 `v1-5-pruned-emaonly-fp16.safetensors` and `CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors`):

```powershell
L:/ComfyUI/.venv/Scripts/python.exe tools/install_live_avatar_ai_assets.py --comfy-root L:/ComfyUI/ComfyUI
```

## Key Implementation Notes

- **DirectML Face/Person Swap (`face_swap.py`):** Runs strictly on ONNX Runtime DirectML without importing `insightface` (avoids protobuf conflicts with audio packs). Default GPU split: `dml_device_id = 1` (R9700: swapper, enhancer, Spout/OBS), `mask_device_id = 0` (RX 9070 XT: occluder, parser, MODNet worker thread). Automatically serializes if both IDs match (two threads on one DirectML adapter fail in ORT).
- **Controls (`v1.1.0`):** `identity_strength`, `temporal_smoothing`, `mask_feather`, `lookahead_frames`, `glasses` (`swap`/`keep`/`remove`), `shave`, `keep_mouth`, `color_match`, `background_mode` (`off`/`image`/`green`/`blur`), plus DeepFaceLive `.dfm` models in `models/deepfacelive/`.
- **Browser VRM (`/dawasteh/vrm-live/`):** Built from local npm packages (`frontend/`); loopback-only routes with traversal protection. Supports VRM 0.x (`@pixiv/three-vrm`). Tracks render FPS and tracking FPS separately, clamps/slew-limits joints, and decays lost targets toward rest.
- **Persistent Spout (`DaWastehPersistentSpout`):** Background thread keeps the latest RGBA frame live in OBS between runs and logs separate AI-frame, presentation, and duplicate counters under `<ComfyUI-parent>/logs/` (restricted to `.json` inside the local log root).
- **Continuous modes (`05`, `12-II`, `16`, `17`):** Start once with normal **Run** (never `Run (Instant)`) and stop via **Interrupt**. Close the Workflow-06 browser tab before opening the same webcam in ComfyUI.

## Detailed Docs

- [`LIVE_AVATAR_ANLEITUNG.md`](../../LIVE_AVATAR_ANLEITUNG.md) — German user guide & OBS troubleshooting
- [`docs/LIVE_PERSON_SWAP_V100.md`](../../docs/LIVE_PERSON_SWAP_V100.md) & [`docs/LIVE_FACE_SWAP_V099.md`](../../docs/LIVE_FACE_SWAP_V099.md) — DirectML swap architecture, models, hashes & measurements
- [`docs/LIVE_AVATAR_WORKFLOW_12_13.md`](../../docs/LIVE_AVATAR_WORKFLOW_12_13.md) & [`docs/live-avatar-local-blender-vrm.md`](../../docs/live-avatar-local-blender-vrm.md) — Workflow 12–15 & local Blender VRM pipeline
- [`docs/LIVE_VOICE_SWAP_V095.md`](../../docs/LIVE_VOICE_SWAP_V095.md) — DirectML RVC voice-swap setup & limits
