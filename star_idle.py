#!/usr/bin/env python3
"""STAR Language IDLE - A simple GUI for writing and running STAR programs.

A tkinter-based IDE for the STAR Language interpreter. Features:

* File operations: New, Open, Save, Save As
* Run STAR programs (.st files) and view output in console
* Syntax-aware editor with line numbers
* STAR logo as window icon

Usage:
    python star_idle.py
    python star_idle.py examples/hello_world.st
"""

import ctypes
import io
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

# Add the project directory to the path so we can import star_language
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pathlib import Path
from star_language.interpreter import Interpreter
from star_language.parser import parse
from star_language.errors import StarError

# Enable DPI awareness on Windows so the UI isn't blurry on high-resolution displays
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # Windows 8.1+
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()  # Windows Vista/7
        except Exception:
            pass


class StarIdle:
    def __init__(self, root, initial_file=None):
        self.root = root
        self.root.title("STAR Language IDLE")
        self.root.geometry("900x700")
        self.root.tk.call("tk", "scaling", 1.0)  # Reset scaling to avoid double-scaling

        self.current_file = initial_file
        self.is_modified = False

        self._setup_icon()
        self._setup_ui()
        self._setup_bindings()

        if initial_file:
            self.open_file(initial_file)

    def _setup_icon(self):
        """Set the STAR logo as the window icon."""
        icon_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "star_language", "icon.ico"
        )
        if os.path.exists(icon_path):
            try:
                self.root.iconbitmap(icon_path)
            except Exception:
                pass  # Icon may not be supported on all platforms

    def _setup_ui(self):
        """Build the user interface."""
        # Menu bar
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New", command=self.new_file, accelerator="Ctrl+N")
        file_menu.add_command(label="Open", command=self.open_file_dialog, accelerator="Ctrl+O")
        file_menu.add_command(label="Save", command=self.save_file, accelerator="Ctrl+S")
        file_menu.add_command(label="Save As", command=self.save_file_as, accelerator="Ctrl+Shift+S")
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        # Run menu
        run_menu = tk.Menu(menubar, tearoff=0)
        run_menu.add_command(label="Run", command=self.run_program, accelerator="F5")
        run_menu.add_command(label="Check Syntax", command=self.check_syntax, accelerator="F6")
        menubar.add_cascade(label="Run", menu=run_menu)

        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        # Editor frame with line numbers
        editor_frame = tk.Frame(self.root)
        editor_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Line numbers
        self.line_numbers = tk.Text(
            editor_frame, width=4, padx=3, takefocus=0,
            border=0, background="#f0f0f0", foreground="#666666",
            state=tk.DISABLED, wrap=tk.NONE
        )
        self.line_numbers.pack(side=tk.LEFT, fill=tk.Y)

        # Code editor
        self.editor = scrolledtext.ScrolledText(
            editor_frame, wrap=tk.NONE, undo=True,
            font=("Consolas", 11),
            background="#ffffff", foreground="#000000",
            insertbackground="#000000",
            selectbackground="#0078d7", selectforeground="#ffffff"
        )
        self.editor.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # Sync line numbers with editor
        self.editor.bind("<KeyRelease>", self._on_key_release)
        self.editor.bind("<ButtonRelease-1>", self._on_key_release)
        self.editor.bind("<MouseWheel>", self._on_key_release)
        self._update_line_numbers()

        # Output console
        console_frame = tk.Frame(self.root)
        console_frame.pack(fill=tk.X, padx=5, pady=(0, 5))

        tk.Label(console_frame, text="Output:", anchor=tk.W).pack(side=tk.TOP, fill=tk.X)
        self.console = scrolledtext.ScrolledText(
            console_frame, height=10, wrap=tk.WORD,
            font=("Consolas", 10),
            background="#1e1e1e", foreground="#d4d4d4",
            insertbackground="#d4d4d4"
        )
        self.console.pack(fill=tk.BOTH, expand=True)
        self.console.config(state=tk.DISABLED)

        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = tk.Label(
            self.root, textvariable=self.status_var,
            bd=1, relief=tk.SUNKEN, anchor=tk.W
        )
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def _setup_bindings(self):
        """Set up keyboard shortcuts."""
        self.root.bind("<Control-n>", lambda e: self.new_file())
        self.root.bind("<Control-o>", lambda e: self.open_file_dialog())
        self.root.bind("<Control-s>", lambda e: self.save_file())
        self.root.bind("<Control-Shift-S>", lambda e: self.save_file_as())
        self.root.bind("<F5>", lambda e: self.run_program())
        self.root.bind("<F6>", lambda e: self.check_syntax())

    def _on_key_release(self, event=None):
        """Handle editor changes."""
        self._update_line_numbers()
        self._mark_modified()

    def _update_line_numbers(self):
        """Update the line numbers display."""
        lines = self.editor.get("1.0", tk.END + "-1c").split("\n")
        line_numbers = "\n".join(str(i + 1) for i in range(len(lines)))
        self.line_numbers.config(state=tk.NORMAL)
        self.line_numbers.delete("1.0", tk.END)
        self.line_numbers.insert("1.0", line_numbers)
        self.line_numbers.config(state=tk.DISABLED)

    def _mark_modified(self):
        """Mark the document as modified."""
        if not self.is_modified:
            self.is_modified = True
            self.root.title(f"STAR Language IDLE - *{self.current_file or 'untitled'}")

    def _set_clean(self):
        """Mark the document as saved."""
        self.is_modified = False
        name = self.current_file or "untitled"
        self.root.title(f"STAR Language IDLE - {name}")

    def _log(self, message):
        """Write a message to the output console."""
        self.console.config(state=tk.NORMAL)
        self.console.insert(tk.END, message + "\n")
        self.console.see(tk.END)
        self.console.config(state=tk.DISABLED)

    def _clear_console(self):
        """Clear the output console."""
        self.console.config(state=tk.NORMAL)
        self.console.delete("1.0", tk.END)
        self.console.config(state=tk.DISABLED)

    def new_file(self):
        """Create a new empty file."""
        if self.is_modified:
            result = messagebox.askyesnocancel(
                "Unsaved Changes",
                "Save changes to the current file before creating a new one?"
            )
            if result is True:
                if not self.save_file():
                    return
            elif result is None:
                return
        self.editor.delete("1.0", tk.END)
        self.current_file = None
        self.is_modified = False
        self._set_clean()
        self._clear_console()
        self._update_line_numbers()

    def open_file_dialog(self):
        """Open a file selection dialog."""
        if self.is_modified:
            result = messagebox.askyesnocancel(
                "Unsaved Changes",
                "Save changes to the current file before opening another?"
            )
            if result is True:
                if not self.save_file():
                    return
            elif result is None:
                return
        path = filedialog.askopenfilename(
            defaultextension=".st",
            filetypes=[("STAR Language files", "*.st"), ("All files", "*.*")]
        )
        if path:
            self.open_file(path)

    def open_file(self, path=None):
        """Open and display a STAR source file."""
        if path is None:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            self.editor.delete("1.0", tk.END)
            self.editor.insert("1.0", content)
            self.current_file = path
            self.is_modified = False
            self._set_clean()
            self._clear_console()
            self._update_line_numbers()
            self.status_var.set(f"Opened: {path}")
        except Exception as exc:
            messagebox.showerror("Error Opening File", str(exc))

    def save_file(self):
        """Save the current file."""
        if self.current_file is None:
            return self.save_file_as()
        try:
            content = self.editor.get("1.0", tk.END + "-1c")
            with open(self.current_file, "w", encoding="utf-8") as f:
                f.write(content)
            self.is_modified = False
            self._set_clean()
            self.status_var.set(f"Saved: {self.current_file}")
            return True
        except Exception as exc:
            messagebox.showerror("Error Saving File", str(exc))
            return False

    def save_file_as(self):
        """Save the current file with a new name."""
        path = filedialog.asksaveasfilename(
            defaultextension=".st",
            filetypes=[("STAR Language files", "*.st"), ("All files", "*.*")]
        )
        if path:
            self.current_file = path
            return self.save_file()
        return False

    def run_program(self):
        """Run the current STAR program."""
        content = self.editor.get("1.0", tk.END + "-1c")
        if not content.strip():
            self._log("No program to run.")
            return

        # Save first if there's a file
        if self.current_file and self.is_modified:
            self.save_file()

        self._clear_console()
        self.status_var.set("Running...")
        self.root.update()

        try:
            # Write to a temp file if no current file, so the interpreter
            # can resolve relative imports correctly
            import tempfile
            from pathlib import Path
            if self.current_file:
                source_path = Path(self.current_file)
                project_root = source_path.parent.resolve()
            else:
                fd, source_path_str = tempfile.mkstemp(suffix=".st")
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    f.write(content)
                source_path = Path(source_path_str)
                project_root = source_path.parent.resolve()

            # Capture output through both the interpreter callback and stdout
            output_lines = []

            def output(value):
                output_lines.append(str(value))

            interpreter = Interpreter(
                output=output,
                project_root=project_root,
                current_file=source_path.resolve(),
            )
            program = parse(content)

            # Also capture anything printed to stdout during execution
            old_stdout = sys.stdout
            sys.stdout = io.StringIO()
            try:
                interpreter.execute(program)
                stdout_text = sys.stdout.getvalue()
            finally:
                sys.stdout = old_stdout

            # Log all captured output
            for line in output_lines:
                self._log(line)
            if stdout_text:
                for line in stdout_text.splitlines():
                    if line.strip():
                        self._log(line)

            if not output_lines and not stdout_text.strip():
                self._log("(no output)")

            self.status_var.set("Finished successfully")
        except StarError as exc:
            self._log(f"star: {exc}")
            if hasattr(exc, 'frames') and exc.frames:
                for name, line_num, col in reversed(exc.frames):
                    self._log(f"  in {name} (called at line {line_num}, column {col})")
            self.status_var.set("Runtime error")
        except Exception as exc:
            self._log(f"Error: {exc}")
            self.status_var.set("Error")

        # Clean up temp file
        if self.current_file is None and 'source_path' in locals():
            try:
                os.unlink(source_path)
            except Exception:
                pass

    def check_syntax(self):
        """Check the syntax of the current program."""
        content = self.editor.get("1.0", tk.END + "-1c")
        if not content.strip():
            self._log("No program to check.")
            return

        self._clear_console()
        self.status_var.set("Checking syntax...")
        self.root.update()

        try:
            program = parse(content)
            from star_language.diagnostics import analyze
            diagnostics = analyze(program)
            errors = [d for d in diagnostics if d.severity == "error"]
            warnings = [d for d in diagnostics if d.severity == "warning"]

            if errors:
                for d in errors:
                    self._log(f"{self.current_file or 'program'}:{d.line}:{d.column}: {d.severity} [{d.code}]: {d.message}")
                self.status_var.set(f"{len(errors)} syntax error(s)")
            else:
                self._log("Syntax OK")
                if warnings:
                    for d in warnings:
                        self._log(f"warning [{d.code}]: {d.message}")
                    self.status_var.set(f"Syntax OK ({len(warnings)} warning(s))")
                else:
                    self.status_var.set("Syntax OK")
        except StarError as exc:
            self._log(f"star: {exc}")
            self.status_var.set("Syntax error")

    def show_about(self):
        """Show the about dialog."""
        messagebox.showinfo(
            "About STAR Language IDLE",
            "STAR Language IDLE\n"
            "A simple GUI for the STAR Language interpreter.\n\n"
            "STAR is a beginner-friendly, English-like programming language.\n"
            "Version 1.0"
        )


def main():
    root = tk.Tk()
    initial_file = sys.argv[1] if len(sys.argv) > 1 else None
    app = StarIdle(root, initial_file=initial_file)
    root.mainloop()


if __name__ == "__main__":
    main()
