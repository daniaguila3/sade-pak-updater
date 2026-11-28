# Changelog

## 1.1.1
- Fixed: the app closed when dropping files onto the window.
- Drag & drop now uses `tkinterdnd2` (bundled in the `.exe`), with a built-in Windows fallback.
- If the app closes unexpectedly, the reason is written to `.sade_pak_updater_crash.log` in the user folder.

## 1.1.0
- Drag one or more `.pak` files onto the window or onto the `.exe` icon to convert them right away.
- Only the output folder is needed (the game's `~mods` is recommended and detected automatically).
- Interface and messages in English and Spanish, switchable from the window.
- Warns when two mods replace the same vehicle.
- Converting a pak already in the output folder saves the original to `SADE-Pak-Updater backup`.
- Paks that need no changes are copied to the output folder as they are.
- Textures and other files keep their original compression.

## 1.0.0
- First version: removes the old adjacency buffer from vehicle meshes and redirects the glass and common materials renamed in patch 1.112.
