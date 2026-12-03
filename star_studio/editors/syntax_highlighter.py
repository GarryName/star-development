from PySide6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor
from PySide6.QtCore import QRegularExpression


class StarPythonSyntaxHighlighter(QSyntaxHighlighter):
    def __init__(self, document) -> None:
        super().__init__(document)
        self.format = QTextCharFormat()
        self.keyword_format = QTextCharFormat()
        self.keyword_format.setForeground(QColor("#75baff"))
        self.string_format = QTextCharFormat()
        self.string_format.setForeground(QColor("#9ad49b"))
        self.number_format = QTextCharFormat()
        self.number_format.setForeground(QColor("#d5a5ff"))
        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor("#7d8996"))
        self.comment_format.setFontItalic(True)
        self.error_format = QTextCharFormat()
        self.error_format.setUnderlineColor(QColor("#ff5f63"))
        self.error_format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SpellCheckUnderline)
        self.error_line: int | None = None
        self.keywords = QRegularExpression(
            r"\b(remember|set|change|show|if|otherwise|end|repeat|times|while|until|create|action|do|return|use|as|for|each|true|false|null|and|or|not|is|greater|less|equal|try|handle|error|stop|continue|repeating|def|class|import|from|else)\b"
        )
        self.strings = QRegularExpression(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'')
        self.numbers = QRegularExpression(r"\b\d+(?:\.\d+)?\b")
        self.comments = QRegularExpression(r"#.*$")

    def highlightBlock(self, text: str) -> None:
        self._apply_pattern(text, self.keywords, self.keyword_format)
        self._apply_pattern(text, self.numbers, self.number_format)
        self._apply_pattern(text, self.strings, self.string_format)
        self._apply_pattern(text, self.comments, self.comment_format)
        if self.error_line == self.currentBlock().blockNumber() + 1:
            self.setFormat(0, max(1, len(text)), self.error_format)

    def set_error_line(self, line: int | None) -> None:
        if line == self.error_line:
            return
        previous = self.error_line
        self.error_line = line
        if previous is not None:
            block = self.document().findBlockByNumber(previous - 1)
            if block.isValid():
                self.rehighlightBlock(block)
        if line is not None:
            block = self.document().findBlockByNumber(line - 1)
            if block.isValid():
                self.rehighlightBlock(block)

    def _apply_pattern(self, text, pattern, text_format) -> None:
        iterator = pattern.globalMatch(text)
        while iterator.hasNext():
            match = iterator.next()
            self.setFormat(match.capturedStart(), match.capturedLength(), text_format)
