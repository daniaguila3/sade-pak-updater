# SA DE Pak Updater

**Converts old `.pak` mods for GTA San Andreas – The Definitive Edition so they work on version 1.112** (the November 2024 patch).

*Versión en español: [LEEME.md](LEEME.md).*

---

## What it fixes

Since patch 1.112, most vehicle mods released before it crash the game as soon as the car loads, with errors like:

```
LowLevelFatalError [File:Unknown] [Line: 3320]
SkeletalMesh /Game/SanAndreas/Vehicles/SKR_cabbie.SKR_cabbie: Serial size mismatch: Got 1683136, Expected 1683134
```

or

```
Serialization Error : Action Needed
Corrupt data found, please verify your installation.
```

And when the car does load, the **windows sometimes show a grey checkerboard**.

## Why it happens

1. **Adjacency buffer.** Meshes exported before the patch store a tessellation adjacency index buffer in every LOD. The updated game no longer reads it, so loading goes out of sync and crashes. The game's own cars and mods made for 1.112 don't have it.
2. **Renamed materials.** The patch renamed the glass materials and moved some common ones. When a mod asks for one that no longer exists, the game draws the default checker texture:

   | Old material | Material in 1.112 |
   |---|---|
   | `MI_vehiclegeneric256_FFFFFFxx` (glass) | `MI_Vehicle_Glass_SA_VGD` |
   | `MI_vehicleshatter128…` (broken glass) | `MI_Vehicle_Glass_Shatter_SA_VGD` |
   | `/Game/Common/MI_…` | `/Game/Common/Materials/MI_…` |

The tool removes the adjacency buffer, fixes the package sizes and offsets, redirects the missing materials and repacks the `.pak`. Every other file in the mod (textures, etc.) is copied as-is, keeping its original compression.

## Screenshots

| Before: the game crashes when the car loads | Before: grey checkerboard windows |
|---|---|
| ![Crash when loading an old vehicle mod](docs/screenshots/before-crash.png) | ![Old mod with checkerboard windows](docs/screenshots/before-windows.jpg) |

**After converting:** the same mods load and the windows look right.

![Converted mod working in the game](docs/screenshots/after-phoenix.jpg)

| Before | After |
|---|---|
| ![Lamborghini mod (Bullet) with checkerboard windows](docs/screenshots/before-bullet.jpg) | ![Lamborghini mod (Bullet) after converting](docs/screenshots/after-bullet.jpg) |

**The app:**

![SA DE Pak Updater window](docs/screenshots/app.png)

## Download

Get `SADE-Pak-Updater-x.y.z-win64.zip` from the **Releases** page, extract it anywhere and run `SADE-Pak-Updater.exe`. Nothing else to install.

> **Windows SmartScreen / antivirus:** the `.exe` is not code-signed, so Windows may show "Windows protected your PC" (click **More info → Run anyway**), and some antivirus programs flag PyInstaller executables by mistake. The full source code is in this repository and every release `.exe` is built automatically by GitHub Actions from it.

## How to use it

1. Open `SADE-Pak-Updater.exe`.
2. **Output folder:** the recommended one is the game's `~mods` folder:
   `…\GTA San Andreas - Definitive Edition\Gameface\Content\Paks\~mods`
   The tool tries to find it on its own (**Use the game's ~mods** button). With `~mods` as the output, converted mods are installed right away, and the tool also checks for missing materials and for mods that replace the same car.
3. **Drag one or more `.pak` files** onto the window (or click the box to pick them). They are converted immediately.

You can also drag `.pak` files onto the `.exe` icon. The language (English / Español) can be changed at the top right.

- Original files are never modified. If you convert a pak that is already in the output folder (for example, one that is already in `~mods`), the original is first saved to `SADE-Pak-Updater backup`, next to the `Gameface` folder (outside `Paks`, so the game does not load it).
- Converted files keep their original names. This matters: paks ending in `_P` need that suffix to get priority.
- Paks that need no changes (texture-only mods, mods already made for 1.112) are copied to the output folder as they are.

### Command line

```
python -m sade_pak_updater mod1.pak mod2.pak -o "…\Gameface\Content\Paks\~mods"
python -m sade_pak_updater mods_folder -o out --dry-run --lang en
```

`--dry-run` only analyzes and reports what would change.

## Limitations

- Made for **vehicle** mods (SkeletalMesh). If a mesh uses something the tool doesn't recognize (cloth physics, skin weight profiles, streamed LODs…), nothing is written for that pak and the reason is shown.
- If a mod asks for a material that exists neither in the game nor in the mod itself, and there is no known equivalent, the tool warns about it; that part will show a checkerboard. This check only runs when the output folder is inside the game.
- Some mods bundle data files (`handling.cfg`, `carcols.dat`, `vehicles.ide`…) from an older version. They replace the whole game file and may undo changes from the patch. The tool warns but does not touch them.
- The converted mesh is stored uncompressed, so the `.pak` may be slightly larger than the original.
- Unencrypted version-3 paks only (the format used by every Definitive Edition mod).

## Requirements

- The `.exe` needs nothing else.
- To run from source: Python 3.8 or newer. Double-click `SADE-Pak-Updater.pyw`. Drag & drop works best with `pip install tkinterdnd2` (the `.exe` already includes it); without it, a built-in Windows fallback is used.
- If the app ever closes unexpectedly, the reason is written to `.sade_pak_updater_crash.log` in your user folder.

### Building the `.exe`

On Windows, with Python installed, run `build_exe.bat`. The executable ends up in `dist\SADE-Pak-Updater.exe`.

Releases are built automatically: pushing a tag like `v1.1.1` makes GitHub Actions build the `.exe` on Windows and attach the zip to the release.

## About converted mods

This tool does not include any file from the game or from any mod. Converted mods still belong to their authors: use them yourself, and **ask the original author before re-uploading them**.

## License

MIT. See [LICENSE](LICENSE).
