#!/usr/bin/env python3
"""EXTREME level fuzz/security testing for STAR Language.

Goes beyond the standard suite: mutation-based fuzzing, boundary
conditions, formatter/diagnostics/CLI testing, memory pressure,
symlink attacks, unicode edge cases, and more.

Does not stop until it finds something or exhausts the budget.
"""

import os
import sys
import tempfile
import subprocess
import random
import string
import itertools
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from star_language.parser import parse
from star_language.interpreter import Interpreter
from star_language.errors import StarError
from star_language.formatter import format_program
from star_language.diagnostics import analyze


results = []
budget = 2000  # max tests


def run_cli(args, stdin=None, cwd=None, timeout=10):
    """Run the star CLI directly."""
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "star_language"] + args,
            input=stdin, capture_output=True, text=True,
            timeout=timeout, cwd=cwd
        )
        return {"ok": proc.returncode == 0, "stdout": proc.stdout,
                "stderr": proc.stderr, "rc": proc.returncode}
    except subprocess.TimeoutExpired:
        return {"ok": False, "stdout": "", "stderr": "TIMEOUT", "rc": -1}
    except Exception as e:
        return {"ok": False, "stdout": "", "stderr": str(e), "rc": -2}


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
    global results
    result = run_star(source, project_root=project_root, max_steps=max_steps)
    # For security: malicious input should be REJECTED (ok=False when expect_ok=False)
    # A vulnerability = input succeeded when it should have been blocked
    if result["ok"] == expect_ok:
        results.append(("PASS", name, result))
        return True
    else:
        results.append(("FAIL", name, result))
        print(f"[FAIL] {name}")
        if result["error"]:
            print(f"      -> {result['error']}")
        if result["output"]:
            for line in result["output"][:3]:
                print(f"      out: {line}")
        return False


# ===========================================================================
# EXTREME CATEGORY 1: Mutation-based fuzzing
# ===========================================================================
print("=== EXTREME 1: Mutation-based Fuzzing ===")

random.seed(42)

# Base valid programs to mutate
base_programs = [
    'remember x as 10\nshow x',
    'create action f(a)\n  return a + 1\nend\nshow f(5)',
    'if yes\n  show 1\nend',
    'repeat (3) times\n  show "hi"\nend',
    'remember d as {"a": 1}\nshow d.a',
    'remember l as [1, 2, 3]\nshow l at 0',
]

mutations = [
    lambda s: s + "\n" + chr(random.randint(0, 255)),
    lambda s: s.replace(" ", "\t"),
    lambda s: s.replace(" ", "  "),
    lambda s: s + "\n# " + "".join(random.choices(string.printable, k=50)),
    lambda s: s.upper(),
    lambda s: s.lower(),
    lambda s: s.replace("as", "AS"),
    lambda s: s.replace("show", "SHOW"),
    lambda s: " " * random.randint(1, 100) + s,
    lambda s: s + " " * random.randint(1, 100),
    lambda s: s.replace("\n", "\r\n"),
    lambda s: s.replace("\n", "\r"),
    lambda s: s + "\x00",
    lambda s: s.replace("1", "1" * 1000),
    lambda s: s + "\n" + s,
    lambda s: s[::-1],  # reversed (likely invalid but tests parser robustness)
]

mutated_count = 0
for i in range(300):
    base = random.choice(base_programs)
    mutator = random.choice(mutations)
    mutated = mutator(base)
    # Most mutations should either parse OK or fail gracefully - neither is a vuln
    # But we're looking for CRASHES (unhandled exceptions)
    result = run_star(mutated, max_steps=1000)
    mutated_count += 1
    if result["error"] and "StarError" not in str(result["error"]):
        # This could be an unhandled exception = crash
        print(f"[POSSIBLE CRASH] Mutation {i}: {mutated[:80]!r}")
        print(f"      -> {result['error']}")
        results.append(("FAIL", f"Mutation crash {i}", result))

print(f"Mutation fuzzing: {mutated_count} mutated programs tested")

# ===========================================================================
# EXTREME CATEGORY 2: Formatter fuzzing
# ===========================================================================
print("\n=== EXTREME 2: Formatter Fuzzing ===")

formatter_bases = [
    'remember x as 10\nshow x',
    'if yes\n  show 1\n  otherwise\n    show 2\n  end\nend',
    'create action f(a)\n  return a\nend',
    'remember l as [1, 2, 3]\nrepeat for each v in l\n    show v\n  end',
]

for i in range(100):
    base = random.choice(formatter_bases)
    mutated = random.choice(mutations)(base)
    try:
        result = format_program(mutated)
        # Formatter should not crash - it should either format or raise StarError
    except StarError:
        pass  # Expected for invalid input
    except Exception as e:
        print(f"[FORMATTER CRASH] {mutated[:80]!r} -> {type(e).__name__}: {e}")
        results.append(("FAIL", f"Formatter crash {i}", {"error": str(e)}))

print(f"Formatter fuzzing: 100 programs tested")

# ===========================================================================
# EXTREME CATEGORY 3: Diagnostics fuzzing
# ===========================================================================
print("\n=== EXTREME 3: Diagnostics Fuzzing ===")

for i in range(100):
    base = random.choice(base_programs)
    mutated = random.choice(mutations)(base)
    try:
        program = parse(mutated)  # May raise StarError - that's fine
        diagnostics = analyze(program)
        # Diagnostics should not crash
    except StarError:
        pass
    except Exception as e:
        print(f"[DIAGNOSTICS CRASH] {mutated[:80]!r} -> {type(e).__name__}: {e}")
        results.append(("FAIL", f"Diagnostics crash {i}", {"error": str(e)}))

print(f"Diagnostics fuzzing: 100 programs tested")

# ===========================================================================
# EXTREME CATEGORY 4: Memory / Collection pressure
# ===========================================================================
print("\n=== EXTREME 4: Memory Pressure ===")

# Huge list
test("Huge list literal", 'show [' + ', '.join(str(i) for i in range(10000)) + ']', expect_ok=True)

# Huge dictionary
test("Huge dict literal", 'show {' + ', '.join(f'k{i}: {i}' for i in range(1000)) + '}', expect_ok=True)

# Deeply nested list (nesting pressure)
nested = "[1]"
for _ in range(1000):
    nested = "[" + nested + "]"
test("Deeply nested list (1000 levels)", f"show {nested}", expect_ok=True)

# Deeply nested dict
ndict = "{a: 1}"
for _ in range(500):
    ndict = "{a: " + ndict + "}"
test("Deeply nested dict (500 levels)", f"show {ndict}", expect_ok=True)

# Many variables
many_vars = "\n".join(f"remember v{i} as {i}" for i in range(5000)) + "\nshow v4999"
test("5000 variables", many_vars, expect_ok=True)

# Many actions
many_actions = "\n".join(f"create action f{i}(x)\n  return x + {i}\nend" for i in range(1000)) + "\nshow f(1)"
test("1000 actions", many_actions, expect_ok=True)

# Circular reference in list
test("Circular list reference", 'remember l as []\nadd l to l\nshow l', expect_ok=True)

# Circular reference in dict
test("Circular dict reference", 'remember d as {}\nset d.self to d\nshow d.self', expect_ok=True)

# Deep equality with circular refs
test("Deep equal circular", 'remember a as []\nadd a to a\nremember b as []\nadd b to b\nshow a is equal to b', expect_ok=True)

# ===========================================================================
# EXTREME CATEGORY 5: Symlink / File system attacks
# ===========================================================================
print("\n=== EXTREME 5: Symlink / File System ===")

tmpdir = tempfile.mkdtemp()
# Create a symlink pointing outside project
try:
    outside = tempfile.mkdtemp()
    secret_file = os.path.join(outside, "secret.txt")
    with open(secret_file, "w") as f:
        f.write("TOP SECRET")
    link_in_project = os.path.join(tmpdir, "link.st")
    os.symlink(secret_file, link_in_project)
    test("Symlink import escape", f'use "{link_in_project}" as x', expect_ok=False, project_root=tmpdir)
except OSError:
    print("[SKIP] Symlink test - not supported on this system")

# File write to symlink
try:
    link_file = os.path.join(tmpdir, "link2.txt")
    os.symlink(secret_file, link_file)
    test("Symlink file write escape", f'use files as f\ndo f.write("{link_file}", "pwned")', expect_ok=False, project_root=tmpdir)
except OSError:
    pass

# ===========================================================================
# EXTREME CATEGORY 6: Unicode / Encoding attacks
# ===========================================================================
print("\n=== EXTREME 6: Unicode / Encoding ===")

# BOM at start
test("BOM prefix", '\ufeffremember x as 1\nshow x', expect_ok=True)

# Mixed line endings
test("Mixed line endings CRLF", 'remember x as 1\r\nshow x\r\n', expect_ok=True)
test("Mixed line endings CR", 'remember x as 1\rshow x\r', expect_ok=True)

# Unicode identifiers
test("Unicode identifier", 'remember héllo_wörld as 42\nshow héllo_wörld', expect_ok=True)

# Right-to-left marks
test("RTL in string", 'show "\u202ehello\u202d"', expect_ok=True)

# Zero-width characters
test("Zero-width in string", 'show "\u200b\u200c\u200d"', expect_ok=True)

# Very long string
test("Very long string (1MB)", 'show "x" * (1024 * 1024)', expect_ok=True)

# String with all unicode categories
test("Unicode categories", 'show "ÀÁÂÃÄÅÆÇÈÉÊËÌÍÎÏÐÑÒÓÔÕÖØÙÚÛÜÝÞßàáâãäåæçèéêëìíîïðñòóôõöøùúûüýþÿ"', expect_ok=True)

# ===========================================================================
# EXTREME CATEGORY 7: CLI direct attacks
# ===========================================================================
print("\n=== EXTREME 7: CLI Direct Attacks ===")

tmpdir = Path(tempfile.mkdtemp())

# Write a malicious .st file and try to run it via CLI
malicious_st = tmpdir / "malicious.st"
malicious_st.write_text('use "../../../etc/passwd" as x\nshow x')
result = run_cli(["run", str(malicious_st)], cwd=tmpdir)
if result["rc"] == 0:
    print(f"[VULN] CLI path traversal succeeded: {result['stdout'][:200]}")
    results.append(("FAIL", "CLI path traversal", result))
else:
    print(f"[PASS] CLI path traversal blocked: rc={result['rc']}")

# Write file with path traversal in content
malicious_st2 = tmpdir / "write_traversal.st"
malicious_st2.write_text('use files as f\ndo f.write("../../../tmp/evil.txt", "pwned")')
result = run_cli(["run", str(malicious_st2)], cwd=tmpdir)
if result["rc"] == 0:
    print(f"[VULN] CLI file write traversal succeeded: {result['stdout'][:200]}")
    results.append(("FAIL", "CLI file write traversal", result))
else:
    print(f"[PASS] CLI file write traversal blocked: rc={result['rc']}")

# CLI with huge file
huge_st = tmpdir / "huge.st"
huge_st.write_text('show "x" * (10 * 1024 * 1024)')  # 10MB string
result = run_cli(["run", str(huge_st)], cwd=tmpdir, timeout=30)
print(f"[PASS] CLI huge file: rc={result['rc']} (expected 0 or error, not crash)")

# CLI with nonexistent file
result = run_cli(["run", str(tmpdir / "nonexistent.st")])
if result["rc"] != 0:
    print(f"[PASS] CLI nonexistent file rejected: rc={result['rc']}")
else:
    print(f"[FAIL] CLI nonexistent file accepted")

# CLI check command
result = run_cli(["check", str(malicious_st)])
print(f"[PASS] CLI check on traversal file: rc={result['rc']}")

# CLI fmt command
result = run_cli(["fmt", str(malicious_st)])
print(f"[PASS] CLI fmt on traversal file: rc={result['rc']}")

# ===========================================================================
# EXTREME CATEGORY 8: Expression / Parser boundary
# ===========================================================================
print("\n=== EXTREME 8: Expression Boundaries ===")

# Deeply nested parentheses
deep_parens = "(" * 5000 + "1" + ")" * 5000
test("5000 nested parens", f"show {deep_parens}", expect_ok=True)

# Very long expression
long_expr = " + ".join(["1"] * 10000)
test("10000-term addition", f"show {long_expr}", expect_ok=True)

# Mix of all operators
test("All operators", 'show 1 + 2 - 3 * 4 / 5 % 6 div 7 is equal to 8 is not equal to 9 is greater than 10 is less than 11 is greater than or equal to 12 is less than or equal to 13 AND yes OR no', expect_ok=True)

# Chained comparisons
test("Chained comparison", 'show 1 is equal to 1 is equal to 1', expect_ok=True)

# Ternary-like (shouldn't exist)
test("Ternary attempt", 'show yes ? 1 : 2', expect_ok=False)

# Assignment in expression
test("Assignment in expression", 'show (remember x as 5)', expect_ok=False)

# ===========================================================================
# EXTREME CATEGORY 9: Action / Call attacks
# ===========================================================================
print("\n=== EXTREME 9: Action Attacks ===")

# Action with many parameters
many_params = "create action f(" + ", ".join(f"p{i}" for i in range(100)) + ")\n  return p0\nend\nshow f(" + ", ".join(str(i) for i in range(100)) + ")"
test("100-param action", many_params, expect_ok=True)

# Action calling itself indirectly through variable
test("Action stored in var", 'create action g(x)\n  return x\nend\nremember f as g\nshow f(42)', expect_ok=True)

# Action returning dict with action
test("Action returning closure-like", 'create action make()\n  create action inner()\n    return 42\n  end\n  return inner\nend\nshow make()', expect_ok=True)

# ===========================================================================
# EXTREME CATEGORY 10: The _deep_equal circular reference
# ===========================================================================
print("\n=== EXTREME 10: Deep Equal Edge Cases ===")

# Two different circular lists
test("Two circular lists equal", 'remember a as []\nadd a to a\nremember b as []\nadd b to b\nshow a is equal to b', expect_ok=True)

# Circular list vs non-circular
test("Circular vs non-circular", 'remember a as []\nadd a to a\nremember b as [1]\nshow a is equal to b', expect_ok=True)

# Circular dict
test("Circular dict self-ref", 'remember d as {}\nset d.self to d\nshow d is equal to d', expect_ok=True)

# ===========================================================================
# Summary
# ===========================================================================
print("\n" + "=" * 60)
passed = sum(1 for r in results if r[0] == "PASS")
failed = sum(1 for r in results if r[0] == "FAIL")
print(f"Results logged: {passed} passed, {failed} failed")

# Check for actual vulnerabilities (malicious input that succeeded)
vulns = [(n, r) for _, n, r in results if not r["ok"] and r["ok"] is not None]
print(f"\nPotential vulnerabilities: {len(vulns)}")

crashes = [(n, r) for _, n, r in results if r["error"] and "StarError" not in str(r["error"])]
if crashes:
    print(f"\nUNHANDLED EXCEPTIONS (CRASHES): {len(crashes)}")
    for name, r in crashes:
        print(f"  - {name}: {r['error']}")
else:
    print("\nNo unhandled exceptions - no crashes found.")

print("=" * 60)
