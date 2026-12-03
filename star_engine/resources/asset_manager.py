from __future__ import annotations

from pathlib import Path

import pygame

from star_engine.errors import EngineError


class AssetError(EngineError):
    """Raised when a project asset cannot be safely resolved or loaded."""


class AssetManager:
    """Loads and caches images beneath a configured project asset directory."""

    def __init__(
        self,
        project_root: str | Path,
        *,
        asset_directory: str | Path = "assets",
    ) -> None:
        root = Path(project_root).expanduser().resolve()
        if not root.is_dir():
            raise AssetError(f"Project directory does not exist: {root}")
        directory = Path(asset_directory)
        if directory.is_absolute():
            candidate = directory.resolve()
        else:
            candidate = (root / directory).resolve()
        if not self._is_within(candidate, root):
            raise AssetError("Asset directory must be inside the project directory")
        self.project_root = root
        self.asset_root = candidate
        self._images: dict[Path, pygame.Surface] = {}

    @property
    def cached_image_count(self) -> int:
        return len(self._images)

    @property
    def cached_paths(self) -> tuple[Path, ...]:
        return tuple(self._images)

    def load_image(self, path: str | Path) -> pygame.Surface:
        resolved = self._resolve_asset(path)
        cached = self._images.get(resolved)
        if cached is not None:
            return cached
        try:
            image = pygame.image.load(str(resolved))
            if pygame.display.get_init() and pygame.display.get_surface() is not None:
                image = image.convert_alpha()
            else:
                image = image.copy()
        except (pygame.error, OSError, ValueError) as exc:
            raise AssetError(f"Could not load image asset {resolved}: {exc}") from exc
        self._images[resolved] = image
        return image

    def resolve_asset_path(self, path: str | Path, *, require_exists: bool = True) -> Path:
        """Resolve a project asset while enforcing the configured asset boundary."""
        if not isinstance(path, (str, Path)) or not str(path).strip():
            raise AssetError("Asset path must be a non-empty relative path")
        relative = Path(path)
        if relative.is_absolute():
            raise AssetError("Absolute asset paths are not permitted")
        resolved = (self.asset_root / relative).resolve()
        if not self._is_within(resolved, self.asset_root):
            raise AssetError("Asset path escapes the configured asset directory")
        if require_exists and not resolved.is_file():
            raise AssetError(f"Asset does not exist or is not a file: {resolved}")
        return resolved

    def unload(self, path: str | Path) -> bool:
        resolved = self._resolve_asset(path, require_exists=False)
        return self._images.pop(resolved, None) is not None

    def unload_all(self) -> None:
        self._images.clear()

    def _resolve_asset(self, path: str | Path, *, require_exists: bool = True) -> Path:
        resolved = self.resolve_asset_path(path, require_exists=require_exists)
        if require_exists and not resolved.is_file():
            raise AssetError(f"Image asset does not exist or is not a file: {resolved}")
        return resolved

    @staticmethod
    def _is_within(path: Path, parent: Path) -> bool:
        try:
            path.relative_to(parent)
        except ValueError:
            return False
        return True
