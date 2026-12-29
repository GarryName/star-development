; STAR Language Functions Demo
; Demonstrates: function definitions, parameters, returns, recursion, closures

show "=== STAR Functions Demo ==="
show ""

; Basic function with parameters and return
create action greet(name)
    return "Hello, " + name + "!"
end

show "Basic function:"
show greet("World")
show greet("STAR")
show ""

; Function with multiple parameters
create action add(a, b)
    return a + b
end

show "Multiple parameters:"
show "add(5, 3) = " + add(5, 3)
show ""

; Function with optional parameters (defaults)
create action power(base, exponent as 2)
    remember result as 1
    repeat (exponent) times
        change result to result * base
    end
    return result
end

show "Optional parameters:"
show "power(2) = " + power(2)        ; 2^2 = 4
show "power(2, 3) = " + power(2, 3)  ; 2^3 = 8
show "power(5, 1) = " + power(5, 1)  ; 5^1 = 5
show ""

; Function modifying global variable
remember counter as 0

create action increment()
    change counter by 1
    return counter
end

show "Global variable modification:"
show "increment() = " + increment()
show "increment() = " + increment()
show "increment() = " + increment()
show "counter = " + counter
show ""

; Recursion - factorial
create action factorial(n)
    if n is less than or equal to 1
        return 1
    otherwise
        return n * factorial(n - 1)
    end
end

show "Recursion (factorial):"
show "factorial(5) = " + factorial(5)
show "factorial(0) = " + factorial(0)
show ""

; Recursion - fibonacci
create action fibonacci(n)
    if n is less than or equal to 1
        return n
    otherwise
        return fibonacci(n - 1) + fibonacci(n - 2)
    end
end

show "Recursion (fibonacci):"
repeat for each i in [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    show "fib(" + i + ") = " + fibonacci(i)
end
show ""

; Manual map/filter using loops
use text as t

show "Manual map/filter with loops:"
remember numbers as [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
remember squared as []
remember evens as []

repeat for each n in numbers
    add n * n to squared
end

repeat for each n in numbers
    if n % 2 is equal to 0
        add n to evens
    end
end

create action join_list(list)
    remember result as ""
    remember first as yes
    repeat for each item in list
        if first
            set first to no
        otherwise
            change result to result + ", "
        end
        change result to result + item
    end
    return result
end

show "Original: " + join_list(numbers)
show "Squared: " + join_list(squared)
show "Evens: " + join_list(evens)
show ""

; Function as statement with do
create action announce(message)
    show "ANNOUNCEMENT: " + message
end

show "Function as statement (do):"
do announce("STAR Language is awesome!")
do announce("Functions work great!")
show ""

show "=== Functions Demo Complete ==="