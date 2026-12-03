# STAR Language

STAR is case-sensitive for identifiers and case-insensitive for keywords and
comparison phrases. One statement is normally written per line. Comments begin
with `#`.

## First program

```star
show "Hello, STAR!"
```

Run it with:

```powershell
star hello.st
```

## Variables

```star
remember score as 0
remember name as "Alex"
remember alive as true
set score to 100
change score by 10
```

## Data types

STAR supports integers, finite floating-point numbers, strings, booleans,
`null`, lists and dictionaries.

## Expressions

```star
remember total as 10 + 20
remember result as 100 / 5
remember doubled as (5 + 5) * 2
```

Operators include `+`, `-`, `*`, `/`, `%`, unary signs and parentheses.

## Conditions

```star
if score is greater than 50
show "Passed"
otherwise
show "Try again"
end
```

Supported comparisons are `is equal to`, `is not equal to`, `is greater than`,
`is less than`, `is greater than or equal to` and `is less than or equal to`.
Logical operators are `AND`, `OR` and `NOT`.

## Loops

```star
repeat (3) times
show "Again"
end

repeat while score is less than 100
change score by 10
end

repeat until score is equal to 100
change score by 10
end
```

## Actions

```star
create action greet(name)
show "Hello, " + name
end

do greet("Alex")

create action square(value)
return value * value
end

remember answer as square(12)
```

Actions may have parameters and return values. Execution is bounded by the
interpreter step limit.

## Collections

```star
remember inventory as ["sword", "shield"]
remember player as {name: "Alex", health: 100}
change inventory at 0 to "bow"
change player.health to 90
add "map" to inventory

repeat for each item in inventory
show item
end
```
