# Renpy_fonts_replacement

[简体中文](README.md) | [English](README_EN.md)

A lightweight toolkit for quick font replacement in Ren'Py using `config.font_replacement_map`. It includes helper scripts to extract font paths from a game and `.rpy` templates that apply replacements per language while preserving and restoring the original font mappings.

## Features

- **Language-Scoped Replacement**: Applies custom font mappings only when the target translation language (default example: `Chinese`) is active, and restores the original mappings when switching back to the default language (`None`).
- **Original Mapping Backup & Restore**: Saves a copy of `config.font_replacement_map` before the first replacement and restores it via `restore_font_replacement()`. If the game launches in the default language (`None`) before any replacement has occurred, the original configuration is left untouched.
- **Two Template Modes**: Choose between per-style configuration (regular, bold, italic, bold-italic) or an all-in-one automatic mapping template.
- **Unified Font Discovery Helper**: `scan_fonts.py` scans both `.rpy` script references and `.ttf` / `.otf` / `.ttc` font files, outputting a deduplicated `define game_fonts = [...]` list with diff annotations.

## Files Overview

| File | Purpose | When to Use |
| --- | --- | --- |
| `fonts_replacement.rpy` | Detailed font replacement template | When you want to specify separate files for regular, bold, italic, and bold-italic styles (`None` allowed for fallbacks) |
| `fonts_replacement all-auto.rpy` | All-in-one automatic template | When a single replacement font should automatically cover regular, bold, italic, and bold-italic combinations |
| `scan_fonts.py` | Unified font scanner & extractor | Scans `.rpy` font references and `.ttf`/`.otf`/`.ttc` files in one pass (skips exact `tl` directories) |

## Usage

### 1. Extract the Game's Font List

Run `scan_fonts.py` (if scripts or fonts are packed in `.rpa` archives, unpack them first):

- **Interactive mode**:
  ```bash
  python scan_fonts.py
  ```
  Enter the directory to scan (typically the game's `game` folder) when prompted, then pick a mode:
  1. Scan both `.rpy` script references and font files (default, recommended)
  2. Scan `.rpy` script references only
  3. Scan font files only

- **CLI mode**:
  ```bash
  python scan_fonts.py -d /path/to/game -m both -o fonts_output.rpy
  ```
  - `-d / --dir`: Target directory to scan
  - `-m / --mode`: `both` (default), `script`, or `files`
  - `-o / --output`: Output file path (defaults to `fonts_output.rpy` next to the script)

The script normalizes paths to forward slashes (`/`), ignores `tl` translation directories and `#` comment lines, and in `both` mode outputs a single deduplicated `define game_fonts = [...]` list with comments distinguishing shared entries, script-only references, and file-only fonts.

### 2. Pick and Install One `.rpy` Template

Copy **only one** of the following files into your Ren'Py project's `game/` folder (or `game/tl/<language>/`):

- `fonts_replacement.rpy` (per-style control)
- `fonts_replacement all-auto.rpy` (automatic all-style mapping)

> **Warning**: Do not place both `.rpy` files in the same Ren'Py project, as they share global names such as `game_fonts` and `apply_font_replacement()`.

### 3. Configure Font Mappings

Populate `game_fonts` with the extracted font paths, then add your replacement font paths in matching order (relative to `game/`, e.g., `"tl/Chinese/fonts/xxx.ttf"`).

#### Option A: `fonts_replacement.rpy` (Per-Style Control)

```python
define game_fonts = [
    "fonts/old_font.ttf",
]

define replacement_fonts = [
    "tl/Chinese/fonts/new_regular.ttf",
]

define replacement_bold_fonts = [
    "tl/Chinese/fonts/new_bold.ttf",  # Use None if no dedicated bold font exists
]

define replacement_italic_fonts = [
    None,  # None lets Ren'Py synthesize italics or fall back to the regular font
]

define replacement_bold_italic_fonts = [
    None,
]
```

> **Note**: `replacement_fonts`, `replacement_bold_fonts`, `replacement_italic_fonts`, and `replacement_bold_italic_fonts` must all have the same length as `game_fonts`, or an `Exception` will be raised.

#### Option B: `fonts_replacement all-auto.rpy` (Automatic All-Style Mapping)

Only `game_fonts` and `replacement_fonts` (same length) are required. Every `(old_font, new_font)` pair is mapped across all four `(bold, italic)` combinations: `(False, False)`, `(True, False)`, `(False, True)`, and `(True, True)`:

```python
define game_fonts = [
    "fonts/old_font.ttf",
]

define replacement_fonts = [
    "tl/Chinese/fonts/new_font.ttf",
]
```

### 4. Adjust the Translation Language Name

By default, both templates activate for `Chinese` and restore on `None`:

```python
translate Chinese python:
    apply_font_replacement()

translate None python:
    restore_font_replacement()
```

If your translation uses a different language identifier (e.g., `schinese`, `chinese`, `Japanese`), update `translate Chinese python:` accordingly.

## How Backup & Restore Works

- **Deferred Backup**: Instead of capturing `config.font_replacement_map` during `init` (which could run before the game sets up its own mappings), `_original_font_replacement_map` is populated on the first call to `apply_font_replacement()` after list length checks pass, using `(config.font_replacement_map or {}).copy()`.
- **Safe Restore**: `restore_font_replacement()` in `translate None python:` restores `_original_font_replacement_map.copy()` only if a backup exists. Launching the game in the default language `None` will not overwrite existing mappings.
- **Clean Replacement Scope**: When `apply_font_replacement()` runs, `config.font_replacement_map` is reset before applying your configured entries so leftover bold/italic mappings from the original game do not override fallback styles; switching back to `None` restores the full original map.

## Notes

- Make sure every font path in `game_fonts` matches the exact relative path (including casing) referenced in the game's scripts.
- If your project allows switching directly between multiple translation languages (e.g., from `Chinese` to `Japanese` without going through `None`), call `restore_font_replacement()` or handle mappings in those `translate <language> python:` blocks as needed.
- Check the Ren'Py console output for replacement and restoration logs to verify mappings at runtime.

## License

Released under the [MIT License](LICENSE).
