import subprocess
import sys
import os

STAR_EXE = [sys.executable, "-m", "star_language"]
BASE = "C:/Users/vahra/Downloads/Star Language"

def run_star(source):
    """Write source to a temp file and run it."""
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".st", delete=False, encoding="utf-8") as f:
        f.write(source)
        path = f.name
    try:
        result = subprocess.run(
            STAR_EXE + [path],
            cwd=BASE,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        return result.returncode, result.stdout + result.stderr
    finally:
        os.unlink(path)

tests = [
    ("scientific_notation", "show 1.5e10\n"),
    ("scope_leak_global", "remember x as 10\ncreate action outer()\n  set x to 99\n  show x\nend\ndo outer()\nshow x\n"),
    ("unicode_escape", "show \"hello\\u0041world\"\n"),
    ("string_concat_num", "show \"value: \" + 42\n"),
    ("try_catch_syntax", "try\n  show \"ok\"\ncatch e\n  show \"error\"\nend\n"),
    ("try_handle_error", "try\n  show \"ok\"\nhandle error as e\n  show \"error\"\nend\n"),
    ("import_without_alias", "use \"utils.st\"\n"),
    ("div_float", "show 7.5 div 2\n"),
    ("negative_index", "remember lst as [10, 20, 30]\nshow lst at -1\n"),
    ("dict_key_not_str", "remember d as {1: \"one\"}\n"),
    ("set_no_remember", "create action test()\n  set x to 99\n  show x\nend\ndo test()\n"),
    ("change_to_simple", "remember x as 10\nchange x to 99\nshow x\n"),
    ("bool_arithmetic", "show true + false\n"),
    ("compare_diff_types", "show 1 is equal to \"1\"\n"),
    ("template_no_interp", "show \"hello world\"\n"),
    ("empty_list", "remember lst as []\nshow lst\n"),
    ("empty_dict", "remember d as {}\nshow d\n"),
    ("nested_dict", "remember d as {\"a\": {\"b\": 1}}\nshow d.a.b\n"),
    ("function_no_return", "create action no_return()\n  show \"hi\"\nend\nshow no_return()\n"),
    ("null_value", "show null\n"),
    ("not_operator", "show not true\n"),
    ("and_operator", "show true and false\n"),
    ("or_operator", "show true or false\n"),
    ("repeat_until", "remember i as 0\nrepeat until i is equal to 3\n  show i\n  change i by 1\nend\n"),
    ("module_reimport", "use \"modules/utils.st\" as utils\nuse \"modules/utils.st\" as utils2\n"),
]

for name, source in tests:
    rc, out = run_star(source)
    print(f"=== {name} ===")
    print(out.strip()[:500])
    print()

for name, source in tests:
    rc, out = run_star(source)
    print(f"=== {name} ===")
    print(out.strip()[:500])
    print()
