; STAR Language Modules Demo
; Demonstrates: file imports, standard library imports, host imports, module scope

show "=== STAR Modules Demo ==="
show ""

; Create a module file for testing
use "modules/math_utils.st" as math_utils
use "modules/string_utils.st" as string_utils

show "--- File Imports ---"
show "math_utils.PI = ${math_utils.PI}"
show "math_utils.circle_area(5) = ${math_utils.circle_area(5)}"
show "math_utils.factorial(5) = ${math_utils.factorial(5)}"
show ""
show "string_utils.reverse(\"hello\") = ${string_utils.reverse(\"hello\")}"
show "string_utils.capitalize(\"hello world\") = ${string_utils.capitalize(\"hello world\")}"
show "string_utils.word_count(\"hello world how are you\") = ${string_utils.word_count(\"hello world how are you\")}"
show ""

; Standard library imports
show "--- Standard Library Imports ---"
use math as m
use random as r
use text as t
use json as j
use time as time
use collections as c

show "math.abs(-10) = ${m.abs(-10)}"
show "math.square(4) = ${m.square(4)}"
show "math.max(1, 5, 3, 9, 2) = ${m.max(1, 5, 3, 9, 2)}"
show ""

show "random.integer(1, 100) = ${r.integer(1, 100)}"
show "random.choice([\"a\", \"b\", \"c\"]) = ${r.choice([\"a\", \"b\", \"c\"])}"
show ""

show "text.uppercase(\"hello\") = ${t.uppercase(\"hello\")}"
show "text.join(\"-\", [\"a\", \"b\", \"c\"]) = ${t.join(\"-\", [\"a\", \"b\", \"c\"])}"
show ""

show "JSON encoding:"
remember data as {name: "STAR", version: 1, features: ["fast", "simple"]}
show "  encoded: ${j.encode(data)}"
show "  decoded name: ${j.parse(j.encode(data)).name}"
show ""

show "time.current_time() = ${time.current_time()}"
show "time.date() = ${time.date()}"
show ""

show "collections.sort([3, 1, 4, 1, 5]) = ${c.sort([3, 1, 4, 1, 5])}"
show "collections.find([\"a\", \"b\", \"c\"], \"b\") = ${c.find([\"a\", \"b\", \"c\"], \"b\")}"
show ""

; Module scope isolation
show "--- Module Scope Isolation ---"
use "modules/counter.st" as counter1
use "modules/counter.st" as counter2

show "counter1.increment() = ${counter1.increment()}"
show "counter1.increment() = ${counter1.increment()}"
show "counter2.increment() = ${counter2.increment()}"
show "counter1.increment() = ${counter1.increment()}"
show "  (Each import gets its own module instance with separate state)"
show ""

; Nested imports
show "--- Nested Imports ---"
use "modules/nested_api.st" as api
show "api.get_message() = ${api.get_message()}"
show "api.get_value() = ${api.get_value()}"
show ""

show "=== Modules Demo Complete ==="