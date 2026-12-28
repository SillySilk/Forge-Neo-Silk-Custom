<h1 align="center">Forge-Neo-Silk-Custom</h1>

<p align="center">
A customized fork of <a href="https://github.com/Haoming02/sd-webui-forge-classic/tree/neo">Stable Diffusion WebUI Forge Neo</a>, built around MOSS-Image and Krea 2: box-by-box layouts, inpainting that knows which box you painted, LoRAs kept to their own box, and an extended inpaint canvas.
</p>

---

## What is Forge Neo?

**Stable Diffusion WebUI Forge** is a platform built on top of [Automatic1111's WebUI](https://github.com/AUTOMATIC1111/stable-diffusion-webui) that optimizes resource management, speeds up inference, and supports the latest models. **Forge Neo** is a continuation fork by [Haoming02](https://github.com/Haoming02/sd-webui-forge-classic) focused on optimization and usability, supporting modern architectures like Flux, Wan, Qwen, and more.

> For the full feature list of Forge Neo itself, see the [upstream README](https://github.com/Haoming02/sd-webui-forge-classic/tree/neo).

This fork (**Forge-Neo-Silk-Custom**) sits on top of that — tracking the upstream `neo` branch while layering additional enhancements focused on inpainting workflow, ControlNet reliability, and daily usability.

---

## Custom Features in This Fork

### 1. MOSS-Image layouts, inpainting and LoRAs

- **[MOSS Layout](https://github.com/SillySilk/sd-forge-moss-layout)** (separate extension, works on any recent Forge Neo): draw boxes, describe each one, send the layout prompt. Includes a character library, panel templates, a depth-map send, layouts reopened from saved pictures, and boxes you can switch off.
- **Inpaint only the boxes under the mask** (part of MOSS Layout): repaint the roses and the boxes for the rest of the garden are left out of the prompt; the main caption, tags and LoRAs stay.
- **LoRA per box:** a `<lora:...>` tag inside a box's caption acts only inside that box; tags outside the boxes stay global. A second engine, ported from [comfyui-moonpack](https://github.com/moonwhaler/comfyui-moonpack), is included as an alternative.
- **Mixed prompt lengths in one batch** come out right on MOSS.

### 2. Models, LoRAs and references

- **The Checkpoint list follows the UI Preset.** The model type is read from inside each file, not from its name.
- **LoRA folder picker** beside Search in the Lora tab, so LoRAs for different models don't mix. It can follow the UI Preset.
- **Wrong-model LoRA warning:** a pop-up says when a LoRA doesn't fit the loaded model, instead of silently doing nothing.
- **Reference auto-switch:** adding a picture to ImageStitch turns on the matching MOSS or Krea 2 reference setting; removing the last one turns it off.
- **Krea 2 regional prompts and regional LoRAs** through our [sd-forge-couple fork](https://github.com/SillySilk/sd-forge-couple) (separate extension).

### 3. Enhanced Inpaint Sketch Canvas

The built-in canvas has been significantly extended beyond upstream's improvements:

**Stamp Shape System**
- Built-in shapes across categories: basic geometry, stars, arrows, comic effects, cartoon emotions and motion lines
- Shape palette picker; shapes are filled with the brush color

**Brush Enhancements**
- Brush shape toggle: circle or rectangle (`B` key)
- Brush rotation 0–360° via slider or `D` + scroll wheel
- Independent width/height controls with an aspect ratio link toggle
- Ctrl+Click straight-line drawing from the last stroke endpoint — chain multiple clicks for multi-segment lines

**Cursor & Rendering Fixes**
- Cursor preview accurately matches stamp size and rotation at all zoom levels
- Zoom-independent stamp sizing
- Fixed cursor drift and undo step accumulation; 50 undo steps

---

### 4. ControlNet Batch Processing Fix

Upstream ControlNet batch modes only processed the first image in a set. This fork fixes:

- **Folder batch mode** — all images are now processed, not just image 0
- **Upload batch (MERGE mode)** — fixed NoneType iteration error and batch freeze after first iteration
- **Memory-optimized sub-batching** — large batches are split to avoid VRAM exhaustion; configurable in `scripts/controlnet.py`:

```python
optimal_batch_size = 2  # 6-8 GB VRAM: 1-2 | 10-12 GB: 2-4 | 16+ GB: 4-6
```

---

### 5. Preprocessor Resize Fix

ControlNet preprocessors previously crashed on images with invalid or non-standard resolutions. This fork adds graceful handling for those edge cases.

---

### 6. Custom Generation Defaults

| Setting | Upstream | This Fork |
|---|---|---|
| Denoising strength | 0.75 | 0.60 |

---

## Installation

### Prerequisites

- [Git](https://git-scm.com/downloads)
- Python 3.13 (recommended) — or use [uv](https://github.com/astral-sh/uv) (see below)
- An NVIDIA GPU with CUDA support

### Steps

1. **Clone this repo**
   ```bash
   git clone --recurse-submodules https://github.com/SillySilk/Forge-Neo-Silk-Custom sd-forge-neo --branch neo
   cd sd-forge-neo
   ```
   > Extensions (adetailer, sd-forge-cleaner) are tracked as submodules. The `--recurse-submodules` flag pulls them in automatically. If you cloned without it, run `git submodule update --init` inside the folder. Note: ForgeUI-MaskEraser-Extension is bundled as regular files (not a submodule) and is included automatically.

2. **Set up Python environment**

   Recommended — using `uv` (much faster installs):
   ```bash
   uv venv venv --python 3.13 --seed
   ```
   Then add `--uv` to your launch arguments in `webui.settings.bat`.

   Or standard Python:
   - Install [Python 3.13](https://www.python.org/downloads/) with "Add to PATH" checked

3. **Configure launch arguments**

   Open `webui.settings.bat` and edit the `COMMANDLINE_ARGS` line. Example for 16 GB VRAM:
   ```bat
   set COMMANDLINE_ARGS=--sage --cuda-malloc --cuda-stream --pin-shared-memory --fast-fp16 --highvram
   ```
   See the [upstream commandline docs](https://github.com/Haoming02/sd-webui-forge-classic/tree/neo#commandline) for all available flags.

4. **Launch**
   ```bash
   webui.bat
   ```
   The first launch installs all dependencies automatically. The browser will open when ready.

---

## AI-Assisted Installation (Recommended for Troubleshooting)

If you run into issues during installation — dependency conflicts, CUDA errors, VRAM configuration, missing packages — using an AI CLI tool to guide you through it is extremely effective. These tools can read your error output and fix problems iteratively.

**Tools that work well for this:**

- **[Claude Code](https://claude.ai/code)** (`claude` CLI) — run `claude` in the install directory and describe what you're trying to do
- **[Gemini CLI](https://github.com/google-gemini/gemini-cli)** — `gemini` in the terminal
- **[OpenAI Codex CLI](https://github.com/openai/codex)** — `codex` in the terminal

**Example prompt to get started:**

> "I'm trying to install a Stable Diffusion WebUI (Forge Neo) in this directory. Please help me set up a Python virtual environment, install the requirements, and get it running. My GPU is an [RTX XXXX] with [X] GB VRAM."

The AI can read files in the directory, run commands, and troubleshoot errors as they come up — far faster than searching forums manually.

---

## Documentation

- [Changelog](CHANGELOG.md): what changed in this fork, newest first
- [Canvas Enhancements](docs/canvas-enhancements.md) — brush shape, rotation, straight-line drawing
- [Custom Stamp Shapes](docs/canvas-custom-shapes.md) — full shape library reference

---

## Repository History

| Date | Event |
|---|---|
| 2026-03-30 | Moved to public repo: **[SillySilk/Forge-Neo-Silk-Custom](https://github.com/SillySilk/Forge-Neo-Silk-Custom)** |
| Prior | Developed under private repo: `SillySilk/sd-webui-forge-private` |

---

## Version & Sync Status

This fork may not always be on the latest upstream Forge Neo release. Merging upstream changes requires carefully resolving conflicts between our custom modifications and upstream rewrites — particularly in the canvas and ControlNet code.

**Recommended approach for updating:** Use an AI CLI tool (Claude Code, Gemini CLI, OpenAI Codex) to guide the merge process. These tools can read the conflict diffs, understand the intent of both sides, and resolve them correctly without losing custom changes. Attempting a blind merge without this assistance risks overwriting the custom features.

---

## Updating from Upstream

This fork tracks `upstream/neo` (Haoming02's repo). To pull in new upstream changes:

```bash
git fetch upstream
git log --oneline neo..upstream/neo   # preview incoming commits
git merge upstream/neo
```

The key custom files to watch for conflicts:

| File | Why |
|---|---|
| `modules_forge/forge_canvas/canvas.js` | Custom stamp/brush system |
| `modules_forge/forge_canvas/shapes.js` | Shape library |
| `extensions-builtin/sd_forge_controlnet/scripts/controlnet.py` | Batch processing fix |
| `modules/processing.py` | Custom denoising default |

When in doubt, keep the local version for canvas and ControlNet files — those are the most heavily modified.

---

## Credits

- **[lllyasviel](https://github.com/lllyasviel)** — original Stable Diffusion WebUI Forge
- **[AUTOMATIC1111](https://github.com/AUTOMATIC1111)** — original Stable Diffusion WebUI
- **[Haoming02](https://github.com/Haoming02/sd-webui-forge-classic)** — Forge Neo fork (upstream of this repo)
- **[comfyanonymous](https://github.com/comfyanonymous)**, **kijai**, **city96** — backend contributions
