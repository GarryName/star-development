import tempfile
import unittest
from pathlib import Path

from star_language.errors import RuntimeStarError
from star_language.interpreter import Interpreter
from star_language.parser import parse


class ModuleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.entry = self.root / "main.st"

    def tearDown(self):
        self.temp.cleanup()

    def _execute(self, source: str):
        self.entry.write_text(source, encoding="utf-8")
        output = []
        interpreter = Interpreter(
            output.append,
            project_root=self.root,
            current_file=self.entry,
        )
        interpreter.execute(parse(source))
        return output, interpreter

    def test_import_namespace_functions_and_variables(self):
        (self.root / "math.st").write_text(
            "remember factor as 3\n"
            "create action square(value)\n"
            "return value * value\n"
            "end\n",
            encoding="utf-8",
        )
        output, _ = self._execute('use "math.st" as math\nshow math.factor\nshow math.square(5)\n')
        self.assertEqual(output, [3, 25])

    def test_relative_nested_import_and_module_scope(self):
        (self.root / "lib").mkdir()
        (self.root / "lib" / "values.st").write_text("remember answer as 42\n", encoding="utf-8")
        (self.root / "lib" / "api.st").write_text(
            'use "values.st" as values\n'
            "create action get_answer()\n"
            "return values.answer\n"
            "end\n",
            encoding="utf-8",
        )
        output, _ = self._execute('use "lib/api.st" as api\nshow api.get_answer()\n')
        self.assertEqual(output, [42])

    def test_import_cache_executes_module_once(self):
        module = self.root / "state.st"
        module.write_text("remember value as 10\n", encoding="utf-8")
        source = 'use "state.st" as first\nuse "state.st" as second\nshow first.value\nshow second.value\n'
        output, interpreter = self._execute(source)
        self.assertEqual(output, [10, 10])
        self.assertIs(interpreter.environment.values["first"], interpreter.environment.values["second"])
        self.assertEqual(len(interpreter._module_cache), 1)

    def test_module_cannot_escape_project_root(self):
        outside = self.root.parent / "outside.st"
        outside.write_text("show 1\n", encoding="utf-8")
        try:
            with self.assertRaisesRegex(RuntimeStarError, "escapes the project"):
                self._execute('use "../outside.st" as outside\n')
        finally:
            outside.unlink(missing_ok=True)

    def test_module_rejects_absolute_path_and_wrong_extension(self):
        with self.assertRaisesRegex(RuntimeStarError, "relative .st"):
            self._execute(f'use "{self.entry.as_posix()}" as absolute\n')
        with self.assertRaisesRegex(RuntimeStarError, "relative .st"):
            self._execute('use "module.py" as module\n')

    def test_missing_module_has_clear_error(self):
        with self.assertRaisesRegex(RuntimeStarError, "Module file not found"):
            self._execute('use "missing.st" as missing\n')

    def test_circular_import_is_detected(self):
        (self.root / "a.st").write_text('use "b.st" as b\n', encoding="utf-8")
        (self.root / "b.st").write_text('use "a.st" as a\n', encoding="utf-8")
        with self.assertRaisesRegex(RuntimeStarError, "Circular module import detected"):
            self._execute('use "a.st" as a\n')

    def test_module_syntax_error_has_import_context(self):
        (self.root / "broken.st").write_text("show )\n", encoding="utf-8")
        with self.assertRaisesRegex(RuntimeStarError, "Invalid module broken.st"):
            self._execute('use "broken.st" as broken\n')

    def test_imported_action_updates_its_module_scope_not_caller_scope(self):
        (self.root / "counter.st").write_text(
            "remember value as 1\n"
            "create action increment()\n"
            "change value by 1\n"
            "return value\n"
            "end\n",
            encoding="utf-8",
        )
        output, _ = self._execute(
            'remember value as 100\n'
            'use "counter.st" as counter\n'
            'show counter.increment()\n'
            'show counter.increment()\n'
            'show value\n'
        )
        self.assertEqual(output, [2, 3, 100])

    def test_import_requires_file_context_when_interpreter_used_directly(self):
        with self.assertRaisesRegex(RuntimeStarError, "require a source file path"):
            Interpreter(lambda _: None).execute(parse('use "module.st" as module\n'))
