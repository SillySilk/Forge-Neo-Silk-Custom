import importlib.util
import os
import sys
import types
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)

LORA = "Krea2 Identity Edit v2"

shared = types.SimpleNamespace(options_templates={}, options_section=lambda section, options: options)
shared.OptionInfo = lambda *a, **k: types.SimpleNamespace(info=lambda text: a)
modules = types.ModuleType("modules")
modules.scripts = types.SimpleNamespace(Script=object, AlwaysVisible=True)
modules.shared = shared
sys.modules["modules"] = modules
networks = types.ModuleType("networks")
sys.modules["networks"] = networks

spec = importlib.util.spec_from_file_location("krea_person", os.path.join(ROOT, "extensions-builtin/sd_forge_reference_autoswitch/scripts/krea_person.py"))
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)


class Krea2:
    ref_latents = ["photo"]


class MOSSImage:
    ref_latents = ["photo"]


class Person(unittest.TestCase):
    def run_script(self, model=Krea2, person=True, reference=True, refs=("photo",), lora=LORA, **attrs):
        shared.opts = types.SimpleNamespace(krea2_person_to_person=person, krea2_do_reference=reference, krea2_person_lora=lora, krea2_person_lora_weight=1.0)
        shared.sd_model = model()
        shared.sd_model.ref_latents = list(refs)
        networks.available_networks = {LORA: types.SimpleNamespace(alias="identity")}
        self.comments = []
        p = types.SimpleNamespace(all_prompts=["a man"], comment=self.comments.append, **attrs)
        script.KreaPerson().process(p)
        return p

    def test_adds_the_lora(self):
        self.assertEqual(self.run_script().all_prompts, [f"a man <lora:{LORA}:1>"])
        self.assertEqual(self.comments, [])

    def test_hires_too(self):
        p = self.run_script(enable_hr=True, all_hr_prompts=["b"])
        self.assertEqual(p.all_hr_prompts, [f"b <lora:{LORA}:1>"])

    def test_img2img_picture_counts(self):
        self.assertIn(LORA, self.run_script(refs=(), init_images=["x"]).all_prompts[0])

    def test_silent_when_off_or_other_model(self):
        for kwargs in ({"person": False}, {"model": MOSSImage}):
            self.assertEqual(self.run_script(**kwargs).all_prompts, ["a man"])
            self.assertEqual(self.comments, [])

    def test_says_why_nothing_was_added(self):
        for kwargs in ({"refs": ()}, {"reference": False}, {"lora": "gone"}):
            self.assertEqual(self.run_script(**kwargs).all_prompts, ["a man"])
            self.assertEqual(len(self.comments), 1)


if __name__ == "__main__":
    unittest.main()
