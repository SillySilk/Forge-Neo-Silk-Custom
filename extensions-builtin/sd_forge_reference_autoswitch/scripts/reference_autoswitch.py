# CUSTOM (Forge Neo): ImageStitch reference auto-switch.
#
# A picture put into ImageStitch Integrated ticks its accordion on and sets the
# "[Moss-Image] Reference Method" quicksetting to ai-toolkit; emptying the gallery (Delete of the
# last picture, Clear All References) sets it back to Disable, so plain img2img works again.
# Our own add-on: no upstream file is touched.
#
# The galleries are built inside the txt2img / img2img Blocks, the quicksetting later inside the
# main demo Blocks, so the events are wired from the quicksetting's after_component hook, once
# every piece exists. Setting the dropdown's value fires its own change event, which is how Forge
# saves a quicksetting (ui_settings.add_functionality), so the option is stored like a hand pick.
#
# A gallery value set by a button's handler does not fire the gallery's change event here, so
# Delete and Clear are hooked themselves; they read the gallery as it was before the click.

from dataclasses import dataclass, field

import gradio as gr
from gradio.context import Context

from modules import script_callbacks
from modules.ui_components import InputAccordionImpl

SETTING_KEY = "moss_do_reference"
ON, OFF = "ai-toolkit", "Disable"
GALLERY_IDS = {
    "script_txt2img_imagestitch_integrated_ref_latent",
    "script_img2img_imagestitch_integrated_ref_latent",
}


@dataclass
class _Stitch:
    gallery: gr.Gallery
    accordion: InputAccordionImpl | None
    index: gr.State | None = None  # ImageStitch's selected-picture index, made right after the gallery
    buttons: dict[str, gr.Button] = field(default_factory=dict)


_last_accordion: InputAccordionImpl | None = None
_stitches: list[_Stitch] = []


def _switch(has_pictures: bool, with_accordion: bool):
    value = ON if has_pictures else OFF
    return (value, has_pictures) if with_accordion else value


def _after_component(component, **kwargs):
    global _last_accordion

    if isinstance(component, InputAccordionImpl):
        _last_accordion = component  # ImageStitch's accordion comes just before its gallery
        return

    elem_id = kwargs.get("elem_id")
    if elem_id in GALLERY_IDS:
        _stitches.append(_Stitch(component, _last_accordion))
        return

    if _stitches:
        current = _stitches[-1]
        if isinstance(component, gr.State) and current.index is None and not current.buttons:
            current.index = component
            return
        if isinstance(component, gr.Button) and component.value in ("Delete Selected Image", "Clear All References"):
            current.buttons.setdefault(component.value, component)
            return

    # the setting is also built outside any Blocks; only the quicksetting copy, built inside the
    # main demo, can take events
    if elem_id != f"setting_{SETTING_KEY}" or not _stitches or Context.root_block is None:
        return

    for s in _stitches:
        acc = s.accordion is not None
        outputs = [component, s.accordion] if acc else [component]
        common = dict(outputs=outputs, show_progress=False, queue=False)

        # a picture dropped in or removed in the gallery itself
        for event in (s.gallery.upload, s.gallery.change):
            event(fn=lambda g, acc=acc: _switch(bool(g), acc), inputs=[s.gallery], **common)

        if clear := s.buttons.get("Clear All References"):
            clear.click(fn=lambda acc=acc: _switch(False, acc), **common)

        if delete := s.buttons.get("Delete Selected Image"):
            if s.index is not None:
                def after_delete(index, gallery, acc=acc):
                    count = len(gallery or [])
                    removed = 1 if 0 <= index < count else 0
                    return _switch(count - removed > 0, acc)

                delete.click(fn=after_delete, inputs=[s.index, s.gallery], **common)
            else:
                delete.click(fn=lambda g, acc=acc: _switch(len(g or []) > 1, acc), inputs=[s.gallery], **common)

    print(f"[Reference auto-switch] ImageStitch now switches {SETTING_KEY} ({len(_stitches)} galleries)")


script_callbacks.on_after_component(_after_component, name="reference_autoswitch")
