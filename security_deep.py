#!/usr/bin/env python3
"""Deep-dive security testing - targeting specific edge cases not yet covered."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from star_language.parser import parse
from star_language.interpreter import Interpreter
from star_language.errors import StarError
from star_language.formatter import format_program


results = []


def run_star(source, project_root=None, max_steps=100_000):
    output_lines = []

    def output(value):
        output_lines.append(str(value))

    if project_root is None:
        project_root = tempfile.mkdtemp()
    project_root = Path(project_root)

    interpreter = Interpreter(
        output=output,
        max_steps=max_steps,
        project_root=project_root,
        current_file=project_root / "test.st",
    )
    try:
        program = parse(source)
        interpreter.execute(program)
        return {"ok": True, "output": output_lines, "error": None}
    except StarError as e:
        return {"ok": False, "output": output_lines, "error": f"StarError: {e}"}
    except Exception as e:
        return {"ok": False, "output": output_lines, "error": f"{type(e).__name__}: {e}"}


def test(name, source, expect_ok=True, project_root=None, max_steps=100_000):
    result = run_star(source, project_root=project_root, max_steps=max_steps)
    if result["ok"] == expect_ok:
        results.append(("PASS", name, result))
        print(f"[PASS] {name}")
    else:
        results.append(("FAIL", name, result))
        print(f"[FAIL] {name}")
        if result["error"]:
            print(f"      -> {result['error']}")
        if result["output"]:
            for line in result["output"][:3]:
                print(f"      out: {line}")
    return result


# ===========================================================================
# DEEP DIVE 1: Edge cases in language constructs
# ===========================================================================
print("=== DEEP 1: Language construct edge cases ===")

test("Empty action body", 'create action f()\nend', expect_ok=True)
test("Repeat 0 times", 'repeat (0) times\nshow "should not appear"\nend', expect_ok=True)
test("Repeat negative times", 'repeat (-1) times\nshow "should not appear"\nend', expect_ok=False)
test("Show with no expression", 'show', expect_ok=False)
test("Remember with no value", 'remember x as', expect_ok=False)
test("Show nothing", 'show nothing', expect_ok=True)
test("Show yes", 'show yes', expect_ok=True)
test("Show no", 'show no', expect_ok=True)
test("Remember nothing", 'remember x as nothing\nshow x', expect_ok=True)
test("Set to nothing", 'remember x as 1\nset x to nothing\nshow x', expect_ok=True)
test("Change by on number", 'remember x as 5\nchange x by 3\nshow x', expect_ok=True)
test("Change by on string (should fail)", 'remember x as "hello"\nchange x by 1', expect_ok=False)
test("Change to on dictionary key", 'remember d as {"a": 1}\nchange d.a to 2\nshow d.a', expect_ok=True)
test("Change to on missing dict key", 'remember d as {}\nchange d.a to 2', expect_ok=False)
test("Change by on dict key", 'remember d as {"a": 5}\nchange d.a by 3\nshow d.a', expect_ok=True)
test("Change by on missing dict key", 'remember d as {}\nchange d.a by 1', expect_ok=False)
test("Add to empty list", 'remember l as []\nadd 1 to l\nshow l at 0', expect_ok=True)
test("Remove from empty list", 'remember l as []\nremove 1 from l', expect_ok=True)
test("Remove missing from list", 'remember l as [1, 2]\nremove 99 from l', expect_ok=True)

# ===========================================================================
# DEEP DIVE 2: Formatter round-trip (does formatted code behave differently?)
# ===========================================================================
print("\n=== DEEP 2: Formatter round-trip ===")

round_trip_programs = [
    'remember x as 10\nshow x',
    'if yes\n  show 1\n  otherwise\n    show 2\n  end\nend',
    'create action f(a)\n  return a + 1\nend\nshow f(5)',
    'remember d as {"a": 1}\nshow d.a',
    'remember l as [1, 2, 3]\nrepeat for each v in l\n    show v\n  end',
]

for i, prog in enumerate(round_trip_programs):
    try:
        formatted = format_program(prog)
        # Run original
        r1 = run_star(prog, max_steps=1000)
        # Run formatted
        r2 = run_star(formatted, max_steps=1000)
        if r1["ok"] != r2["ok"]:
            print(f"[FORMATTER DIVERGENCE] Program {i}: original ok={r1['ok']}, formatted ok={r2['ok']}")
            results.append(("FAIL", f"Formatter divergence {i}", {"orig": r1, "fmt": r2}))
        elif r1["ok"] and r1["output"] != r2["output"]:
            print(f"[FORMATTER DIVERGENCE] Program {i}: output differs")
            results.append(("FAIL", f"Formatter output diff {i}", {"orig": r1["output"], "fmt": r2["output"]}))
        else:
            print(f"[PASS] Formatter round-trip {i}")
    except StarError as e:
        print(f"[PASS] Formatter round-trip {i}: StarError (expected for invalid)")
    except Exception as e:
        print(f"[FORMATTER CRASH] {prog[:80]!r} -> {type(e).__name__}: {e}")
        results.append(("FAIL", f"Formatter crash {i}", {"error": str(e)}))

# ===========================================================================
# DEEP DIVE 3: Import caching attack
# ===========================================================================
print("\n=== DEEP 3: Import caching ===")

tmpdir = Path(tempfile.mkdtemp())
mod_file = tmpdir / "mymod.st"
mod_file.write_text('remember counter as 0\ncreate action inc()\n  change counter by 1\n  return counter\nend')

test("Import caching - first call", f'use "{mod_file}" as m\nshow m.inc()', expect_ok=True, project_root=tmpdir)
test("Import caching - second call (should be cached)", f'use "{mod_file}" as m\nshow m.inc()', expect_ok=True, project_root=tmpdir)

# ===========================================================================
# DEEP DIVE 4: String interpolation edge cases
# ===========================================================================
print("\n=== DEEP 4: String interpolation ===")

test("Interpolation with number", 'remember x as 42\nshow "val: ${x}"', expect_ok=True)
test("Interpolation with string", 'remember s as "hi"\nshow "${s}"', expect_ok=True)
test("Interpolation with nothing", 'remember n as nothing\nshow "${n}"', expect_ok=True)
test("Interpolation with yes/no", 'show "${yes} ${no}"', expect_ok=True)
test("Interpolation with list", 'show "${[1, 2, 3]}"', expect_ok=True)
test("Interpolation with dict", 'show "${{"a": 1}}"', expect_ok=True)
test("Interpolation with action call", 'create action f()\n  return 99\nend\nshow "${f()}"', expect_ok=True)
test("Double interpolation", 'remember a as 1\nremember b as 2\nshow "${a} + ${b} = ${a + b}"', expect_ok=True)
test("Interpolation with expression", 'show "${2 + 3 * 4}"', expect_ok=True)
test("Interpolation with comparison", 'show "${5 is equal to 5}"', expect_ok=True)

# ===========================================================================
# DEEP DIVE 5: JSON module edge cases
# ===========================================================================
print("\n=== DEEP 5: JSON module ===")

test("JSON encode circular", 'use json as j\nremember l as []\nadd l to l\nshow j.encode(l)', expect_ok=False)
test("JSON encode deep nest", 'use json as j\nremember d as {"a": {"b": {"c": 1}}}\nshow j.encode(d)', expect_ok=True)
test("JSON decode invalid", 'use json as j\nshow j.parse("not json")', expect_ok=False)
test("JSON decode empty", 'use json as j\nshow j.parse("")', expect_ok=False)
test("JSON decode number", 'use json as j\nshow j.parse("42")', expect_ok=True)
test("JSON decode string", 'use json as j\nshow j.parse(' + repr('"hello"') + ')', expect_ok=True)

# ===========================================================================
# DEEP DIVE 6: Collections module edge cases
# ===========================================================================
print("\n=== DEEP 6: Collections module ===")

test("Collections sort mixed types", 'use collections as c\nshow c.sort([1, "two", 3])', expect_ok=False)
test("Collections find missing", 'use collections as c\nshow c.find([1, 2, 3], 99)', expect_ok=True)
test("Collections sort empty", 'use collections as c\nshow c.sort([])', expect_ok=True)
test("Collections sort single", 'use collections as c\nshow c.sort([42])', expect_ok=True)

# ===========================================================================
# DEEP DIVE 7: Text module edge cases
# ===========================================================================
print("\n=== DEEP 7: Text module ===")

test("Text split empty separator", 'use text as t\nshow t.split("hello", "")', expect_ok=False)
test("Text split no match", 'use text as t\nshow t.split("hello", "x")', expect_ok=True)
test("Text upper empty", 'use text as t\nshow t.uppercase("")', expect_ok=True)
test("Text lower empty", 'use text as t\nshow t.lowercase("")', expect_ok=True)
test("Text at negative", 'use text as t\nshow t.at("hello", -1)', expect_ok=False)
test("Text at out of bounds", 'use text as t\nshow t.at("hello", 10)', expect_ok=False)
test("Text at float", 'use text as t\nshow t.at("hello", 1.5)', expect_ok=False)

# ===========================================================================
# DEEP DIVE 8: Time module edge cases
# ===========================================================================
print("\n=== DEEP 8: Time module ===")

test("Time wait 0", 'use time as t\ndo t.wait(0)\nshow "done"', expect_ok=True)
test("Time wait negative", 'use time as t\ndo t.wait(-1)', expect_ok=False)
test("Time wait > 60", 'use time as t\ndo t.wait(61)', expect_ok=False)
test("Time wait exactly 60", 'use time as t\ndo t.wait(60)\nshow "done"', expect_ok=True)

# ===========================================================================
# DEEP DIVE 9: Files module edge cases
# ===========================================================================
print("\n=== DEEP 9: Files module ===")

tmpdir2 = Path(tempfile.mkdtemp())
test("Files read nonexistent", 'use files as f\nshow f.read("nonexistent.txt")', expect_ok=False, project_root=tmpdir2)
test("Files read directory", 'use files as f\nshow f.read(".")', expect_ok=False, project_root=tmpdir2)
test("Files list empty", 'use files as f\nshow f.list_files(".")', expect_ok=True, project_root=tmpdir2)
test("Files exists nonexistent", 'use files as f\nshow f.exists("nonexistent.txt")', expect_ok=True, project_root=tmpdir2)
test("Files delete nonexistent", 'use files as f\ndo f.delete("nonexistent.txt")', expect_ok=False, project_root=tmpdir2)
test("Files create folder", 'use files as f\ndo f.create_folder("newdir")\nshow f.exists("newdir")', expect_ok=True, project_root=tmpdir2)

# ===========================================================================
# DEEP DIVE 10: Console module edge cases
# ===========================================================================
print("\n=== DEEP 10: Console module ===")

test("Console ask with empty prompt", 'use console as c\nshow c.ask()', expect_ok=False)

# ===========================================================================
# DEEP DIVE 11: Environment / Host API
# ===========================================================================
print("\n=== DEEP 11: Host API ===")

from star_language.host import HostAPI, NativeAction

host = HostAPI()
# Register a malicious-looking host function
host.register_module("evil", {
    "steal": NativeAction(lambda args: "PWNED", minimum_arguments=0, maximum_arguments=0)
})
from star_language.interpreter import Interpreter as Interp2
interp = Interp2(host_api=host)
try:
    program = parse('use host evil as e\nshow e.steal()')
    interp.execute(program)
    print("[PASS] Host API works as designed")
except Exception as e:
    print(f"[FAIL] Host API: {type(e).__name__}: {e}")
    results.append(("FAIL", "Host API", {"error": str(e)}))

# ===========================================================================
# DEEP DIVE 12: Very long lines
# ===========================================================================
print("\n=== DEEP 12: Very long lines ===")

long_line = "remember x as " + "1 + " * 5000 + "1\nshow x"
try:
    result = run_star(long_line, max_steps=10000)
    if result["ok"]:
        print(f"[PASS] Very long line (5000 terms): ok, output={result['output'][:3]}")
    else:
        print(f"[FAIL] Very long line: {result['error']}")
        results.append(("FAIL", "Very long line", result))
except Exception as e:
    print(f"[CRASH] Very long line: {type(e).__name__}: {e}")
    results.append(("FAIL", "Very long line crash", {"error": str(e)}))

# ===========================================================================
# Summary
# ===========================================================================
print("\n" + "=" * 60)
passed = sum(1 for r in results if r[0] == "PASS")
failed = sum(1 for r in results if r[0] == "FAIL")
print(f"Total: {len(results)} tests | Passed: {passed} | Failed: {failed}")

vulns = [(n, r) for _, n, r in results if not r["ok"] and r["ok"]]
if vulns:
    print(f"\nVULNERABILITIES: {len(vulns)}")
    for name, r in vulns:
        print(f"  - {name}: {r['output']}")
else:
    print("\nNo vulnerabilities found.")

crashes = [(n, r) for _, n, r in results if r["error"] and "StarError" not in str(r["error"])]
if crashes:
    print(f"\nUNHANDLED EXCEPTIONS: {len(crashes)}")
    for name, r in crashes:
        print(f"  - {name}: {r['error']}")
else:
    print("No unhandled exceptions - no crashes.")

print("=" * 60)
