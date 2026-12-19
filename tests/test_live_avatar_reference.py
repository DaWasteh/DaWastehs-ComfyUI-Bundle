"""v1.4.0 regression test: SDXL-based LiveAvatar-10 reference workflow and template were retired."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReferenceWorkflow(unittest.TestCase):
    def test_sdxl_liveavatar_10_is_retired_in_v140(self):
        self.assertFalse((ROOT / "assets/live-avatar-v072/workflow-10.template.json").exists())
        self.assertFalse(
            (ROOT / "workflows/Live Avatar/LiveAvatar-10-Realistic-Adult-Character-Reference-Prompt+Image.json").exists()
        )


if __name__ == "__main__":
    unittest.main()
