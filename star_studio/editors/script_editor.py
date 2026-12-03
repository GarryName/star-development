import re
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont, QTextCursor
from PySide6.QtWidgets import (
    QWidget,
    QTabWidget,
    QPlainTextEdit,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QFileDialog,
    QMessageBox,
    QCompleter,
    QDialog,
    QInputDialog,
    QListWidget,
)
from pathlib import Path

from star_studio.editors.syntax_highlighter import StarPythonSyntaxHighlighter


class StarCodeEditor(QPlainTextEdit):
    WORDS = (
        "remember", "set", "change", "show", "if", "otherwise", "end",
        "repeat", "times", "while", "until", "create", "action", "do",
        "return", "use", "as", "for", "each", "true", "false", "null",
        "and", "or", "not", "is", "greater", "less", "equal", "try",
        "handle", "error", "stop", "continue", "repeating",
    )

    def __init__(self) -> None:
        super().__init__()
        self._completer = QCompleter(self.WORDS, self)
        self._completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._completer.setWidget(self)
        self._completer.activated.connect(self._insert_completion)

    def keyPressEvent(self, event) -> None:
        popup = self._completer.popup()
        if popup.isVisible() and event.key() in (
            Qt.Key.Key_Enter, Qt.Key.Key_Return, Qt.Key.Key_Tab, Qt.Key.Key_Backtab
        ):
            event.accept()
            return
        if popup.isVisible() and event.key() == Qt.Key.Key_Escape:
            popup.hide()
            return
        request = (
            event.key() == Qt.Key.Key_Space
            and bool(event.modifiers() & Qt.KeyboardModifier.ControlModifier)
        )
        super().keyPressEvent(event)
        if request or (event.text() and (event.text().isalnum() or event.text() == "_")):
            cursor = self.textCursor()
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
            prefix = cursor.selectedText()
            if len(prefix) > 1:
                self._completer.setCompletionPrefix(prefix)
                self._completer.complete(self.cursorRect())
            else:
                popup.hide()
        elif popup.isVisible():
            popup.hide()

    def _insert_completion(self, text: str) -> None:
        cursor = self.textCursor()
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        cursor.insertText(text)
        self.setTextCursor(cursor)


class ScriptEditor(QWidget):
    def __init__(self, main_window) -> None:
        super().__init__(main_window)
        self.main_window = main_window
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(8, 6, 8, 6)
        self.layout.setSpacing(6)
        helper = QHBoxLayout()
        helper.addWidget(QLabel("Add STAR code"))
        for label, snippet in (
            ("Make a character", self._character_snippet()),
            ("Move with arrow keys", self._movement_snippet()),
            ("Collect a star", self._collection_snippet()),
            ("Say hello", 'show "Hello, player!"\n'),
        ):
            button = QPushButton(label)
            button.clicked.connect(lambda checked=False, text=snippet: self.insert_text(text))
            helper.addWidget(button)
        check = QPushButton("Check")
        check.clicked.connect(self.check_current)
        helper.addWidget(check)
        format_button = QPushButton("Format")
        format_button.clicked.connect(self.format_current)
        helper.addWidget(format_button)
        references = QPushButton("Find References")
        references.clicked.connect(self.find_references)
        helper.addWidget(references)
        rename = QPushButton("Rename Symbol")
        rename.clicked.connect(self.rename_symbol)
        helper.addWidget(rename)
        helper.addStretch()
        self.layout.addLayout(helper)
        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._update_tab_title)
        self.layout.addWidget(self.tabs)
        self.document_widget = None
        self.diagnostic_label = QLabel("STAR syntax checks run as you type.")
        self.diagnostic_label.setObjectName("ScriptDiagnostic")
        self.layout.addWidget(self.diagnostic_label)
        self._lint_timer = QTimer(self)
        self._lint_timer.setSingleShot(True)
        self._lint_timer.setInterval(500)
        self._lint_timer.timeout.connect(self._lint_current)
        self.tabs.currentChanged.connect(lambda _index: self._lint_timer.start())

    def insert_text(self, text: str) -> None:
        if self.tabs.count() == 0:
            self._create_editor("Untitled.st")
        editor = self.tabs.currentWidget()
        if isinstance(editor, QPlainTextEdit):
            editor.insertPlainText(("\n" if editor.toPlainText() and not editor.toPlainText().endswith("\n") else "") + text)
            editor.setFocus()

    def _create_editor(self, title: str, path: Path | None = None, text: str = "") -> QPlainTextEdit:
        editor = StarCodeEditor()
        editor.setFont(QFont("Consolas", 11))
        editor.setObjectName("ScriptTextEditor")
        editor.setPlainText(text)
        editor._star_highlighter = StarPythonSyntaxHighlighter(editor.document())
        index = self.tabs.addTab(editor, title)
        if path is not None:
            self.tabs.setTabToolTip(index, str(path.resolve()))
        editor.document().setModified(False)
        editor.document().modificationChanged.connect(
            lambda _modified, target=editor: self._update_editor_title(target)
        )
        editor.textChanged.connect(self._lint_timer.start)
        self.tabs.setCurrentIndex(index)
        return editor

    @staticmethod
    def _character_snippet() -> str:
        return (
            'use host game as game\n'
            'use host transform as transform\n'
            'use host graphics as graphics\n'
            'remember player as game.create_object("Player")\n'
            'do transform.set_position(player, 400, 300)\n'
            'do graphics.set_sprite(player, "player.png")\n'
        )

    @staticmethod
    def _movement_snippet() -> str:
        return (
            'use host game as game\n'
            'use host input as input\n'
            'use host transform as transform\n'
            'create action on_update(delta_time)\n'
            'if input.is_key_down("right")\n'
            'do transform.move(game.self(), 200 * delta_time, 0)\n'
            'end\n'
            'end\n'
        )

    @staticmethod
    def _collection_snippet() -> str:
        return (
            'remember stars as 0\n'
            'create action collect_star()\n'
            'change stars by 1\n'
            'show "You collected " + stars\n'
            'end\n'
        )

    def set_document_widget(self, widget) -> None:
        self.document_widget = widget

    def open_file(self, path: str | Path) -> None:
        path = Path(path)
        if not path.is_file():
            return
        for index in range(self.tabs.count()):
            if self.tabs.tabToolTip(index) == str(path):
                self.tabs.setCurrentIndex(index)
                return
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            QMessageBox.critical(self, "Could not open script", str(exc))
            return
        self._create_editor(path.name, path, text)

    def save_current(self) -> bool:
        editor = self.tabs.currentWidget()
        if not isinstance(editor, QPlainTextEdit):
            return True
        path_text = self.tabs.tabToolTip(self.tabs.currentIndex())
        path = Path(path_text) if path_text else None
        if path is None:
            filename, _ = QFileDialog.getSaveFileName(
                self, "Save Script", "", "STAR scripts (*.st);;Python scripts (*.py);;All files (*)"
            )
            if not filename:
                return False
            path = Path(filename)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(editor.toPlainText(), encoding="utf-8")
        except OSError as exc:
            QMessageBox.critical(self, "Could not save script", str(exc))
            return False
        self.tabs.setTabToolTip(self.tabs.currentIndex(), str(path.resolve()))
        editor.document().setModified(False)
        self._update_editor_title(editor)
        return True

    def save_all(self) -> bool:
        for index in range(self.tabs.count()):
            editor = self.tabs.widget(index)
            if not isinstance(editor, QPlainTextEdit) or not editor.document().isModified():
                continue
            self.tabs.setCurrentIndex(index)
            if not self.save_current():
                return False
        return True

    def has_unsaved_files(self) -> bool:
        return any(
            isinstance(self.tabs.widget(index), QPlainTextEdit)
            and self.tabs.widget(index).document().isModified()
            for index in range(self.tabs.count())
        )

    def open_dialog(self) -> None:
        filename, _ = QFileDialog.getOpenFileName(
            self, "Open Script", "", "STAR and Python scripts (*.st *.py);;All files (*)"
        )
        if filename:
            self.open_file(filename)

    def new_file(self) -> None:
        self._create_editor("Untitled.st")

    def close_tab(self, index: int) -> None:
        editor = self.tabs.widget(index)
        if isinstance(editor, QPlainTextEdit) and editor.document().isModified():
            answer = QMessageBox.question(
                self, "Unsaved Script", f"Save changes to {self.tabs.tabText(index).rstrip('*')}?",
                QMessageBox.StandardButton.Save
                | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                return
            if answer == QMessageBox.StandardButton.Save:
                self.tabs.setCurrentIndex(index)
                if not self.save_current():
                    return
        self.tabs.removeTab(index)
        if editor is not None:
            editor.deleteLater()

    def _update_editor_title(self, editor: QPlainTextEdit) -> None:
        index = self.tabs.indexOf(editor)
        if index < 0:
            return
        path = self.tabs.tabToolTip(index)
        title = Path(path).name if path else self.tabs.tabText(index).rstrip("*")
        if editor.document().isModified():
            title += "*"
        self.tabs.setTabText(index, title)

    def _update_tab_title(self, index: int) -> None:
        editor = self.tabs.widget(index)
        if isinstance(editor, QPlainTextEdit):
            self._update_editor_title(editor)

    def check_current(self) -> list[str]:
        editor = self.tabs.currentWidget()
        if not isinstance(editor, QPlainTextEdit):
            return []
        from star_language.parser import parse
        from star_language.errors import StarError

        try:
            parse(editor.toPlainText())
        except StarError as exc:
            editor._star_highlighter.set_error_line(exc.line)
            self.diagnostic_label.setText(
                f"Line {exc.line}, column {exc.column}: {exc.message}"
            )
            self.main_window.output.append_output(f"STAR syntax error: {exc}")
            self.main_window.statusBar().showMessage(str(exc), 6000)
            return [str(exc)]
        editor._star_highlighter.set_error_line(None)
        self.diagnostic_label.setText("STAR syntax is valid.")
        self.main_window.statusBar().showMessage("Script syntax is valid.", 3000)
        return []

    def _lint_current(self) -> None:
        editor = self.tabs.currentWidget()
        if not isinstance(editor, QPlainTextEdit):
            return
        from star_language.errors import StarError
        from star_language.parser import parse

        try:
            parse(editor.toPlainText())
        except StarError as exc:
            editor._star_highlighter.set_error_line(exc.line)
            self.diagnostic_label.setText(
                f"Line {exc.line}, column {exc.column}: {exc.message}"
            )
        else:
            editor._star_highlighter.set_error_line(None)
            self.diagnostic_label.setText("STAR syntax is valid.")

    @staticmethod
    def format_star_source(source: str) -> str:
        lines: list[str] = []
        indentation = 0
        starts = re.compile(r"^(?:if\b|repeat\b|try\b|create\s+action\b)")
        middle = re.compile(r"^(?:otherwise\b|handle\b)")
        for raw_line in source.splitlines():
            content = raw_line.strip()
            if not content:
                lines.append("")
                continue
            lowered = content.casefold()
            if lowered == "end" or middle.match(lowered):
                indentation = max(0, indentation - 1)
            lines.append("    " * indentation + content)
            if starts.match(lowered) or middle.match(lowered):
                indentation += 1
        return "\n".join(lines) + ("\n" if source.endswith("\n") else "")

    def format_current(self) -> None:
        editor = self.tabs.currentWidget()
        if not isinstance(editor, QPlainTextEdit):
            return
        cursor = editor.textCursor()
        cursor.beginEditBlock()
        cursor.select(QTextCursor.SelectionType.Document)
        cursor.insertText(self.format_star_source(editor.toPlainText()))
        cursor.endEditBlock()

    def find_references(self) -> list[tuple[Path, int, str]]:
        editor = self.tabs.currentWidget()
        if not isinstance(editor, QPlainTextEdit) or self.main_window.project is None:
            return []
        cursor = editor.textCursor()
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        symbol = cursor.selectedText()
        if not symbol:
            return []
        root = self.main_window.project.root
        references: list[tuple[Path, int, str]] = []
        for path in root.rglob("*"):
            if (
                not path.is_file()
                or path.suffix.casefold() not in {".st", ".py"}
                or any(
                    part.startswith(".") or part in {"__pycache__", "build", "dist"}
                    for part in path.relative_to(root).parts
                )
            ):
                continue
            try:
                for line_number, line in enumerate(
                    path.read_text(encoding="utf-8").splitlines(), 1
                ):
                    if re.search(rf"\b{re.escape(symbol)}\b", line):
                        references.append((path, line_number, line.strip()))
            except (OSError, UnicodeError):
                continue
        dialog = QDialog(self)
        dialog.setWindowTitle(f"References to {symbol}")
        layout = QVBoxLayout(dialog)
        result_list = QListWidget(dialog)
        for path, line_number, line in references:
            result_list.addItem(f"{path.relative_to(root)}:{line_number}: {line}")
        layout.addWidget(result_list)
        result_list.itemDoubleClicked.connect(
            lambda item: self._open_reference(root, item.text(), dialog)
        )
        dialog.resize(720, 420)
        dialog.exec()
        return references

    def _open_reference(self, root: Path, entry: str, dialog: QDialog) -> None:
        match = re.match(r"^(.*):(\d+): ", entry)
        if match is None:
            return
        self.open_file(root / match.group(1))
        editor = self.tabs.currentWidget()
        if isinstance(editor, QPlainTextEdit):
            block = editor.document().findBlockByNumber(int(match.group(2)) - 1)
            editor.setTextCursor(QTextCursor(block))
            editor.setFocus()
        dialog.accept()

    def rename_symbol(self) -> int:
        editor = self.tabs.currentWidget()
        if not isinstance(editor, QPlainTextEdit) or self.main_window.project is None:
            return 0
        cursor = editor.textCursor()
        cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        current = cursor.selectedText()
        if not current:
            return 0
        old, accepted = QInputDialog.getText(
            self, "Rename Symbol", "Symbol:", text=current
        )
        if not accepted or not old:
            return 0
        new, accepted = QInputDialog.getText(
            self, "Rename Symbol", "New name:", text=old
        )
        if not accepted or not re.fullmatch(r"[A-Za-z_]\w*", new):
            return 0
        if not self.save_all():
            return 0
        root = self.main_window.project.root
        pattern = re.compile(rf"\b{re.escape(old)}\b")
        changes: dict[Path, tuple[str, str]] = {}
        for path in root.rglob("*"):
            if (
                not path.is_file()
                or path.suffix.casefold() not in {".st", ".py"}
                or any(
                    part.startswith(".") or part in {"__pycache__", "build", "dist"}
                    for part in path.relative_to(root).parts
                )
            ):
                continue
            try:
                original = path.read_text(encoding="utf-8")
            except (OSError, UnicodeError):
                continue
            updated, count = pattern.subn(new, original)
            if count:
                changes[path] = (original, updated)
        if not changes:
            return 0
        answer = QMessageBox.question(
            self,
            "Rename Symbol",
            f"Replace {old!r} with {new!r} in {len(changes)} script file(s)?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return 0
        written: list[Path] = []
        try:
            for path, (_original, updated) in changes.items():
                path.write_text(updated, encoding="utf-8")
                written.append(path)
        except OSError as exc:
            for path in written:
                path.write_text(changes[path][0], encoding="utf-8")
            QMessageBox.critical(self, "Rename failed", str(exc))
            return 0
        self._reload_open_files(written)
        return sum(
            len(pattern.findall(original)) for original, _updated in changes.values()
        )

    def _reload_open_files(self, paths: list[Path]) -> None:
        changed = {path.resolve() for path in paths}
        for index in range(self.tabs.count()):
            path_text = self.tabs.tabToolTip(index)
            if not path_text or Path(path_text).resolve() not in changed:
                continue
            editor = self.tabs.widget(index)
            if isinstance(editor, QPlainTextEdit):
                editor.setPlainText(Path(path_text).read_text(encoding="utf-8"))
                editor.document().setModified(False)
