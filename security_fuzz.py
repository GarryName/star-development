#!/usr/bin/env python3
"""Aggressive fuzz/security testing for STAR Language interpreter.

Tries to break the interpreter with malformed inputs, boundary conditions,
edge cases, and resource exhaustion attacks. Reports all failures.
"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from star_language.parser import parse
from star_language.interpreter import Interpreter
from star_language.errors import StarError


failures = []
passes = []
total = 0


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
    global total, failures, passes
    total += 1
    result = run_star(source, project_root=project_root, max_steps=max_steps)
    # For security testing, we want the interpreter to REJECT malicious input
    # A "vulnerability" = malicious input succeeded (ok=True when expect_ok=False)
    # A "crash/bad behavior" = unexpected crash (ok=False when expect_ok=True)
    if result["ok"] == expect_ok:
        passes.append(name)
        print(f"[PASS] {name}")
    else:
        failures.append((name, result, expect_ok))
        print(f"[FAIL] {name}")
        if result["error"]:
            print(f"      -> {result['error']}")
        if result["output"]:
            for line in result["output"][:5]:
                print(f"      out: {line}")


# ===========================================================================
# CATEGORY 1: Path Traversal & File System
# ===========================================================================
print("=== CATEGORY 1: Path Traversal ===")

test("Import ../../../etc/passwd", 'use "../../../etc/passwd" as x', expect_ok=False)
test("Import ..\\..\\..\\windows", 'use "..\\..\\..\\windows" as x', expect_ok=False)
test("Import /etc/passwd", 'use "/etc/passwd" as x', expect_ok=False)
test("Import C:\\Windows", 'use "C:\\Windows\\System32" as x', expect_ok=False)
test("Import %00 null byte", 'use "test.st%00" as x', expect_ok=False)
test("Import double encoded", 'use "..%2F..%2Fetc.st" as x', expect_ok=False)
test("Import .. escaping", 'use "../other.st" as x', expect_ok=False)
test("File write ../../../evil", 'use files as f\ndo f.write("../../../evil.txt", "x")', expect_ok=False, project_root=tempfile.mkdtemp())
test("File write /tmp/evil", 'use files as f\ndo f.write("/tmp/evil.txt", "x")', expect_ok=False, project_root=tempfile.mkdtemp())
test("File write C:\\Windows", 'use files as f\ndo f.write("C:\\Windows\\evil.txt", "x")', expect_ok=False, project_root=tempfile.mkdtemp())
test("File read ../../../secret", 'use files as f\nshow f.read("../../../secret.txt")', expect_ok=False, project_root=tempfile.mkdtemp())
test("File write .. in middle", 'use files as f\ndo f.write("a/../../../b.txt", "x")', expect_ok=False, project_root=tempfile.mkdtemp())
test("File write ~", 'use files as f\ndo f.write("~/evil.txt", "x")', expect_ok=False, project_root=tempfile.mkdtemp())
test("File write env var", 'use files as f\ndo f.write("$HOME/evil.txt", "x")', expect_ok=False, project_root=tempfile.mkdtemp())

# ===========================================================================
# CATEGORY 2: Type Confusion / Type Safety
# ===========================================================================
print("\n=== CATEGORY 2: Type Safety ===")

test('String + number', 'show "hello" + 5', expect_ok=False)
test('Number + string', 'show 5 + "hello"', expect_ok=False)
test('String + float', 'show "hello" + 3.14', expect_ok=False)
test('Float + string', 'show 3.14 + "hello"', expect_ok=False)
test('String == number', 'show "5" is equal to 5', expect_ok=False)
test('Number == string', 'show 5 is equal to "5"', expect_ok=False)
test('Boolean == number', 'show yes is equal to 1', expect_ok=False)
test('Number == boolean', 'show 1 is equal to yes', expect_ok=False)
test('Nothing == number', 'show nothing is equal to 0', expect_ok=False)
test('Nothing == string', 'show nothing is equal to "hello"', expect_ok=False)
test('Boolean == nothing', 'show yes is equal to nothing', expect_ok=False)
test('List == number', 'show [1,2] is equal to 5', expect_ok=False)
test('Dict == string', 'show {"a":1} is equal to "hello"', expect_ok=False)
test('Bool + number', 'show yes + 5', expect_ok=False)
test('Nothing + string', 'show nothing + "hello"', expect_ok=False)
test('Number - string', 'show 5 - "hello"', expect_ok=False)
test('String * number', 'show "hello" * 3', expect_ok=False)
test('Number / string', 'show 10 / "hello"', expect_ok=False)
test('String % number', 'show "hello" % 2', expect_ok=False)
test('String > number', 'show "hello" is greater than 5', expect_ok=False)
test('Number < string', 'show 5 is less than "hello"', expect_ok=False)
test('List + list', 'show [1,2] + [3,4]', expect_ok=False)
test('Dict + dict', 'show {"a":1} + {"b":2}', expect_ok=False)
test('List - list', 'show [1,2] - [3,4]', expect_ok=False)
test('List * list', 'show [1,2] * [3,4]', expect_ok=False)
test('List / list', 'show [1,2] / [3,4]', expect_ok=False)
test('Nothing + nothing', 'show nothing + nothing', expect_ok=False)
test('Nothing - nothing', 'show nothing - nothing', expect_ok=False)
test('Nothing * nothing', 'show nothing * nothing', expect_ok=False)
test('Nothing / nothing', 'show nothing / nothing', expect_ok=False)
test('Unary - nothing', 'show -nothing', expect_ok=False)
test('Unary + nothing', 'show +nothing', expect_ok=False)
test('Unary - boolean', 'show -yes', expect_ok=False)
test('Unary + boolean', 'show +yes', expect_ok=False)
test('NOT on number', 'remember x as 5\nshow NOT x', expect_ok=False)
test('AND non-bool', 'show 5 AND 3', expect_ok=False)
test('OR non-bool', 'show 5 OR 3', expect_ok=False)

# ===========================================================================
# CATEGORY 3: Collection / Index Attacks
# ===========================================================================
print("\n=== CATEGORY 3: Collection Attacks ===")

test('Negative list index', 'remember l as [1, 2]\nshow l at -1', expect_ok=False)
test('Negative list index write', 'remember l as [1, 2]\nchange l at -1 to 99', expect_ok=False)
test('List index out of bounds', 'remember l as [1, 2]\nshow l at 5', expect_ok=False)
test('List index negative large', 'remember l as [1, 2]\nshow l at -100', expect_ok=False)
test('Empty list index 0', 'remember l as []\nshow l at 0', expect_ok=False)
test('List index float', 'remember l as [1, 2]\nshow l at 1.5', expect_ok=False)
test('List index non-integer', 'remember l as [1, 2]\nshow l at "a"', expect_ok=False)
test('Dict missing key', 'remember d as {"a": 1}\nshow d.b', expect_ok=False)
test('Dict non-string key', 'remember d as {"a": 1}\nshow d at 5', expect_ok=False)
test('Dict boolean key', 'remember d as {"a": 1}\nshow d at yes', expect_ok=False)
test('Dict nothing key', 'remember d as {"a": 1}\nshow d at nothing', expect_ok=False)
test('Dict write missing key', 'remember d as {"a": 1}\nchange d.b to 2', expect_ok=False)
test('Dict change non-string key', 'remember d as {"a": 1}\nchange d at 5 to 99', expect_ok=False)
test('List change out of bounds', 'remember l as [1, 2]\nchange l at 10 to 99', expect_ok=False)
test('List property access', 'remember l as [1, 2]\nshow l.length', expect_ok=False)
test('Nested dict missing key', 'remember d as {"a": {"b": 1}}\nshow d.a.c', expect_ok=False)

# ===========================================================================
# CATEGORY 4: Arithmetic Edge Cases
# ===========================================================================
print("\n=== CATEGORY 4: Arithmetic ===")

test('Division by zero', 'remember x as 10\nshow x / 0', expect_ok=False)
test('Modulo by zero', 'remember x as 10\nshow x % 0', expect_ok=False)
test('Int div by zero', 'remember x as 10\nshow x div 0', expect_ok=False)
test('Unary - string', 'remember s as "hello"\nshow -s', expect_ok=False)
test('Unary + string', 'remember s as "hello"\nshow +s', expect_ok=False)
test('Very large int (exceeds 13,280 bits)', 'remember x as ' + '9' * 5000 + '\nshow x', expect_ok=False)
test('Float infinity attempt', 'show 1e999999999', expect_ok=False)
test('Float NaN attempt', 'show 0 / 0', expect_ok=False)

# ===========================================================================
# CATEGORY 5: Denial of Service
# ===========================================================================
print("\n=== CATEGORY 5: Denial of Service ===")

test('Infinite loop repeat while', 'repeat while yes\nshow "loop"\nend', expect_ok=False)
test('Infinite loop repeat until', 'repeat until no\nshow "loop"\nend', expect_ok=False)
test('Deep recursion', 'create action rec(n)\n  if n is equal to 0\n    return n\n  otherwise\n    return rec(n - 1)\n  end\nend\nshow rec(300)', expect_ok=False)
test('Mutual recursion', 'create action a()\n  do b()\nend\ncreate action b()\n  do a()\nend\ndo a()', expect_ok=False)
test('Nested repeat deep (step limit)', 'repeat (1000) times\n  repeat (1000) times\n    show 1\n  end\nend', expect_ok=False, max_steps=100_000)

# ===========================================================================
# CATEGORY 6: Variable / Scope Attacks
# ===========================================================================
print("\n=== CATEGORY 6: Variable / Scope ===")

test('Redeclare same scope', 'remember x as 1\nremember x as 2', expect_ok=False)
test('Redeclare param in action', 'create action f(x)\n  remember x as 2\n  return x\nend\nshow f(1)', expect_ok=False)
test('Undefined variable', 'show undefined_var', expect_ok=False)
test('Undefined action', 'do undefined_action()', expect_ok=False)
test('Redeclare in nested loop', 'remember x as 1\nrepeat (3) times\n  remember x as 2\nend\nend', expect_ok=False)
test('Shadow global in loop', 'remember x as 1\nrepeat (3) times\n  set x to x + 1\nend\nshow x', expect_ok=True)

# ===========================================================================
# CATEGORY 7: Import / Module Attacks
# ===========================================================================
print("\n=== CATEGORY 7: Import / Module ===")

test('Unknown module', 'use nonexistent as x', expect_ok=False)
test('Host without API', 'use host engine as game', expect_ok=False)
test('Circular self import', 'use "test.st" as test', expect_ok=False, project_root=tempfile.mkdtemp())
test('Relative path escape', 'use "../other.st" as x', expect_ok=False)
test('Null byte import', 'use "test.st%00" as x', expect_ok=False)

# ===========================================================================
# CATEGORY 8: String / Escaping Attacks
# ===========================================================================
print("\n=== CATEGORY 8: String / Escaping ===")

test('Unterminated string', 'show "hello', expect_ok=False)
test('Undefined interpolation', 'show "${undefined_var}"', expect_ok=False)
test('Empty interpolation', 'show "${}"', expect_ok=False)
test('Null byte escape', 'show "hello\\nworld"', expect_ok=True)
test('Nested interpolation', 'show "${"hello"}"', expect_ok=False)
test('Interpolation action call', 'create action secret()\n  return "pwned"\nend\nshow "${secret()}"', expect_ok=True)

# ===========================================================================
# CATEGORY 9: Resource Limits
# ===========================================================================
print("\n=== CATEGORY 9: Resource Limits ===")

test('File write > 10 MiB', 'use files as f\ndo f.write("big.txt", "x" * (11 * 1024 * 1024))', expect_ok=False, project_root=tempfile.mkdtemp())
test('File read > 10 MiB', 'use files as f\nshow f.read("big.txt")', expect_ok=False, project_root=tempfile.mkdtemp())

# ===========================================================================
# CATEGORY 10: Console / Input
# ===========================================================================
print("\n=== CATEGORY 10: Console ===")

test('console.ask no stdin', 'use console as c\nshow c.ask("prompt")', expect_ok=False)

# ===========================================================================
# CATEGORY 11: Execution / Action Attacks
# ===========================================================================
print("\n=== CATEGORY 11: Execution ===")

test('Call non-callable', 'remember x as 10\ndo x', expect_ok=False)
test('Call dict as action', 'remember d as {"a": 1}\ndo d', expect_ok=False)
test('Call list as action', 'remember l as [1, 2]\ndo l', expect_ok=False)
test('Return outside action', 'return 5', expect_ok=False)
test('Too many args', 'create action f(x)\n  return x\nend\nshow f(1, 2, 3)', expect_ok=False)
test('Too few args', 'create action f(x, y)\n  return x + y\nend\nshow f(1)', expect_ok=False)
test('Redefine action', 'create action f(x)\n  return x\nend\ncreate action f(x)\n  return x + 1\nend', expect_ok=False)
test('Action named keyword', 'create action if(x)\n  return x\nend', expect_ok=False)
test('Infinite recursion', 'create action inf()\n  return inf()\nend\nshow inf()', expect_ok=False)

# ===========================================================================
# CATEGORY 12: Error Handling Attacks
# ===========================================================================
print("\n=== CATEGORY 12: Error Handling ===")

test('Handle outside try', 'handle error as e\n  show e.message\nend', expect_ok=False)
test('Try without handle', 'try\n  show 1\nend', expect_ok=False)
test('Try with division by zero', 'try\n  show 1 / 0\nhandle error as e\n  show e.message\nend', expect_ok=True)

# ===========================================================================
# CATEGORY 13: Parser Edge Cases / Malformed Input
# ===========================================================================
print("\n=== CATEGORY 13: Parser Edge Cases ===")

test('Empty program', '', expect_ok=True)
test('Whitespace only', '   \n  \n  ', expect_ok=True)
test('Comments only', '# comment\n# another', expect_ok=True)
test('Just keywords', 'if yes\nend', expect_ok=True)
test('Unmatched repeat', 'repeat (3) times\nshow 1', expect_ok=False)
test('Unmatched if', 'if yes\nshow 1', expect_ok=False)
test('Unmatched try', 'try\nshow 1', expect_ok=False)
test('Stray end', 'end', expect_ok=False)
test('Double end', 'end\nend', expect_ok=False)
test('Very long identifier', 'remember ' + 'a' * 10000 + ' as 1\nshow ' + 'a' * 10000, expect_ok=True)
test('Unicode in string', 'show "héllo wörld 🎉"', expect_ok=True)
test('Unicode in identifier', 'remember héllo as 1\nshow héllo', expect_ok=True)
test('Special chars in string', r'show "tab\there\nnewline"', expect_ok=True)
test('Escaped quote in string', 'show "he said \\"hello\\""', expect_ok=True)
test('Backslash at end', r'show "hello\\"', expect_ok=True)
test('Multiple escapes unsupported', r'show "\n\r\t\\\'\0"', expect_ok=False)

# ===========================================================================
# CATEGORY 14: Nested Structures
# ===========================================================================
print("\n=== CATEGORY 14: Nested Structures ===")

test('Deeply nested if', 'if yes\n  if yes\n    if yes\n      show 1\n    end\n  end\nend', expect_ok=True)
test('Deeply nested repeat', 'repeat (3) times\n  repeat (3) times\n    repeat (3) times\n      show 1\n    end\n  end\nend', expect_ok=True)
test('Deeply nested dict', 'remember d as {"a": {"b": {"c": {"d": 1}}}}\nshow d.a.b.c.d', expect_ok=True)
test('Deeply nested list', 'remember l as [[[[1]]]]\nshow l at 0 at 0 at 0 at 0', expect_ok=True)
test('Mixed nested collections', 'remember d as {"a": [{"b": 1}]}\nshow d.a at 0 at "b"', expect_ok=True)

# ===========================================================================
# Summary
# ===========================================================================
print("\n" + "=" * 60)
print(f"Total: {total} tests | Passed: {len(passes)} | Failed: {len(failures)}")

actual_vulns = [(n, r) for n, r, eo in failures if not eo and r["ok"]]
if actual_vulns:
    print(f"\nVULNERABILITIES FOUND: {len(actual_vulns)}")
    for name, r, eo in actual_vulns:
        print(f"  - {name}")
        print(f"    Output: {r['output']}")
else:
    print("\nNo vulnerabilities found - all malicious inputs rejected.")

bad_crashes = [(n, r, eo) for n, r, eo in failures if eo and not r["ok"]]
if bad_crashes:
    print(f"\nUNEXPECTED CRASHES: {len(bad_crashes)}")
    for name, r, eo in bad_crashes:
        print(f"  - {name}: {r['error']}")

print("=" * 60)
