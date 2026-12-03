# Building and exporting

## Engine executable

```powershell
python -m pip install -e ".[engine-build]"
python -m PyInstaller --noconfirm --clean star-engine.spec
```

## Project export

```powershell
star-engine build MyGame --output dist
```

The export command validates the project, generates a scoped launcher/spec and
runs PyInstaller.

## Export collection rules

The current `ProjectService.build` recursively collects every regular file
inside the project except:

- `.git`, `.hg`, `.svn`, `.venv`, `venv`, `__pycache__`, `build`, `dist`,
  `tests` and `test` directories.
- `.env`, `.env.local`, `.env.development`, `.env.production`,
  `credentials.json`, `secrets.json`, `id_rsa`, `id_ed25519`.
- `.pem`, `.key`, `.p12`, `.pfx` private-key suffixes.
- Symlinks.
- Generated `_star_export_launcher.py` and `_star_export.spec`.

Imported STAR modules and project assets are included only if they are regular
files below the project root. Files outside the project root and symlinks are
excluded. The generated launcher uses the PyInstaller extraction directory as
the runtime project root, preserving project-relative paths.

## Clean

```powershell
star-engine clean MyGame
```

`clean` removes `build`, `dist`, `_star_export_launcher.py` and
`_star_export.spec`. It does not remove saved-game data or source project files.

## Verification

```powershell
star-engine check MyGame
star-engine build MyGame --output dist
.\dist\MyGame.exe
```

Verify on Windows with the SDL dummy driver for automated smoke:

```powershell
$env:SDL_VIDEODRIVER="dummy"
$env:SDL_AUDIODRIVER="dummy"
.\dist\MyGame.exe
```

The project executable is not considered release-verifiable on a clean Windows
machine until it is tested there with real Pygame audio/video, asset loading,
save files and STAR/Python entry scripts.
