# STAR Language Reference

STAR is a small, independent programming language with an English-like syntax.
The interpreter is written in Python; STAR programs are parsed and executed as
STAR, never as Python code.

## Variables and values

Values are integers, floating-point numbers, strings, booleans (`yes`/`no`),
and `nothing`.

```star
remember score as 10
remember player_name as "Alex"
remember alive as yes
remember nothing_value as nothing
```

Strings support `$name` interpolation for a simple variable and
`${expression}` for any STAR expression. Interpolated values are formatted as
STAR values; they are never evaluated as Python code:

```star
remember name as "STAR"
remember version as 1
show "Language: $name v$version"
show "Next version: ${version + 1}"
```

## Arithmetic

```star
set total to score + 5
set half to score / 2
set doubled to score * 2
set remainder to score % 3
```

## Conditionals

```star
if score is greater than or equal to 10 AND alive
    show "Still in the game"
otherwise
    show "Game over"
end
```

## Loops

```star
repeat (3) times
    show "Again"
end

repeat while score is less than 20
    change score by 1
end

repeat until score is equal to 20
    change score by 1
end
```

Loop control — `continue repeating` skips to the next iteration; `stop repeating`
exits the innermost loop:

```star
repeat while yes
    show "Type 'quit' to exit"
    remember choice as console.ask("> ")
    if choice is equal to "quit"
        stop repeating
    end
end
```

## Actions

```star
create action greet(name)
    show "Hello, " + name
end

do greet("STAR")

create action double(value)
    return value * 2
end

remember answer as double(21)
show answer
```

Optional parameters use `as` to specify a default value:

```star
create action power(base, exponent as 2)
    remember result as 1
    repeat (exponent) times
        change result to result * base
    end
    return result
end

show power(2)        ; 4  (exponent defaults to 2)
show power(2, 3)     ; 8
```

## Collections

Lists and dictionaries can contain any STAR value, including nested collections.

```star
remember inventory as ["sword", "shield", "potion"]
remember player as {
    name: "Alex"
    health: 100
    inventory: ["sword", {"potion": 2}]
}

show inventory at 0
show player.name
```

Add, remove, and update collection items:

```star
add "map" to inventory
remove "shield" from inventory
change inventory at 0 to "bow"
change player.health to 90
```

Iterate over collections:

```star
repeat for each item in inventory
    show item
end
```

## Modules

Import another STAR file with a quoted relative path and a namespace alias:

```star
use "modules/math.st" as math
show math.square(5)
```

## Standard library

```star
use math as m
use text as t
show m.square(5)
show t.uppercase("star")
```

## Errors and debugging

```star
try
    show 10 / 0
handle error as problem
    show problem.message
    show problem.line
end
```

`star debug FILE.st` traces each executed statement; `star run FILE.st --trace`
enables tracing alongside normal execution.
