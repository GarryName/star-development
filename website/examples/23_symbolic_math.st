; Project 23: Symbolic Math System
; Expression trees, simplification, evaluation, substitution, and symbolic
; differentiation with product, quotient, and integer-power rules.

use math as m
use text as t

; --- Test harness ---
remember tests_run as 0
remember failures as []

create action check(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

; --- Expression constructors ---
create action number(value)
    return {kind: "number", value: value}
end

create action variable(name)
    return {kind: "variable", name: name}
end

create action binary(op, left, right)
    return {kind: "binary", op: op, left: left, right: right}
end

create action unary(op, child)
    return {kind: "unary", op: op, child: child}
end

create action power(base, exponent)
    return binary("^", base, exponent)
end

; --- Expression evaluation ---
create action evaluate(expr, env)
    if expr.kind is equal to "number"
        return expr.value
    end
    if expr.kind is equal to "variable"
        return env[expr.name]
    end
    if expr.kind is equal to "unary"
        remember child_value as evaluate(expr.child, env)
        if expr.op is equal to "-"
            return 0 - child_value
        end
        return nothing
    end
    if expr.kind is equal to "binary"
        remember left_value as evaluate(expr.left, env)
        remember right_value as evaluate(expr.right, env)
        if expr.op is equal to "+"
            return left_value + right_value
        end
        if expr.op is equal to "-"
            return left_value - right_value
        end
        if expr.op is equal to "*"
            return left_value * right_value
        end
        if expr.op is equal to "/"
            if right_value is equal to 0
                return nothing
            end
            return left_value / right_value
        end
        if expr.op is equal to "^"
            return m.pow(left_value, right_value)
        end
    end
    return nothing
end

; --- Simplification ---
create action simplify(expr)
    if expr.kind is equal to "number" or expr.kind is equal to "variable"
        return expr
    end
    if expr.kind is equal to "unary"
        remember child as simplify(expr.child)
        if expr.op is equal to "-"
            if child.kind is equal to "number"
                return number(0 - child.value)
            end
            if child.kind is equal to "unary" and child.op is equal to "-"
                return child.child
            end
            return unary("-", child)
        end
        return unary(expr.op, child)
    end
    if expr.kind is equal to "binary"
        remember left as simplify(expr.left)
        remember right as simplify(expr.right)
        remember op as expr.op
        if left.kind is equal to "number" and right.kind is equal to "number"
            if op is equal to "+"
                return number(left.value + right.value)
            end
            if op is equal to "-"
                return number(left.value - right.value)
            end
            if op is equal to "*"
                return number(left.value * right.value)
            end
            if op is equal to "/" and right.value is not equal to 0
                return number(left.value / right.value)
            end
            if op is equal to "^"
                return number(m.pow(left.value, right.value))
            end
        end
        if op is equal to "+"
            if right.kind is equal to "number" and right.value is equal to 0
                return left
            end
            if left.kind is equal to "number" and left.value is equal to 0
                return right
            end
        end
        if op is equal to "-"
            if right.kind is equal to "number" and right.value is equal to 0
                return left
            end
            if left is equal to right
                return number(0)
            end
        end
        if op is equal to "*"
            if left.kind is equal to "number" and left.value is equal to 0
                return number(0)
            end
            if right.kind is equal to "number" and right.value is equal to 0
                return number(0)
            end
            if left.kind is equal to "number" and left.value is equal to 1
                return right
            end
            if right.kind is equal to "number" and right.value is equal to 1
                return left
            end
        end
        if op is equal to "/"
            if left.kind is equal to "number" and left.value is equal to 0 and right.kind is not equal to "number"
                return number(0)
            end
            if right.kind is equal to "number" and right.value is equal to 1
                return left
            end
        end
        if op is equal to "^"
            if right.kind is equal to "number" and right.value is equal to 0
                return number(1)
            end
            if right.kind is equal to "number" and right.value is equal to 1
                return left
            end
            if left.kind is equal to "number" and left.value is equal to 1
                return number(1)
            end
        end
        return binary(op, left, right)
    end
    return expr
end

; --- Symbolic derivative ---
create action differentiate(expr, with_respect_to)
    if expr.kind is equal to "number"
        return number(0)
    end
    if expr.kind is equal to "variable"
        if expr.name is equal to with_respect_to
            return number(1)
        end
        return number(0)
    end
    if expr.kind is equal to "unary"
        if expr.op is equal to "-"
            return unary("-", differentiate(expr.child, with_respect_to))
        end
        return number(0)
    end
    if expr.kind is equal to "binary"
        remember u as expr.left
        remember v as expr.right
        remember du as differentiate(u, with_respect_to)
        remember dv as differentiate(v, with_respect_to)
        if expr.op is equal to "+"
            return simplify(binary("+", du, dv))
        end
        if expr.op is equal to "-"
            return simplify(binary("-", du, dv))
        end
        if expr.op is equal to "*"
            return simplify(binary("+", binary("*", du, v), binary("*", u, dv)))
        end
        if expr.op is equal to "/"
            remember numerator as binary("-", binary("*", du, v), binary("*", u, dv))
            remember denominator as power(v, number(2))
            return simplify(binary("/", numerator, denominator))
        end
        if expr.op is equal to "^"
            if v.kind is equal to "number"
                remember n as v.value
                remember coefficient as number(n)
                remember lowered_power as power(u, number(n - 1))
                remember product as binary("*", coefficient, lowered_power)
                return simplify(binary("*", product, du))
            end
        end
    end
    return number(0)
end

; --- Substitution ---
create action substitute(expr, target, replacement)
    if expr.kind is equal to "number"
        return expr
    end
    if expr.kind is equal to "variable"
        if expr.name is equal to target
            return replacement
        end
        return expr
    end
    if expr.kind is equal to "unary"
        return simplify(unary(expr.op, substitute(expr.child, target, replacement)))
    end
    if expr.kind is equal to "binary"
        remember new_left as substitute(expr.left, target, replacement)
        remember new_right as substitute(expr.right, target, replacement)
        return simplify(binary(expr.op, new_left, new_right))
    end
    return expr
end

; --- Pretty printer ---
create action format_expr(expr)
    if expr.kind is equal to "number"
        return "${expr.value}"
    end
    if expr.kind is equal to "variable"
        return expr.name
    end
    if expr.kind is equal to "unary"
        return "(-${format_expr(expr.child)})"
    end
    if expr.kind is equal to "binary"
        return "(${format_expr(expr.left)} ${expr.op} ${format_expr(expr.right)})"
    end
    return "?"
end

; --- Polynomial coefficient collection for a variable ---
; Supports linear expressions made from +, -, unary -, and multiplication by constants.
create action linear_coefficient(expr, target)
    if expr.kind is equal to "number"
        return 0
    end
    if expr.kind is equal to "variable"
        if expr.name is equal to target
            return 1
        end
        return 0
    end
    if expr.kind is equal to "unary"
        return 0 - linear_coefficient(expr.child, target)
    end
    if expr.kind is equal to "binary"
        if expr.op is equal to "+"
            return linear_coefficient(expr.left, target) + linear_coefficient(expr.right, target)
        end
        if expr.op is equal to "-"
            return linear_coefficient(expr.left, target) - linear_coefficient(expr.right, target)
        end
        if expr.op is equal to "*"
            if expr.left.kind is equal to "number"
                return expr.left.value * linear_coefficient(expr.right, target)
            end
            if expr.right.kind is equal to "number"
                return expr.right.value * linear_coefficient(expr.left, target)
            end
        end
    end
    return 0
end

; --- Tests ---
show "=== PROJECT 23: SYMBOLIC MATH SYSTEM ==="

; Test 1: AST constructors
show "Test 1: Expression constructors"
remember x as variable("x")
remember y as variable("y")
remember three as number(3)
remember expr1 as binary("+", x, three)
do check(expr1.kind is equal to "binary", "binary node kind")
do check(expr1.left.name is equal to "x", "left variable retained")
do check(expr1.right.value is equal to 3, "right constant retained")

; Test 2: Numeric evaluation
show "Test 2: Numeric evaluation"
remember env1 as {x: 5, y: 2}
remember eval1 as evaluate(binary("+", x, three), env1)
do check(eval1 is equal to 8, "x + 3 evaluates")
remember eval2 as evaluate(binary("*", binary("+", x, number(2)), y), env1)
do check(eval2 is equal to 14, "nested expression evaluates")
remember eval3 as evaluate(power(x, number(3)), env1)
do check(eval3 is equal to 125, "integer power evaluates")
remember eval4 as evaluate(binary("/", x, number(0)), env1)
do check(eval4 is equal to nothing, "division by zero returns nothing")

; Test 3: Constant folding
show "Test 3: Constant folding"
remember folded1 as simplify(binary("+", number(2), number(3)))
do check(folded1.kind is equal to "number" and folded1.value is equal to 5, "addition folds")
remember folded2 as simplify(binary("*", binary("+", number(2), number(3)), number(4)))
do check(folded2.value is equal to 20, "nested constants fold")
remember folded3 as simplify(binary("^", number(2), number(5)))
do check(folded3.value is equal to 32, "power folds")

; Test 4: Additive and multiplicative identities
show "Test 4: Algebraic identities"
remember id1 as simplify(binary("+", x, number(0)))
do check(id1 is equal to x, "x + 0 simplifies to x")
remember id2 as simplify(binary("*", number(1), x))
do check(id2 is equal to x, "1 * x simplifies to x")
remember id3 as simplify(binary("*", x, number(0)))
do check(id3.kind is equal to "number" and id3.value is equal to 0, "x * 0 simplifies to zero")
remember id4 as simplify(binary("^", x, number(1)))
do check(id4 is equal to x, "x ^ 1 simplifies to x")
remember id5 as simplify(binary("^", x, number(0)))
do check(id5.value is equal to 1, "x ^ 0 simplifies to one")

; Test 5: Cancellation and unary simplification
show "Test 5: Cancellation rules"
remember cancel1 as simplify(binary("-", x, x))
do check(cancel1.kind is equal to "number" and cancel1.value is equal to 0, "x - x simplifies to zero")
remember neg1 as simplify(unary("-", number(7)))
do check(neg1.value is equal to -7, "constant negation folds")
remember neg2 as simplify(unary("-", unary("-", x)))
do check(neg2 is equal to x, "double negation cancels")

; Test 6: Differentiation of constants and variables
show "Test 6: Basic derivatives"
remember dx1 as differentiate(number(9), "x")
do check(dx1.value is equal to 0, "derivative of constant is zero")
remember dx2 as differentiate(x, "x")
do check(dx2.value is equal to 1, "d/dx x is one")
remember dy1 as differentiate(y, "x")
do check(dy1.value is equal to 0, "d/dx y is zero")

; Test 7: Sum and difference rules
show "Test 7: Sum and difference derivatives"
remember sum_expr as binary("+", power(x, number(2)), binary("*", number(3), x))
remember sum_deriv as simplify(differentiate(sum_expr, "x"))
remember sum_value as evaluate(sum_deriv, {x: 4})
do check(sum_value is equal to 11, "d/dx (x^2 + 3x) at x=4 is 11")
remember diff_expr as binary("-", binary("*", number(5), x), number(2))
remember diff_deriv as simplify(differentiate(diff_expr, "x"))
do check(evaluate(diff_deriv, {x: 10}) is equal to 5, "d/dx (5x - 2) is 5")

; Test 8: Product rule
show "Test 8: Product rule"
remember product_expr as binary("*", x, y)
remember product_dx as differentiate(product_expr, "x")
remember product_val as evaluate(product_dx, {x: 3, y: 7})
do check(product_val is equal to 7, "d/dx (xy) = y")
remember square_expr as binary("*", x, x)
remember square_dx as simplify(differentiate(square_expr, "x"))
do check(evaluate(square_dx, {x: 6}) is equal to 12, "d/dx (x*x) = 2x")

; Test 9: Quotient rule
show "Test 9: Quotient rule"
remember quotient_expr as binary("/", x, y)
remember quotient_dx as differentiate(quotient_expr, "x")
remember quotient_val as evaluate(quotient_dx, {x: 6, y: 2})
do check(quotient_val is equal to 0.5, "d/dx (x/y) = 1/y")
remember quotient_dy as differentiate(quotient_expr, "y")
remember quotient_yval as evaluate(quotient_dy, {x: 6, y: 2})
do check(quotient_yval is equal to -1.5, "d/dy (x/y) = -x/y^2")

; Test 10: Power rule
show "Test 10: Power rule"
remember cubic as power(x, number(3))
remember cubic_dx as differentiate(cubic, "x")
remember cubic_val as evaluate(cubic_dx, {x: 2})
do check(cubic_val is equal to 12, "d/dx x^3 at x=2 is 12")
remember square_power as power(x, number(2))
remember square_power_dx as differentiate(square_power, "x")
do check(evaluate(square_power_dx, {x: 5}) is equal to 10, "d/dx x^2 at x=5 is 10")

; Test 11: Substitution
show "Test 11: Variable substitution"
remember subst_expr as binary("+", x, binary("*", number(2), y))
remember subst_result as substitute(subst_expr, "x", number(4))
do check(evaluate(subst_result, {y: 3}) is equal to 10, "substitute x=4")
remember subst_var as substitute(x, "x", y)
do check(subst_var is equal to y, "substitute variable with variable")
remember subst_other as substitute(y, "x", number(9))
do check(subst_other is equal to y, "unmatched variable unchanged")

; Test 12: Pretty printing
show "Test 12: Pretty printing"
remember pretty1 as format_expr(binary("+", x, number(3)))
do check(pretty1 is equal to "(x + 3)", "binary pretty print")
remember pretty2 as format_expr(unary("-", x))
do check(pretty2 is equal to "(-x)", "unary pretty print")
remember pretty3 as format_expr(power(x, number(2)))
do check(pretty3 is equal to "(x ^ 2)", "power pretty print")

; Test 13: Linear coefficient extraction
show "Test 13: Linear coefficient extraction"
remember linear_expr as binary("+", binary("*", number(4), x), binary("-", y, binary("*", number(2), x)))
do check(linear_coefficient(linear_expr, "x") is equal to 2, "collect x coefficient")
do check(linear_coefficient(linear_expr, "y") is equal to 1, "collect y coefficient")
remember constant_expr as binary("+", number(8), binary("*", number(3), x))
do check(linear_coefficient(constant_expr, "x") is equal to 3, "constant does not affect coefficient")

; Test 14: Simplification preserves evaluation
show "Test 14: Simplification preserves meaning"
remember complex_expr as binary("+", binary("*", binary("+", x, number(0)), number(1)), binary("-", number(4), number(4)))
remember simple_expr as simplify(complex_expr)
do check(evaluate(complex_expr, {x: 17}) is equal to evaluate(simple_expr, {x: 17}), "simplification preserves value")
do check(evaluate(simple_expr, {x: -3}) is equal to -3, "simplified expression remains evaluable")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} symbolic math assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end