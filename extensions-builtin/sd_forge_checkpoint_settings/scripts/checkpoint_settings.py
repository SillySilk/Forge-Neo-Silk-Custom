# CUSTOM (Forge Neo): adds the LoRA that belongs to the loaded checkpoint (see modules_forge/checkpoint_settings.py).
# The tag goes at the very end of the prompt, outside a MOSS layout's { }, so it acts on the whole picture
# and is recorded with the image.

import logging
import re

from modules import scripts, shared
from modules_forge.checkpoint_settings import profile_of

logger = logging.getLogger("checkpoint_settings")


def add_tag(prompts: list[str], name: str, weight: float) -> list[str]:
    """a tag for the same LoRA already in the prompt wins"""
    present = re.compile(rf"<lora:{re.escape(name)}(?=[:>])", re.IGNORECASE)
    return [prompt if present.search(prompt) else f"{prompt} <lora:{name}:{weight}>" for prompt in prompts]


class CheckpointSettings(scripts.Script):
    sorting_priority = 1000  # after sd-dynamic-prompts, which writes the final prompts

    def title(self):
        return "Checkpoint Settings"

    def show(self, is_img2img):
        return scripts.AlwaysVisible

    def process(self, p, *args):
        profile = profile_of(shared.sd_model.sd_checkpoint_info.filename)
        if profile is None:
            return

        import networks

        if profile.lora not in networks.available_networks:
            message = f'LoRA "{profile.lora}" was not found in the active Lora folder; this model needs it to work in {profile.steps} steps'
            logger.error(message)
            p.comment(message)
            return

        if p.steps <= profile.lora_max_steps:
            p.all_prompts = add_tag(p.all_prompts, profile.lora, profile.lora_weight)
        if getattr(p, "enable_hr", False) and (p.hr_second_pass_steps or p.steps) <= profile.lora_max_steps:
            p.all_hr_prompts = add_tag(p.all_hr_prompts, profile.lora, profile.lora_weight)
