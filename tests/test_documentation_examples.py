import unittest
from pathlib import Path

from star_language.parser import parse
from star_language.interpreter import Interpreter


class DocumentationExampleTests(unittest.TestCase):
    def test_language_documentation_examples_parse(self):
        examples = (
            'remember score as 0\nremember name as "Alex"\nremember alive as true\n',
            'remember total as 10 + 20\nremember result as 100 / 5\n',
            'if 10 is greater than 5\nshow "Passed"\notherwise\nshow "Failed"\nend\n',
            'repeat (3) times\nshow "Again"\nend\n',
            'create action square(value)\nreturn value * value\nend\nremember answer as square(12)\n',
            'remember inventory as ["sword", "shield"]\nremember player as {name: "Alex", health: 100}\n',
        )
        for source in examples:
            with self.subTest(source=source):
                parse(source)

    def test_readme_first_example_executes(self):
        interpreter = Interpreter(output=lambda value: None)
        interpreter.execute(parse('remember name as "STAR"\nshow "Hello, " + name\n'))


if __name__ == "__main__":
    unittest.main()
