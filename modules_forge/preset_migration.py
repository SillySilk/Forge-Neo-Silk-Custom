"""
CUSTOM (Forge Neo): one-time move of an existing config.json onto upstream's new Preset system (2.34).

Upstream asks for a clean reinstall instead (``launch_utils.verify_version`` exits). This keeps the
owner's setup: per-preset checkpoint / VAE / TE / dtype go into ``forge_preset_models`` (keyed by the
preset's *name* now, e.g. "Moss-Image" instead of "moss"), the per-preset sampling settings that differ
from ``presets/builtin.json`` go into ``presets/overrides.json``, and ``forge_preset`` becomes the name.
config.json is backed up first as ``config.json.bak-pre-presets``.

Standard library only: it runs before ``prepare_environment()``.
"""

import json
import os
import shutil

OLD_UID = "PY313"

_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_presets_dir = os.path.join(_root, "presets")

# architectures that extensions register themselves (their preset name, as the extension registers it)
_EXTENSION_NAMES = {"ideogram": "Ideogram"}


def _sampling(old: dict, arch: str, tab: str, base: dict, preset: dict) -> dict:
    """`tab` is "t2i", "t2i_hr" or "i2i" (the old option prefixes)"""
    new = dict(base)
    keys = ("step", "cfg") if tab == "t2i_hr" else ("sampler", "scheduler", "step", "cfg", "width", "height", "batch_size")
    for key in keys:
        if (value := old.get(f"{arch}_{tab}_{key}")) is not None:
            new[key] = value
    if (value := old.get(f"{arch}_{tab}_dcfg")) is not None:
        if preset.get("shift"):
            new["shift"] = value
        elif preset.get("distill"):
            new["dcfg"] = value
    return new


def migrate(settings_file: os.PathLike, new_uid: str) -> bool:
    """`True` if config.json was migrated and now carries `new_uid`"""
    with open(settings_file, "r", encoding="utf8") as file:
        old: dict = json.load(file)

    if old.get("VERSION_UID", None) != OLD_UID:
        return False

    with open(os.path.join(_presets_dir, "builtin.json"), "r", encoding="utf8") as file:
        builtin: list[dict] = json.load(file)

    names = {p["arch"]: p["name"] for p in builtin} | _EXTENSION_NAMES

    shutil.copyfile(settings_file, f"{settings_file}.bak-pre-presets")

    # 1. models per preset
    preset_models: dict = old.get("forge_preset_models", {}) or {}
    for arch, name in names.items():
        models = {}
        if (ckpt := old.get(f"forge_checkpoint_{arch}")) is not None:
            models["checkpoint"] = ckpt
        if (modules := old.get(f"forge_additional_modules_{arch}")) is not None:
            models["modules"] = modules
        if (dtype := old.get(f"forge_unet_storage_dtype_{arch}")) is not None:
            models["dtype"] = dtype
        if models:
            preset_models.setdefault(name, {}).update(models)

    new = {k: v for k, v in old.items() if not k.startswith(("forge_checkpoint_", "forge_additional_modules_", "forge_unet_storage_dtype_"))}
    new["forge_preset_models"] = preset_models
    new["forge_preset"] = names.get(old.get("forge_preset", ""), old.get("forge_preset", ""))

    # 2. sampling settings that differ from the built-in presets
    overrides_file = os.path.join(_presets_dir, "overrides.json")
    if not os.path.isfile(overrides_file):
        overrides = {}
        for preset in builtin:
            arch = preset["arch"]
            changed = dict(preset)
            changed["t2i"] = _sampling(old, arch, "t2i", preset["t2i"], preset)
            changed["hr"] = _sampling(old, arch, "t2i_hr", preset["hr"], preset)
            changed["i2i"] = _sampling(old, arch, "i2i", preset["i2i"], preset)
            if preset.get("shift") and (show := old.get(f"{arch}_show_shift")) is not None:
                changed["shift"] = bool(show)
            if changed != preset:
                overrides[arch] = changed
        if overrides:
            with open(overrides_file, "w", encoding="utf8") as file:
                json.dump(overrides, file, indent=4)

    # 3. options whose type changed
    if isinstance(qa := new.get("quicksettings_accordion"), bool):
        new["quicksettings_accordion"] = ("Closed" if new.get("quicksettings_accordion_starts_closed") else "Opened") if qa else "Off"
    new.pop("quicksettings_accordion_starts_closed", None)

    new["VERSION_UID"] = new_uid
    with open(settings_file, "w", encoding="utf8") as file:
        json.dump(new, file, indent=4, ensure_ascii=False)

    print(f"[Forge Neo] Moved config.json onto the new Preset system (backup: {os.path.basename(settings_file)}.bak-pre-presets)")
    return True
