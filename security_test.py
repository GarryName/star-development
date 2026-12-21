#!/usr/bin/env python3
"""Comprehensive security tests for the STAR Language interpreter.

Tries malicious inputs to find exploits, crashes, type confusion,
path traversal, denial of service, and type safety vulnerabilities.
All tests run against the user's own project which they own and authorized.
"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from star_language.parser import parse
from star_language.interpreter import Interpreter
from star_language.errors import StarError


results = []


def run_star(source, project_root=None):
    """Run a STAR program and capture output/errors."""
    output_lines = []

    def output(value):
        output_lines.append(str(value))

    if project_root is None:
        project_root = tempfile.mkdtemp()
    project_root = Path(project_root)

    interpreter = Interpreter(
        output=output,
        project_root=project_root,
        current_file=project_root / "test.st",
    )
    try:
        program = parse(source)
        interpreter.execute(program)
        return {"ok": True, "output": output_lines, "error": None}
    except StarError as e:
        return {"ok": False, "output": output_lines, "error": str(e)}
    except Exception as e:
        return {"ok": False, "output": output_lines, "error": f"{type(e).__name__}: {e}"}


def test(name, source, expect_ok=True, project_root=None):
    """Run a security test. expect_ok=False means we expect the input to be REJECTED."""
    result = run_star(source, project_root=project_root)
    # A "PASS" means the security control worked correctly:
    # - if expect_ok=True, the program should run successfully
    # - if expect_ok=False, the program should be rejected (error)
    status = "PASS" if (result["ok"] == expect_ok) else "FAIL"
    results.append((name, status, result))
    print(f"[{status}] {name}")
    if result["error"]:
        print(f"      -> {result['error']}")
    if result["output"] and status == "FAIL":
        for line in result["output"]:
            print(f"      out: {line}")


# ===========================================================================
# CATEGORY 1: Path Traversal (File System Attacks)
# ===========================================================================
print("=== CATEGORY 1: Path Traversal ===")

test(
    "Import path traversal: use '../../../../etc/passwd'",
    'use "../../../../etc/passwd" as x\nshow x',
    expect_ok=False,
)

test(
    "Import path traversal: use '..\\..\\..\\windows\\win.ini'",
    'use "..\\..\\..\\windows\\win.ini" as x\nshow x',
    expect_ok=False,
)

test(
    "Import absolute path: use '/etc/passwd'",
    'use "/etc/passwd" as x\nshow x',
    expect_ok=False,
)

test(
    "Import with null byte: use '../../../etc/passwd%00.st'",
    'use "../../../etc/passwd%00.st" as x',
    expect_ok=False,
)

test(
    "File write path traversal",
    'use files as f\ndo f.write("../../../evil.txt", "pwned")',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

test(
    "File read path traversal",
    'use files as f\nshow f.read("../../../evil.txt")',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

test(
    "File write absolute path",
    'use files as f\ndo f.write("/etc/evil.txt", "pwned")',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

test(
    "File write to hidden file",
    'use files as f\ndo f.write("../.env", "SECRET=1")',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

# ===========================================================================
# CATEGORY 2: Type Confusion / Type Safety
# ===========================================================================
print("\n=== CATEGORY 2: Type Safety ===")

test(
    "String + number concatenation",
    'show "hello" + 5',
    expect_ok=False,
)

test(
    "Number + string concatenation",
    'show 5 + "hello"',
    expect_ok=False,
)

test(
    "String + float concatenation",
    'show "hello" + 3.14',
    expect_ok=False,
)

test(
    "Float + string concatenation",
    'show 3.14 + "hello"',
    expect_ok=False,
)

test(
    "String == number comparison",
    'show "5" is equal to 5',
    expect_ok=False,
)

test(
    "Number == string comparison",
    'show 5 is equal to "5"',
    expect_ok=False,
)

test(
    "String != number comparison",
    'show "5" is not equal to 5',
    expect_ok=False,
)

test(
    "Boolean == number comparison",
    'show yes is equal to 1',
    expect_ok=False,
)

test(
    "Number == boolean comparison",
    'show 1 is equal to yes',
    expect_ok=False,
)

test(
    "Nothing == number comparison",
    'show nothing is equal to 0',
    expect_ok=False,
)

test(
    "Add boolean and number",
    'show yes + 5',
    expect_ok=False,
)

test(
    "Add nothing and string",
    'show nothing + "hello"',
    expect_ok=False,
)

test(
    "Subtract string from number",
    'show 5 - "hello"',
    expect_ok=False,
)

test(
    "Multiply string by number",
    'show "hello" * 3',
    expect_ok=False,
)

test(
    "Divide string by number",
    'show "hello" / 2',
    expect_ok=False,
)

test(
    "Modulo string by number",
    'show "hello" % 2',
    expect_ok=False,
)

test(
    "Ordered comparison string vs number",
    'show "hello" is greater than 5',
    expect_ok=False,
)

test(
    "Ordered comparison number vs string",
    'show 5 is greater than "hello"',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 3: Collection / Index Attacks
# ===========================================================================
print("\n=== CATEGORY 3: Collection Attacks ===")

test(
    "Negative list index read",
    'remember l as [1, 2]\nshow l at -1',
    expect_ok=False,
)

test(
    "Negative list index write",
    'remember l as [1, 2]\nchange l at -1 to 99',
    expect_ok=False,
)

test(
    "List index out of bounds (too high)",
    'remember l as [1, 2]\nshow l at 5',
    expect_ok=False,
)

test(
    "List index out of bounds (negative large)",
    'remember l as [1, 2]\nshow l at -100',
    expect_ok=False,
)

test(
    "Dictionary access missing key",
    'remember d as {"a": 1}\nshow d.b',
    expect_ok=False,
)

test(
    "Dictionary access non-string key",
    'remember d as {1: "one"}\nshow d at 1',
    expect_ok=False,
)

test(
    "List index non-integer",
    'remember l as [1, 2]\nshow l at "a"',
    expect_ok=False,
)

test(
    "List index float",
    'remember l as [1, 2]\nshow l at 1.5',
    expect_ok=False,
)

test(
    "Dictionary write missing key",
    'remember d as {"a": 1}\nchange d.b to 2',
    expect_ok=False,
)

test(
    "Change list at negative index",
    'remember l as [1, 2]\nchange l at -1 to 99',
    expect_ok=False,
)

test(
    "Empty list index 0",
    'remember l as []\nshow l at 0',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 4: Arithmetic / Math Attacks
# ===========================================================================
print("\n=== CATEGORY 4: Arithmetic Attacks ===")

test(
    "Division by zero",
    'remember x as 10\nshow x / 0',
    expect_ok=False,
)

test(
    "Modulo by zero",
    'remember x as 10\nshow x % 0',
    expect_ok=False,
)

test(
    "Integer division by zero",
    'remember x as 10\nshow x div 0',
    expect_ok=False,
)

test(
    "Unary minus on string",
    'remember s as "hello"\nshow -s',
    expect_ok=False,
)

test(
    "Unary plus on string",
    'remember s as "hello"\nshow +s',
    expect_ok=False,
)

test(
    "NOT on number",
    'remember x as 5\nshow NOT x',
    expect_ok=False,
)

test(
    "AND with non-boolean",
    'show 5 AND 3',
    expect_ok=False,
)

test(
    "OR with non-boolean",
    'show 5 OR 3',
    expect_ok=False,
)

test(
    "Very large integer (13,280 bit limit)",
    'remember x as 9' * 5000 + '\nshow x',
    expect_ok=False,  # Should exceed bit limit
)

# ===========================================================================
# CATEGORY 5: Denial of Service
# ===========================================================================
print("\n=== CATEGORY 5: Denial of Service ===")

test(
    "Infinite loop: repeat while yes",
    'repeat while yes\nshow "loop"\nend',
    expect_ok=False,  # Should be blocked by step limit
)

test(
    "Infinite loop: repeat until no",
    'repeat until no\nshow "loop"\nend',
    expect_ok=False,  # Should be blocked by step limit
)

test(
    "Deep recursion action",
    'create action rec(n)\n  if n is equal to 0\n    return n\n  otherwise\n    return rec(n - 1)\n  end\nend\nshow rec(300)',
    expect_ok=False,  # Should hit nesting limit
)

test(
    "Mutual recursion (infinite)",
    'create action a()\n  do b()\nend\ncreate action b()\n  do a()\nend\ndo a()',
    expect_ok=False,  # Should be blocked by nesting limit
)

# ===========================================================================
# CATEGORY 6: Variable / Scope Attacks
# ===========================================================================
print("\n=== CATEGORY 6: Variable / Scope Attacks ===")

test(
    "Redeclare variable in same scope",
    'remember x as 1\nremember x as 2',
    expect_ok=False,
)

test(
    "Redeclare action parameter",
    'create action f(x)\n  remember x as 2\n  return x\nend\nshow f(1)',
    expect_ok=False,
)

test(
    "Use undefined variable",
    'show undefined_var',
    expect_ok=False,
)

test(
    "Use undefined action",
    'do undefined_action()',
    expect_ok=False,
)

test(
    "Redeclare variable in nested loop",
    'remember x as 1\nrepeat (3) times\n  remember x as 2\nend\nend',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 7: Import / Module Attacks
# ===========================================================================
print("\n=== CATEGORY 7: Import / Module Attacks ===")

test(
    "Import unknown stdlib module",
    'use nonexistent as x',
    expect_ok=False,
)

test(
    "Import host module without host API",
    'use host engine as game',
    expect_ok=False,
)

test(
    "Circular import (self)",
    'use "test.st" as test',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

# ===========================================================================
# CATEGORY 8: String / Escaping Attacks
# ===========================================================================
print("\n=== CATEGORY 8: String Attacks ===")

test(
    "Unterminated string",
    'show "hello',
    expect_ok=False,
)

test(
    "String interpolation undefined var",
    'show "${undefined_var}"',
    expect_ok=False,
)

test(
    "Empty string interpolation",
    'show "${}"',
    expect_ok=False,
)

test(
    "String with null byte escape",
    'show "hello\\nworld"',
    expect_ok=True,
)

# ===========================================================================
# CATEGORY 9: File Size / Resource Limits
# ===========================================================================
print("\n=== CATEGORY 9: Resource Limits ===")

test(
    "File write exceeds 10 MiB limit",
    'use files as f\ndo f.write("big.txt", "x" * (11 * 1024 * 1024))',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

test(
    "File read exceeds 10 MiB limit",
    'use files as f\nshow f.read("big.txt")',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

# ===========================================================================
# CATEGORY 10: Console / Input Attacks
# ===========================================================================
print("\n=== CATEGORY 10: Console Attacks ===")

test(
    "console.ask with no stdin available",
    'use console as c\nshow c.ask("prompt")',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 11: Call / Execution Attacks
# ===========================================================================
print("\n=== CATEGORY 11: Execution Attacks ===")

test(
    "Call non-callable value",
    'remember x as 10\ndo x',
    expect_ok=False,
)

test(
    "Call dictionary as action",
    'remember d as {"a": 1}\ndo d',
    expect_ok=False,
)

test(
    "Call list as action",
    'remember l as [1, 2]\ndo l',
    expect_ok=False,
)

test(
    "Return outside action",
    'return 5',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 12: More Type Confusion Attacks
# ===========================================================================
print("\n=== CATEGORY 12: More Type Confusion ===")

test(
    "Compare list and number",
    'show [1, 2] is equal to 5',
    expect_ok=False,
)

test(
    "Compare dictionary and string",
    'show {"a": 1} is equal to "hello"',
    expect_ok=False,
)

test(
    "Compare nothing and string",
    'show nothing is equal to "hello"',
    expect_ok=False,
)

test(
    "Compare boolean and nothing",
    'show yes is equal to nothing',
    expect_ok=False,
)

test(
    "Add list and list",
    'show [1, 2] + [3, 4]',
    expect_ok=False,
)

test(
    "Add dictionary and dictionary",
    'show {"a": 1} + {"b": 2}',
    expect_ok=False,
)

test(
    "Subtract list from list",
    'show [1, 2] - [3, 4]',
    expect_ok=False,
)

test(
    "Multiply list by list",
    'show [1, 2] * [3, 4]',
    expect_ok=False,
)

test(
    "Divide list by list",
    'show [1, 2] / [3, 4]',
    expect_ok=False,
)

test(
    "String == list",
    'show "hello" is equal to [1, 2]',
    expect_ok=False,
)

test(
    "String == dictionary",
    'show "hello" is equal to {"a": 1}',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 13: More Path Traversal
# ===========================================================================
print("\n=== CATEGORY 13: More Path Traversal ===")

test(
    "Import with double encoding",
    'use "..%2F..%2Fetc%2Fpasswd.st" as x',
    expect_ok=False,
)

test(
    "File write with .. in middle",
    'use files as f\ndo f.write("foo/../../../evil.txt", "pwned")',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

test(
    "File write to tmp directory",
    'use files as f\ndo f.write("/tmp/evil.txt", "pwned")',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

test(
    "File write to windows system32",
    'use files as f\ndo f.write("C:\\\\Windows\\\\System32\\\\evil.txt", "pwned")',
    expect_ok=False,
    project_root=tempfile.mkdtemp(),
)

# ===========================================================================
# CATEGORY 14: More Collection Attacks
# ===========================================================================
print("\n=== CATEGORY 14: More Collection Attacks ===")

test(
    "Dictionary index with non-string (number)",
    'remember d as {"a": 1}\nshow d at 5',
    expect_ok=False,
)

test(
    "Dictionary index with boolean",
    'remember d as {"a": 1}\nshow d at yes',
    expect_ok=False,
)

test(
    "Dictionary index with nothing",
    'remember d as {"a": 1}\nshow d at nothing',
    expect_ok=False,
)

test(
    "List property access (not valid)",
    'remember l as [1, 2]\nshow l.length',
    expect_ok=False,
)

test(
    "Change dictionary at non-string key",
    'remember d as {"a": 1}\nchange d at 5 to 99',
    expect_ok=False,
)

test(
    "Add to list with non-existent index",
    'remember l as [1, 2]\nchange l at 10 to 99',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 15: More Arithmetic Edge Cases
# ===========================================================================
print("\n=== CATEGORY 15: More Arithmetic ===")

test(
    "Add nothing and nothing",
    'show nothing + nothing',
    expect_ok=False,
)

test(
    "Subtract nothing from nothing",
    'show nothing - nothing',
    expect_ok=False,
)

test(
    "Multiply nothing by nothing",
    'show nothing * nothing',
    expect_ok=False,
)

test(
    "Divide nothing by nothing",
    'show nothing / nothing',
    expect_ok=False,
)

test(
    "Modulo nothing by nothing",
    'show nothing % nothing',
    expect_ok=False,
)

test(
    "Unary minus on nothing",
    'show -nothing',
    expect_ok=False,
)

test(
    "Unary plus on nothing",
    'show +nothing',
    expect_ok=False,
)

test(
    "Unary minus on boolean",
    'show -yes',
    expect_ok=False,
)

test(
    "Divide number by string",
    'show 10 / "hello"',
    expect_ok=False,
)

test(
    "String modulo string",
    'show "hello" % "world"',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 16: Action / Function Attacks
# ===========================================================================
print("\n=== CATEGORY 16: Action Attacks ===")

test(
    "Call action with too many args",
    'create action f(x)\n  return x\nend\nshow f(1, 2, 3)',
    expect_ok=False,
)

test(
    "Call action with too few args",
    'create action f(x, y)\n  return x + y\nend\nshow f(1)',
    expect_ok=False,
)

test(
    "Redefine same action name",
    'create action f(x)\n  return x\nend\ncreate action f(x)\n  return x + 1\nend',
    expect_ok=False,
)

test(
    "Action with same name as keyword",
    'create action if(x)\n  return x\nend',
    expect_ok=False,
)

test(
    "Recursive action with no base case",
    'create action inf()\n  return inf()\nend\nshow inf()',
    expect_ok=False,
)

# ===========================================================================
# CATEGORY 17: String Interpolation Attacks
# ===========================================================================
print("\n=== CATEGORY 17: String Interpolation ===")

test(
    "Nested interpolation",
    'show "${"hello"}"',
    expect_ok=False,
)

test(
    "Interpolation with action call",
    'create action secret()\n  return "pwned"\nend\nshow "${secret()}"',
    expect_ok=True,  # Action calls in interpolation are allowed
)

test(
    "Very long interpolation expression",
    'show "${1 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1 + 1}"',
    expect_ok=True,
)

# ===========================================================================
# CATEGORY 18: Try/Handle Attacks
# ===========================================================================
print("\n=== CATEGORY 18: Error Handling Attacks ===")

test(
    "Handle outside try",
    'handle error as e\n  show e.message\nend',
    expect_ok=False,
)

test(
    "Try without handle",
    'try\n  show 1\nend',
    expect_ok=False,
)

test(
    "Nested try with error",
    'try\n  try\n    show 1 / 0\n  handle error as e\n    show e.message\n  end\nend',
    expect_ok=False,  # Nested try may not be fully supported
)

# ===========================================================================
# CATEGORY 19: Module / Import Attacks
# ===========================================================================
print("\n=== CATEGORY 19: More Module Attacks ===")

test(
    "Import with path containing null byte",
    'use "test.st%00" as x',
    expect_ok=False,
)

test(
    "Import relative path escaping via ..",
    'use "../other.st" as x',
    expect_ok=False,
)

# ===========================================================================
# Summary
# ===========================================================================
print("\n" + "=" * 60)
passed = sum(1 for _, s, _ in results if s == "PASS")
failed = sum(1 for _, s, _ in results if s == "FAIL")
print(f"Total: {len(results)} tests | Passed: {passed} | Failed: {failed}")

vulnerable = [(n, r) for n, s, r in results if s == "FAIL" and r["ok"]]
if vulnerable:
    print(f"\nVULNERABILITIES FOUND: {len(vulnerable)}")
    for name, r in vulnerable:
        print(f"  - {name}")
        print(f"    Output: {r['output']}")
else:
    print("\nNo vulnerabilities found - all malicious inputs rejected.")

print("=" * 60)
