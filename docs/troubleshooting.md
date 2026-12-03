# Troubleshooting

## `star` or `star-engine` is not recognized

The console script may be in the active interpreter's `Scripts` directory.
Activate a virtual environment or add the Python user Scripts directory to
Windows `Path`.

## Pygame is missing

Install:

```powershell
python -m pip install -e ".[engine]"
```

## PySide6 is missing

Install:

```powershell
python -m pip install -e ".[studio]"
```

## Script path rejected

STAR scripts must use `.st`, be below the configured project root and use
relative paths. Absolute script paths and `../` traversal are rejected.

## Asset missing

Asset paths are relative to the configured asset directory, normally
`assets/`. Missing and outside-root assets raise `AssetError`.

## Export executable cannot find files

Run `star-engine check PROJECT`, build again, and verify the entry script,
assets, scripts and scenes are below the project root. Secret, test and
symlinked files are intentionally excluded.
