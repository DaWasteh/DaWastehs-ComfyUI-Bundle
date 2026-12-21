"""v1.4.0 bundle verification: new 2026 model suites, consolidated RODENT Kombiworkflows,
lazy ComfySwitchNode invariants, retired-model cleanliness, CNR updater, and gallery integrity.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from tools import build_v140_workflows as v140_builder
from tools import update_cnr_nodes as cnr

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / "workflows"
EXAMPLES = ROOT / "examples"
GALLERY_JS = EXAMPLES / "assets" / "gallery-data.js"
MIGRATION = json.loads((ROOT / "tools" / "workflow_migration_v140.json").read_text(encoding="utf-8"))
MODELS_V140 = json.loads((ROOT / "tools" / "workflow_templates" / "v140" / "models.json").read_text(encoding="utf-8"))

RETIRED_MODEL_TOKENS = (
    "qwen_image_edit_2511_bf16.safetensors",
    "qwen_image_edit_2509_fp8",
    "scale2\\sam3.1_multiplex_fp16.safetensors",
    "stable_audio_3_medium.safetensors",
    "krea2_raw_bf16.safetensors",
    "ming_image_0.1",
    "ideogram4_fp8",
    "ailab_sdmatte",
    "ltx-2.3",
    "flux1-dev",
    "flux-2-dev",
    "cosmos_predict2",
    "kandinsky5",
    "bernini_r",
    "longcat_image",
    "boogu_image",
    "anima-base",
    "realvisxl",
    "ponydiffusion",
    "illustrious_v2",
)
LOADER_TYPES = {
    "UNETLoader", "DaWVUReadOnlyUNETLoader", "CheckpointLoaderSimple", "CLIPLoader",
    "DualCLIPLoader", "VAELoader", "LoraLoader", "LoraLoaderModelOnly", "AudioEncoderLoader",
    "CLIPVisionLoader", "LoadBackgroundRemovalModel", "UpscaleModelLoader", "AILab_SDMatte",
}


class V140CollectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.built = v140_builder.build_all()
        cls.disk_files = sorted(p.relative_to(WF).as_posix() for p in WF.rglob("*.json"))

    def test_exact_v140_counts_and_categories(self) -> None:
        self.assertEqual(len(self.disk_files), 114)
        categories = sorted({p.split("/")[0] for p in self.disk_files})
        self.assertEqual(len(categories), 28)
        for retired_cat in ("Pixaroma Node Demos", "NSFW", "Templates & Tests", "Character & Consistency", "Video Editing"):
            self.assertFalse((WF / retired_cat).exists(), retired_cat)

    def test_all_43_v140_workflows_rebuild_deterministically(self) -> None:
        self.assertEqual(len(self.built), 43)
        for rel, expected in self.built.items():
            with self.subTest(workflow=rel):
                actual = json.loads((WF / rel).read_text(encoding="utf-8"))
                self.assertEqual(actual, expected)

    def test_all_six_new_model_suites_present_with_switches_and_gpu_safety(self) -> None:
        checks = {
            "Music Generation/ACE_Music_V1_Flash_INT8-Tags+Lyrics-to-Song.json": (
                "ace_music_v1_flash_int8_convrot.safetensors", "AceMusicFlashGenerateABC", "gpu:0",
            ),
            "Video Upscaling/RelayVSR_INT8-Video-Upscale-2x-4x.json": (
                "relayvsr_x4_int8_convrot.safetensors", "ComfySwitchNode", "gpu:0",
            ),
            "Image Utilities/BiRefNet_V2+RMBG3_INT8-Background-Remover.json": (
                "birefnet_v2_dis5k_bf16.safetensors", "rmbg3_int8_convrot.safetensors", None,
            ),
            "Text to Image/Ideogram_4_6_INT8-Text-to-Image.json": (
                "ideogram_4.6_int8_convrot.safetensors", "qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors", None,
            ),
            "Image Editing/Ideogram_4_6_INT8-Image-Edit.json": (
                "ideogram_4.6_int8_convrot.safetensors", "ComfySwitchNode", None,
            ),
            "Text to Image/Ming_Image_0_2_Design_INT8-Text-to-Image+RGBA.json": (
                "ming_image_0.2_design_int8_convrot.safetensors", "ming_image_0.2_ling_mini_2.0_int8_convrot.safetensors", "gpu:0",
            ),
            "Image Editing/Ming_Image_0_2_Design_INT8-Image-Edit.json": (
                "ming_image_0.2_design_int8_convrot.safetensors", "TextEncodeMingImageEdit", "gpu:0",
            ),
            "Image Utilities/Ming_Image_0_2_Design_Layer_INT8-Image-to-Layers.json": (
                "ming_image_0.2_design_layer_int8_convrot.safetensors", "DaWMingLayerSplit", "gpu:0",
            ),
            "Game Development/Comfy_Tatami_INT8-Text-or-Image-to-Seamless-PBR-Material.json": (
                "qwen3vl_32b_minimax_h3_int8_convrot.safetensors", "ComfySwitchNode", "gpu:0",
            ),
        }
        for rel, (tok1, tok2, required_clip_dev) in checks.items():
            with self.subTest(workflow=rel):
                raw = (WF / rel).read_text(encoding="utf-8")
                self.assertIn(tok1, raw)
                self.assertIn(tok2, raw)
                if required_clip_dev is not None:
                    wf = json.loads(raw)
                    ctrl = next(n for n in wf["nodes"] if n["type"] == "DaWMultiGPUDeviceControl")
                    self.assertEqual(ctrl["widgets_values"][1], required_clip_dev)

    def test_zero_retired_model_references_in_active_workflows(self) -> None:
        hits = []
        for rel in self.disk_files:
            wf = json.loads((WF / rel).read_text(encoding="utf-8"))
            def _scan(g: dict) -> None:
                for n in g.get("nodes", []):
                    if n.get("type") in LOADER_TYPES:
                        wv = json.dumps(n.get("widgets_values", []), ensure_ascii=False).lower()
                        for tok in RETIRED_MODEL_TOKENS:
                            if tok in wv:
                                hits.append((rel, n["type"], tok))
                for sg in g.get("definitions", {}).get("subgraphs", []):
                    _scan(sg)
            _scan(wf)
        self.assertEqual(hits, [])

    def test_liveavatar_13_uses_int8_and_matches_template(self) -> None:
        rel = "Live Avatar/LiveAvatar-13-Synthetic-Character-Sheet.json"
        wf_bytes = (WF / rel).read_bytes()
        tpl_bytes = (ROOT / "assets" / "live-avatar-v080" / "LiveAvatar-13-Synthetic-Character-Sheet.template.json").read_bytes()
        self.assertEqual(wf_bytes, tpl_bytes)
        text = wf_bytes.decode("utf-8")
        self.assertIn("qwen_image_edit_2511_int8_convrot.safetensors", text)
        self.assertNotIn("qwen_image_edit_2511_bf16.safetensors", text)

    def test_v140_models_manifest_pins_sizes_and_sha256(self) -> None:
        self.assertEqual(len(MODELS_V140), 35)
        for item in MODELS_V140:
            self.assertGreater(item["size"], 0, item["path"])
            self.assertRegex(item["sha256"], r"^[0-9a-f]{64}$", item["path"])
            self.assertTrue(item["url"].startswith("https://"), item["path"])

    def test_cnr_updater_and_ps1_integration(self) -> None:
        self.assertIn("comfyui-kjnodes", cnr.POST_UPDATE_PATCHES)
        self.assertTrue(callable(cnr.read_cnr_package))
        self.assertTrue(callable(cnr.fetch_latest_install_info))
        ps1 = (ROOT / "tools" / "update-comfyui-rdna4.ps1").read_text(encoding="utf-8-sig")
        self.assertIn("update_cnr_nodes.py", ps1)
        for src, dst in MIGRATION["consolidated"].items():
            if src != dst:
                self.assertIn(f'"{src}"', ps1)

    def test_gallery_matches_114_workflows_and_v140_metadata(self) -> None:
        raw = GALLERY_JS.read_text(encoding="utf-8")
        data = json.loads(raw[raw.index("=") + 1:].strip().rstrip(";"))
        self.assertEqual(data["version"], "v1.4.2")
        self.assertEqual(data["system"]["ComfyUI"], "0.49.0")
        self.assertEqual(data["system"]["Frontend"], "1.62.3")
        self.assertEqual(len(data["workflows"]), 114)
        self.assertEqual(len(data["categories"]), 28)
        self.assertEqual({w["file"] for w in data["workflows"]}, set(self.disk_files))

    def test_no_stale_widgets_values_named_anywhere(self) -> None:
        offenders: list[str] = []
        for rel in self.disk_files:
            wf = json.loads((ROOT / "workflows" / rel).read_text(encoding="utf-8"))
            for n in wf.get("nodes", []):
                if "widgets_values_named" in n:
                    offenders.append(f"{rel}#{n.get('id')}")
            for sg in (wf.get("definitions") or {}).get("subgraphs") or []:
                for n in sg.get("nodes", []):
                    if "widgets_values_named" in n:
                        offenders.append(f"{rel}#sg:{n.get('id')}")
        self.assertEqual(offenders, [], "ComfyUI Frontend 1.62+ prefers stale widgets_values_named over widgets_values")

    def test_cnr_widget_schemas_and_clean_speaker_defaults(self) -> None:
        for rel in self.disk_files:
            wf = json.loads((ROOT / "workflows" / rel).read_text(encoding="utf-8"))
            for n in wf.get("nodes", []):
                nt = n.get("type")
                wv = n.get("widgets_values")
                if nt == "RMBG":
                    self.assertEqual(len(wv), 10, f"{rel}#{n['id']} RMBG must have 10 widgets (comfyui-rmbg 3.6.0)")
                    self.assertIsInstance(wv[7], bool, f"{rel}#{n['id']} RMBG[7] must be unload_model bool")
                    self.assertIn(wv[8], ("Alpha", "Color"), f"{rel}#{n['id']} RMBG[8] must be background mode")
                elif nt == "FB_Qwen3TTSVoiceClone":
                    self.assertEqual(len(wv), 18, f"{rel}#{n['id']} VoiceClone must have 18 widgets (qwen3-tts 1.1.0)")
                    self.assertIn(wv[15], ("auto", "sage_attn", "flash_attn", "sdpa", "eager"), f"{rel}#{n['id']} attention slot")
                elif nt == "FB_Qwen3TTSLoadSpeaker":
                    self.assertNotIn("Basti_Ref_Audio", str(wv), f"{rel}#{n['id']} must not reference personal audio")
            if rel == "Image Editing/Qwen_Image_2_1_BF16+AnyAngle-Image-to-Camera-Angle.json":
                studio = next(n for n in wf["nodes"] if n.get("type") == "AnyAngleStudioT8")
                self.assertEqual(studio.get("mode"), 2, "AnyAngleStudioT8 must be muted by default so Guide-LoRA validates")

    def test_v141_rocm_oom_and_seedvr_fixes(self) -> None:
        import importlib.util
        import types

        # 1. WAN22_I2V_14B uses VAEDecodeTiled so 1280x720x81 fits under R9700 VRAM guard
        wan = json.loads((ROOT / "workflows/Text+Image to Video/WAN22_I2V_14B_FP8+LightX2V-Text+Image-to-Video.json").read_text(encoding="utf-8"))
        dec = next(n for n in wan["nodes"] if n.get("id") == 15)
        self.assertEqual((dec["type"], dec["widgets_values"]), ("VAEDecodeTiled", [512, 64, 64, 8]))

        # 2. seedvr_rocm.apply() idempotently disables CUDA-only _ck_eligible on HIP
        spec = importlib.util.spec_from_file_location(
            "dawasteh_seedvr_rocm_test",
            ROOT / "custom_nodes/ComfyUI-DaWasteh-MultiGPU-Control/seedvr_rocm.py",
        )
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        dummy = types.SimpleNamespace(_ck_eligible=lambda x: True)
        self.assertTrue(mod.apply(target_module=dummy, force_rocm=True))
        self.assertFalse(dummy._ck_eligible(object()))
        self.assertFalse(mod.apply(target_module=dummy, force_rocm=True))


if __name__ == "__main__":
    unittest.main()
