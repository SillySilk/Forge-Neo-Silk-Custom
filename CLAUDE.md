# Forge Neo — Silk Custom — Project Instructions

A customized fork of Forge Neo: extra ForgeCanvas tools, ControlNet features, region
randomization, model support, and 16 GB-tuned defaults. When merging upstream, preserve
everything under **"Custom work to preserve."**

- **origin** — https://github.com/SillySilk/Forge-Neo-Silk-Custom (branch `neo`)
- **upstream** — https://github.com/Haoming02/sd-webui-forge-classic (branch `neo`)

> Pre-rewrite verbose notes are archived in `CLAUDE.archive-pre-2026-06-rewrite.md`
> (kept as a safety net; deletable once this file is trusted). That file is still present
> as of this writing, and no decision to delete it has been recorded anywhere — treat it
> as still pending, not resolved.

> This repo lives one level deeper than sibling AI projects, at `Forge_neo\forge-neo\`.
> The parent `Forge_neo\` folder also holds `forge-openai-proxy.py`, an `orphan/` dir of
> stray checkpoint files, and `_dotgit-backups/` (archived `.git` dirs from other
> extensions) — none of that is part of this repo.

---

## ⚠️ Launcher — read this first

The **active launcher is `webui.settings.bat`** (it sets `COMMANDLINE_ARGS`). It only *sets*
the args: **run `webui.bat`** (which `call`s `webui.settings.bat` first). Starting
`webui.settings.bat` on its own does nothing visible (cost 15 min on 2026-09-03).
**`webui-user.bat` is gitignored and NOT used** — editing it changes nothing. This cost
real debugging time once; always edit args in `webui.settings.bat`.

- Verify args took effect via the console line: `Launching Web UI with arguments:`.
- Arg changes need a **full process restart** — the in-app "Reload UI" does **not** re-read them.
- **Pre-launch cleanup (2026-09-03):** `webui.settings.bat` first kills any python running this
  repo's `launch.py` and waits until nothing listens on 7860, so a relaunch always lands on 7860
  instead of drifting to 7861. Verified against a live instance. Leaves the forge-neo MCP server alone.

Current confirmed-good args — **treat as the default set** (Anima-primary workflow,
re-confirmed working wonderfully 2026-07-01; heavily A/B-adjusted, so only change one
arg at a time with comparison testing):
```
--api --cuda-malloc --cuda-stream --pin-shared-memory --flash --bf16-unet --autotune --nunchaku --lora-dirs "G:\LORAS" --gradio-allowed-path "G:\LORAS" --ckpt-dirs "G:\Wan\checkpoints" --text-encoder-dirs "G:\Wan\text_encoders" --reserve-vram 2
```
- **`--bf16-unet` is fine for Anima/Z-Image** — they are already native bf16, so it does
  *not* dequantize them. It is also **safe for GGUF checkpoints** (Klein/ERNIE/Krea/Wan/Qwen):
  `loader.py:448` catches `state_dict_dtype == "gguf"` *before* `override_dtype` is ever read at
  `:455`, so `--bf16-unet` cannot dequantize a GGUF UNet. Avoid it only for **fp8** models.
- **`--pin-shared-memory`** — back in the preferred set. If other apps get starved of RAM, drop it.
- **`--lora-dirs "G:\LORAS"`** — LoRAs live on the G: drive; **`--gradio-allowed-path "G:\LORAS"`** lets the UI read them.
- **`--reserve-vram 2` is load-bearing — do NOT drop it.** Measured 2026-07-27 on Klein 4B
  (1024², 20 steps): with it, text-encode cost 3.55 s; **without it, 28.34 s** and total gen
  24.09 s → 51.68 s (**2.1× slower**). Removing the reserve lets the allocator over-commit, so
  pulling the text encoder in evicts far more. The old note claiming this arg was "dropped" was
  wrong — it is in `webui.settings.bat` and must stay.
- **`--bnb` was REMOVED 2026-08-20** — upstream commit `4e94f1fd` deleted bitsandbytes support
  entirely (`backend/operations_bnb.py` gone, zero `bnb` references left). `modules/shared_cmd_options.py:13`
  uses **strict `parse_args()`**, so leaving `--bnb` in `webui.settings.bat` is a **hard launch crash**
  ("unrecognized arguments"), not a warning. No impact here: none of our models are nf4/fp4.
- **`--tiled-conv2d 512`** (→256/128) is still the knob to re-add if VAE-decode OOM resurfaces.

---

## Test-driving & logs — you have full permission here

**Standing instruction:** whenever a change *can* be exercised by running the app, do it — start
the program, reproduce, read the log, fix, restart, confirm. Don't stop at "compiles" or a
unit-level repro. Most bugs here are visible directly in the runtime log, so reach for the log
before theorizing. **You may start and stop the program and run generations freely** without
asking each time — testing is expected, not exceptional.

**Why it's safe:** this repo is backed up on GitHub (`origin/neo`). Anything you change locally is
reversible (`git restore` / `git checkout origin/neo -- <file>` / reset). You cannot permanently
break it as long as that backup holds — so don't be timid about test runs.

**Where the logs are (important nuance):** `webui.bat` runs `launch.py` and prints to the
**console** — it does **not** auto-write a runtime log file. `tmp/stdout.txt` / `tmp/stderr.txt` are
only the env-probe logs (python/pip/venv checks), *not* the app output. So to "check logs," you
must capture the console yourself.

**How to test-drive headlessly** (the args already include `--api`):
1. Launch with output captured, in the background:
   `venv/Scripts/python.exe launch.py <args from webui.settings.bat> > tmp/run.log 2>&1` &
   (or run `webui.bat` redirected — but it ends in `pause`, so background + redirect is cleaner).
2. Poll `tmp/run.log` until `Running on local URL:  http://127.0.0.1:7860` appears.
   **Gotcha (cost real time during the LoRA Tidy project):** Gradio prints that line to
   **stderr**, not stdout. A single `> tmp/run.log 2>&1` redirect still catches it, but if you
   split stdout/stderr into separate files (e.g. `-RedirectStandardOutput` /
   `-RedirectStandardError` in PowerShell), you must poll **both** files, or the ready-check
   never fires even though the server is up.
3. Drive a generation via the API (`POST http://127.0.0.1:7860/sdapi/v1/txt2img` or `/img2img`),
   including the ControlNet / Forge-Couple payload needed to reproduce the case.
4. Read `tmp/run.log` for the error / success markers (e.g. `Loaded Control-LLLite (Anima) (N modules)`).
5. Stop the server (kill the launch.py process / free port 7860) before editing, then repeat.
6. **When the work is done, close Forge.** The user closes it after work and starts it again
   with `webui.bat` when they want it, so never leave a test instance running. First check
   `/sdapi/v1/progress` shows no job, then stop the venv python, then tell the user it's closed.

Three gotchas learned 2026-09-04 (each cost a failed run):
- **Wait for the `Startup time:` line, not `Running on local URL:`.** Gradio accepts requests
  before the script-args table exists; a txt2img sent in that gap dies with
  `IndexError: list assignment index out of range` in `init_script_args`.
- **Never keep test outputs under `tmp/`.** `clean_temp_dir_at_start` deletes every `*.png`
  there at each launch, so a restart mid-test wipes your reference images. Write to the
  session scratchpad instead.
- **A stale browser tab reconnects and re-sends its old checkpoint.** If the UI is open in a
  browser (yours or the user's), the page's reconnect after a restart pushes its dropdown
  state — it switched the model to a nunchaku Qwen-Image-Edit checkpoint under a running API
  request (`AssertionError: You do not have Qwen 2.5 state dict!`). Check
  `netstat -ano | findstr :7860` for `ESTABLISHED` browser PIDs and `/sdapi/v1/progress`
  before restarting; the user may be generating from that tab.
- `taskkill /PID` and `tasklist /FI` do **not** work from Git Bash (MSYS turns `/PID` into a
  path). Use the PowerShell tool: `Stop-Process -Id <pid> -Force`.

Reproduce → log → fix → re-run is the loop. A fix isn't "verified" until the log shows it.

---

## Custom work to preserve on every upstream merge

Back up first (`git branch neo-backup-YYYYMMDD`), merge, then re-apply/verify these.
Files marked ⚠ conflict on essentially every merge.

### ForgeCanvas — `modules_forge/forge_canvas/canvas.js` ⚠
Never take upstream's `canvas.js` wholesale (it has **none** of our customs). Hand-merge
and keep all of these (runnable check: every one of
`forgeCanvasInstances|drawWithStamps|_scatterJitterCache|no_shapes|scribbleRotation|scribbleHeight|MAX_HISTORY|_abort`
must grep in `canvas.js`, and the file should stay ~2.3× upstream's line count — ours ~1750+,
upstream ~750):
- constructor params `no_shapes`, `scribbleRotation`/`scribbleRotationFixed`, `scribbleHeight`/`scribbleHeightFixed`
- `window.forgeCanvasInstances` registry (the ForgeUI-MaskEraser extension depends on it)
  + `destroy()` / `AbortController` teardown of document-level listeners
- `drawWithStamps` stamp-shape drawing system (+ `shapes.js`, loaded via `canvas.py`)
- scatter brush with per-stroke jitter cache (`_scatterJitterCache`)
- built-in Shift-key eraser left **commented out** (it conflicts with ForgeUI-MaskEraser)
- 50-step undo (`MAX_HISTORY`) vs upstream's `HISTORY_LIMIT = 16`; history entries are PNG
  data URLs, not raw ImageData
- Shape **stroke/outline was removed 2026-11-08** (user decision; it never drew right): no Stroke
  Color picker, no Stroke Width slider, no Fill/Outline toggle (`H`, `Shift+E`). Stamped shapes are
  always filled with the one brush colour. Do not bring it back on a merge.
- **Inpaint mask look: grey only (2026-11-08, user choice).** `drawWithStamps` (rect/triangle brush,
  rotation, width ≠ height, scatter) ignores `contrast_scribbles` and paints the solid mask colour,
  so with "Use high-contrast brush" on, one mask mixed checkerboard and grey. That setting
  (`img2img_inpaint_mask_high_contrast`) is now **off**: everything paints `#808080` at 75%.
  Display only; the mask sent to generation is just the painted alpha. Sketch canvases start black.

### ControlNet — `sd_forge_controlnet` ⚠ `controlnet_ui_group.py`, `controlnet.py`
- Tabbed batch UI: **Single Image / Batch Folder / Batch Upload** (galleries). Keep the
  `gr.Tabs` structure and fold upstream's additions (canvas_editor, download-preview, etc.) *inside* it.
- Those nested tabs are `.tabitem` too, so `javascript/active_units.js` and `javascript/openpose_editor.js`
  filter to the **unit** tabs only (2026-11-15, `// CUSTOM (Forge Neo)`). Without it both threw on every page
  load and the unit badge / active-unit highlight never attached. Upstream edits these files; re-check on merge.
- `controlnet.py` uses upstream's `try_load_supported_control_model` — our old
  `cached_controlnet_loader` was undefined/broken; do not reintroduce it.

### sd-forge-couple — Krea 2 fork (2026-09-04) ⚠ own repo, not this one
Runs branch **`krea2-lora`** of our public fork `SillySilk/sd-forge-couple` (`origin` = fork,
`upstream` = Haoming02). It is stock upstream `c7884e8` plus a third engine for **Krea 2**
(`lib_couple/krea.py` + `krea_bias.py`: joint-attention-bias regional prompting; global
lines are *derived* from full-frame masks, so Couple's own UI drives everything with no new
controls) and **regional LoRAs on Krea 2** (`krea_lora.py`: a `<lora>` tag on a region line
applies only there). Offered upstream as two stacked PRs: `krea2` (regions,
[PR #148](https://github.com/Haoming02/sd-forge-couple/pull/148)) and `krea2-lora` (open it
once PR 1 lands, after rebasing onto `upstream/main`). Spec + plan:
`docs/superpowers/{specs,plans}/2026-09-04-forge-couple-krea2*.md` (local, gitignored).
- Krea-only knobs live in **Settings → Forge Couple**: `[Krea 2] Region Blend` (0.25; above
  0.4 seams / duplicates) and `[Krea 2] Regional LoRA` (on). Edit / reference mode is
  unsupported (one warning, plain image). Regional generations run on SDPA, ~27% slower.
- Verified 2026-09-04 on Krea 2 Turbo: Basic None / First / Last, Advanced swap, Mask via API
  and via the UI editor, CFG 3 + negative, hires with Compatibility off, edit mode inert,
  plain-before/after byte-identical, Anima through Couple byte-identical to upstream `main`,
  two character LoRAs each confined to its own line.
- The Extensions-tab updater does `git reset --hard origin/<current branch>`; origin is our
  fork, so updating is safe. Take upstream changes by rebasing `krea2` then `krea2-lora` onto
  `upstream/main`, re-running `tests/test_krea_*.py` and one live Krea generation.
- **Supersedes `sd-forge-krea-regional`** (disabled in `config.json` 2026-09-04, kept on disk).
  Its mask-editor port and `layout.py` have no equivalent here because Couple's own UI is used.
- The old 2026-08 local fork (regional_anima/qwen/flux, Region Blend slider, mask presets,
  Randomize Regions, the +3 `tile_funcs` index shift) stays retired — do not reintroduce it;
  recoverable from extensions-repo tag `pre-update-2026-08-29`, presets in
  `../_extension-backups/sd-forge-couple-customs-20260829/`.

### LoRA folder picker ⚠ (added 2026-08-25) — 5 files, 3 of them upstream's
An **"Active Lora folder"** `<select>` in the LoRA tab's control row, right next to Search.
Auto-populated with the immediate subfolders of the LoRA roots; picking one scopes the tab
(and what can be loaded) to that folder, with no restart. Every LoRA is model-specific, so a
flat list mixes Krea 2 / Anima / Klein together — `G:\LORAS` is now organised by model
(`Anima`, `krea2`, `Klein`, `controlnet`).

All edits are marked `# CUSTOM (Forge Neo)`:
- `extensions-builtin/sd_forge_lora/networks.py` — `ALL_LORA_FOLDERS`, `lora_root_dirs()`,
  `available_lora_folders()`, `active_lora_dirs()`; `process_network_files()` iterates
  `active_lora_dirs()` instead of `[shared.cmd_opts.lora_dir, *shared.cmd_opts.lora_dirs]`.
  A renamed/deleted folder falls back to all roots **with a warning**, never an empty tab.
- `extensions-builtin/sd_forge_lora/scripts/lora_script.py` — the `lora_active_dir` option.
  Upstream edits this options block; expect conflicts.
- `extensions-builtin/sd_forge_lora/ui_extra_networks_lora.py` — `create_folder_selector_html()`
  builds the `<select>`; `set_active_dir()` applies it (`run_callbacks=False`, since the
  refresh that follows re-scans anyway) and saves `config.json`.
- ⚠ `modules/ui_extra_networks.py` — base no-op `create_folder_selector_html()` /
  `set_active_dir()`, the `folder_selector` page param, and the hidden
  `{tabname}_{page}_active_dir` textbox + `_set_active_dir` button in `create_ui()`
  (mirrors the existing `_extra_refresh_internal` bridge pattern).
- ⚠ `modules/ui_extra_networks.py` — `directories_for_browsing()`, used by
  `create_tree_view_html()` and `create_dirs_view_html()` in place of
  `allowed_directories_for_previews()`. **Keep these two separate.** The latter is a
  *permission* list (gradio allowed paths at `:88`, save-preview safety at `:837`) and must
  stay wide, or previews break when the active folder changes; the former is what the folder
  chips and tree enumerate. Without this split the chip row still listed every `Anima\...`
  folder while `krea2` was selected, which defeats the whole feature.
- ⚠ `html/extra-networks-pane.html` — the `{folder_selector}` slot after the search div.
  **Any page param added here must also be added to `create_html()`'s `page_params`** or
  `.format()` raises `KeyError`.
- ⚠ `javascript/extraNetworks.js` — `extraNetworksControlFolderOnChange()`; `style.css` —
  `.extra-network-control--folder`.

**The folder follows the UI Preset (2026-11-15).** `syncLoraFolderToPreset()` in `javascript/extraNetworks.js`
(`LORA_FOLDER_BY_PRESET`: anima→Anima, klein→Klein, krea→krea2, moss→Moss, qwen21→Qwen2.1; any other preset → All)
runs on page load and on every preset change, wired in ⚠ `modules_forge/main_entry.py`. A folder picked by hand
holds until the next preset change or reload. **Gradio never fires a `.then()` chained after a js-only step**, so
the preset-change hook calls `clickLoraRefresh(); syncLoraFolderToPreset();` in one js step; a second
`.then(js=...)` silently never runs. Verified live: moss 62, krea 536, wan → All 733, both tabs.

Gotchas:
- **Turn `lora_preset_filter` OFF.** It compounds with the folder picker: with folder=`Anima`
  and UI Preset `krea` it hid 121 of 129 cards. The picker replaces it and needs no tagging.
  Set to `false` 2026-08-25.
- The control row is **duplicated in the DOM** (the pane copy plus the one the JS moves into
  the tab nav), so `#{tabname}_lora_folder_select` matches two elements — pre-existing for
  Search/Sort too. Use `querySelector`, not a strict single-element locator.
- Options registered by this extension never appear in the `/sdapi/v1/options` **GET** (the
  response model is built before extension options register) — pre-existing for
  `lora_preset_filter`/`sd_lora`. `POST` works, which is how this is testable headlessly.
- `config.json` is **gitignored** and is rewritten by a running Forge — never hand-edit it
  while the app is up, the edit will be silently clobbered.

Verified live 2026-08-25: picker renders in txt2img **and** img2img next to Search; switching
to `Anima` gives 129 cards, `krea2` gives 167, matching disk exactly; selection survives a
refresh; 0 tracebacks.

### Checkpoint dropdown filtered by UI Preset ⚠ (added 2026-10-22)
The Checkpoint dropdown lists only checkpoints of the selected preset (anima → Anima files, moss →
MOSS files, ...). The type is read from **inside** each file, not the filename: `modules_forge/checkpoint_arch.py`
builds meta tensors from the safetensors/GGUF header and runs `huggingface_guess.guess` on them
(all 28 files in ~1 s, cached by path+size+mtime), then maps the guess class to a `PresetArch` name.
Files it cannot recognize are listed under every preset, with a warning in the log.
- ⚠ `modules_forge/main_entry.py` — `checkpoint_choices(preset)`; `refresh_model_list()` and
  `on_preset_change()` use it. `refresh_models()` still returns the **full** list on purpose
  (ADetailer, merge-studio and `modules/ui.py` call it). If the preset's remembered checkpoint is of
  another type, `on_preset_change()` picks the first matching one.
- `modules/shared_options.py` — `forge_filter_checkpoints_by_preset` (Settings, on by default) turns it off.
- A new upstream model class needs a line in `_CLASS_TO_PRESET`, or its files show under every preset.
- Verified live: moss 5, anima 3, krea 6, klein 3, wan 5, qwen21 3, matching the files on disk exactly.

### Kromoss: settings that follow a checkpoint ⚠ `main_entry.py` (added 2026-12-29)
Picking a checkpoint with `kromoss` in its file name sets 8 steps, CFG 1.75, Euler / Simple on both tabs (hires too); picking
another MOSS model puts the previous values back; changing the UI Preset just uses that preset's values. `PROFILES` in
`modules_forge/checkpoint_settings.py` holds the table (add a line for another such model); one `checkpoint_settings.wire(...)`
line in `forge_main_entry()` connects it.
- Its speed LoRA (`G:\LORAS\Moss\speed\Kromoss 8 steps`, weight 0.7) is added to the end of the prompt by
  `extensions-builtin/sd_forge_checkpoint_settings` when an image is made. Not added above 12 steps (then it runs as a normal
  ~50-step, CFG 3 model); a tag for it already in the prompt wins. API calls get the LoRA but must send their own steps / CFG.
- Files: `lodestones/Kromoss` (Apache-2.0), int8 convrot + `8-steps-dmd-lora`.
- Measured 1280², seed 777, layout prompt: Kromoss 15 s sampling, Shutter v2.0 at 25 steps CFG 6 55 s; every box in place.
  "Automatic (fp16 LoRA)" (on-the-fly) was 3x slower (50 s) for a slightly cleaner face; the plain merge is fine.
- Tests: `extensions-builtin/sd_forge_checkpoint_settings/tests/`. Verified in a browser: pick, un-pick, preset round trip, reload.

### Krea 2 reference size + edit LoRAs ⚠ `backend/diffusion_engine/krea.py`, `backend/misc/image_resize.py` (added 2026-12-29)
Krea 2 references keep up to 2048x2048 worth of pixels whatever `reference_max_side` (1024) says: `resize_reference(..., max_side=2048)`.
At 1024 a 1152x1664 reference came back with doubled edges (upstream issue 1668). MOSS / Qwen still use the setting.
`G:\LORAS\krea2\image edit mode\`: `Krea2 Identity Edit v2` (same person, new scene) and `Krea2 General Edit v2` (change one thing), r128,
conradlocke, V2 = non-commercial. One at a time, weight 1, 8 steps, CFG 1, picture in ImageStitch (the auto-switch ticks the reference
setting). About 2 min per edit at 1152x1664. This supersedes the "open quality issue" note further down for these LoRAs.

### [Krea2] Person to Person box — `sd_forge_reference_autoswitch/scripts/krea_person.py` (added 2026-12-29)
A second Quicksettings box next to `krea2_do_reference` (`krea2_person_to_person`; pinned in `quicksettings_list`). Ticking it ticks the
reference box; unticking it keeps the reference box only while ImageStitch holds a picture (wired in `reference_autoswitch.py`, needs both
boxes pinned). While on, `process()` adds the LoRA from **Settings → Krea 2 Person to Person** (`krea2_person_lora`, `krea2_person_lora_weight`;
default `Krea2 Identity Edit v2` at 1) to the end of the prompt, only on Krea 2 and only with a reference picture (img2img's own picture
counts). A tag for that LoRA already in the prompt, by file name or alias, wins. When a new version comes out, change it in Settings, not in code.
- `add_tag()` is shared with the Kromoss add-on and lives in `modules_forge/checkpoint_settings.py`.
- Verified in a browser: every box / photo combination, the Settings dropdown, and a two-photo swap (scene first, person second, 1280², the preset's
  9 steps ER SDE: about 3 min sampling). The person's own sweater carried over despite the prompt, a known limit of the LoRA. Tests: `tests/test_krea_person.py`.

### JSON Builder → moved out to MOSS Layout (2026-11-15)
All of our JSON Builder work (follow txt2img size, LoRA picker, reference image, editing tools, characters,
tags / palette, Thing-o-Matic panel) now lives in its own public extension
**[SillySilk/sd-forge-moss-layout](https://github.com/SillySilk/sd-forge-moss-layout)** (AGPL-3, branch `main`),
installed at `extensions/sd-forge-moss-layout` (own `.git`, ignored by the extensions repo). Its tab is **MOSS Layout**;
its working notes are in that repo's `CLAUDE.md`. Everything is renamed (`ml-` / `ml*` / `/moss_layout/characters`)
so it runs beside the stock builder. Personal `.jbcast` casts live in its `characters/` (gitignored there).
- **`extensions-builtin/sd_forge_json_builder` is upstream's again** and is in `disabled_extensions`. Take upstream's
  version on every merge; never re-customise it. The old customs are in history up to `12bda952`.
- **Boxes from picture** (2026-12-28) runs the installed LoRA Forge in the background; its folder is the option
  `moss_layout_lora_forge_dir`. The extension's `CLAUDE.md` lists the LoRA Forge functions it relies on.
- The prompt format is unchanged, so the MOSS regional LoRA add-on and the sd-dynamic-prompts `_protect_layout` fix
  work with MOSS Layout prompts exactly as before.
- Upstream PRs #1591-1593 (from the built-in era) may still be open; if they merge, nothing here changes.

### MOSS inpaint: only the boxes under the mask (added 2026-12-28)
Lives in the MOSS Layout extension (`scripts/moss_inpaint.py`, notes in its `CLAUDE.md`); toggle `moss_inpaint_boxes` is in Quicksettings, on.
This repo's part: `sd_forge_moss_regional_lora/scripts/moss_regional_lora.py` reads `p._ml_inpaint_prompts` (the cut-down prompt) before
`p.all_prompts`. The disabled `_mp` engine does **not**: it plans item numbers in `before_process_batch`, maybe before the cut. Fix that
before re-enabling it. Verified in the browser on a garden layout (Shutter v2.0): toggle off painted a mini garden into the rose bed, on gave
only roses; two boxes with a global, a box and a dropped LoRA; Whole picture. Since then only the unpainted boxes are cut; the main
caption, tags and Extra stay word for word (owner's decision; run live on the garden). Not covered: upscaled / cropped pictures, ADetailer's pass.

### Wrong-model LoRA pop-up (added 2026-11-20) ⚠ `networks.py`, `extra_networks_lora.py`, `main_thread.py`
A LoRA that patches nothing into the loaded model (e.g. a MOSS LoRA on Krea 2) is listed in `mismatched_networks`
with a plain reason (`mismatch_reason()`: model name + the LoRA's own architecture or its `G:\LORAS` folder), and a
15 s browser pop-up says `LoRA skipped, wrong model: ...`. `main_thread.py` runs each task in the caller's
`contextvars` context, or `gr.Warning` never reaches the browser. Skipped for nunchaku. Marked `# CUSTOM (Forge Neo)`.

### `backend/loader.py` — Qwen3 fp8 upcast ⚠
Keep the separate `elif state_dict_dtype in [torch.float8_e4m3fn, torch.float8_e5m2]:`
branch that upcasts fp8 text-encoder weights to float16 (fp8 loses text-comprehension
precision; matters for Z-Image). Upstream folds fp8 in with nf4/fp4/gguf. Marked `# CUSTOM (Forge Neo)`.

### MOSS regional LoRA — `extensions-builtin/sd_forge_moss_regional_lora` (added 2026-10-30)
Our own add-on, no upstream files touched. A `<lora:...>` tag inside a JSON Builder **item** caption
(the per-item **+ LoRA** button) acts only inside that item's box; tags in the summary caption or
Extra stay global. Same subtraction as the Couple Krea 2 fork's `krea_lora.py`: Forge merges the LoRA
everywhere, then its low-rank delta is subtracted from every token outside the item's box, and from
every text token outside that item's `{...}`. No attention bias: MOSS already places items from
the bboxes. On/off: Settings → MOSS Regional LoRA (`moss_regional_lora`, on). Infotext:
`MOSS regional LoRA: name: item N`. Tests: run `tests/test_*.py` directly with the venv python.
- Patches swap `MOSSImage._forward` and `moss_image.linear_input_act` (the int8 `ffn_down` path never
  calls the module's forward). Restored in `postprocess`. Reference-in-sequence edit modes are skipped.
- Forge loads the **slow** Qwen tokenizer (no character offsets); the add-on loads the fast one from
  the same folder and refuses to run if the two disagree on ids.
- LoRAs trained on separate `q`/`k`/`v` (e.g. ComicMIX) reach MOSS's fused `qkv` as offset patches;
  they are stacked into one low-rank pair. Before that fix 126 layers stayed global.
- sd-dynamic-prompts used to strip every `{ }` from a JSON Builder prompt (its variant syntax), breaking
  the layout. **Fixed 2026-10-30** in its `silk-custom` branch (`_protect_layout` in `dynamic_prompting.py`):
  the layout's own braces are hidden from the parser, so `{a|b}` and `@@wildcards@@` inside captions still work.
  If that extension is ever reset to upstream, the bug comes back.
- Verified 2026-10-30 (Artius 8 steps and Base CFG 3): Homer + plain woman, ComicMIX on one person,
  Homer + Marge each in its box; no tracebacks, no slowdown.

### MOSS regional LoRA, Moonpack-style engine — `extensions-builtin/sd_forge_moss_regional_lora_mp` (added 2026-11-23)
A second box-LoRA engine next to the Original, ported from moonwhaler/comfyui-moonpack 0.4.0 (commit `d4ce788`,
GPL-3.0; credit header on each ported file). Package `lib_moss_regional_mp`, script `moss_regional_lora_mp.py`.
- **Not yet tried live** (the owner was using Forge). Verified by unit tests and a tiny CPU model test only.
- **Switch:** accordion "MOSS regional LoRA" in the txt2img/img2img panel, **Engine** = Original (default) /
  Moonpack-style / Off. `process()` sets `p._moss_regional_engine`. Original runs as before; Off = plain Forge
  (LoRAs global); Moonpack-style = this engine. Sliders: feather, skirt, text tokens, ownership, measure until, spill, start, end, strength multiplier.
- **Gate in the Original:** `process_before_every_sampling` in `sd_forge_moss_regional_lora/scripts/moss_regional_lora.py`
  returns right after `engine.unpatch()` unless `_moss_regional_engine` is "Original" (absent counts as Original). Keep that line.
- **Faithful port:** add-only (zero LoRA outside the mask); item 1 is front-most and takes any overlap; layers with no
  token axis (vec) get no box LoRA; text modes: masked (none), own caption (box caption tokens, positive rows only,
  text embedder weight 0), global (all text, negative rows too); ownership boxes or attention (measured over the first steps).
- **Prompt handling:** box `<lora:...>` tags are taken out of the prompt only when the engine is Moonpack-style, so Forge
  never merges them; the Original's behaviour is untouched. Hires prompts are stripped for the batch and restored in `process_batch`.
  If the hires prompts plan different box LoRAs, the tags stay in them and Forge merges those LoRAs globally in the hires pass
  (warning and infotext say so). Off leaves the tags in, so LoRAs go global.
- **Swaps** (restored in `postprocess`): `MOSSImage._forward`, `moss_image.linear_input_act`, and `MOSSImage.preprocess_refs`
  (reference blocks see only reference tokens, so no box LoRA there).
- **Hires pass:** start/end map onto the full sigma schedule, not the hires slice.
- **Infotext:** key shared with the Original ("MOSS regional LoRA"); this engine's line starts with "moonpack-style".
  Cleared per batch (after the gate, so the Original's line stays). Every skip logs `[MOSS Regional LoRA mp]` and adds its reason to the infotext.
- **Engine-side skips drop the box LoRA, they do not make it global:** tokenizer mismatch, not a layout at encode time,
  references in the sequence, batch mismatch, and LoKr / LoHa / OFT layers (only plain LoRA layers can be masked). The tag was already
  taken out of the prompt, so that LoRA is simply absent for the skipped part.
- **Tests:** from the forge-neo root, `venv/Scripts/python.exe extensions-builtin/sd_forge_moss_regional_lora_mp/tests/<file>.py`
  for each `test_*.py`; Original: `extensions-builtin/sd_forge_moss_regional_lora/tests/test_*.py` (includes `test_engine_switch.py`).

### ImageStitch reference auto-switch — `extensions-builtin/sd_forge_reference_autoswitch` (added 2026-12-11)
Our own add-on, no upstream file touched. A picture put into ImageStitch Integrated (txt2img or img2img) ticks its
accordion on and sets the `moss_do_reference` quicksetting to ai-toolkit; deleting the last picture or Clear All
References sets it back to Disable (ai-toolkit turns img2img into edit mode). Wired from the quicksetting's
`after_component` hook, so it only acts while `moss_do_reference` is in Quicksettings. A gallery value set by a button
handler does not fire the gallery's change event here, so Delete / Clear are hooked themselves; if upstream renames those
buttons the switch-off stops working. Verified in a browser on both tabs.
- **Krea 2 too (2026-12-16):** the same picture also ticks `krea2_do_reference` ("[Krea2] Enable Reference"), and emptying
  the gallery unticks it, so Krea 2 img2img works again with no references. Each setting is wired only if it is in Quicksettings
  (`quicksettings_list` now has both). Verified in a browser: add → Krea ticked + MOSS ai-toolkit; Clear → both off.

### `backend/attention.py` — `enable_gqa` in `attention_flash` (added 2026-12-11)
With `--flash`, `attention_flash` dropped `enable_gqa`, so a masked GQA LLM call fell back to SDPA and died
("size of tensor a (32) must match ... (8)"). Ideogram's Magic Prompt hit it every time. Both SDPA calls in that function
now pass `enable_gqa=gqa`. Marked `# CUSTOM (Forge Neo)`; upstream edits this file.

### `backend/nn/moss_image.py` — mixed-length prompt batches (added 2026-10-28)
MOSS-Image reads every text token, but Forge pads a shorter prompt in a batch by repeating its last
token (`prompt_parser.stack_conds`). With sd-dynamic-prompts and batch size > 1 each image has its own
prompt, so those images came out wrong. `prompt_lengths()` spots the padding (also when the padded
prompt was then tiled against the negative by `ConditionCrossAttn.concat`), and `forward()` runs each
such sample alone at its real length, with `cond_or_uncond` sliced to match. A batch with no padding
takes the unchanged path (`_forward`). Marked `# CUSTOM (Forge Neo)`; upstream edits this file, so
expect conflicts. Verified on a tiny CPU model: patched batch = per-sample runs exactly (diff 0.0),
unpatched differs.

### `modules/shared_options.py` — MOSS edit method trimmed (2026-11-01)
`moss_do_reference` offers only **Disable / ai-toolkit**; upstream's `Moss-Image-Edit` choice is removed
(`# CUSTOM (Forge Neo)`). A/B on MOSS Moody (seed 777, 25 steps, CFG 3): armV5 + ai-toolkit did the full edit
(red shirt *and* snow; cat + glasses), chinoll + Moss-Image-Edit missed the snow, and no LoRA could not edit.
The chinoll LoRA was deleted from `G:\LORAS\Moss`. The engine's `REFERENCE_METHODS` entry is upstream and left alone.
Upstream edits this options block, so expect the line to conflict on a merge; keep our two-choice tuple.

### `modules_forge/utils.py` — resolution guard ⚠
`resize_image_with_pad` has a custom `if resolution <= 0:` guard (avoids div-by-zero /
negative resize on odd ControlNet inputs). Upstream lacks it. Marked `# CUSTOM (Forge Neo)`.

### `modules/generation_parameters_copypaste.py` — compat shim
Upstream renamed this module to `modules.infotext_utils`. We added a shim re-exporting the
old name so legacy extensions (sd-dynamic-prompts, forge2_cleaner) still import successfully.

### Not custom anymore — do NOT recreate
- **ERNIE-Image** is now **official upstream**: use `backend/diffusion_engine/ernie.py`,
  `backend/nn/ernie.py`, `Ministral3_3B`, `backend/huggingface/baidu/ERNIE-Image/`. Our custom
  `ernie_image.py` / `ernie_engine.py` / custom `Ministral3` were deleted June 2026 (untested duplicate).
- **LTX-Video** was discarded June 2026 (never worked) — all wiring removed. Verify with a **precise**
  pattern (plain `git grep -i ltx` is NOT clean — it matches token-vocab JSON under
  `backend/huggingface/`, a `Ltxt` variable in `backend/nn/pixeldit/model.py`, and these docs):
  `git grep -iE 'ltx[-_]?video|ltxv|LTXVideo|ltx_pipeline' -- '*.py' '*.js' ':!backend/huggingface/*' ':!CLAUDE*.md'`
  should be empty.
- **Z-Image ControlNet** was removed July 2026 (no longer using Z-Image; the misto-line default
  model was gone and the port had an inert start/end-percent bug). Deleted:
  `modules_forge/supported_controlnet_zit.py`, `backend/nn/lumina_controlnet.py`, the registration
  import in `supported_controlnet.py`, the patch hooks in `backend/nn/lumina.py`, and
  `javascript/controlnet_defaults.js` (hardcoded the removed `mistoline_v10`). Z-Image *model*
  support (`backend/diffusion_engine/zimage.py`, `zit` preset) is upstream and stays.
- **ForgeCanvas modular refactor** was abandoned and deleted July 2026 (`forge_canvas/modules/`,
  `build-canvas.sh`, `REFACTORING_*.md`, `.backup` files). The live files are the monolithic
  `canvas.js` + `shapes.js` only — never run a "build" step; edit `canvas.js` directly.

### Extensions cleanup — 2026-12-05 (owner runs only MOSS + Krea 2)
Deleted from `extensions/`: ADetailer-Neo, PussyWagon, ScribeNEO, composer_forge_neo, minimax-h3, moss-image-forge-neo,
sd-forge-emotions, sd-forge-ic-light, sd-forge-krea-regional, sd-forge-lora-tidy, sd-webui-mosaic-outpaint, FreeU/SAG/PAG neo,
sd-forge-cleaner (self-authored ones recoverable from extensions-repo commit before `4ab18ac`). Built-ins are **switched off,
not deleted** (deleting breaks upstream merges): `disabled_extensions` = json_builder, controlnet + 4 preprocessors,
controlllite, ipadapter, radial, compile. Empty leftover folders `sd_forge_mod_guidance`, `seed-variance-enhancer` removed.
The inventory below predates this; entries for removed extensions are history. Overview page: https://claude.ai/artifact/JkevoKKjSNnWtgP6hr9ccK
- 2026-12-11 (user's call): `sd_forge_pid` and `sd_forge_sparse` added to `disabled_extensions`; `--sd-webui-ar-plusplus`
  (Aspect Ratio buttons) **deleted** (no local edits; reinstall from github.com/altoiddealer/--sd-webui-ar-plusplus).
  Both MOSS regional LoRA add-ons (`sd_forge_moss_regional_lora`, `_mp`) also disabled: box `<lora>` tags now apply globally.
- 2026-12-12 (user's call, after a MOSS compatibility check): **deleted** `ideogram-forge-neo`, `neo-krea2-conditioning`,
  `sd-webui-reactor-Nsfw_freedom`, `sd-webui-merge-studio` (all stock GitHub copies, no local edits) and the Ideogram model files
  (checkpoint, `TE (Ideogram)`, `G:\LORAS\Ideogram`). Forge Couple kept for Krea 2. Guide: https://claude.ai/artifact/44hnrL1AHZe3Zt1t9QQEia
- `sd-civitai-browser-neo` is **not** in `disabled_extensions` (notes below say disabled) — it is live.
- Soft MOSS faces = ADetailer Ultimate (0.4 denoise face redraw, settings remembered via `ad_remember_last_settings`), not a bug.
  `adetailer-ultimate` was then **deleted** (user's call: softness seen even with it off). Reinstall from
  github.com/xXIlRizzoXx/adetailer-ultimate if wanted. Leftover `ad_*` keys in config.json are inert.
  **Reinstalled 2026-12-06** at the owner's request (v26.2.0+plus.10, own `.git`). Its remembered settings may
  turn the face redraw back on: check the ADetailer accordion is off when softness matters.

### Extensions inventory — upstreams & update status (audited 2026-08-29)
`extensions/` is its own repo (`SillySilk/forge-neo-silk-extensions`), **not** part of this
one. All were brought to their upstream HEAD on **2026-08-29** (restore point: extensions-repo
tag `pre-update-2026-08-29`).

**Nested `.git` restored 2026-08-30** — every extension with an upstream now carries its own
repo, so **Forge's Extensions tab checks and applies updates itself**. Just use the tab; the
old `--git-dir=_dotgit-backups/...` dance is obsolete. (`_dotgit-backups/` is kept as a cold
archive only.)

⚠ **The updater is destructive, and four extensions are deliberately shielded from it.**
`Extension.fetch_and_reset_hard()` runs `git reset --hard origin/<branch>`
(`modules/extensions.py:219`), which erases local changes. So **ADetailer-Neo**,
**ForgeUI-MaskEraser-Extension**, **sd-civitai-browser-neo** and **sd-dynamic-prompts** sit on
a local **`silk-custom`** branch. `origin/silk-custom` does not exist → `check_updates()` hits
its `except` and reports *"unknown (remote error)"* → `can_update` stays False →
`ui_extensions.py:167` never renders the update checkbox → the reset can never fire.
**Do not move these four back onto `main`/`revamp`** — that re-arms the wipe. Take upstream
changes by rebasing `silk-custom` by hand.

Because git cannot track files inside a nested repo, those 12 directories are **gitignored**
in the extensions repo (history up to `f624332` is still there). Their local modifications are
exported to **`extensions/silk-custom-*.patch`** — the only off-machine copy, since the
`silk-custom` branches have no remote. Re-export them after changing any custom.

Verify the whole arrangement by replaying Forge's own logic — 8 should say `latest`, the 4
custom ones `unknown (remote error)`:
```python
from modules.gitpython_hack import Repo   # run from the forge-neo root with the venv python
```
First-run gotcha: GitPython's `fetch(dry_run=True)` reads `.git/FETCH_HEAD`, which `--dry-run`
never writes, so a repo that has never fetched raises `FileNotFoundError` and shows a bogus
error. One real `git fetch` in that extension fixes it permanently.

| Extension | Upstream |
|---|---|
| `--sd-webui-ar-plusplus` | altoiddealer/--sd-webui-ar-plusplus |
| `ADetailer-Neo` | Haoming02/ADetailer-Neo |
| `composer_forge_neo` | abzaloff/composer_forge_neo |
| `forge2_cleaner` | DenOfEquity/forge2_cleaner |
| `ForgeUI-MaskEraser-Extension` | MrLawli3t/ForgeUI-MaskEraser-Extension |
| `ScribeNEO` | **hirorohi03**/ScribeNEO — account renamed; the old `SiliconeShojo/ScribeNEO` URL 404s |
| `sd-dynamic-prompts` | adieyal/sd-dynamic-prompts (upstream dormant since 2024-07) |
| `sd-forge-couple` | Haoming02/sd-forge-couple — **runs our fork `SillySilk/sd-forge-couple`, branch `krea2-lora`** (see its section above) |
| `sd-forge-ic-light` | Haoming02/sd-forge-ic-light |
| `sd-webui-mosaic-outpaint` | Haoming02/sd-webui-mosaic-outpaint |
| `smart-outpaint` | ruboard/smart-outpaint |
| `sd-civitai-browser-neo` | eduardoabreu81, branch `revamp` — see its own section below |

**No upstream exists** for these — don't go looking:
- `sd_forge_freeu_neo`, `sd_forge_sag_neo`, `sd_forge_perturbed_attention_neo` — local
  revivals of Forge Neo's own built-ins, deleted upstream 2025-07-28 (`05285774 "yeet"`).
  PAG is byte-identical to the deleted original; FreeU and SAG carry local edits.
- `sd-forge-emotions`, `PussyWagon` — self-authored.
- `sd-forge-cleaner` — empty leftover folder, safe to delete.
- `sd-forge-lora-tidy` — self-authored (2026-09-02). Replaces `sd-civitai-browser-neo` for
  preview fetch, trigger words and rename + in-file alias. Spec + plan in its `docs/`.
- `sd-forge-krea-regional` — self-authored (2026-09-03), **DISABLED 2026-09-04, superseded by
  the Couple fork** (see the sd-forge-couple section). Kept on disk as history: the original
  standalone Krea 2 regional prompting (joint-attention bias), regional LoRAs, and a private
  GPL-3 port of Couple's mask editor onto ForgeCanvas. Its one reusable lesson: Forge's API
  init calls `Script.ui()` again (`api.py init_default_script_args`), so any script holding
  UI state must cache the built components per tab. Spec + plans in its `docs/`.

**Local customs still carried on top of upstream** (re-apply after any update):
- **sd-dynamic-prompts**: wildcard delimiter changed `__` → `@@` (avoids LoRA-tag conflicts).
  Also (2026-11-15) `dynamic_prompting_hints.js` merges into Forge's `const titles` with `Object.assign`
  (reassigning threw on every page load and dropped all its tooltips).
  Deliberately **kept** on 2026-08-29; upstream is dormant so there is nothing to take.
  Also (2026-10-30) leaves JSON Builder layout braces alone (`_protect_layout`), see the MOSS regional LoRA section.
- **ADetailer-Neo**: adds a `"None"` entry to the ADetailer-checkpoint dropdown
  (`lib_adetailer/ui.py`) and treats it as unset (`scripts/adetailer.py`), so enabling
  "Use separate Checkpoint" no longer force-overrides the model. Upstream still lacks this.
- **ForgeUI-MaskEraser-Extension**: `eraserBtn.className` (upstream sets `.class`, which is
  not a DOM property — the button renders unstyled without this) plus button sizing and the
  `ERASER_IDLE_BORDER` idle outline. The ForgeCanvas shape-deselect integration that used
  `window.forgeCanvasInstances` was **removed 2026-08-29 at the user's direction** — do not
  reintroduce it. (`canvas.js` still exports the registry; other things may use it.)

### sd-civitai-browser-neo ⚠ — tracked in `SillySilk/forge-neo-silk-extensions`, NOT here
> **DISABLED 2026-09-02** in `config.json` (`disabled_extensions`), superseded by
> `sd-forge-lora-tidy`. Kept on disk with its `silk-custom` branch and patch; do not delete.

Upstream is **[eduardoabreu81/sd-civitai-browser-neo](https://github.com/eduardoabreu81/sd-civitai-browser-neo)**
(fork of BlafKing's archived `sd-civitai-browser-plus`). Its `main` is frozen at v0.9.0;
**all development happens on the `revamp` branch** — that's what we track. Remote `ext-upstream`
is already configured. The extension lives in a *subdirectory* of the extensions repo, so
updating is a snapshot sync (`git rm -r` + `git read-tree --prefix=`), **not** `git pull`.

Synced **2026-08-29** to `revamp` @ `f9ef12b` (24 commits past the previous `04996798`).
Re-apply the item below on every upstream sync — a plain re-sync silently reverts it:

1. ~~**`--lora-dirs` support**~~ — **NOW UPSTREAM, do not re-apply.**
   **[PR #3](https://github.com/eduardoabreu81/sd-civitai-browser-neo/pull/3)** was merged
   upstream at `634a77b` (2026-08-19), and `8ee7019` extended the same fix to `--vae-dirs`.
   On the 2026-08-29 sync the old local hunk conflicted with the merged version in
   `resolve_path`; **upstream's was kept** (it is strictly better — it also covers VAE).
   If a future sync ever loses it, the symptom is downloads ignoring `G:\LORAS` and landing
   in `models/Lora`, because Forge Neo's `--ckpt-dirs`/`--lora-dirs`/`--text-encoder-dirs`
   are argparse `action="append"` **lists** and `Path(list)` raises `TypeError`.
2. **Security hardening** (commit `bb6b76b`, in the **private** `forge-neo-silk-extensions`
   repo) — from a 2026-07-26 audit, all verified against a running install. Touches: aria2
   RPC binding/secret, third-party request headers, archive extraction, HTML escaping, TLS
   verification, URL host matching, and delete safety.

   > **Details are deliberately omitted from this public file** pending upstream disclosure
   > (emailed to the maintainer 2026-07-26). Do not open a public issue/PR or expand this
   > section until the maintainer ships a fix. Full write-up lives in commit `bb6b76b` and
   > the private repo.

> Verify after any sync: `grep -c "rpc-listen-all=false" scripts/civitai_download.py` (→1),
> `grep -c "no_api=True" scripts/browser_sources/*.py` (→6 across 4 files),
> `grep -c "lora_dirs" scripts/civitai_api.py` (→**7** since the upstream merge; was 3), and
> `grep -rE '^\s*except:\s*$' scripts/` should be empty. Ships its own suite: run each
> `tests/*.py` directly with the venv python (stdlib `unittest`, no pytest, no
> `tests/__init__.py`) — **220 tests** should pass (158 before the 2026-08-29 sync).

---

## Local environment & model setup

- **GPU** RTX 4060 Ti 16 GB · **RAM** 32 GB · **Python** 3.13 · main drive (C:) space freed up 2026-07-06, no longer near-full — still worth checking before large downloads.
- **LoRAs** live on `G:\LORAS` (685 files, moved off SSD; served via `--lora-dirs`).
- **Per-model modules** (selected as "additional modules" for each UI preset). All VAE /
  text-encoder files are named `TE (<models it serves>)` / `VAE (<models it serves>)` —
  just the models that need them, plus a variant word only where two would collide
  (`TE (Anima) heretic`). Set by the user 2026-10-20 (was `TE <arch> (...)` since 2026-07-02); the list must name **every** model a file serves, so adding a model means renaming its shared files (done 2026-10-22: `+ MOSS`, `+ Krea 2`, `Klein 4B`). Unused leftovers are named `... (spare)`;
  the dropdown groups TEs and VAEs and says what pairs with what. Lora Forge's training sets
  also store these paths — update `C:\AI\Apps\Lora Forge\sets\*.json` on any rename. Renaming these files is safe:
  Forge detects module type from state-dict contents, not filename; only `config.json`
  (per-preset module lists), `ui-config.json` (PiD defaults), and this doc reference the names.
  | Model | Preset | VAE | Text encoder |
  |---|---|---|---|
  | Chroma1-HD | `flux` | `VAE (Chroma)` | `TE T5-XXL fp8 (Chroma)` (T5 only, no CLIP-L) |
  | Z-Image / Moody Pro Mix | `zit` | `VAE (Z-Image)` | `TE (Z-Image + Klein)` |
  | Anima | `anima` | `VAE (Anima + Krea 2 + PiD)` | `TE (Anima) heretic` (or `base` variant; + T5 tokenizer) |
  | Flux.2-Klein 4B (Q8 GGUF) | `klein` | `VAE (Klein + ERNIE + MOSS)` | **`TE (Z-Image + Klein 4B) heretic Q8.gguf`** — see "GGUF text encoders" below |
  | **Flux.2-Klein 9B** (`snofs…Klein9b…fp8`, the current `klein` preset) | `klein` | `VAE (Klein + ERNIE + MOSS)` | **`TE (Klein 9B) heretic Q8.gguf`** (Qwen3-8B, LuffyTheFox `Qwen3-8B-heretic-Genesis.Q8_0`, 8.7 GB) — the 4B TE fails with "You do not have Qwen3 state dict!" |
  | ERNIE-Image-Turbo (Q6 GGUF) | `ernie` | `VAE (Klein + ERNIE + MOSS)` | `TE (ERNIE)` |
  | Wan 2.2 14B T2V (Q4 GGUF ×2, G:) | `wan` | `VAE (Wan video)` | `TE (Wan video)` (G:) |
  | **Qwen-Image-2.1 Turbo** (Comfy-Org `int8_convrot`, 7.3 GB) | `qwen21` | `VAE (Qwen Image 2.1)` | `TE (Qwen Image 2.1)` (Comfy-Org `qwen3vl_8b_w4a8`, 6.3 GB) |
  | **MOSS-Image SFT** (Comfy-Org `moss_image_sft_int8_convrot`, 5.4 GB; added 2026-10-21) | `moss` | `VAE (Klein + ERNIE + MOSS)` (the full FLUX.2 VAE, as the moss-image-forge-neo extension asks; switched 2026-10-22. `VAE FLUX.2 small (spare)` is Comfy-Org `flux2-vae_small`, a slimmer decoder, kept as a spare) | `TE (MOSS-Image)` (Comfy-Org `qwen3.5_9b_w4a8_gptq`, 7.3 GB). Preset defaults are 50 steps, CFG 3, Euler/Simple: about 57 s at 1024² on the 4060 Ti |
  | Krea 2 Turbo (Q6 GGUF, `krea2_turbo-Q6_K`) | `krea` | `VAE (Anima + Krea 2 + PiD)` | **`TE (Krea 2) heretic`** (2026-12-15: DreamFast `qwen3-vl-4b-heretic_int8`, ConvRot INT8, 4.8 GB, sha256 checked; replaced `TE (Krea 2) Engineer`, same-seed images near-identical). Must be Qwen3-VL-**4B** multimodal: Krea 2 code is 4B-only (`txtdim=2560`); not 8B, not text-only `Qwen3-4B`. Old `TE (Krea 2)` (official fp8) and `Engineer` kept on disk |
  > Chroma is *de-distilled* → use real **CFG 4–5** (not 1.0), ~30 steps. Klein/ERNIE/**Krea 2 Turbo** are
  > distilled → CFG 1, ~8 steps (**Krea 2 Raw** would need CFG 3–5, ~28 steps). Switching the **checkpoint**
  > dropdown does NOT change modules — switch the **UI Preset** dropdown, which auto-loads that preset's
  > `forge_additional_modules_<preset>` list from `config.json` via `on_preset_change` (main_entry.py). An
  > empty/incomplete list = the TE/VAE won't auto-populate (that was the 2026-07 `krea` empty / `qwen` missing-TE bug).
  > `TE (ERNIE).safetensors` was rebuilt 2026-10-21 (the old one had gone missing) from
  > Comfy-Org/ERNIE-Image `text_encoders/ministral-3-3b.safetensors` with `vision_tower.*` and
  > `multi_modal_projector.*` dropped — a missing ERNIE TE shows as "You do not have Mistral3 state dict!".
  > Qwen 2.1 Turbo uses the **`Qwen 2.1 Turbo`** schedule type (`modules/sd_schedulers.py`, the
  > checkpoint's official fixed sigmas) instead of Simple.
  > Unused spares: `TE CLIP-L (spare)`, `VAE (SDXL)`.
  > **MOSS runs on Forge's built-in support; the `moss-image-forge-neo` extension is DISABLED (2026-10-22).**
  > Since the 2026-10-21 merge both claim `image_model: moss_image`. Upstream's `MOSSImage` sits earlier in
  > `model_list.models`, so it wins the match, but it receives the extension's detected config (`freq_dim`,
  > `fused_qkv`, ...) → `TypeError: MOSSImage.__init__() got an unexpected keyword argument 'freq_dim'` on load.
  > With the extension off: same checkpoint/TE/VAE, 1024², 50 steps, CFG 3 → clean image, 81 s cold.
  > Re-enabling it needs the extension to insert its model at the *front* of `model_list.models`.
- **Qwen-Image-2.1 Turbo replaced Qwen Image Edit 2511 (2026-10-20, user decision).** 2.1 is one model
  for generation *and* editing (up to 10 references, RGBA). Turbo = **8 steps, CFG 1, Euler/Simple**
  (the engine computes its own shift). Measured 1024²: 7 s warm, ~35 s cold; edit via ImageStitch
  Integrated with `qwen21_do_reference` (default ON) — 23 s, kept the source photo intact. Qwen-Image-3.0
  (2026-07) is API-only, no weights. Removed: the nunchaku Edit 2511 checkpoint, `TE (Qwen Image Edit)`,
  both Lightning LoRAs and `G:\LORAS\Qwen`, and the `sd-forge-qwen-lightning` extension. The `qwen`
  preset is hidden from the dropdown (`HIDDEN_PRESETS` in `main_entry.py`); the enum stays for LoRA
  tags. `VAE (Anima + Krea 2 + PiD)` is **kept** — Anima, PiD and Krea 2 still use it.
  Licence: Qwen Research License (non-commercial).
- **GGUF text encoders are supported — and are a big win for Klein** (verified 2026-07-27).
  A `.gguf` TE dropped in `models/text_encoder/` appears in the additional-modules dropdown
  (`main_entry.py:98`), gets llama.cpp→HF key remapping (`loader_gguf.py:46-72`, the `blk.*`
  branch), and routes on hidden size to `qwen3_06b/4b/8b` (`loader.py:742-746`).
  **Klein 4B now uses `TE (Z-Image + Klein 4B) heretic Q8.gguf`** (4.28 GB, from
  [LuffyTheFox/Qwen3-Uncensored-TextEncoders-Klein-Z-Image-Anima-GGUF](https://huggingface.co/LuffyTheFox/Qwen3-Uncensored-TextEncoders-Klein-Z-Image-Anima-GGUF),
  Heretic-abliterated) instead of the 7.49 GB bf16 safetensors. Measured, 1024², same session:

  | Klein 4B Q8 | 8 steps (native) | 20 steps | text-encode cost |
  |---|---|---|---|
  | bf16 TE 7.49 GB | 13.78 s | 24.09 s | 3.55–5.25 s (14.7–38.1%) |
  | **Q8 GGUF TE 4.28 GB** | **8.70 s** | **20.66 s** | **0.15–0.18 s (0.7–2.0%)** |

  **~37% faster at Klein's native 8 steps.** The mechanism is a *threshold*, not linear byte
  scaling: at 7.49 GB the TE cannot stay resident beside the UNet, so every prompt change
  triggers `Unloaded partially` / `Moving model(s)` thrash cycles; at 4.28 GB both fit and the
  thrash lines vanish from the log entirely (`grep -c "Unloaded partially"` → **0**). Sampling
  speed is unchanged (cached-prompt runs 20.54 s vs 20.51 s), confirming the per-forward
  dequant in `ForgeOperationsGGUF.Linear.forward` (`operations.py:441`) costs nothing here —
  the TE runs **once** per generation (`processing.py:977`, outside the sampling loop), and a
  repeated prompt hits the class-level conditioning cache and skips it entirely.
  - Text-encode cost is **weight movement, not compute** — a 400-token prompt and `"a cat"`
    timed identically (5.36 s vs 5.34 s). So the fix is always *fit it in VRAM*, not *shrink the prompt*.
  - **Anima has nothing to gain** — its 1.11 GB TE is already only ~1.1% of a generation.
  - The repo's **`Qwen3-VL-4B` file will NOT work for Krea 2**: 398 tensors, zero `v.*`/`mm.*`
    vision tensors (llama.cpp splits vision into a separate `mmproj` that repo lacks). Krea is
    detected via `model.visual.deepstack_merger_list.0.norm.weight` (`loader.py:731`); without
    it the file misroutes to the plain `qwen3_4b` slot. Its README also admits it is vanilla, not
    uncensored. The `Qwen3-8B` file targets **Klein 9B**, which we do not have.
  - `zit` (Z-Image) still points at the old bf16 safetensors — deliberately left alone since
    Z-Image is not in use; that file is also the fallback, so **do not delete it**.
- **PiD files replaced 2026-12-29** by v1.5 int8 (Hippotes repack, 1.7 GB each): `pid_v1.5_flux2_int8 (MOSS)` + `VAE (Klein + ERNIE + MOSS)`,
  `pid_v1.5_qwenimage_int8 (Krea 2)` + `VAE (Anima + Krea 2 + PiD)`. Both verified 512² → 2048². The v1.0 qwenimage and sdxl files are gone;
  the `sd_forge_pid` extension is still disabled (owner does not use it). Older notes:
- **PiD (NVIDIA pixel-diffusion decoder/upscaler)** — default-OFF (flipped 2026-07-01: the
  4× fixed upscale means 1280² → 5120² output every gen, too heavy as a default). Enable
  per-image via the "PiD Integrated" accordion checkbox in txt2img/img2img — the Anima
  model/VAE defaults are still preconfigured in `ui-config.json`. 4 steps, ~6 s at 512²,
  ~1 min extra at 1280² (5120² output, model-swap each gen). Variants are per-latent-family:
  `pid_qwenimage_*` + `VAE (Anima + Krea 2 + PiD)` for **Anima** (the default), `pid_sdxl_*` + SDXL/Pony
  VAE for **Pony** — switch both dropdowns together. Incompatible with Hires Fix (skips itself).
  TE = `TE (PiD)` (ex `gemma_2_2b_it_elm_fp8_scaled`). New files went to `models/Stable-diffusion/` + `models/text_encoder/`.
- **Model research + Civitai vetted picks:** `docs/model-research.md`.
  **Civitai API helper:** `tools/civitai_search.py` (use `--insecure` on Windows; `--nsfw` needs a token).
- **LoRA preset filtering** — Settings → Extra Networks → "Filter Lora based on selected Preset"
  (`lora_preset_filter`, enabled 2026-07) hides LoRA cards whose `"sd version"` sidecar tag doesn't
  match the active UI preset. `tools/lora_autotag.py` bulk-tags `G:\LORAS` from safetensors headers
  (dry-run by default, `--apply` to write); run it again after downloading new LoRAs.

---

## Upstream merge workflow

1. `git branch neo-backup-YYYYMMDD`; commit any pending custom work.
2. `git merge upstream/neo`; resolve conflicts preserving everything above (the ⚠ files
   conflict almost every time). For `canvas.js`, hand-merge — never accept upstream's whole file.
3. Verify: canvas.js grep check (see ForgeCanvas section above) + `node --check` on changed `.js`,
   no LTX-Video wiring (use the **precise** grep from the LTX-Video note
   above — not plain `git grep -i ltx`), ERNIE = upstream only,
   `python -m py_compile` on changed `.py`.
4. Last big merge: **June 2026** — upstream/neo, 175 commits, tags 2.22–2.25 (16 conflicting files resolved).
5. Prior merge: **2026-07-01** — upstream/neo tag 2.26, 28 commits (Krea2, PiD, GGUF/LoRA fixes,
   Anima addcmul opt). Only 2 conflicts (README = ours; detection.py = dropped our stale
   `ernie_image` block — upstream's own ERNIE detection is the live one). canvas.js untouched.
6. Latest merge: **2026-07-13** — upstream/neo, 7 commits (k_predictor refactor, ModelMerger
   update, int8 moved into comfy-kitchen, emphasis-stripped token counter, empty-prompt qwen3vl
   fix, upscaler tweaks). Zero conflicts; no ⚠ files touched. **comfy-kitchen bumped
   0.2.10 → 0.2.16** (`pip install` needed after pulling this merge). Verified with a live
   Anima generation via API (k_predictor exercises every engine's sampling path).
7. Latest merge: **2026-07-16** — upstream/neo tag 2.27 (12 commits) **+ open PR #1316
   (PiD v1.5)**, taken before it landed upstream (it's Haoming02's own branch).
   Only conflict = README (ours). No ⚠ file needed hand-merging: the PR edits loader.py's
   **UNet** loader (~line 446) while our fp8 upcast is in the **Qwen3 TE** loader (~line 281),
   so git auto-merged. **comfy-kitchen 0.2.16 → 0.2.20** (launcher auto-installs on boot).
   Verified live: PiD 512→2048, Anima txt2img, LoRA gen; 0 tracebacks.
   - **PiD v1.5 is inert for us today** — it's gated on `lq_proj.pit_head.weight`, which our
     v1.0 weights lack (they report `lq_hidden_dim=512`, the old default), so they take an
     unchanged legacy path. Benefits need published v1.5 weights; none found as of this merge.
   - **Triton flag flip is a NO-OP for us** — upstream flipped `--enable-triton-backend` →
     `--disable-triton-backend` (opt-in → opt-out), but **triton is not installed** and is not
     in `requirements.txt`. Without the flag, `backend/quant_ops.py:31-35` falls into
     `try: import triton` → `ImportError` → `ck.registry.disable("triton")`. Verified live:
     `ck.registry` reports `triton: available=False, disabled=True,
     unavailable_reason="ImportError: No module named 'triton'"`. Nothing changed; no arg needed.
   - The PR's new `storage_dtype = torch.bfloat16` MixedPrecision branch never fires for our
     models (log shows only "MixedPrecision for **Gemma2**" — the TE branch at `loader.py:202`,
     which the PR does not touch). If you ever see "MixedPrecision for **Model**", that's the
     changed UNet branch and is worth re-testing.
8. Latest merge: **2026-07-23** — upstream/neo, **36 commits, UNTAGGED** (past tag 2.27;
   target `2.27-38-g97ff3a40`). First run of the new **`/updateforge` skill**
   (`.claude/skills/updateforge/`, local-only). **Clean merge — zero conflicts** (README did
   not conflict this time; `backend/loader.py` auto-merged and the fp8 TE-upcast branch survived —
   verified at loader.py:280-281). No ⚠ file needed hand-merging; `canvas.js`, forge-couple
   `tile_funcs.py`, `utils.py`, and the controlnet UI were untouched by upstream in this range.
   - **Dependency bumps (11):** comfy-kitchen 0.2.20→0.2.22, transformers 4.56.2→**4.57.6**,
     safetensors 0.7.0→**0.8.0**, accelerate 1.13→1.14, opencv 4.10→4.11, Pillow 12.2→12.3,
     GitPython, av, rich, pillow-heif, pillow-jxl. **Removed from requirements:** `peft`,
     `torchdiffeq` (still installed in venv, harmless). Synced via `pip install -r requirements.txt`.
     `pip check` conflicts (gradio/Pillow, litelama/kornia+omegaconf) are **pre-existing Forge
     version overrides**, not new.
   - **Notable upstream content:** several "speed" optimizations; refiner **cfg** + refiner
     **lora** support (`modules/processing_scripts/refiner.py` +77); img2img refactor;
     torch.compile tweaks (`sd_forge_compile/scripts/compile.py`); `backend/operations_triton.py`
     expanded (+197) and `quant_rotation`/`quant_ops` changes; a **PiD v1.5** commit; new
     `javascript/keepAlive.js` (replaces deleted `javascript/gradio.js`).
   - **Verified live:** Anima txt2img 512², 12 steps, seed 777 via `/sdapi/v1/txt2img` → valid
     298 KB PNG in 21.9 s; **0 tracebacks** in `tmp/run.log`; 29 JS + 32 PY changed files compile
     clean. PDF report at `docs/updates/forge-neo-update-2026-07-23-2.27-38-g97ff3a40.pdf`.

9. Latest merge: **2026-08-20** — upstream/neo, **39 commits**, `2.27-70` → **`2.28.1-10-ge782dc3f`**
   (crosses new tags **2.28** and **2.28.1**). Only **2 conflicts**: README (kept ours) and
   `modules/processing.py` (see below). `canvas.js`, forge-couple, and the ControlNet UI were
   **untouched by upstream** in this range — no hand-merge needed. All 8 canvas markers verified
   (1988 lines vs upstream 857); 62 changed .py files compile clean; LTX/ERNIE greps empty.
   - **`modules/processing.py` conflict — recurring, now resolved in upstream's idiom.** Upstream
     rewrote the hires-modules guard as `"Use same choices" not in (getattr(self, "hr_additional_modules", []) or [])`.
     That **enters** the branch when the attr is None (its dataclass default) and passes None to
     `main_entry.modules_change()` → `for v in None` → **TypeError**. Our guard skips instead. Kept ours,
     rewritten as a walrus + marked `# CUSTOM (Forge Neo)` so it stops conflicting every merge.
   - **4 backend modules DELETED** (folded into comfy-kitchen): `backend/float.py`,
     `operations_bnb.py`, `operations_triton.py`, `quant_rotation.py`. This makes the
     **comfy-kitchen bump mandatory**, not optional.
   - **Dependency bumps (10):** comfy-kitchen 0.2.22→**0.2.31**, opencv-python 4.11→**5.0.0.93** (major),
     httpx 0.24.1→0.28.1, GitPython 3.1.52→3.1.57, lark 1.2.2→1.3.1, omegaconf 2.2.3→2.3.1,
     psutil 6.1.1→7.2.2, pillow-heif 1.4.0→1.5.0, tqdm 4.67.3→4.70.0; `setuptools` dropped.
   - **Also fixed (not upstream):** `requests` 2.32.5 → **2.34.2** kills the boot-time
     `RequestsDependencyWarning`. Cause is **chardet, not urllib3**: requests 2.32 asserts
     `3.0.2 <= chardet < 6.0.0`, and `ZipUnicode` pulls **chardet 7.4.3**; since chardet is present,
     requests checks it and never looks at the valid `charset_normalizer`. `requests` is transitive
     (not in `requirements.txt`), so this won't fight future merges.
   - **Verified live:** Krea 2 GGUF txt2img 768×1024 via `/sdapi/v1/txt2img`; **0 tracebacks**.
   - Upstream also notes our **PyTorch 2.10.0+cu130 is now flagged "outdated"** at boot. Not acted on.
10. Latest merge: **2026-09-10** — upstream/neo, **34 commits**, `2.28.1` → **`2.29`** (new tag).
    **6 conflicts**, all resolved; two of them (`backend/attention.py`, `backend/patcher/base.py`)
    aren't in any documented custom-preserve rule — both were clean upstream additions our side
    simply lacked, resolved by taking upstream's side. `canvas.js` and forge-couple were untouched
    by upstream in this range (all 8 canvas markers verified, 1988 lines).
    - **Big upstream content:** new **Anima 2.9B and 3.8B** model-size variants, an Anima LoRA
      rewrite, VRAM/OOM fixes, a "SolAttn" change, one self-reverted commit ("maybe...?" →
      "Revert 'maybe...?'"). `backend/float.py` re-added (was deleted in the 2026-08-20 merge,
      folded back in via the LoRA rewrite) — not a conflict, upstream's file taken as-is.
    - **`modules/processing.py` conflict was a false alarm — pure line-ending artifact, not real
      divergence.** Our tracked blob had been silently normalized to LF somewhere along the way
      while upstream/merge-base stayed CRLF, so git's line diff saw *every line* as different and
      flagged the whole 3800-line file as one giant conflict. Diagnosed via
      `git diff --ignore-cr-at-eol <merge-base> upstream/neo -- modules/processing.py`, which
      showed upstream's real change was one line (`self.outpath_samples = opts.outdir_hires_samples
      or self.outpath_samples` in the hires sampling pass). Took our HEAD version whole and
      hand-inserted that one line, preserving the CUSTOM `hr_additional_modules` guard, the
      Wan-model safe seed/prompt indexing, and the local 0.60 denoising-strength defaults (0.75
      upstream). **If a future merge shows this file as one monolithic conflict again, check line
      endings first** (`git show HEAD:modules/processing.py | head -c 200 | xxd` vs the same for
      `upstream/neo`) before assuming real divergence.
    - **`extensions-builtin/sd_forge_lora/networks.py` — real conflict.** Upstream generalized
      `process_anima()` to remap 28/40/52-block Anima LoRAs (supporting the new 2.9B/3.8B sizes);
      ours only handled 28/40. Took upstream's version whole (strict superset, not a documented
      custom) and dropped our now-redundant duplicate `process_anima()` call site. Folder-picker
      customs in the same file (`ALL_LORA_FOLDERS`, `active_lora_dirs()`, etc.) untouched, verified intact.
    - **Two clean (non-conflicting) auto-merges were silently broken — only the live-test caught
      them; static verification and `py_compile` both passed.**
      1. `backend/args.py`: `--use-ck-attention` got registered **twice** — upstream added it at
         its new canonical spot (grouped with the other attention flags), while our own prior
         local addition already had it further down (grouped with the install flags). Neither
         side's diff conflicted with the other's context, so git silently applied both →
         `argparse.ArgumentError` at every launch. Fixed by deleting our duplicate, keeping
         upstream's placement.
      2. `backend/patcher/base.py`: our `unpatch_model()` still called
         `reset_weight_functions(m, wipe=True)` in a second cleanup loop; upstream's refactor
         **renamed/replaced that function** with `wipe_lowvram_weight()` (called earlier, only in
         the lowvram-specific branch) and dropped the second loop entirely. The old call survived
         the merge untouched (git had no reason to touch that line) but its target no longer
         existed → `NameError` on **every** model unload/swap, i.e. every generation. Fixed by
         deleting the dead loop to match upstream's current design.
      - **Lesson: a clean/conflict-free merge is not proof of correctness when two branches touch
        the same symbol from different angles.** Both bugs were syntactically valid and passed
        `py_compile`; only actually launching and generating surfaced them. The Phase 6 live test
        is load-bearing, not a formality.
    - **Dependency bump:** comfy-kitchen 0.2.31 → 0.2.33.
    - **Verified live:** Krea 2 GGUF (`sickOllieKrea2GGUF_v10`) txt2img 512×512, 12 steps, seed 777
      via `/sdapi/v1/txt2img` → HTTP 200, valid 286 KB PNG, **0 tracebacks** — after the two fixes
      above. PDF report at `docs/updates/forge-neo-update-2026-09-10-2.29-17-g76586f6a.pdf`.
11. Latest merge: **2026-09-15** — upstream/neo, **7 commits, UNTAGGED** (`2.29` → `2.29-24-g73a4eb7c`,
    no new tag reached). Small update. **1 conflict:** `backend/loader.py`. `canvas.js`, forge-couple,
    the ControlNet UI, `modules_forge/utils.py`, and `modules/generation_parameters_copypaste.py`
    were all untouched by upstream in this range — no hand-merge needed there.
    - **`backend/loader.py` conflict.** Upstream collapsed the duplicated per-component
      dtype-detection blocks (Qwen2.5, Gemma2, Mistral3, Qwen3, T5XXL, UNet) into one shared
      `_detect_dtype()` helper and dropped the dead `nf4`/`fp4` branches (bitsandbytes was already
      gone). Our **CUSTOM (Forge Neo) Qwen3 fp8-upcast** branch lived inside the old duplicated
      `if/elif` chain upstream deleted. Resolved by keeping upstream's `_detect_dtype()` call, then
      adding a Qwen3-only override right after it: `if quant_config is None and state_dict_dtype in
      (torch.float8_e4m3fn, torch.float8_e5m2):` resets `storage_dtype` back to
      `memory_management.text_encoder_dtype()` and upcasts the fp8 weights in place — same behavior
      and log message as before, just re-anchored to the new helper structure. Marked
      `# CUSTOM (Forge Neo)`, verified present post-merge at loader.py:254-263.
    - `modules_forge/packages/huggingface_guess/detection.py` also changed (dropped unused
      `image_size`/`legacy`/`use_temporal_resblock`/`use_temporal_attention` keys from the SD1.5/SDXL
      `unet_config` dicts) but auto-merged with **zero conflict** — no ERNIE involvement, confirmed
      by diff.
    - **Dependency bump:** comfy-kitchen 0.2.33 → 0.2.34.
    - **Verified live:** Krea 2 GGUF (`sickOllieKrea2GGUF_v10`) txt2img 512×512, 8 steps, seed 777 via
      `/sdapi/v1/txt2img` → HTTP 200, valid image, **0 tracebacks** — exercises the Qwen3-VL-4B
      (Krea 2) TE load path the hand-merge touched. PDF report at
      `docs/updates/forge-neo-update-2026-09-15-2.29-24-g73a4eb7c.pdf`.
    - **Side note, unrelated to this merge:** the live-test log showed CivitAI Browser Neo starting
      its Aria2 RPC, even though this file marks that extension **DISABLED 2026-09-02**. Not
      investigated — flagged here for whoever looks at it next.
12. Latest merge: **2026-09-25** — upstream/neo, **17 commits**, `2.29` → **`2.29.1-7-g710f1e25`**
    (crosses new tag **2.29.1**). **3 conflicts**: README (kept ours), `modules/processing.py`
    (line-ending artifact again + real changes), `extensions-builtin/sd_forge_controlnet/scripts/controlnet.py`
    (hand-merged). `canvas.js`, forge-couple, `backend/loader.py`, `modules_forge/utils.py`, and
    `modules/generation_parameters_copypaste.py` were untouched by upstream — no hand-merge needed there.
    - **`modules/processing.py` conflict** — line-ending artifact (ours=LF, upstream=CRLF) again
      causing whole-file conflict. Took our HEAD, then applied real upstream changes: (1) added
      `self.width, self.height = image.size` after img2img resize (keeps `p` dimensions in sync with
      actual resized output), (2) removed stale `self.firstpass_use_distilled_cfg_scale` assignment in
      hires checkpoint branch, (3) quote-style `'Use same checkpoint'` → `"Use same checkpoint"`.
      **Preserved our CUSTOM guards**: Wan safe seed/prompt indexing (`seed_idx`/`prompt_idx` min()),
      `0.60` denoising_strength defaults (upstream reverted to `0.75`), and the `hr_additional_modules`
      None-safe walrus guard. **If this file conflicts as a monolithic block again, check line endings
      first** — see 2026-09-10 entry for the diagnosis pattern.
    - **`controlnet.py` conflict** — small conflict: upstream added `if params.model is None: return`
      before a block where our custom batch-iteration tensor slicing lives. Hand-merged: kept upstream's
      model-is-None guard AND our `control_cond_full[start_idx:end_idx]` slicing below it.
    - **Notable upstream content:** ControlLLLite × MultiDiffusion integration (`b469e221`),
      controlnet changes (`41359cd4`), res/resize fixes (`38bffce2`, `6266f6a6`), rope changes
      (`6f616e8d`), dtype refactor (`23332996`), metadata (`3baffa8b`), compat fixes (`7e790110`).
    - **Dependency bump:** comfy-kitchen 0.2.34 → 0.2.35.
    - **Verified live:** Krea 2 GGUF (`sickOllieKrea2GGUF_v10`) txt2img 512×512, 8 steps, seed 777 via
      `/sdapi/v1/txt2img` → HTTP 200, valid 359 KB PNG, **0 tracebacks** (used existing running server).
      PDF report at `docs/updates/forge-neo-update-2026-09-25-2.29.1-7-g710f1e25.pdf`.
13. Latest merge: **2026-10-06** — upstream/neo, **15 commits**, `2.29.1-7` → **`2.29.2-6-gbd1d0159`**
    (crosses new tag **2.29.2**). **2 conflicts**: README (kept ours) and `canvas.js` (hand-merged).
    `loader.py`, `utils.py`, the copypaste shim, ControlNet UI and the LoRA folder-picker files all
    auto-merged with customs intact.
    - **`canvas.js` conflict** — upstream fixed a duplicated first stroke point (pointerdown seeded
      `temp_draw_points` *and* `handleDraw` pushed the same point) and added a 1 px dot for a single
      click. Kept our whole stamp/Ctrl-line pointerdown block, changed only its seed to `[]`, and put
      upstream's `arc` line inside our **line-based** branch of `handleDraw` (the stamp branch already
      draws single points). All 8 markers present, 1989 lines.
    - **TextProcessingEngine rewrite (`21886f41`)** — the per-model engines (`qwen3vl_engine`,
      `qwen3_engine`, `t5_engine`, `umt5_engine`, `gemma*`, `ministral3_engine`, `qwen_engine`) are
      deleted, replaced by a shared `backend/text_processing/_comfy.py` plus thin per-model files;
      `classic_engine.py` → `sd_engine.py`. Grepped all extensions: nothing imports the deleted modules.
      Note `backend/text_processing/ernie_engine.py` now exists — it is **upstream's**, not our old
      custom `diffusion_engine/ernie_engine.py`; the "no custom ERNIE" grep will flag it, ignore it.
      The open Krea 2 reference-quality hypothesis (bare `<|vision_start|>` in `qwen3vl_engine.py`)
      must be re-checked against `krea2_engine.py` now.
    - **Dependency bump:** comfy-kitchen 0.2.35 → 0.2.37.
    - **Verified live:** Krea 2 GGUF txt2img 512×512, 8 steps, seed 777 → HTTP 200, clean 357 KB PNG.
      Forge was relaunched from outside the session mid-test (its `webui.settings.bat` pre-launch cleanup killed the headless launch)
      so the test ran against that instance and its console log was not captured.
      PDF report at `docs/updates/forge-neo-update-2026-10-06-2.29.2-6-gbd1d0159.pdf`.
14. Latest merge: **2026-10-14** — upstream/neo, **19 commits**, `2.29.2-6` → **`2.30-11-g46af880c`**
    (crosses new tag **2.30**). **2 conflicts**: README (kept ours) and `modules/processing.py` —
    the line-ending false conflict again; took ours and hand-applied upstream's one real change
    (`set_shift(...)` now also gets `width`/`height`, 3 call sites). All other customs auto-merged.
    - **Upstream content:** Qwen-Image-2.1 engine (+ `qwen21_do_reference` setting), Qwen3-VL-**8B**
      TE accepted for Krea 2 (`loader.py` now routes `qwen3vl_{4,8}b` by size), `batch_cond_uncond`
      option (default on), resolution-aware shift, refiner dropdown rework, `sd_modules_dropdown_use_short`,
      `scripts/degrid.py` (**needs triton — inert here**), `textual_inversion/autocrop.py` deleted.
      README now shows "Nunchaku Support" unticked, but the nunchaku code is all still present.
    - `set_shift` gained width/height: any engine overriding `set_shift(self, shift)` breaks. Only
      offender found is third-party **minimax-h3-forge-neo** (disabled) — left unpatched.
    - No dependency changes.
    - **Verified live:** Krea 2 (`eventHorizon_krea2V10`) txt2img 512², 8 steps, seed 777 → clean PNG;
      user also ran two browser batches on the merged build. PDF report at
      `docs/updates/forge-neo-update-2026-10-14-2.30-11-g46af880c.pdf`.
15. Latest merge: **2026-10-21**: upstream/neo, **17 commits**, `2.30-90` → **`2.31-1-g2c24de16`**
    (crosses the new tag **2.31**). **2 conflicts**: README (kept ours) and `modules/processing.py`,
    the line-ending false conflict for the third time. Took ours and hand-applied upstream's one
    real hunk (a simpler VAE-override swap in `process_images`).
    - **Upstream content:** **MOSS-Image** (`moss` preset, Qwen3.5-9B TE `Qwen35_9B`, `slg.py`
      Skip Layer Guidance settings, and the `sd_forge_json_builder` layout extension), a Spectrum
      rewrite, and xyz_grid/gguf/cpu fixes.
    - **Removed launch flag `--onnxruntime-gpu`**: launch.py now exits with "unrecognized arguments".
      It has been dropped from `webui.settings.bat`. onnxruntime-gpu 1.28 dev is already in the venv.
    - **Dependency bumps:** comfy-kitchen 0.2.37 → 0.2.39, Pillow 12.3 → 13.0, accelerate 1.15,
      GitPython, pillow-heif and tqdm (`pip install -r requirements.txt`).
    - All customs verified intact: the canvas markers, the fp8 TE upcast, the wrong-module retry,
      and the `Qwen 2.1 Turbo` schedule. **Verified live:** Qwen 2.1 and Klein 9B txt2img at 1024²,
      0 tracebacks.
16. Latest merge: **2026-10-23**: upstream/neo, **7 commits, UNTAGGED**, `2.31-1` → **`2.31-8-g0c388f8b`**.
    **Clean merge, zero conflicts**; no ⚠ file touched. All 8 canvas markers present (1989 lines).
    - **Upstream content:** Skip Layer Guidance clean-up (`slg.py` now restores the sampling hook
      when scripts unload), a LoRA patch addition in `modules_forge/packages/comfy/lora.py`, preset
      sampler/scheduler dropdowns accept custom values, small attention / memory / degrid tweaks.
    - **Dependency bump:** comfy-kitchen 0.2.39 → 0.2.40.
    - **Verified live:** MOSS (`artiusMoss_v10`) txt2img 768², 30 steps, CFG 3, seed 777 → HTTP 200,
      clean image, **0 tracebacks** (exercises the changed SLG path). PDF report at
      `docs/updates/forge-neo-update-2026-10-23-2.31-8-g0c388f8b.pdf`.
17. Latest merge: **2026-10-27**: upstream/neo, **2 commits, UNTAGGED**, `2.31-8` → **`2.31-10-gc6c2b43d`**.
    **Clean merge, zero conflicts**; no ⚠ file touched. Canvas markers present, fp8 TE upcast intact.
    - **Upstream content:** **Moss-Image-Edit** — new Settings option `moss_do_reference`
      ("[Moss-Image] Reference Method": Disable / ai-toolkit / Moss-Image-Edit, default Disable),
      reference K/V caching in `backend/nn/moss_image.py`, and `loader.py` no longer skips the
      Qwen3.5 TE's `visual` weights (needed for edit references).
    - No dependency changes.
    - **Verified live:** MOSS (`MOSS Artius`) txt2img 768², 8 steps, CFG 1, seed 777 → HTTP 200,
      clean image, **0 tracebacks** (exercises the changed TE load path). PDF report at
      `docs/updates/forge-neo-update-2026-10-27-2.31-10-gc6c2b43d.pdf`.
18. Latest merge: **2026-10-28**: upstream/neo, **3 commits, UNTAGGED**, `2.31-10` → **`2.31-13-g2900d594`**.
    **1 conflict:** README (kept ours). `backend/nn/moss_image.py` auto-merged (upstream only added
    early `del` of attention tensors); our CUSTOM mixed-length batch code is intact.
    - **Upstream content:** AMD ROCm Dockerfile, gfx11 VAE attention opt-out (AMD only, inert here),
      MOSS memory frees.
    - No dependency changes.
    - **Verified live:** MOSS Artius txt2img 768², 8 steps, CFG 1, seed 777 → HTTP 200, clean image;
      batch of 2 at 512² → HTTP 200; **0 tracebacks**. PDF report at
      `docs/updates/forge-neo-update-2026-10-28-2.31-13-g2900d594.pdf`.
19. Latest merge: **2026-10-31**: upstream/neo, **9 commits, UNTAGGED**, `2.31-13` → **`2.31-22-g2d79fc2f`**.
    **Clean merge, zero conflicts**; no ⚠ file touched. Canvas markers present (1989 lines), fp8 TE
    upcast, resolution guard, folder picker and MOSS customs intact.
    - **Upstream content:** mixed-shape batching. `prompt_parser.stack_conds` no longer pads a shorter
      prompt by repeating its last token; prompts of different lengths are now grouped by shape and run
      as separate sub-batches (`backend/sampling/condition.py` `batch_indices`, `sampling_function.py`).
      So our MOSS mixed-length custom in `moss_image.py` now normally sees no padding and takes its
      unchanged path. Kept anyway (harmless, still covers any padded input). Also: failed LoRAs are
      remembered and skipped (`failed_networks` in `networks.py`, auto-merged beside the folder picker),
      shared Wan/Qwen 2.1 VAE cache (`backend/nn/_wan_cache.py`), nunchaku UNet detection, checkpoint
      metadata editor, settings tweaks.
    - No dependency changes.
    - **Verified live:** Krea 2 (`Krea Sick Ollie`) txt2img 512², 8 steps, CFG 1, seed 777, batch of 2 →
      2 images; same with a Krea 2 LoRA → image; **0 tracebacks**. MOSS regional LoRA unit tests pass (9).
      PDF report at `docs/updates/forge-neo-update-2026-10-31-2.31-22-g2d79fc2f.pdf`.
20. Latest merge: **2026-11-02**: upstream/neo, **5 commits, UNTAGGED**, `2.31-22` → **`2.31-27-gb59500ed`**.
    **2 conflicts**, both hand-merged:
    - `extensions-builtin/sd_forge_lora/networks.py`: upstream made `process_network_files()` collect into a
      `set` and sort naturally. Kept our `active_lora_dirs()` loop (folder picker) with upstream's `set.update`.
    - `modules_forge/main_entry.py`: upstream turned `module_list`/`module_map` into sorted `OrderedDict`s.
      Kept our `HIDDEN_PRESETS` line above them; `checkpoint_choices()` untouched (it sorts on its own).
    - **Upstream content:** `get_attn_precision()` was missing its `return` (attention upcast never applied),
      new `javascript/dimRounding.js` (width/height rounding), natural sort for checkpoint/VAE/LoRA lists,
      xyz_grid and PiD tweaks. Our flash_attn fp32 skip in `attention.py` auto-merged intact.
    - No dependency changes.
    - **Verified live:** MOSS Moody txt2img 512², 12 steps, CFG 3, seed 777 → HTTP 200, clean image,
      **0 tracebacks**; LoRA list (active folder) 42, checkpoints 19, modules 24. MOSS regional LoRA tests pass (9).
      PDF report at `docs/updates/forge-neo-update-2026-11-02-2.31-27-gb59500ed.pdf`.
21. Latest merge: **2026-11-03**: upstream/neo, **1 commit, UNTAGGED**, `2.31-27` → **`2.31-28-g286a244e`**.
    **Clean merge, zero conflicts**; only `modules/scripts.py` changed (upstream deleted a second, identical
    `ScriptRunner.process_before_every_sampling`; Python already used the later copy, so no behaviour change).
    No ⚠ file touched; all canvas markers and CUSTOM markers intact. No dependency changes.
    - **Verified live:** MOSS Moody txt2img 512², 8 steps, seed 777 → HTTP 200, clean image, **0 tracebacks**.
      MOSS regional LoRA tests pass (9). PDF report at
      `docs/updates/forge-neo-update-2026-11-03-2.31-28-g286a244e.pdf`.
22. Latest merge: **2026-11-04**: upstream/neo, **2 commits, UNTAGGED**, `2.31-28` → **`2.31-30-g936d9dac`**.
    **Clean merge, zero conflicts**; only `backend/args.py` and `scripts/xyz_grid.py` changed. No ⚠ file touched;
    all canvas markers and CUSTOM markers intact. No dependency changes.
    - **Upstream content:** new XYZ axis **Prompt S/R (LoRA)** (labels grid cells with LoRA name and weight);
      `EnumAction` removed from `args.py`, so `--sage-function` converts through the enum directly. We don't pass that flag.
    - **Verified live:** MOSS Moody txt2img 512², 8 steps, CFG 3, seed 777 → HTTP 200, clean image, **0 tracebacks**.
      MOSS regional LoRA tests pass (9). New label function checked directly on sample strings; no full XYZ grid run.
      PDF report at `docs/updates/forge-neo-update-2026-11-04-2.31-30-g936d9dac.pdf`.
23. Latest merge: **2026-11-05**: upstream/neo, **8 commits, UNTAGGED**, `2.31-30` → **`2.31-38-g51c0b26a`**.
    **2 conflicts**, both hand-merged; no ⚠ file besides `main_entry.py`. Canvas markers (1989 lines) and CUSTOM markers intact.
    - `modules/processing.py`: the line-ending false conflict again. Took ours and applied upstream's two `disable_log=hasattr(p, "is_xyz_pass")` edits.
    - `modules_forge/main_entry.py`: upstream's `preset_choices()` (`--disable-preset`, `--sort-preset`) now also leaves out our `HIDDEN_PRESETS`;
      `checkpoint_choices()` kept above upstream's new `refresh_model_loading_parameters(disable_log=)` signature. Note the conflicted working copy is CRLF, so a scripted resolve must handle `
`.
    - **Upstream content:** XYZ grid gains a **Text Encoder** axis and module handling through `override_settings` (quieter logs via `is_xyz_pass`), Anima 4-channel (RGBA) VAE support (`wan_vae.py`, `patcher/vae.py`, `loader.py`), new launch flags `--disable-preset` / `--sort-preset`, an RGBA fix when sending images between tabs, a small card margin in `style.css`, lint in `sysinfo.py`.
    - **Dependency bump:** comfy-kitchen 0.2.40 → 0.2.41.
    - **Verified live:** 512² txt2img, seed 777, on MOSS Moody, Anima (`waiANIMA`, exercises the changed Wan-VAE load) and Krea 2 (`Krea Sick Ollie`) → clean images; XYZ grid across two MOSS checkpoints plus the new Text Encoder axis → grid image; **0 tracebacks**. Preset dropdown hides `qwen`/`xl`/`flux`/`zit`; checkpoint filter gave moss 5, anima 2, krea 2, wan 5, qwen21 2. Unit tests pass: MOSS regional LoRA (9), Couple Krea (28).
      RGBA Anima itself not run (no such model here). PDF report at
      `docs/updates/forge-neo-update-2026-11-05-2.31-38-g51c0b26a.pdf`.
24. Latest merge: **2026-11-06**: upstream/neo, **2 commits, UNTAGGED**, `2.31-38` → **`2.31-40-g4f4284b0`**.
    **Clean merge, zero conflicts**; only `backend/nn/krea.py` and `backend/patcher/vae.py` changed. No ⚠ file touched;
    all canvas markers (1989 lines) and CUSTOM markers intact. No dependency changes.
    - **Upstream content:** faster Krea 2 attention and norm paths (`ck.rms_adaln`, `ck.rms_rope_`, already in comfy-kitchen 0.2.41);
      `DiT.last` now receives **only the image tokens**; a VAE without `decoder.head` no longer crashes.
    - **The clean merge still broke a custom.** Couple's regional LoRA (`extensions/sd-forge-couple/lib_couple/krea.py`,
      `_lora_linear_forward`) skips any layer whose token count differs from the full sequence, so `last.linear` silently went global
      for the 11 of 528 Krea LoRAs that train it. No error, no log line. Fixed by using the image-token tail of the weights for that layer.
      Committed locally on the `krea2-lora` branch of the Couple repo, **not pushed yet**: the Extensions-tab updater could erase it
      if origin's branch ever moves first, so push it to `SillySilk/sd-forge-couple`.
    - **Verified live:** Krea 2 (`Krea Sick Ollie`) plain, Couple regional, regional at CFG 3 + negative, and regional LoRA (`AfterHours`, one of the 11;
      same seed gives a different image once the fix is in, as expected) → all clean; Anima (`waiANIMA`) and MOSS Moody 512² → clean; **0 tracebacks**.
      Unit tests pass: MOSS regional LoRA (9), Couple Krea (28). PDF report at
      `docs/updates/forge-neo-update-2026-11-06-2.31-40-g4f4284b0.pdf`.
25. Latest merge: **2026-11-15** (unattended dashboard run): upstream/neo, **17 commits**, → **`2.32-15-g8406f5d0`**
    (crosses the new tag **2.32**). **1 conflict:** README (kept ours). `loader.py`, `moss_image.py` and
    `shared_options.py` auto-merged with their CUSTOM lines intact (all `CUSTOM (Forge Neo)` marker counts unchanged).
    - **Upstream content:** the vendored `modules_forge/packages/gguf` is cut down to Forge's kernels
      (`quants.py`, new `kquant_triton.py`); file parsing now comes from the pip **`gguf==0.19.0`** package.
      Our `checkpoint_arch.py` does `import gguf` and now gets the pip one (works: Wan → `wan`, Krea GGUF → `krea`).
      Extensions tab rewritten (`ui_extensions.py`), but the update checkbox is still gated on `can_update`,
      so the four `silk-custom` extensions stay shielded. Setting `qwen_vae_resize` replaced by
      `reference_max_side` (1024, applies to img2img + ImageStitch references). GGUF loader/ops rework,
      fp16 fix in MOSS blocks, `pyproject.toml` gains project metadata + stricter ruff.
    - **Dependency bumps:** `gguf` 0.19.0 (new), protobuf 4.25.9 → **6.33.6**, GitPython 3.1.62 → 3.2.1.
    - **Verified live:** Krea 2 GGUF (`Krea Sick Ollie`) 512², 8 steps, seed 777 → clean image; MOSS Moody 512²,
      12 steps, CFG 3, batch 2 → 2 clean images; **0 tracebacks**. Unit tests pass: JSON Builder (21 + 2 JS),
      MOSS regional LoRA, Couple Krea. PDF report at `docs/updates/forge-neo-update-2026-11-15-2.32-15-g8406f5d0.pdf`.
26. Latest merge: **2026-11-20** (unattended dashboard run): upstream/neo, **6 commits, UNTAGGED**, `2.32-15` →
    **`2.32-21-gdb117cb2`**. **Clean merge, zero conflicts**; canvas markers (1887 lines) and all 28 CUSTOM-marked files intact.
    - **Upstream content:** GGUF pin-memory / state-dict fixes (GGUF layers no longer dequantized on load), `operations.py`
      rework, unreadable checkpoints skipped instead of crashing the list, `on_preset_change` ignores modules no longer on disk
      (auto-merged beside our checkpoint filter), JSON Builder rewrite (built-in stays disabled; MOSS Layout replaces it).
    - **Dependency:** `spandrel-extra-arches` dropped from requirements; only CodeFormer imports it now (lazily). Still installed.
    - **Verified live:** Krea 2 GGUF (`Krea Sick Ollie`) 512², 8 steps and MOSS Moody 512², 12 steps CFG 3 → clean images,
      **0 tracebacks**. Unit tests pass: MOSS regional LoRA, Couple Krea. PDF report at
      `docs/updates/forge-neo-update-2026-11-20-2.32-21-gdb117cb2.pdf`.
27. Latest merge: **2026-11-22** (unattended dashboard run): upstream/neo, **2 commits**, `2.32-21` → **`2.33-1-g6d5aa3bc`**
    (crosses the new tag **2.33**). **1 conflict:** README (kept ours). All canvas markers (1887 lines) and CUSTOM markers intact.
    - **Upstream dropped ERNIE-Image entirely** (`ernie.py` engine + nn, `Ministral3_3B`, Mistral3 TE loader, `PresetArch.ernie`,
      `backend/huggingface/baidu/ERNIE-Image/`). The "ERNIE = upstream" note above is now obsolete: ERNIE checkpoints and
      `TE (ERNIE)` no longer load. Our `checkpoint_arch.py` `ErnieImage` mapping was removed to match. Stale `ernie` keys in
      `config.json` are ignored.
    - No dependency changes.
    - **Verified live:** MOSS Moody 512², 12 steps, CFG 3, seed 777 → image, **0 tracebacks**. Unit tests pass: MOSS regional
      LoRA, Couple Krea. PDF report at `docs/updates/forge-neo-update-2026-11-22-2.33-1-g6d5aa3bc.pdf`.
28. Latest merge: **2026-11-30** (unattended dashboard run): upstream/neo, **6 commits, UNTAGGED**, `2.33-1` → **`2.33-7-g696fe35d`**.
    **2 conflicts**, both resolved; all canvas markers (1887 lines) and 63 CUSTOM markers in 30 files intact.
    - `modules/initialize_util.py`: upstream fixed the same discarded-`build_middleware_stack()` bug as our `e3931682`, guarded by
      `if app.middleware_stack is not None` (otherwise Starlette builds lazily with GZip already in `user_middleware`). Took upstream's;
      our fix is no longer needed. Verified live: `/sdapi/v1/samplers` still answers `content-encoding: gzip`.
    - `modules/processing.py`: the line-ending false conflict again. Took ours, added upstream's one line (`moss_do_reference` in the cache key).
    - **Upstream content:** MOSS drops the Qwen3.5 TE's `visual` tower when `moss_do_reference` is Disable (reloads when it changes;
      `has_vision` property), a Gradio bundle patch middleware (`GradioFastPropChangeMiddleware`, header `X-Forge-Gradio-Patch`) that
      replaces the deleted `promptDebounce.js` / `prompt_debounce` option, natural path sort for checkpoints/modules (`model_path_sort_key`),
      `paste_safe_guard` reworked, `gradioWarnings.js`, i18n and CPU fixes.
    - Our `checkpoint_choices()` now sorts with upstream's `model_path_sort_key` too, so the filtered dropdown keeps upstream's order.
    - No dependency changes.
    - **Verified live:** MOSS (`Moody-Moss-Mix-V6`) 512², 12 steps, CFG 3, seed 777, twice (second run reused the model) → images,
      **0 tracebacks**; Gradio patch header served. Unit tests pass: MOSS regional LoRA (both engines), Couple Krea. PDF report at
      `docs/updates/forge-neo-update-2026-11-30-2.33-7-g696fe35d.pdf`.
29. Latest merge: **2026-12-01** (unattended dashboard run): upstream/neo, **1 commit, UNTAGGED**, `2.33-7` → **`2.33-8-g1d8acfe7`**.
    **Clean merge, zero conflicts**; only `modules/sd_models.py`, `ui_extra_networks_checkpoints.py`, `ui_settings.py` changed.
    No ⚠ file touched; canvas markers (1887 lines) and 63 CUSTOM markers in 30 files intact.
    - **Upstream content:** a `checkpoints_lock` (non-reentrant `threading.Lock`) guards the checkpoint registry: `list_models()`
      scans disk before clearing, `calculate_shorthash()` hashes outside the lock and skips re-registering an entry a refresh replaced,
      the Checkpoints card page and "calculate all hashes" take snapshots under it. Our `checkpoint_choices()` reads
      `checkpoints_list.values()` without the lock (fine: it copies to a list). Don't call `list_models()` while holding the lock.
    - No dependency changes.
    - **Verified live:** MOSS (`Moody-Moss-Mix-V6`) 512², 12 steps, CFG 3, seed 777 → image; checkpoint list 17 = files on disk, still 17
      after `/refresh-checkpoints`; **0 tracebacks**. (One earlier launch listed 13 at startup, 17 after refresh; not reproduced on relaunch,
      likely G: drive waking.) Unit tests pass: MOSS regional LoRA (both engines), Couple Krea. PDF report at
      `docs/updates/forge-neo-update-2026-12-01-2.33-8-g1d8acfe7.pdf`.
30. Latest merge: **2026-12-02** (unattended dashboard run): upstream/neo, **2 commits, UNTAGGED**, `2.33-8` → **`2.33-10-g22505e9e`**.
    **Clean merge, zero conflicts**; only `modules/sd_samplers_common.py` and `requirements.txt` changed. No ⚠ file touched;
    canvas markers (1887 lines) and CUSTOM markers intact.
    - **Upstream content:** `apply_refiner()` now calls `p.clear_prompt_cache()` before `setup_conds()`, so the refiner
      re-encodes the prompt instead of reusing the first pass's cached conditioning.
    - **Dependency bump:** comfy-kitchen 0.2.41 → 0.2.42.
    - **Verified live:** MOSS (`Moody-Moss-Mix-V6`) 512², 12 steps, CFG 3, seed 777 → image; same with Refiner `MOSS Moody` at 0.6
      → image, infotext shows the refiner; **0 tracebacks**. Unit tests pass: MOSS regional LoRA (both engines), Couple Krea. PDF report at
      `docs/updates/forge-neo-update-2026-12-02-2.33-10-g22505e9e.pdf`.
31. Latest merge: **2026-12-06** (unattended dashboard run): upstream/neo, **6 commits**, `2.33-10` → **`2.33.1-1-g3e6168c3`**
    (crosses the new tag **2.33.1**). **2 conflicts**: README (kept ours) and `canvas.js`.
    - **`canvas.js`:** upstream's "sketch" commit changes the redraw in its erase-then-redraw (`destination-out` then stroke)
      no-softness path from `source-over` to `lighter`. Our file never had that path (dropped with the custom base), so git
      put the hunk inside `drawWithStamps`. Kept ours whole; nothing to apply. All 8 markers present, 1887 lines.
    - **Upstream content:** new launch flag `--fast-fp16-excl-bf16`; `text_encoder_dtype(weight_dtype=)` keeps bf16 TEs in
      bf16 when the GPU supports it (all TE loaders in `loader.py`); `memory_management.synchronize()` helper; quant_ops / mixed
      precision / Wan cache tweaks. Our Qwen3 fp8 upcast still calls `text_encoder_dtype()` with no weight dtype, so it still
      upcasts to float16 as before.
    - No dependency changes.
    - **Checked:** start-up only (per dashboard rules, no generations): our args accepted, `Startup time` reached, 0 tracebacks.
      Unit tests pass: MOSS regional LoRA (both engines), Couple Krea. No PDF report this run.
32. Latest merge: **2026-12-09** (unattended dashboard run): upstream/neo, **6 commits, UNTAGGED**, `2.33.1-1` → **`2.33.1-7-ge7830806`**.
    **Clean merge, zero conflicts**; no ⚠ file touched. Canvas markers (1887 lines) and CUSTOM markers intact.
    - **Upstream content:** TAESD live preview decodes in tiles when VAE memory is short (`sd_samplers_common.py`); new filename
      pattern `[model_architecture]` (the UI preset, upper-case) and `%s` (Unix time) in `[datetime<...>]`; ControlNet `cldm` /
      `t2i_adapter` imported lazily; `sd_forge_sparse` rework; triton install spec quoted in `launch_utils.py`.
    - **Dependency bump:** comfy-kitchen 0.2.42 → 0.2.43.
    - **Checked:** start-up only (no generations): our args accepted, `Startup time` reached, 0 tracebacks.
      Unit tests pass: MOSS regional LoRA (both engines), Couple Krea. No PDF report this run.
33. Latest merge: **2026-12-11** (unattended dashboard run): upstream/neo, **12 commits**, `2.33.1-7` → **`2.34-4-gfc764fa6`**
    (crosses the new tag **2.34**). **3 conflicts**: README (kept ours), `modules/processing.py` (the line-ending false conflict;
    took ours + upstream's Shift-infotext hunks) and `modules_forge/main_entry.py` (new preset system, see below).
    - **Upstream rewrote the Preset system.** Presets are JSON now: `presets/builtin.json` (tracked), `presets/overrides.json` and
      `presets/user.json` (gitignored), a Presets editor tab (`forge_presets_editor`), and presets have a **name** separate from
      the arch (`moss` → "Moss-Image", `krea` → "Krea-2-Turbo", `klein` → "Flux.2-Klein", `qwen21` → "Qwen-Image-2.1").
      `opts.forge_preset` holds the name; per-preset models live in one option `forge_preset_models[name] = {checkpoint, modules, dtype}`
      (the old `forge_checkpoint_<arch>` / `forge_additional_modules_<arch>` keys and the `<arch>_t2i_*` options are gone).
    - **Upstream's `verify_version()` now exits** unless config.json has `VERSION_UID = "PRESET+TORCH215"` (it asks for a clean
      reinstall). Ours instead runs `modules_forge/preset_migration.py` (CUSTOM) once: models per preset → `forge_preset_models`,
      sampling settings that differ from builtin → `presets/overrides.json`, `forge_preset` → name, `quicksettings_accordion`
      bool → Off/Closed/Opened. Backup: `config.json.bak-pre-presets`. Ran on the real config 2026-12-11 (14 presets loaded).
    - Customs re-anchored to the new system: `HIDDEN_PRESETS` filters by `preset.arch`; `checkpoint_choices()` takes a preset name and
      maps it to its arch; `on_preset_change()` falls back to the first matching checkpoint from `forge_preset_models`; the wrong-module
      retry `_preset_modules_for()` in `sd_models.py` reads `forge_preset_models`; `LORA_FOLDER_BY_PRESET` in `extraNetworks.js` is keyed by
      preset name (arch keys kept). `_load_presets()` now always saves + refreshes upstream, so our comment there was dropped.
    - Upstream also: torch 2.15/cu134 install defaults (only used on a fresh venv; ours stays 2.10), `mslk` attention fallback for
      xformers, live preview by percent, AGENTS.md. `lora_preset_filter` (off) still compares arch with the preset *name* upstream.
    - No dependency changes in requirements.
    - **Checked:** start-up only (no generations): migration ran, args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea. Ideogram's own `tests/test_presets.py` needs pytest (not in venv), not run.
34. Latest merge: **2026-12-12** (unattended dashboard run): upstream/neo, **1 commit, UNTAGGED**, `2.34-4` → **`2.34-5-ga8d7cd21`**.
    **Clean merge, zero conflicts**; only `modules/shared_options.py` (help text), `modules/ui_toprow.py` and `style.css` changed.
    `moss_do_reference` two-choice custom and canvas markers (1887 lines) intact.
    - **Upstream content:** the "Scrollable" Prompt Layout now gives prompt boxes a scrollbar and a resize handle (no auto-grow).
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea. No PDF report this run.
35. Latest merge: **2026-12-14** (unattended dashboard run): upstream/neo, **9 commits, UNTAGGED**, `2.34-5` → **`2.34-14-gf721d269`**.
    **2 conflicts**: README (kept ours) and `modules/processing.py` (the line-ending false conflict; took ours and applied
    upstream's one real change). All canvas markers (1887 lines) and CUSTOM markers intact.
    - **Upstream reverted resolution-aware Shift:** `set_shift()` takes only `shift` again (no `width`/`height`), the
      `--automatic-shift` flag is gone, and `base.py` lost the dynamic-shift maths. All three `set_shift` calls in
      `processing.py` were trimmed to match. No extension here overrides `set_shift`.
    - **Also upstream:** script `before/after_component` callbacks now run only inside a Gradio Blocks context (temporary
      update components no longer fire them; `gradio_extensions.py`), Settings sections can group into Row/Column/Group,
      option keys starting with `_` are left out of the API options model, DWPose annotator and ControlLLLite rework
      (both disabled here), nunchaku wheel URL fix.
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, no merge-related errors. One traceback
      at LoRA scan: `G:\LORAS\Moss\Style\ICE.safetensors` is listed but no longer on disk (file-side, not the merge).
      Unit tests pass: MOSS regional LoRA (both engines), Couple Krea. No PDF report this run.

36. Latest merge: **2026-12-14** (second unattended dashboard run): upstream/neo, **1 commit, UNTAGGED**, `2.34-14` → **`2.34-15-g48805ea7`**.
    **Clean merge, zero conflicts**; only `docker/entrypoint.sh` changed (not used on this Windows install). Canvas markers and CUSTOM markers intact.
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea. No PDF report this run.
37. Latest merge: **2026-12-17** (unattended dashboard run): upstream/neo, **1 commit, UNTAGGED**, `2.34-15` → **`2.34-16-g781a1939`**.
    **Clean merge, zero conflicts**; only `extensions-builtin/extra-options-section/scripts/extra_options_section.py` changed
    (title "Extra Options", no panel at all when no settings are picked, column slider max 10, help text). No ⚠ file touched;
    canvas markers (1887 lines) and CUSTOM markers intact. No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea. No PDF report this run.
38. Latest merge: **2026-12-18** (unattended dashboard run): upstream/neo, **2 commits, UNTAGGED**, `2.34-16` → **`2.34-18-g8bd95bb1`**.
    **Clean merge, zero conflicts**; only `backend/attention.py` and `extensions-builtin/sd_forge_lora/ui_extra_networks_lora.py` changed.
    Our `enable_gqa` fix, the LoRA folder picker, canvas markers (1887 lines) and all CUSTOM markers intact.
    - **Upstream content:** `slice_attention_vae` no longer divides by zero when free memory reads 0; `lora_preset_filter` now compares
      against the preset's arch instead of its name (fixes the mismatch noted in entry 33; the setting stays off here).
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea. No PDF report this run.
39. Latest merge: **2026-12-20** (unattended dashboard run): upstream/neo, **1 commit, UNTAGGED**, `2.34-18` → **`2.34-19-g8b582a82`**.
    **Clean merge, zero conflicts**; only `backend/args.py` and `backend/nn/anima.py` changed. No ⚠ file touched;
    canvas markers (1887 lines) and CUSTOM markers intact.
    - **Upstream content:** new opt-in launch flag `--ck-anima` (Anima's AdaLN via `ck.adaln`: faster, changes results; not
      in our args); Anima block residual adds no longer cast gate/result to the residual dtype (`addcmul` handles mixed precision).
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea. No PDF report this run.
40. Latest merge: **2026-12-26** (unattended dashboard run): upstream/neo, **14 commits, UNTAGGED**, `2.34-19` → **`2.34-33-ga926d8bc`**.
    **1 conflict:** `modules/processing.py` (the line-ending false conflict). Merged LF copies with `git merge-file`, which left one real
    clash: upstream now saves `pp.infotext or infotext(i)` with `suffix=pp.suffix`; kept that with our safe `seed_idx` / `prompt_idx`.
    `loader.py` auto-merged with the Qwen3 fp8 upcast intact; canvas markers (1887 lines) and all CUSTOM marker counts unchanged.
    - **Upstream content:** text-encoder embeddings keep fp16/bf16 storage (`out_dtype` on `ForgeOperations.Embedding`), mmap-backed weights
      are kept as backups when a model only partly fits in VRAM, `unload_all_models()` covers every GPU, single-frame causal conv3d runs as conv2d,
      Zero Terminal SNR sigmas are restored even if sampling fails, scripts can set their own infotext / filename suffix per image,
      PiD can save the original image too (disabled here), prompts-from-file and XYZ grid work.
    - **Dependency bump:** comfy-kitchen 0.2.43 → 0.2.45.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea, MOSS Layout. No PDF report this run.
41. Latest merge: **2026-12-27** (unattended dashboard run): upstream/neo, **5 commits, UNTAGGED**, `2.34-33` → **`2.34-38-gac73c77c`**.
    **1 conflict:** `modules/processing.py` (the line-ending false conflict; took ours and applied upstream's one real change).
    Canvas markers (1887 lines) and all CUSTOM marker counts unchanged.
    - **Upstream content:** Spectrum gains a second mode, **Forecast Cache** (`lib_spectrum/forecast_cache.py`), and counts sampler steps
      rather than model calls (correct with SLG or low VRAM); its script args grew from 7 to 12 after `enable`. The Gallery Height setting now
      sets a CSS variable, the hires quick button reloads the model when no hires checkpoint is set (or with PiD), garbage collection runs before
      the CUDA cache is emptied, and the model help link checks for "SD" in the preset name.
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea, MOSS Layout. No PDF report this run.
42. Latest merge: **2026-12-29** (unattended dashboard run): upstream/neo, **5 commits, UNTAGGED**, `2.34-38` → **`2.34-43-g137a0bb8`**.
    **1 conflict:** `modules/processing.py` (the line-ending false conflict; merged LF copies with `git merge-file`, zero real clashes).
    Canvas markers (1887 lines) and all CUSTOM marker counts unchanged.
    - **Upstream content:** new setting `deferred_sampling_group_size` ("Batch Prompt Encoding", default 1 = off) with
      `modules/conditioning_batch.py`: encodes several upcoming prompts before sampling (scripts, batch count, img2img batch).
      Skip pressed during prompt encoding now drops that batch cleanly, "restore progress" works with the video output, and
      `create_submit_args(args, outputCount)` in `ui.js` cuts a **fixed** number of outputs (5 for txt2img / img2img, 4 for upscale,
      3 for extras), so adding an output to those buttons means changing the number. `keepAlive.js` throttles hidden tabs; `--data-dir` static paths.
    - Not tested: Batch Prompt Encoding above 1 with MOSS / box LoRAs / MOSS inpaint. Leave it at 1 until tried.
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass:
      MOSS regional LoRA (both engines), Couple Krea, MOSS Layout (Python + JS). No PDF report this run.
43. Latest merge: **2026-12-30** (unattended dashboard run): upstream/neo, **2 commits, UNTAGGED**, `2.34-43` → **`2.34-45-gf8fb5427`**.
    **Clean merge, zero conflicts**; no ⚠ file touched. Canvas markers (1887 lines) and all CUSTOM marker counts unchanged.
    - **Upstream content:** `checkpoint_tiles()` renamed `checkpoint_titles()` (old name kept as an alias, still used by ADetailer) and it now
      takes `checkpoints_lock`, so never call it while holding that lock (deadlock). img2img batch with "PNG info" reads the settings before
      the resize drops them, and bad Seed / CFG / Steps values fall back to the UI's.
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass: MOSS regional LoRA
      (both engines), checkpoint settings, Person to Person, Couple Krea, MOSS Layout (Python + JS). No PDF report this run.
44. Latest merge: **2026-12-31** (unattended dashboard run): upstream/neo, **3 commits**, `2.34-45` → **`2.35-1-ga04e05df`**
    (crosses the new tag **2.35**). **2 conflicts**: README (kept ours) and `modules/processing.py` (the line-ending false conflict, plus
    6 real clashes on LF copies with `git merge-file`). Canvas markers (1887 lines) and all CUSTOM marker counts unchanged.
    - `processing.py`: upstream saves images with `save_prompts[i]` instead of `p.prompts[i]`; kept that with our safe indexing, so it reads
      `save_prompts[prompt_idx]` / `p.seeds[seed_idx]`. On the next conflict keep `save_prompts`, not `p.prompts`.
    - **Upstream content:** "Save Raw Comments" (`save_prompt_comments`, default off) now also covers the prompt used in file names, the grid, and the
      before-hires-fix image; "Latent Upscale" with whole-picture inpainting falls back to "Just Resize" with a warning.
    - No dependency changes.
    - **Checked:** start-up only (no generations): args accepted, `Startup time` reached, 0 tracebacks. Unit tests pass: MOSS regional LoRA
      (both engines), checkpoint settings, Person to Person, Couple Krea, MOSS Layout (Python + JS). No PDF report this run.

## MOSS — control LoRAs (pose / depth / canny), no ControlNet (tested 2026-12-11)

ControlNet stays disabled: it cannot drive MOSS. thedeoxen's control LoRAs ("MOSS-Image Control" collection on HF,
Apache-2.0) take the control picture as an **ImageStitch reference** with `moss_do_reference` = ai-toolkit (the
auto-switch above sets it). Installed in `G:\LORAS\Moss\control\` (pose, depth, canny; sha256 checked). Card settings:
LoRA 1.0, 30 steps, CFG 4, Euler/Simple, trained on MOSS SFT.
- Pose test (example DWPose skeleton, 704x1024, seed 777): MOSS SFT followed arms + raised knee, Moody only the arms;
  no LoRA = MOSS draws the skeleton itself. Clean images, ~85 s each. Canny not tested yet.
- Depth test (2026-12-24, stock photo, 1024x1024, 20 steps, CFG 4): Moody followed pose, framing and objects closely, 125 s
  including a model reload. MOSS Layout's "Send to txt2img + depth" button does the whole setup (map made on the CPU).
- Pose 3D (`extensions/sd-pose-3d-neo`) has no MOSS support of its own: use its OpenPose + hands / Depth output, ⤓ PNG,
  into ImageStitch. Its Send to ControlNet button needs ControlNet and is useless for MOSS.
- User guide (Claude Doc): https://claude.ai/artifact/35eMYK33GbhDqbEjbTHF4a

## Ideogram 4.6 (`extensions/ideogram-forge-neo`, eduardoabreu81) — set up 2026-12-11

> **Removed 2026-12-12** (extension and model files deleted). Kept as history; the `enable_gqa` attention fix stays.

Files (official `ideogram-ai/Ideogram-4.6-dev-Comfy`, gated, licence accepted on the user's HF account; sha256 checked):
`models/Stable-diffusion/ideogram_4.6_int8_convrot.safetensors` (9.6 GB), `models/text_encoder/TE (Ideogram).safetensors`
(= `qwen3vl_8b_int8_convrot`, 9.4 GB), Magic Prompt LoRA in `G:\LORAS\Ideogram\`, VAE = existing
`models/VAE/flux2-vae.safetensors` (matches the official hash). Preset `ideogram` points at these (set via options API).
- 1024², 12 steps, CFG 1, Euler, schedule "Ideogram 4.6": ~33 s with a new prompt (19 s sampling + model swaps), text clean.
- INT8 model chosen over PotatoForge 6.5-bit / W4A8 (the user's call): the model fits; the squeeze is model + TE (19 GB).
- `TE (Qwen Image 2.1)` (w4a8) also works for generation (~4 s faster, same images) but Magic Prompt takes 2.6x longer
  on it (813 s vs 314 s). Keep `TE (Ideogram)`.
- Magic Prompt is slow here: ~2-3 tokens/s, 5 min per caption (two passes). Needed the attention fix above.
- sd-dynamic-prompts logs a parse traceback on a `$` in a prompt (e.g. "$4"); harmless, the prompt passes through.

## Krea 2 — Reference / Edit / "ControlNet" (tested 2026-08-20)

Krea 2 has **no classic ControlNet** and never will via the ControlNet tab. All Krea 2 "control"
is **LoRA + reference-image conditioning**, which upstream added 2026-07-31 (`7c866142 Krea 2 Edit`,
`0dc18e4f vision`, `c80bb048 ref_latents`).

**The switch you will forget:** Settings → **`krea2_do_reference`** ("[Krea2] Enable Reference"),
**default OFF**. With it off, ImageStitch encodes nothing and reference images are silently ignored
— generations come out byte-identical to no-reference runs. Gated in **two** places:
`backend/diffusion_engine/krea.py:55` and `:103`. Its tooltip warns *"enable Edit ; disable img2img"*
— while ON, `encode_first_stage` diverts the img2img init image into `ref_latents`, so **img2img
breaks**. Pin it to Quicksettings if toggling often. Left **OFF** after testing.

**How to actually use it** (txt2img): set `krea2_do_reference` ON → put the control/reference image
in the **ImageStitch Integrated** accordion (*not* the ControlNet tab) → load the matching edit LoRA.
API: `alwayson_scripts: {"ImageStitch Integrated": {"args": [true, [<b64>], 1024]}}`.

**The base checkpoint cannot edit or pose on its own** — an edit-trained LoRA is mandatory. Verified:
with a DWPose skeleton as reference and no LoRA, Krea 2 just *reproduced the skeleton* as glowing
neon lines over the figure (it preserves the reference, as Edit models do).

| LoRA | What it is | Status here |
|---|---|---|
| [thedeoxen/Krea-2-pose-controlnet](https://huggingface.co/thedeoxen/Krea-2-pose-controlnet) | OpenPose, edit-arch LoRA, 228 MB | **Installed** → `G:\LORAS\controlnet\`. Pose control **confirmed working**. |
| [Patil/Krea-2-depth-controlnet](https://huggingface.co/Patil/Krea-2-depth-controlnet) | Depth, 862 MB, **channel-concat** (token 64→128 via expanded input projection) | **Will NOT work** — Forge feeds 64-dim tokens straight to `SingleStreamDiT.first`; nothing concatenates a control latent. `pad_weight` exists (`backend/patcher/lora.py:100`) but is never set, so it would log `SHAPE MISMATCH ... WEIGHT NOT MERGED`. Needs ~20 lines in `backend/nn/krea.py`. |
| [Krea 2 Identity Edit](https://civitai.com/models/2761113/krea-2-identity-edit) | Identity-preserving image edit | Not downloaded. This is what upstream's README means by "requires specific LoRA". |

No canny / lineart / tile weights are published yet (the training recipe is control-type agnostic,
so they are possible — nobody has released them).

⚠ **Open quality issue — reference path degrades output.** Pose *structure* transfers correctly, but
images generated **with** a reference show heavy dark mottling and skeleton colour bleed; the same
prompt + LoRA **without** a reference is pristine. So the LoRA is fine — the fault is in the reference
conditioning. Prime suspect: `qwen3vl_engine.py` prepends bare `<|vision_start|>` blocks into the
"Describe the image…" system template, whereas ostris's nodes use Krea's own template with
**`Picture N:`** labels *as the LoRAs were trained*. Untested hypothesis — do not treat as diagnosed.

---

## Triton — TESTED AND REJECTED 2026-07-16 (do not reinstall without cause)

**Decision: NOT installed.** `triton-windows==3.7.1.post27` (139 MB) was installed, benchmarked,
and uninstalled the same day. Verified back to baseline afterwards (20.31s vs 20.34s
pre-experiment; compile accordion hidden again; txt2img script count back to 18). **Don't
re-litigate this** — the numbers below are measured, not theorized.

**Why rejected:** its only real benefit is unlocking torch.compile (Path C), and torch.compile's
**break-even is ~19 generations at a fixed resolution**. This workflow is **2–4 images at a
time**, where it's a net *loss*: 3 gens compiled = 20 s compile + 3×19.11 = 77.3 s vs 60.5 s
baseline → **~17 s slower**. Best case even with a persistent inductor cache is ~3 s saved per
session — not worth an unpinned out-of-band dep plus a UI footgun.

**Reinstall only if** the workflow changes to long runs (~19+) at one fixed resolution:
`venv/Scripts/python.exe -m pip install triton-windows` (keep it OUT of `requirements.txt` —
it's not upstream's dep and would become a merge-conflict point).

**Reference — it is *not* a general accelerator.** It gates three separate things; only the
third ever mattered:

| Path | Where | Gated by | Verdict on our hardware |
|---|---|---|---|
| A — ck.registry | `backend/quant_ops.py:29` | flag **and** `import triton` | **Useless.** CUDA is priority-first (`["cuda","triton","eager"]`) and triton's 13 caps are a strict **subset** of CUDA's 32 — measured "triton-only caps: none". |
| B — fused INT8 | `operations_mixed_precision.py:23-28,251,278` | **`import triton` only — flag has NO effect** | **Never fires.** Needs `quant_format == "int8_tensorwise"`; our only comfy_quant model (Gemma2 PiD TE) decodes to `{"format":"float8_e4m3fn"}`. |
| **C — torch.compile** | `extensions-builtin/sd_forge_compile/scripts/compile.py:18-23,48` | `import triton` only | **The only real benefit** — but too small here (see above). `show()` returns `AlwaysVisible if TRITON_AVAILABLE else None` → without triton the **"Torch Compile Integrated" accordion is hidden entirely**, which is why we never knew it existed. Works on **bf16** (i.e. Anima). |

**Measured** (Anima 1024², 20 steps, seed 777, our standard args incl. `--cuda-malloc`):

| config | first | warm avg | vs baseline |
|---|---|---|---|
| baseline, no triton | 40.89s | 20.34s | — |
| triton installed, compile OFF | 30.90s | 20.16s | ~0% — **install alone costs nothing** |
| **`guard_filter_fn`** | 40.30s | **19.11s** | **−5.2% faster** |
| `max-autotune-no-cudagraphs` | 176.81s | 24.66s | **+22% SLOWER — do not use** |

**If ever reinstalled:** the accordion is opt-in per generation; default `"Automatic"` = no
change. `guard_filter_fn` is the only preset that wins here, and it's **not a free default**:
- ~20 s one-time compile, repaid at ~1 s/gen → **break-even ≈ 19 generations** at a *fixed*
  resolution/batch. It recompiles when resolution or batch size changes, so a varied-resolution
  session can be net-negative. Worth it for long batches at one size; not otherwise.
- `max-autotune` / `reduce-overhead` are hard-refused with `--cuda-malloc` (`compile.py:93`).
  **Don't drop `--cuda-malloc` to chase them** — inductor logs *"Not enough SMs to use
  max_autotune_gemm mode"* on the 4060 Ti (34 SMs), so max-autotune can't pay off here anyway.

⚠ `--disable-triton-backend` is **not** a master switch — it only controls Path A. Path B
ignores it. To truly disable triton, uninstall the package.

## Video (Wan) — current status
- **Wan 2.2 5B TI2V is NOT supported** by Forge Neo (14B only, per upstream). The old
  5B GGUF and its `wan2.2_vae.safetensors` were **deleted 2026-07-01** (confirmed failing:
  "cannot reshape array..."). The old `umt5_xxl` on G: was also a **truncated download**
  (1.9 GB of 6.74 GB) and was replaced with the full Comfy-Org file.
- Current working set (installed 2026-07-01): `Wan2.2-T2V-A14B-{High,Low}Noise-Q4_K_M.gguf`
  on `G:\Wan\checkpoints` + `models/VAE/VAE (Wan video).safetensors` + fixed
  `G:\Wan\text_encoders\TE (Wan video).safetensors` (ex `umt5_xxl_fp8_e4m3fn_scaled`).
  Select `wan` preset; HighNoise as checkpoint, LowNoise via the **Refiner** accordion
  (`refiner_checkpoint`, switch_at ≈ **0.875** for T2V / 0.9 for I2V — Forge's own UI
  tooltip gives these values; `show_refiner` must be `true` in config.json for the
  accordion to appear at all). **Frames = Batch size** (video when > 4;
  rounded to 4n+1). Heavy on 16 GB — expect minutes per clip, not a daily driver.
