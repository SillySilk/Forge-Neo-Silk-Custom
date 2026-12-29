# CUSTOM (Forge Neo): "[Krea2] Person to Person" box.
#
# While it is ticked, a Krea 2 picture made from a reference gets the person LoRA chosen in
# Settings > Krea 2 Person to Person. The box also ticks "[Krea2] Enable Reference"; that wiring is in
# reference_autoswitch.py. Without a reference picture nothing is added, so ordinary Krea 2 pictures
# stay unchanged if the box is left on.

import logging
import os

import gradio as gr

from modules import scripts, shared
from modules_forge.checkpoint_settings import add_tag

logger = logging.getLogger("krea_person")

KREA_FOLDER = "krea2"


def lora_choices() -> list[str]:
    """every LoRA in the Krea 2 folder, whichever Lora folder is active right now"""
    import networks

    names = {shared.opts.data.get("krea2_person_lora", DEFAULT_LORA)}
    for root in networks.lora_root_dirs():
        folder = os.path.join(root, KREA_FOLDER)
        if os.path.isdir(folder):
            files = shared.walk_files(folder, allowed_extensions=[".safetensors"])
            names.update(os.path.splitext(os.path.basename(file))[0] for file in files)
    return sorted(filter(None, names), key=shared.natural_sort_key)


DEFAULT_LORA = "Krea2 Identity Edit v2"

shared.options_templates.update(
    shared.options_section(
        ("krea_person", "Krea 2 Person to Person"),
        {
            "krea2_person_to_person": shared.OptionInfo(False, "[Krea2] Person to Person").info("ticks [Krea2] Enable Reference and adds the LoRA below when you generate with a photo in ImageStitch"),
            "krea2_person_lora": shared.OptionInfo(DEFAULT_LORA, "Person to Person LoRA", gr.Dropdown, lambda: {"choices": lora_choices()}, refresh=lambda: None).info("from the krea2 Lora folder ; change this when a newer version comes out"),
            "krea2_person_lora_weight": shared.OptionInfo(1.0, "Person to Person LoRA strength", gr.Slider, {"minimum": 0.0, "maximum": 2.0, "step": 0.05}),
        },
    )
)


class KreaPerson(scripts.Script):
    sorting_priority = 1000  # after ImageStitch, which stores the references, and sd-dynamic-prompts

    def title(self):
        return "Krea 2 Person to Person"

    def show(self, is_img2img):
        return scripts.AlwaysVisible

    def process(self, p, *args):
        opts = shared.opts
        if not opts.krea2_person_to_person or type(shared.sd_model).__name__ != "Krea2":
            return

        # in img2img the picture on the tab is itself a reference
        has_picture = bool(shared.sd_model.ref_latents) or hasattr(p, "init_images")
        if not opts.krea2_do_reference or not has_picture:
            self.warn(p, "Person to Person is on, but no reference photo is in use, so its LoRA was not added")
            return

        import networks

        name = opts.krea2_person_lora
        entry = networks.available_networks.get(name)
        if entry is None:
            self.warn(p, f'Person to Person LoRA "{name}" was not found in the active Lora folder')
            return

        weight = opts.krea2_person_lora_weight
        p.all_prompts = add_tag(p.all_prompts, name, weight, entry.alias)
        if getattr(p, "enable_hr", False):
            p.all_hr_prompts = add_tag(p.all_hr_prompts, name, weight, entry.alias)

    @staticmethod
    def warn(p, message: str):
        logger.warning(message)
        p.comment(message)
