# CUSTOM (Forge Neo): settings that follow a checkpoint.
#
# Picking a checkpoint listed in PROFILES (matched on its file name) sets its own steps, CFG, sampler and
# schedule on both tabs; picking another checkpoint of the same preset puts the previous values back.
# Changing the UI Preset already sets that preset's values, so nothing is put back then.
# The profile's LoRA is added by extensions-builtin/sd_forge_checkpoint_settings when an image is made.

import os
import re
from dataclasses import dataclass

import gradio as gr


@dataclass(frozen=True)
class Profile:
    arch: str
    steps: int
    cfg: float
    sampler: str
    scheduler: str
    lora: str
    lora_weight: float
    lora_max_steps: int  # above this many steps the LoRA stays off: the model then runs as a normal, slow one


PROFILES: dict[str, Profile] = {
    "kromoss": Profile(arch="moss", steps=8, cfg=1.75, sampler="Euler", scheduler="Simple", lora="Kromoss 8 steps", lora_weight=0.7, lora_max_steps=12),
}

# component labels as registered in infotext_utils.paste_fields, and the Profile field each one takes
FIELDS: tuple[tuple[str, str, str], ...] = (
    ("txt2img", "Steps", "steps"),
    ("txt2img", "Hires steps", "steps"),
    ("img2img", "Steps", "steps"),
    ("txt2img", "CFG scale", "cfg"),
    ("txt2img", "Hires CFG Scale", "cfg"),
    ("img2img", "CFG scale", "cfg"),
    ("txt2img", "sampler_name", "sampler"),
    ("img2img", "sampler_name", "sampler"),
    ("txt2img", "scheduler", "scheduler"),
    ("img2img", "scheduler", "scheduler"),
)


def profile_of(checkpoint: str | None) -> Profile | None:
    name = os.path.basename(checkpoint or "").lower()
    return next((profile for key, profile in PROFILES.items() if key in name), None)


def add_tag(prompts: list[str], name: str, weight: float, alias: str | None = None) -> list[str]:
    """adds a LoRA at the end of each prompt; a tag for it already there, under either name, wins"""
    names = "|".join(re.escape(n) for n in (name, alias) if n)
    present = re.compile(rf"<lora:(?:{names})(?=[:>])", re.IGNORECASE)
    return [prompt if present.search(prompt) else f"{prompt} <lora:{name}:{weight:g}>" for prompt in prompts]


def switch(checkpoint: str | None, arch: str | None, saved: dict | None, current: list) -> tuple[dict | None, list | None]:
    """returns the values to remember and the values to show (None = leave the controls alone)"""
    profile = profile_of(checkpoint)
    if profile is not None:
        if saved is None:
            saved = {"arch": profile.arch, "values": list(current)}
        return saved, [getattr(profile, attr) for _, _, attr in FIELDS]

    if saved is not None and saved["arch"] == arch:
        return None, saved["values"]
    return None, None


def wire(checkpoint: gr.Dropdown, preset: gr.Dropdown, presets: dict, find_component):
    controls = [find_component(tab, label) for tab, label, _ in FIELDS]
    saved = gr.State(None)

    def on_change(ckpt, preset_name, saved_values, *current):
        arch = presets[preset_name].arch if preset_name in presets else None
        saved_values, values = switch(ckpt, arch, saved_values, list(current))
        updates = [gr.skip()] * len(controls) if values is None else [gr.update(value=v) for v in values]
        return [saved_values, *updates]

    checkpoint.change(on_change, inputs=[checkpoint, preset, saved, *controls], outputs=[saved, *controls], queue=False, show_progress=False)
