from star_language.interpreter import Interpreter
from star_language.parser import parse

def run(source, label):
    print(f"=== {label} ===")
    program = parse(source)
    interp = Interpreter()
    interp.execute(program)
    print()

# Test scientific notation
run('show 1.5e10\nshow 1e-5\nshow 2E3\n', 'scientific notation')

# Test Unicode escapes
run('show "hello\u0041world"\n', 'unicode escape')

# Test string + number
run('show "value: " + 42\nshow 42 + " is the answer"\n', 'string + number')

# Test negative list indices
run('remember lst as [10, 20, 30]\nshow lst at -1\nshow lst at -2\n', 'negative indices')

# Test div with floats
run('show 7.5 div 2\n', 'div float')

# Test numeric dict keys
run('remember d as {1: "one", 2: "two"}\nshow d at 1\n', 'numeric dict keys')

# Test typeof/len
run('show typeof(42)\nshow typeof("hello")\nshow typeof([1,2,3])\nshow len("hello")\nshow len([1,2,3])\n', 'typeof/len')

# Test min/max/round
run('show min(3, 1, 2)\nshow max(3, 1, 2)\nshow round(3.7)\n', 'min/max/round')

# Test break/continue with limited loop
run('repeat 10 times\nshow "iter"\nbreak repeating\nend\nshow "after break"\n', 'break')

# Test range loop
run('repeat for x from 1 to 5\nshow x\nend\n', 'range loop')

# Test catch keyword
run('try\nshow "in try"\ncatch as e\nshow "caught error"\nend\nshow "after try"\n', 'catch keyword')

# Test set creates new variable - should still error (set requires declaration)
# This is expected behavior: set is for assignment, remember is for declaration

# Test scope isolation - local variable shadows global, does not leak
run('remember x as 10\ncreate action outer()\nremember x as 99\nshow x\nend\ndo outer()\nshow x\n', 'scope isolation')

# Test cross-type comparison
run('show 1 is equal to "1"\n', 'cross-type comparison')

print("All tests passed!")