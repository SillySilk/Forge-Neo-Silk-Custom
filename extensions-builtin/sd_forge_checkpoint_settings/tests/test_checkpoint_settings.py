import importlib.util
import os
import sys
import types
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

from modules_forge.checkpoint_settings import FIELDS, profile_of, switch

modules = types.ModuleType("modules")
modules.scripts = types.SimpleNamespace(Script=object, AlwaysVisible=True)
modules.shared = types.SimpleNamespace()
sys.modules["modules"] = modules
spec = importlib.util.spec_from_file_location("checkpoint_settings_script", os.path.join(ROOT, "extensions-builtin/sd_forge_checkpoint_settings/scripts/checkpoint_settings.py"))
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

KROMOSS = "MOSS Kromoss - CFG 1.75 - 8 steps.safetensors"
SHUTTER = "Shutter v2.0_A_INT8.safetensors"
OLD = [25, 25, 25, 6, 6, 6, "Euler", "Euler", "Simple", "Simple"]


class Switch(unittest.TestCase):
    def test_detects_only_kromoss(self):
        self.assertIsNotNone(profile_of(KROMOSS))
        self.assertIsNone(profile_of(SHUTTER))
        self.assertIsNone(profile_of(None))

    def test_enter_and_leave(self):
        saved, values = switch(KROMOSS, "moss", None, OLD)
        self.assertEqual(values[:6], [8, 8, 8, 1.75, 1.75, 1.75])
        self.assertEqual(len(values), len(FIELDS))
        self.assertEqual(switch(SHUTTER, "moss", saved, values), (None, OLD))

    def test_other_preset_keeps_its_own_values(self):
        saved, values = switch(KROMOSS, "moss", None, OLD)
        self.assertEqual(switch("Krea.gguf", "krea", saved, values), (None, None))

    def test_ordinary_switch_touches_nothing(self):
        self.assertEqual(switch(SHUTTER, "moss", None, OLD), (None, None))


class Tag(unittest.TestCase):
    def test_added_after_layout_once(self):
        out = script.add_tag(['{"items": []}'], "Kromoss 8 steps", 0.7)
        self.assertEqual(out, ['{"items": []} <lora:Kromoss 8 steps:0.7>'])
        self.assertEqual(script.add_tag(out, "Kromoss 8 steps", 0.7), out)

    def test_own_weight_wins(self):
        self.assertEqual(script.add_tag(["a <lora:kromoss 8 steps:1>"], "Kromoss 8 steps", 0.7), ["a <lora:kromoss 8 steps:1>"])

    def test_alias_counts_as_present(self):
        self.assertEqual(script.add_tag(["a <lora:other name:1>"], "File", 1.0, "Other Name"), ["a <lora:other name:1>"])
        self.assertEqual(script.add_tag(["a"], "File", 1.0, "Other Name"), ["a <lora:File:1>"])


if __name__ == "__main__":
    unittest.main()
