# STAR Language 1.0 Language Specification

## Grammar (EBNF)

The following is a high-level implemented grammar. Keywords are
case-insensitive; identifiers are case-sensitive.

```ebnf
program       ::= statement* EOF ;
statement     ::= variable | assignment | output | if | repeat | action |
                  call | return | try | import ;
variable      ::= "remember" identifier "as" expression ;
assignment    ::= ("set" target "to" expression)
                | ("change" target ("to" | "by") expression) ;
target        ::= identifier collection_suffix* ;
output        ::= "show" expression ;
if            ::= "if" expression ("otherwise" statement*)? "end" ;
repeat        ::= fixed_repeat | while_repeat | until_repeat | for_each ;
fixed_repeat  ::= ("repeat" "("? integer ")"? "times") statement* "end" ;
while_repeat  ::= "repeat" "while" expression statement* "end" ;
until_repeat  ::= "repeat" "until" expression statement* "end" ;
for_each      ::= "repeat" "for" "each" identifier "in" expression
                  statement* "end" ;
action        ::= "create" "action" identifier "(" parameters? ")"
                  statement* "end" ;
parameters    ::= parameter ("," parameter)* ;
parameter     ::= identifier ("as" expression)? ;
call          ::= "do" call_expression ;
return        ::= "return" expression? ;
try           ::= "try" statement* "handle" "error" "as" identifier
                  statement* "end" ;
import        ::= "use" ("host" identifier | string | identifier) "as" identifier ;
expression    ::= or_expression ;
or_expression ::= and_expression ("OR" and_expression)* ;
and_expression::= comparison ("AND" comparison)* ;
comparison    ::= additive (comparison_phrase additive)? ;
comparison_phrase
              ::= "is equal to" | "is not equal to"
                | "is greater than" | "is less than"
                | "is greater than or equal to"
                | "is less than or equal to" ;
additive      ::= multiplicative (("+" | "-") multiplicative)* ;
multiplicative::= unary (("*" | "/" | "%") unary)* ;
unary         ::= ("+" | "-" | "NOT") unary
                | primary ;
primary       ::= integer | float | string | "yes" | "no" | "nothing"
                | identifier | list | dictionary | call_expression
                | "(" expression ")" ;
collection_suffix
              ::= "." identifier | "at" expression
                | "[" expression "]" ;
```

This specification describes the implemented STAR interpreter. Keywords are case-insensitive; identifiers are case-sensitive. Identifiers start with a letter or underscore and continue with letters, digits, or underscores. Programs use UTF-8. Statements end at a newline; indentation is optional except that `star fmt` emits four-space block indentation. `#` comments continue to end of line.

## Values and variables

The value types are integer, floating-point number, string, boolean, nothing, list, and dictionary. Booleans are `yes` and `no`; the nothing value is `nothing`. Strings use single or double quotes and support `\\`, `\"`, `\'`, `\n`, `\r`, and `\t` escapes.

```star
remember score as 10
remember player_name as "Alex"
remember ready as yes
remember absent as nothing
set score to 20
change score by 1
```

`remember` declares once in the current environment. `set` and `change` update existing variables. Arithmetic `change name by amount` requires numeric values. A `change target to value` or `set target to value` updates an existing collection element.
`change collection_target by amount` reads and updates an existing collection element, evaluating its target once.

Scope is lexical: the top-level program and each imported module have separate environments. Each action call gets a local environment parented by its definition environment; it can read and update visible outer variables. Actions can recursively call themselves. `repeat for each` creates an iteration-local name, and a `handle error` block receives its error variable in a handler-local environment. `if` and ordinary repeat bodies execute in their enclosing environment, preserving v0.x behavior.

## Expressions and operators

Parentheses group expressions. Precedence, high to low:

1. Function calls, property access, indexing, unary `+`, unary `-`, and `NOT`
2. `*`, `/`, `%`
3. `+`, `-`
4. `is equal to`, `is not equal to`, `is greater than`, `is less than`, `is greater than or equal to`, `is less than or equal to`
5. `AND`
6. `OR`

Logical operators require booleans and short-circuit. Conditions in `if`, `repeat while`, and `repeat until` must evaluate to booleans. Arithmetic operators require numbers, except `+` also concatenates two strings. Division returns a floating-point number. Ordered comparisons require numbers. Equality requires the same type; lists and dictionaries compare recursively by value, with strict type equality for nested items.

Strings support `${expression}` interpolation. The expression is parsed as STAR and formatted as a STAR value; interpolation is not source-code evaluation.

## Conditions

```star
if score is greater than or equal to 50 AND ready
show "Passed"
otherwise
show "Try again"
end
```

## Repetition

```star
repeat 3 times
show "fixed"
end

repeat while score is less than 10
change score by 1
end

repeat until score is equal to 10
change score by 1
end

repeat for each item in inventory
show item
end
```

Fixed counts are non-negative integers. Collection iteration visits list values or dictionary keys in insertion order, over a snapshot. Nested loops are supported. `continue repeating` skips the remainder of the current iteration; `stop repeating` exits the innermost loop. Both are runtime errors outside a loop. A configurable execution-step limit prevents runaway programs.

## Actions

Parameters are positional. Optional parameters use `as` defaults, after all required parameters. Defaults are evaluated at call time from left to right, with earlier parameters in scope.

```star
create action greet(name as "World", greeting as "Hello")
return "${greeting}, ${name}!"
end

show greet()
show greet("STAR")
```

Actions without a `return` produce `nothing`. Bare `return` also returns `nothing`. Actions can be invoked in expressions or as statements with `do`.

## Collections

```star
remember items as ["sword", "shield"]
remember player as {
name: "Alex"
health: 100
}
show items at 0
show player.name
change player.health to 90
add "potion" to items
remove "shield" from items
```

Lists use zero-based non-negative integer indices and support both `value at index` and `value[index]`. Dictionary keys are strings; use dot access for identifier keys or string-key brackets. Updating a missing item/key is an error. Collection literals create fresh objects; assigning a collection variable aliases the same mutable object. Collections may refer to themselves through mutation; display and interpolation use `<cycle>` for circular references, while JSON encoding reports a STAR error. Nesting is subject to available memory and interpreter recursion limits.

Floating-point values must be finite. Integers are limited to 13,280 bits (about 4,000 decimal digits). Numeric literals or operations outside these supported ranges produce source-located STAR errors.

## Modules

```star
use "lib/math_tools.st" as tools
show tools.square(5)

use math as m
show m.abs(-5)

use host engine as game
show game.score()
```

File imports are relative to the importing file and must resolve inside the entry program's directory. Only `.st` files are importable. Successfully loaded files are cached. Circular imports, unknown files, and path escapes fail with STAR errors. Standard library names are `math`, `random`, `text`, `json`, `files`, `time`, `collections`, and `console`. `console.ask(prompt?)` reads one line of terminal input. `host` imports require an embedding application configured with `HostAPI`.

## Error handling

```star
try
show 10 / 0
handle error as problem
show problem.message
show problem.line
end
```

Handlers catch runtime STAR errors, not syntax errors or interpreter control flow. The handler value is a dictionary containing `kind`, `message`, `line`, `column`, and `stack`. Unhandled errors are source-located; calls add action frames. Normal run mode prints concise STAR errors, while `star debug` traces statements and visible variable values and displays action frames.

## Runtime and security limits

There are no Python `eval`/`exec` execution paths. Standard-library file paths must remain under the entry program directory; reads and writes are capped at 10 MiB. `time.wait` accepts 0–60 seconds. The interpreter limits statement and loop steps (default 100,000, configurable by `--max-steps`) and action nesting (200). Host functions are explicitly registered and receive copied STAR values, not interpreter environments or arbitrary host objects.
