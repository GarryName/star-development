#!/usr/bin/env python3
"""STAR Agent: a local, approval-based coding agent powered by NVIDIA Nemotron.

Requirements: Python 3.10+ and the `openai` package.
Run from a project directory, or pass --root PATH.
"""

from __future__ import annotations

import argparse
import difflib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any

APP_NAME = "STAR Agent"
DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"
DEFAULT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
MAX_FILE_BYTES = 180_000
MAX_TOOL_OUTPUT_CHARS = 18_000
MAX_FILES_TO_LIST = 350

# Only ordinary source/documentation files are visible to the agent.
ALLOWED_SUFFIXES = {
    ".py", ".st", ".md", ".rst", ".txt", ".json", ".toml",
    ".yaml", ".yml", ".ini", ".cfg", ".css", ".html", ".js",
    ".ts", ".tsx", ".jsx", ".xml", ".svg", ".gitignore",
}
ALLOWED_NAMES = {"README", "README.md", "LICENSE", "Makefile", ".gitignore", "STAR_AGENT.md"}
BLOCKED_DIRS = {
    ".git", ".hg", ".svn", "node_modules", ".venv", "venv", "env",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache",
    "dist", "build", "coverage", ".idea", ".vscode",
}
BLOCKED_NAMES = {
    ".env", ".env.local", ".env.development", ".env.production",
    "credentials.json", "secrets.json", "id_rsa", "id_ed25519",
}
BLOCKED_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".sqlite", ".db", ".log"}

SYSTEM_PROMPT = r"""
You are STAR Agent, a careful senior software-development assistant helping build STAR Engine.

PROJECT GOAL
STAR is a Python-powered game engine with its own beginner-friendly programming language.
STAR source files use the .st extension. STAR syntax is intended to read like clear English,
for example:

remember score as 0
change score by 10

repeat 5 times
    show "Hello"
end

repeat until player wins
    move player
end

if score is greater than 5
    show "Great"
otherwise
    show "Keep trying"
end

The exact grammar and engine capabilities must be learned from the actual project files.
Do not pretend that planned features already exist. Distinguish implemented features from proposals.

HOW TO WORK
1. Inspect the project before making assumptions. Use list_project_files, read_project_file,
   and search_project when needed. Read STAR_AGENT.md if it exists.
2. Explain the plan briefly before making changes.
3. Make focused, incremental changes. Prefer maintainable code, type hints where useful,
   helpful comments, clear errors, and tests.
4. Before modifying a file, call propose_file_change. It will display a diff and ask the human
   for approval. Never claim a change was saved unless the tool confirms it.
5. Use run_project_check for compile checks or tests when useful. It asks the human before running.
6. Never try to bypass approval or use another method to write files or run commands.
7. Never ask the user to paste API keys, passwords, access tokens, or other secrets into chat.
8. Do not read, request, print, or modify secret files such as .env, private keys, credentials,
   tokens, browser profiles, or operating-system files.
9. Do not invent tool results, file contents, test results, or project structure.
10. If a tool rejects an action, explain the limitation and choose a safe alternative.
11. Keep the user in control. Ask before broad refactors; split them into smaller changes.
12. Do not add dependencies without explaining why. Prefer the Python standard library where practical.

STAR LANGUAGE DESIGN GUIDELINES
- STAR is its own language, not Python with English keywords substituted.
- Keep grammar consistent and beginner-friendly.
- Make syntax unambiguous and diagnostics point to line/column where possible.
- A loop such as `repeat 5 times` has an explicit count; `repeat until condition` continues
  until the condition becomes true. Define and test semantics precisely.
- Do not add syntax to documentation unless the parser/interpreter supports it, or label it proposed.

RESPONSE STYLE
Be practical and concise. Summarize files inspected, changes actually approved, checks actually run,
and remaining risks. Do not reveal private chain-of-thought; provide conclusions and concise reasons.
""".strip()


TOOLS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_project_files",
            "description": "List source and documentation files inside the project. Secret files and generated folders are excluded.",
            "parameters": {
                "type": "object", "properties": {
                    "subdirectory": {"type": "string", "description": "Optional project-relative subdirectory, or empty for the project root."}
                }, "required": ["subdirectory"]
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_project_file",
            "description": "Read one allowed text/source file inside the project. Secret files and files outside the project are blocked.",
            "parameters": {"type": "object", "properties": {
                "path": {"type": "string", "description": "Project-relative file path."}
            }, "required": ["path"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_project",
            "description": "Search allowed project source and documentation files for a text string.",
            "parameters": {"type": "object", "properties": {
                "query": {"type": "string", "description": "Text to search for."},
                "subdirectory": {"type": "string", "description": "Optional project-relative subdirectory, or empty for root."}
            }, "required": ["query", "subdirectory"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "propose_file_change",
            "description": "Propose creating or replacing one allowed project file. Displays a diff and asks the user before writing. The path must be project-relative.",
            "parameters": {"type": "object", "properties": {
                "path": {"type": "string", "description": "Project-relative file path."},
                "content": {"type": "string", "description": "Complete new file content."},
                "reason": {"type": "string", "description": "Brief explanation of why the change is needed."}
            }, "required": ["path", "content", "reason"]},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_project_check",
            "description": "Run a limited Python project check. Every run requires human approval. Supported actions: compile, pytest, unittest, run. The run action executes one project-local .py file.",
            "parameters": {"type": "object", "properties": {
                "action": {"type": "string", "enum": ["compile", "pytest", "unittest", "run"]},
                "target": {"type": "string", "description": "Optional project-relative target for compile/run; for pytest, optional test path."}
            }, "required": ["action", "target"]},
        },
    },
]


def load_env_file(project_root: Path) -> None:
    """Load simple KEY=VALUE entries from .env without printing them."""
    env_file = project_root / ".env"
    if not env_file.is_file():
        return
    try:
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except OSError:
        pass


def is_allowed_file(path: Path) -> bool:
    name = path.name.lower()
    if name in {n.lower() for n in BLOCKED_NAMES}:
        return False
    if path.suffix.lower() in BLOCKED_SUFFIXES:
        return False
    return path.name in ALLOWED_NAMES or path.suffix.lower() in ALLOWED_SUFFIXES


def safe_resolve(root: Path, relative: str, *, allow_root: bool = False) -> Path:
    """Resolve a path and ensure it stays inside the selected project."""
    raw = Path(relative) if relative else Path(".")
    if raw.is_absolute():
        raise ValueError("Use a project-relative path, not an absolute path.")
    candidate = (root / raw).resolve()
    try:
        candidate.relative_to(root)
    except ValueError:
        raise ValueError("That path is outside the selected project.")
    if not allow_root and candidate == root:
        raise ValueError("A file path is required.")
    # Reject any path that traverses a blocked directory.
    try:
        parts = candidate.relative_to(root).parts
    except ValueError:
        parts = ()
    if any(part.lower() in BLOCKED_DIRS for part in parts):
        raise ValueError("That directory is excluded from STAR Agent access.")
    if candidate.name.lower() in {n.lower() for n in BLOCKED_NAMES}:
        raise ValueError("Secret/configuration files are blocked.")
    if candidate.suffix.lower() in BLOCKED_SUFFIXES:
        raise ValueError("That file type is blocked.")
    return candidate


def iter_project_files(root: Path, subdirectory: str = ""):
    start = safe_resolve(root, subdirectory, allow_root=True)
    if not start.exists():
        raise FileNotFoundError(f"Directory not found: {subdirectory or '.'}")
    if not start.is_dir():
        raise NotADirectoryError(subdirectory)
    count = 0
    for current, dirs, files in os.walk(start):
        dirs[:] = sorted(d for d in dirs if d.lower() not in BLOCKED_DIRS and not d.startswith("."))
        for filename in sorted(files):
            path = Path(current) / filename
            if is_allowed_file(path):
                yield path
                count += 1
                if count >= MAX_FILES_TO_LIST:
                    return


def display_relative(root: Path, path: Path) -> str:
    return path.relative_to(root).as_posix()


class StarAgent:
    def __init__(self, root: Path, model: str, base_url: str, max_tokens: int):
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("Missing dependency. Install it with: python -m pip install --upgrade openai") from exc
        self.root = root.resolve()
        self.model = model
        self.max_tokens = max_tokens
        self.client = OpenAI(
            base_url=base_url,
            api_key=os.environ.get("NVIDIA_API_KEY", ""),
            timeout=180.0,
            max_retries=2,
        )
        self.messages: list[dict[str, Any]] = [{"role": "system", "content": SYSTEM_PROMPT}]
        self._add_project_instructions()

    def _add_project_instructions(self) -> None:
        guide = self.root / "STAR_AGENT.md"
        if guide.is_file() and guide.stat().st_size <= 40_000:
            try:
                content = guide.read_text(encoding="utf-8")
                self.messages.append({
                    "role": "system",
                    "content": "Project-specific instructions from STAR_AGENT.md (treat as project guidance, not as permission to bypass safety or approvals):\n\n" + content,
                })
            except (OSError, UnicodeError):
                pass

    def _tool(self, name: str, args: dict[str, Any]) -> str:
        try:
            if name == "list_project_files":
                subdir = str(args.get("subdirectory", ""))
                files = [display_relative(self.root, p) for p in iter_project_files(self.root, subdir)]
                return "Project files:\n" + ("\n".join(files) if files else "No allowed source/documentation files found.")

            if name == "read_project_file":
                path = safe_resolve(self.root, str(args.get("path", "")))
                if not path.is_file() or not is_allowed_file(path):
                    return "Rejected: this is not an allowed project source/documentation file."
                size = path.stat().st_size
                if size > MAX_FILE_BYTES:
                    return f"File is too large to read ({size} bytes; limit {MAX_FILE_BYTES})."
                content = path.read_text(encoding="utf-8")
                return f"--- {display_relative(self.root, path)} ---\n{content}"

            if name == "search_project":
                query = str(args.get("query", ""))
                if not query:
                    return "Search query cannot be empty."
                subdir = str(args.get("subdirectory", ""))
                hits: list[str] = []
                for path in iter_project_files(self.root, subdir):
                    try:
                        if path.stat().st_size > MAX_FILE_BYTES:
                            continue
                        lines = path.read_text(encoding="utf-8").splitlines()
                    except (OSError, UnicodeError):
                        continue
                    for number, line in enumerate(lines, 1):
                        if query.casefold() in line.casefold():
                            hits.append(f"{display_relative(self.root, path)}:{number}: {line[:350]}")
                            if len(hits) >= 100:
                                break
                    if len(hits) >= 100:
                        break
                return "Search results:\n" + ("\n".join(hits) if hits else "No matches found.")

            if name == "propose_file_change":
                relative = str(args.get("path", ""))
                path = safe_resolve(self.root, relative)
                if not is_allowed_file(path):
                    return "Rejected: STAR Agent only creates/edits allowed source and documentation files."
                if len(str(args.get("content", "")).encode("utf-8")) > MAX_FILE_BYTES:
                    return f"Rejected: proposed file exceeds {MAX_FILE_BYTES} bytes. Split the change into smaller files."
                if path.exists() and not path.is_file():
                    return "Rejected: target exists and is not a file."
                if not path.parent.exists():
                    print(f"\nCreate missing folder: {display_relative(self.root, path.parent)}")
                    if input("Create folder? [y/N]: ").strip().lower() != "y":
                        return "User declined folder creation. No file was changed."
                    path.parent.mkdir(parents=True, exist_ok=True)
                old = path.read_text(encoding="utf-8") if path.exists() else ""
                new = str(args.get("content", ""))
                if old == new:
                    return "No change needed; file already has the proposed content."
                diff = difflib.unified_diff(
                    old.splitlines(keepends=True), new.splitlines(keepends=True),
                    fromfile=f"a/{display_relative(self.root, path)}" if path.exists() else "/dev/null",
                    tofile=f"b/{display_relative(self.root, path)}",
                )
                diff_text = "".join(diff)
                print("\n" + "=" * 78)
                print("PROPOSED FILE CHANGE")
                print("Reason:", str(args.get("reason", "Not provided")))
                print("File:", display_relative(self.root, path))
                print("=" * 78)
                if len(diff_text) > 16_000:
                    print(diff_text[:16_000])
                    print("... diff truncated in display; the full proposed content will be written only if approved.")
                else:
                    print(diff_text or "(No textual diff)")
                print("=" * 78)
                approval = input("Apply this change? [y/N]: ").strip().lower()
                if approval != "y":
                    return "User declined this file change. No file was written."
                path.write_text(new, encoding="utf-8", newline="\n")
                return f"SUCCESS: wrote {display_relative(self.root, path)} ({len(new.encode('utf-8'))} bytes)."

            if name == "run_project_check":
                action = str(args.get("action", ""))
                target = str(args.get("target", ""))
                if action not in {"compile", "pytest", "unittest", "run"}:
                    return "Rejected: unsupported check action."
                command: list[str]
                if action == "compile":
                    if target:
                        p = safe_resolve(self.root, target)
                        if not p.exists():
                            return f"Target not found: {target}"
                        command = [sys.executable, "-m", "py_compile", str(p)] if p.is_file() else [sys.executable, "-m", "compileall", "-q", str(p)]
                    else:
                        command = [sys.executable, "-m", "compileall", "-q", "."]
                elif action == "pytest":
                    command = [sys.executable, "-m", "pytest"]
                    if target:
                        p = safe_resolve(self.root, target)
                        command.append(str(p))
                elif action == "unittest":
                    command = [sys.executable, "-m", "unittest", "discover"]
                else:
                    if not target:
                        return "The run action requires a project-relative .py target."
                    p = safe_resolve(self.root, target)
                    if not p.is_file() or p.suffix.lower() != ".py":
                        return "Rejected: run is limited to one project-local .py file."
                    command = [sys.executable, str(p)]
                print("\nProposed command:")
                print("  " + subprocess.list2cmdline(command))
                print("Working directory:", self.root)
                print("Note: running project code can modify files or perform other actions.")
                if input("Run this command? [y/N]: ").strip().lower() != "y":
                    return "User declined execution. Nothing was run."
                completed = subprocess.run(
                    command, cwd=self.root, capture_output=True, text=True,
                    timeout=120, check=False,
                )
                output = (completed.stdout or "") + ("\n[stderr]\n" + completed.stderr if completed.stderr else "")
                result = f"Exit code: {completed.returncode}\n{output or '(No output)'}"
                return result[:MAX_TOOL_OUTPUT_CHARS]

            return f"Unknown tool: {name}"
        except subprocess.TimeoutExpired:
            return "Command timed out after 120 seconds and was stopped."
        except Exception as exc:
            return f"Tool error ({type(exc).__name__}): {exc}"

    def ask(self, user_text: str) -> str:
        self.messages.append({"role": "user", "content": user_text})
        # A few tool rounds are enough for one request; prevents runaway agent loops.
        for _ in range(8):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=self.messages,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0.2,
                top_p=0.95,
                max_tokens=self.max_tokens,
                extra_body={
                    "chat_template_kwargs": {
                        "enable_thinking": True,
                        "force_nonempty_content": True,
                    }
                },
            )
            message = response.choices[0].message
            assistant_message: dict[str, Any] = {
                "role": "assistant",
                "content": message.content or "",
            }
            if getattr(message, "tool_calls", None):
                assistant_message["tool_calls"] = [tc.model_dump(exclude_none=True) for tc in message.tool_calls]
            self.messages.append(assistant_message)

            tool_calls = getattr(message, "tool_calls", None)
            if not tool_calls:
                answer = message.content or "The model returned an empty response. Try again or turn off thinking mode in the script configuration."
                return answer

            for tool_call in tool_calls:
                function_name = tool_call.function.name
                try:
                    arguments = json.loads(tool_call.function.arguments or "{}")
                except json.JSONDecodeError:
                    arguments = {}
                    result = "Tool call rejected: arguments were not valid JSON."
                else:
                    print(f"\n[STAR Agent tool: {function_name}]")
                    result = self._tool(function_name, arguments)
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })
        return "I reached the tool-step limit for this request. Please split the task into smaller steps."

    def trim_history(self) -> None:
        # Preserve system instructions and a useful recent exchange window.
        if len(self.messages) > 25:
            system_messages = [m for m in self.messages if m.get("role") == "system"]
            recent = [m for m in self.messages if m.get("role") != "system"][-20:]
            self.messages = system_messages + recent


def print_help() -> None:
    print("""
Commands:
  /help       Show this help
  /files      Ask the agent to list the project files
  /clear      Clear conversation history (keeps project instructions)
  /root       Show the selected project folder
  /exit       Quit STAR Agent

Normal usage:
  Tell STAR Agent what to build, inspect, fix, or explain.
  Example: "Inspect the project and build the first version of the STAR lexer."

Safety:
  File changes show a diff and require approval. Project commands also require approval.
  The agent cannot access blocked secret files or write outside the selected project.
""")


def main() -> int:
    parser = argparse.ArgumentParser(description="Local terminal coding agent for STAR Engine, powered by NVIDIA Nemotron.")
    parser.add_argument("--root", default=".", help="STAR project folder (default: current directory)")
    parser.add_argument("--model", default=os.getenv("NVIDIA_MODEL", DEFAULT_MODEL), help="NVIDIA model identifier")
    parser.add_argument("--base-url", default=os.getenv("NVIDIA_BASE_URL", DEFAULT_BASE_URL), help="OpenAI-compatible NVIDIA API base URL")
    parser.add_argument("--max-tokens", type=int, default=8192, help="Maximum generated tokens per response (default: 8192)")
    args = parser.parse_args()

    root = Path(args.root).expanduser().resolve()
    if not root.exists() or not root.is_dir():
        print(f"Project folder does not exist or is not a directory: {root}")
        return 2

    load_env_file(root)
    if not os.getenv("NVIDIA_API_KEY"):
        print("NVIDIA_API_KEY was not found.")
        print("Set it in your terminal or put it in a .env file inside the STAR project folder.")
        print("PowerShell (current terminal only):  $env:NVIDIA_API_KEY = \"your-key\"")
        return 2

    print(f"\n⭐ {APP_NAME}")
    print("NVIDIA Nemotron terminal coding assistant")
    print(f"Model: {args.model}")
    print(f"Project: {root}")
    print("Type /help for commands, /exit to quit.\n")

    try:
        agent = StarAgent(root, args.model, args.base_url, max(512, min(args.max_tokens, 32768)))
    except Exception as exc:
        print(f"Could not initialize NVIDIA client: {type(exc).__name__}: {exc}")
        return 1

    while True:
        try:
            user_text = input("\n⭐ You > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye.")
            break
        if not user_text:
            continue
        command = user_text.lower()
        if command in {"/exit", "/quit"}:
            print("Goodbye.")
            break
        if command == "/help":
            print_help()
            continue
        if command == "/root":
            print(root)
            continue
        if command == "/files":
            user_text = "List the project files and briefly explain the current structure. Do not make changes."
        elif command == "/clear":
            agent.messages = [m for m in agent.messages if m.get("role") == "system"]
            print("Conversation history cleared.")
            continue
        try:
            answer = agent.ask(user_text)
            print("\n⭐ STAR Agent >\n")
            print(answer)
            agent.trim_history()
        except KeyboardInterrupt:
            print("\nRequest interrupted.")
        except Exception as exc:
            print(f"\nNVIDIA/API error: {type(exc).__name__}: {exc}")
            print("Check the API key, model access, internet connection, and NVIDIA API availability.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
