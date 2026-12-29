; STAR Language Basics Demo
; Demonstrates: variables, arithmetic, conditionals, loops, output

show "=== STAR Language Basics ==="
show ""

; Variables
remember name as "STAR"
remember version as 1
remember pi as 3.14159
remember is_awesome as yes
remember empty as nothing

show "Variables:"
show "  name = ${name}"
show "  version = ${version}"
show "  pi = ${pi}"
show "  is_awesome = ${is_awesome}"
show "  empty = ${empty}"
show ""

; Arithmetic
remember a as 10
remember b as 3
show "Arithmetic (a=10, b=3):"
show "  a + b = " + (a + b)
show "  a - b = " + (a - b)
show "  a * b = " + (a * b)
show "  a / b = " + (a / b)
show "  a % b = " + (a % b)
show "  -a = " + (-a)
show ""

; Conditionals
remember score as 85
if score is greater than or equal to 90
    show "Grade: A"
otherwise
    if score is greater than or equal to 80
        show "Grade: B"
    otherwise
        if score is greater than or equal to 70
            show "Grade: C"
        otherwise
            show "Grade: F"
        end
    end
end
show ""

; Loops
show "Fixed loop (3 times):"
repeat (3) times
    show "  Iteration"
end
show ""

remember count as 0
show "While loop (count to 3):"
repeat while count is less than 3
    change count by 1
    show "  Count: " + count
end
show ""

remember n as 0
show "Until loop (until 3):"
repeat until n is equal to 3
    change n by 1
    show "  n = " + n
end
show ""

show "=== Basics Complete ==="