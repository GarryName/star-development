import re
import unittest
from pathlib import Path

from star_language.parser import parse


ROOT = Path(__file__).resolve().parents[1]


class DocumentationTests(unittest.TestCase):
    def test_all_star_fenced_examples_parse(self):
        parsed = 0
        for path in (ROOT / "docs").rglob("*.md"):
            source = path.read_text(encoding="utf-8")
            for match in re.finditer(r"```star\s*\n(.*?)```", source, re.DOTALL):
                with self.subTest(file=path.name, example=match.group(1)[:40]):
                    parse(match.group(1))
                parsed += 1
        self.assertGreater(parsed, 10)

    def test_documentation_internal_markdown_links_resolve(self):
        broken = []
        for path in ROOT.rglob("*.md"):
            if path.name == "MAIN.md":
                continue
            if "docs/site" in path.as_posix():
                continue
            source = path.read_text(encoding="utf-8")
            for target in re.findall(r"\[[^\]]*\]\(([^)]+\.md(?:#[^)]+)?|[^)#]+\.md)\)", source):
                if "://" in target:
                    continue
                target_path = target.split("#", 1)[0]
                resolved = (path.parent / target_path).resolve()
                if not resolved.is_file():
                    broken.append(f"{path.relative_to(ROOT)} -> {target}")
        self.assertEqual(broken, [], "\n".join(broken))


if __name__ == "__main__":
    unittest.main()
