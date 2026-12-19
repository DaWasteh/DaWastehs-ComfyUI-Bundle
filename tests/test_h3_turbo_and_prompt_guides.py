from __future__ import annotations

import json
import re
import tempfile
import unittest
from pathlib import Path

from tests._v135_compat import read_release_bytes, read_release_json
from tools.generate_h3_prompt_enhancers import ENHANCERS, generate
from tools.integrate_h3_turbo_lora import (
    DIRECTOR_WORKFLOW,
    LORA_NAME,
    LORA_SHA256,
    VISIBLE_WORKFLOWS,
    integrate,
)


def historical_director_workflow() -> dict:
    """The one-node Director graph as released up to v1.2.1 (v1.2.2 replaced the file with the FastH3 pipeline)."""
    import subprocess
    from tools.workflow_names_v131 import old_key
    key = old_key("Reference to Video/MiniMax_FastH3_INT8-Song+Lyrics-to-Music-Video.json")  # v1.3.1 renamed the file
    raw = subprocess.run(
        ["git", "show", f"v1.2.1:workflows/{key}"],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, check=True,
    ).stdout
    return json.loads(raw.decode("utf-8"))


ROOT = Path(__file__).resolve().parents[1]
H3_DIR = ROOT / "workflows" / "Reference to Video"
PROMPT_DIR = ROOT / "workflows" / "Prompt Enhancer"


class H3TurboWorkflowTests(unittest.TestCase):
    def test_every_visible_h3_workflow_uses_recommended_turbo_path(self):
        for name in VISIBLE_WORKFLOWS:
            with self.subTest(workflow=name):
                workflow = read_release_json(f"Reference to Video/{name}")
                nodes = workflow["nodes"]
                loras = [node for node in nodes if node.get("type") == "LoraLoaderModelOnly" and node.get("properties", {}).get("dawasteh_h3_turbo")]
                self.assertEqual(len(loras), 1)
                self.assertEqual(loras[0]["widgets_values"], [LORA_NAME, 1.0])
                sigma = next(node for node in nodes if node["type"] == "MiniMaxH3SigmaShift")
                sampler = next(node for node in nodes if node["type"] == "KSamplerSelect")
                scheduler = next(node for node in nodes if node["type"] == "BasicScheduler")
                # v1.1.3: Audio-Sigma zurueck auf den Hersteller-Default 3.0 (Audiofix, tools/upgrade_v113.py)
                self.assertEqual(sigma["widgets_values"], [12.0, 3.0])
                self.assertEqual(sampler["widgets_values"], ["res_multistep"])
                self.assertEqual(scheduler["widgets_values"][:2], ["simple", 8])
                marker = workflow["extra"]["dawasteh_h3_turbo_lora"]
                self.assertEqual(marker["sha256"], LORA_SHA256)
                self.assertEqual(marker["sampling"]["steps"], 8)

    def test_visible_model_path_runs_unet_to_lora_to_sigma(self):
        for name in VISIBLE_WORKFLOWS:
            workflow = read_release_json(f"Reference to Video/{name}")
            nodes = {node["id"]: node for node in workflow["nodes"]}
            links = {link[0]: link for link in workflow["links"]}
            unet = next(node for node in nodes.values() if node["type"] == "UNETLoader" and "minimax_h3_" in node["widgets_values"][0])
            lora = next(node for node in nodes.values() if node.get("properties", {}).get("dawasteh_h3_turbo"))
            sigma = next(node for node in nodes.values() if node["type"] == "MiniMaxH3SigmaShift")
            selector_link = links[lora["inputs"][0]["link"]]
            selector = nodes[selector_link[1]]
            unet_link = links[selector["inputs"][0]["link"]]
            sigma_link = links[sigma["inputs"][0]["link"]]
            self.assertEqual(selector["type"], "SelectModelDevice")
            self.assertEqual((unet_link[1], unet_link[3]), (unet["id"], selector["id"]))
            self.assertEqual((selector_link[1], selector_link[3]), (selector["id"], lora["id"]))
            self.assertEqual((sigma_link[1], sigma_link[3]), (lora["id"], sigma["id"]))

    def test_complete_song_director_serializes_quality_turbo_defaults(self):
        workflow = historical_director_workflow()
        director = next(node for node in workflow["nodes"] if node["type"] == "DaWH3MusicVideoDirectorDualGPU")
        values = director["widgets_values"]
        self.assertEqual(values[12], 8)
        # v1.1.3 Audiofix: Hersteller-Sigma/Sampler auch im Director (tools/upgrade_v113.py)
        self.assertEqual(values[31:35], [12.0, 3.0, "res_multistep", "simple"])
        self.assertEqual(workflow["extra"]["dawasteh_h3_turbo_lora"]["lora_name"], LORA_NAME)

    def test_turbo_integrator_is_idempotent_on_release_files(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for name in (*VISIBLE_WORKFLOWS, DIRECTOR_WORKFLOW):
                (target / name).write_bytes(read_release_bytes(f"Reference to Video/{name}"))
            self.assertEqual(integrate(target), [])


class H3PromptGuideWorkflowTests(unittest.TestCase):
    def test_generators_are_deterministic_and_release_managed(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = generate(Path(directory))
            self.assertEqual(len(paths), 2)
            for path in paths:
                self.assertEqual(
                    path.read_bytes().replace(b"\r\n", b"\n"),
                    read_release_bytes(f"Prompt Enhancer/{path.name}").replace(b"\r\n", b"\n"),
                )

    def test_enhancers_embed_the_supplied_guides_and_output_contract(self):
        for enhancer in ENHANCERS:
            with self.subTest(mode=enhancer.name):
                workflow = read_release_json(f"Prompt Enhancer/{enhancer.output}")
                by_id = {node["id"]: node for node in workflow["nodes"]}
                instruction = by_id[1]["widgets_values"][0]
                self.assertIn("OFFICIAL MINIMAX GUIDE", instruction)
                self.assertIn("Return only the finished MiniMax H3 prompt", instruction)
                self.assertIn("USER REQUEST", instruction)
                for guide in enhancer.guides:
                    self.assertIn(guide.read_text(encoding="utf-8").splitlines()[0], instruction)
                self.assertEqual(by_id[4]["widgets_values"], [r"Qwen\qwen3.5_4b_bf16.safetensors", "stable_diffusion", "default"])
                self.assertEqual(by_id[2]["widgets_values"][1], 4096)
                sanitizer = next(node for node in workflow["nodes"] if node["type"] == "RegexReplace")
                regex_values = sanitizer["widgets_values"]
                cleaned = re.sub(
                    regex_values[1], regex_values[2], "[Shot 1] At 00:00.000, A woman walks.",
                    count=regex_values[6], flags=re.IGNORECASE | re.MULTILINE,
                )
                self.assertEqual(cleaned, "[Shot 1] A woman walks.")
                marker = workflow["extra"]["dawasteh_h3_prompt_guide"]
                self.assertEqual(len(marker["guides"]), len(enhancer.guides))
                self.assertEqual(marker["output_contract"], "final prompt only")


if __name__ == "__main__":
    unittest.main()
