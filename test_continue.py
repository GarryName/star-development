from star_language.interpreter import Interpreter
from star_language.parser import parse

# Test continue
print("=== continue ===")
program = parse("repeat 5 times\nshow \"iter\"\ncontinue repeating\nshow \"skipped\"\nend\nshow \"done\"\n")
Interpreter().execute(program)

# Test break in for_range
print("=== break in for_range ===")
program = parse("repeat for x from 1 to 10\nshow x\nif x is equal to 3\nbreak repeating\nend\nend\nshow \"after break\"\n")
Interpreter().execute(program)

# Test continue in for_range
print("=== continue in for_range ===")
program = parse("repeat for x from 1 to 5\nif x is equal to 3\ncontinue repeating\nend\nshow x\nend\nshow \"done\"\n")
Interpreter().execute(program)

print("All extra tests passed!")
