from __future__ import annotations

from pathlib import Path
import subprocess
import sys
from pathlib import Path

from star_engine.errors import EngineError
from .project import GameProject


class ProjectService:
    def create(self, root: str | Path, **kwargs) -> GameProject:
        return GameProject.create(root, **kwargs)

    def open(self, root: str | Path) -> GameProject:
        return GameProject.open(root)

    def check(self, root: str | Path) -> list[str]:
        project = GameProject.open(root)
        return project.check()

    def clean(self, root: str | Path) -> list[Path]:
        project = GameProject.open(root)
        removed: list[Path] = []
        targets = (
            project.root / "build",
            project.root / "dist",
            project.root / "_star_export_launcher.py",
            project.root / "_star_export.spec",
        )
        import shutil
        for target in targets:
            if target.is_dir():
                shutil.rmtree(target)
                removed.append(target)
            elif target.is_file():
                target.unlink()
                removed.append(target)
        return removed

    def build(self, root: str | Path, *, output: str | Path | None = None) -> Path:
        project = GameProject.open(root)
        errors = project.check()
        if errors:
            raise EngineError("Project check failed: " + "; ".join(errors))
        target = (
            Path(output).expanduser().resolve()
            if output is not None
            else project.root / "dist"
        )
        target.mkdir(parents=True, exist_ok=True)
        launcher = project.root / "_star_export_launcher.py"
        launcher.write_text(
            "from pathlib import Path\n"
            "from star_engine.cli import main\n"
            "import sys\n"
            "root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))\n"
            f"entry = root / r'{project.settings.entry_script}'\n"
            "sys.exit(main(['run', str(entry), '--project-root', str(root), '--max-frames', '999999999']))\n",
            encoding="utf-8",
        )
        spec = project.root / "_star_export.spec"
        package_parent = Path(__import__("star_engine").__file__).resolve().parent.parent
        excluded_dirs = {
            ".git", ".hg", ".svn", ".venv", "venv", "__pycache__",
            "build", "dist", "tests", "test",
        }
        blocked_names = {
            ".env", ".env.local", ".env.development", ".env.production",
            "credentials.json", "secrets.json", "id_rsa", "id_ed25519",
        }
        blocked_suffixes = {".pem", ".key", ".p12", ".pfx"}
        datas = []
        for file_path in sorted(project.root.rglob("*")):
            if not file_path.is_file():
                continue
            if file_path.is_symlink():
                continue
            try:
                relative = file_path.resolve().relative_to(project.root.resolve())
            except (OSError, ValueError):
                continue
            if any(part in excluded_dirs for part in relative.parts[:-1]):
                continue
            if relative.parts[-1] in blocked_names:
                continue
            if file_path.suffix.casefold() in blocked_suffixes:
                continue
            if relative.as_posix() in {
                "_star_export_launcher.py",
                "_star_export.spec",
            }:
                continue
            destination = relative.parent.as_posix()
            if destination == ".":
                destination = "."
            datas.append((file_path.as_posix(), destination))
        spec.write_text(
            "hiddenimports=['star_language','star_engine','star_engine.physics','star_engine.audio','star_engine.scripting','star_engine.project','pymunk']\n"
            "a=Analysis([r'%s'], pathex=[r'%s',r'%s'], hiddenimports=hiddenimports, datas=%r, noarchive=False)\n"
            "pyz=PYZ(a.pure)\n"
            "exe=EXE(pyz,a.scripts,a.binaries,a.datas,[],name=%r,console=True)\n"
            % (
                launcher.as_posix(),
                project.root.as_posix(),
                package_parent.as_posix(),
                datas,
                project.settings.name,
            ),
            encoding="utf-8",
        )
        command = [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--distpath",
            str(target),
            "--workpath",
            str(project.root / "build"),
            str(spec),
        ]
        completed = subprocess.run(command, cwd=project.root)
        if completed.returncode != 0:
            raise EngineError(f"Project export failed with exit code {completed.returncode}")
        executable = target / f"{project.settings.name}.exe"
        if not executable.is_file():
            raise EngineError("Project export did not produce the expected executable")
        return executable
