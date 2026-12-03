# Standard library

Import modules explicitly:

```star
use math as m
use text as t
use random as r
use json as j
use files as f
use time as tm
use collections as c
use console as console
```

## Return and error rules

All standard-library calls validate argument counts and types at the source
call location. Invalid values raise a source-located STAR runtime error.
The examples below assume an active interpreter and avoid random/time-dependent
output except where behaviour is explicitly nondeterministic.

## math

| Name | Signature | Required | Optional | Accepted types | Returns |
|---|---|---|---|---|---|
| `math.abs` | `abs(number)` | number | — | integer or float | same numeric family |
| `math.round` | `round(number, places?)` | number | integer places, default 0 | integer/float and integer | integer or float |
| `math.floor` | `floor(number)` | number | — | integer/finite float | integer |
| `math.ceiling` | `ceiling(number)` | number | — | integer/finite float | integer |
| `math.square` | `square(number)` | number | — | integer/finite float | number |
| `math.min` | `min(number, ...)` | at least one number | additional numbers | integers/floats | number |
| `math.max` | `max(number, ...)` | at least one number | additional numbers | integers/floats | number |

```star
use math as math
show math.abs(-12)
show math.round(3.14159, 2)
show math.floor(3.9)
show math.ceiling(3.1)
show math.square(9)
show math.min(4, 2, 8)
show math.max(4, 2, 8)
```

Output: `12`, `3.14`, `3`, `4`, `81`, `2`, `8`.

## random

| Name | Signature | Required | Returns | Notes |
|---|---|---|---|---|
| `random.integer` | `integer(low, high)` | two integers | integer | Bounds are inclusive |
| `random.decimal` | `decimal()` | none | float | From 0 inclusive to less than 1 |
| `random.choice` | `choice(list)` | non-empty list | matching STAR value | The input is not modified |
| `random.shuffle` | `shuffle(list)` | list | list | Returns a shuffled copy |

```star
use random as random
show random.choice(["rock", "paper", "scissors"])
show random.integer(1, 6)
show random.shuffle([1, 2, 3])
```

Exact random values are nondeterministic. `low` must not exceed `high`;
`choice` rejects an empty list.

## text

| Name | Signature | Accepted | Returns |
|---|---|---|---|
| `text.length` | `length(value)` | string, list or dictionary | integer |
| `text.uppercase` | `uppercase(text)` | string | string |
| `text.lowercase` | `lowercase(text)` | string | string |
| `text.contains` | `contains(container, value)` | string/list/dictionary plus compatible value | boolean |
| `text.replace` | `replace(text, old, new)` | three strings | string |
| `text.split` | `split(text, separator)` | two strings; separator non-empty | list |
| `text.join` | `join(separator, list)` | string and list of strings | string |

```star
use text as text
show text.length("STAR")
show text.uppercase("hello")
show text.lowercase("STAR")
show text.contains("Hello", "ell")
show text.replace("banana", "a", "o")
show text.split("a,b,c", ",")
show text.join("-", ["red", "green"])
```

## json

| Name | Signature | Accepted | Returns |
|---|---|---|---|
| `json.parse` | `parse(text)` | JSON text string | STAR value |
| `json.encode` | `encode(value)` | JSON-compatible STAR value | compact UTF-8 JSON text |

```star
use json as json
remember data as json.parse("{\"name\":\"Alex\",\"health\":100}")
show data.name
show json.encode(["map", 2, true, null])
```

`json.parse` rejects non-finite JSON constants and reports line/column.
`json.encode` rejects unsupported values, circular lists/dictionaries and
values that cannot be represented by JSON.

## files

All file functions use paths relative to the entry STAR program directory.
Absolute paths and escaping paths are rejected. Secret/metadata names and
private-key suffixes are blocked. Reads and writes are limited to 10 MiB.

| Name | Signature | Returns |
|---|---|---|
| `files.exists` | `exists(path)` | boolean |
| `files.read` | `read(path)` | UTF-8 string |
| `files.write` | `write(path, text)` | `null` |
| `files.create_folder` | `create_folder(path)` | `null` |
| `files.list` | `list(path)` | sorted list of visible names |

```star
use files as files
do files.create_folder("save")
do files.write("save/player.txt", "Alex")
show files.read("save/player.txt")
show files.exists("save/player.txt")
show files.list("save")
```

The write example creates a project-relative `save/player.txt` file.
`files.list` filters blocked secret/metadata names and private-key suffixes.

## time

| Name | Signature | Returns |
|---|---|---|
| `time.current_time` | `current_time()` | local `HH:MM:SS` text |
| `time.date` | `date()` | local `YYYY-MM-DD` text |
| `time.wait` | `wait(seconds)` | `null` |

`time.wait` accepts 0 through 60 seconds and rejects negative or larger values.

```star
use time as time
show time.date()
show time.current_time()
do time.wait(0.01)
```

## collections

| Name | Signature | Returns |
|---|---|---|
| `collections.sort` | `sort(list)` | sorted copy |
| `collections.find` | `find(list, value)` | first zero-based index or `-1` |
| `collections.contains` | `contains(list, value)` | boolean |
| `collections.first` | `first(list)` | first item |
| `collections.last` | `last(list)` | last item |

`collections.sort` requires a list containing only integers/floats or only
strings, and homogeneous items at the same level. Empty lists are allowed.
`first` and `last` reject empty lists.

```star
use collections as collections
show collections.sort([3, 1, 2])
show collections.find(["a", "b", "a"], "a")
show collections.contains(["a", "b"], "b")
show collections.first([10, 20])
show collections.last([10, 20])
```

## console

| Name | Signature | Returns |
|---|---|---|
| `console.ask` | `ask(prompt?)` | one line of terminal input as text |

```star
use console as console
remember name as console.ask("Name: ")
show "Hello, " + name
```

## math

- `abs(value)` — absolute number.
- `round(value, digits?)` — rounded number.
- `floor(value)` — greatest integer not greater than value.
- `ceiling(value)` — least integer not less than value.
- `square(value)` — value multiplied by itself.
- `min(...values)` — smallest numeric value.
- `max(...values)` — largest numeric value.

## random

- `integer(low, high)` — inclusive integer.
- `decimal()` — random decimal from 0 inclusive to 1 exclusive.
- `choice(list)` — random item.
- `shuffle(list)` — shuffled copy.

## text

- `length(value)` — string/list/dictionary length.
- `uppercase(value)`, `lowercase(value)`.
- `contains(container, item)`.
- `replace(value, old, new)`.
- `split(value, separator)`.
- `join(separator, values)`.

## json

Inspect `star_language/stdlib.py` for exported behavior, or run `star docs`.
