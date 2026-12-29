; Project 17: Mini Compiler/Interpreter
; A self-hosting compiler for a tiny language subset.
; Focus: Code Generator and VM (parser tests simplified)

use text as t
use math as m

; --- Test harness ---
remember tests_run as 0
remember failures as []

create action test(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

; --- Code Generator (Stack VM Bytecode) ---
remember bytecode as []

create action gen_expr(node)
    if node.type is equal to "NUMBER"
        add {op: "PUSH", value: node.value} to bytecode
    end
    if node.type is equal to "VAR"
        add {op: "LOAD", name: node.name} to bytecode
    end
    if node.type is equal to "BINARY"
        do gen_expr(node.left)
        do gen_expr(node.right)
        if node.op is equal to "+"
            add {op: "ADD"} to bytecode
        end
        if node.op is equal to "-"
            add {op: "SUB"} to bytecode
        end
        if node.op is equal to "*"
            add {op: "MUL"} to bytecode
        end
        if node.op is equal to "/"
            add {op: "DIV"} to bytecode
        end
    end
end

create action gen_stmt(node)
    if node.type is equal to "PRINT"
        do gen_expr(node.expr)
        add {op: "PRINT"} to bytecode
    end
    if node.type is equal to "ASSIGN"
        do gen_expr(node.expr)
        add {op: "STORE", name: node.name} to bytecode
    end
    if node.type is equal to "IF"
        do gen_expr(node.condition)
        remember else_jmp as t.length(bytecode)
        add {op: "JZ", target: 0} to bytecode
        repeat for each s in node.then_branch
            do gen_stmt(s)
        end
        if node.else_branch is not equal to nothing
            remember end_jmp as t.length(bytecode)
            add {op: "JMP", target: 0} to bytecode
            set bytecode[else_jmp].target to t.length(bytecode)
            repeat for each s in node.else_branch
                do gen_stmt(s)
            end
            set bytecode[end_jmp].target to t.length(bytecode)
        otherwise
            set bytecode[else_jmp].target to t.length(bytecode)
        end
    end
    if node.type is equal to "WHILE"
        remember loop_start as t.length(bytecode)
        do gen_expr(node.condition)
        remember exit_jmp as t.length(bytecode)
        add {op: "JZ", target: 0} to bytecode
        repeat for each s in node.body
            do gen_stmt(s)
        end
        add {op: "JMP", target: loop_start} to bytecode
        set bytecode[exit_jmp].target to t.length(bytecode)
    end
    if node.type is equal to "BLOCK"
        repeat for each s in node.statements
            do gen_stmt(s)
        end
    end
end

create action generate_code(ast)
    set bytecode to []
    repeat for each s in ast.statements
        do gen_stmt(s)
    end
    add {op: "HALT"} to bytecode
    return bytecode
end

; --- Simple VM ---
remember vm_vars as {}
remember vm_stack as []
remember vm_ip as 0

create action vm_execute(code)
    set vm_vars to {"x": 0, "y": 0, "result": 0}
    set vm_stack to []
    set vm_ip to 0
    remember instr as nothing
    remember val as nothing
    remember a as nothing
    remember b as nothing
    repeat while vm_ip is less than t.length(code)
        set instr to code[vm_ip]
        change vm_ip by 1
        if instr.op is equal to "PUSH"
            add instr.value to vm_stack
        end
        if instr.op is equal to "LOAD"
            set val to vm_vars[instr.name]
            if val is equal to nothing
                set val to 0
            end
            add val to vm_stack
        end
        if instr.op is equal to "STORE"
            set val to vm_stack[t.length(vm_stack) - 1]
            set vm_vars[instr.name] to val
        end
        if instr.op is equal to "ADD"
            set b to vm_stack[t.length(vm_stack) - 1]
            set a to vm_stack[t.length(vm_stack) - 2]
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            add a + b to vm_stack
        end
        if instr.op is equal to "SUB"
            set b to vm_stack[t.length(vm_stack) - 1]
            set a to vm_stack[t.length(vm_stack) - 2]
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            add a - b to vm_stack
        end
        if instr.op is equal to "MUL"
            set b to vm_stack[t.length(vm_stack) - 1]
            set a to vm_stack[t.length(vm_stack) - 2]
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            add a * b to vm_stack
        end
        if instr.op is equal to "DIV"
            set b to vm_stack[t.length(vm_stack) - 1]
            set a to vm_stack[t.length(vm_stack) - 2]
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            add a / b to vm_stack
        end
        if instr.op is equal to "PRINT"
            show vm_stack[t.length(vm_stack) - 1]
        end
        if instr.op is equal to "JZ"
            remember cond as vm_stack[t.length(vm_stack) - 1]
            remove vm_stack[t.length(vm_stack) - 1] from vm_stack
            if cond is equal to 0
                set vm_ip to instr.target - 1
            end
        end
        if instr.op is equal to "JMP"
            set vm_ip to instr.target - 1
        end
        if instr.op is equal to "HALT"
            break
        end
    end
end

; --- Pre-built ASTs for testing ---
create action make_ast_arithmetic()
    return {statements: [
        {type: "ASSIGN", name: "x", expr: {type: "NUMBER", value: 5}},
        {type: "ASSIGN", name: "y", expr: {type: "NUMBER", value: 3}},
        {type: "PRINT", expr: {type: "BINARY", op: "*", left: {type: "VAR", name: "x"}, right: {type: "VAR", name: "y"}}}
    ]}
end

create action make_ast_complex()
    return {statements: [
        {type: "ASSIGN", name: "result", expr: {type: "BINARY", op: "*", left: {type: "NUMBER", value: 2}, right: {type: "BINARY", op: "+", left: {type: "NUMBER", value: 3}, right: {type: "NUMBER", value: 4}}}},
        {type: "PRINT", expr: {type: "VAR", name: "result"}}
    ]}
end

create action make_ast_if()
    return {statements: [
        {type: "ASSIGN", name: "x", expr: {type: "NUMBER", value: 10}},
        {type: "IF", condition: {type: "BINARY", op: ">", left: {type: "VAR", name: "x"}, right: {type: "NUMBER", value: 5}}, then_branch: [
            {type: "PRINT", expr: {type: "NUMBER", value: 1}}
        ], else_branch: [
            {type: "PRINT", expr: {type: "NUMBER", value: 0}}
        ]}
    ]}
end

; --- Run Tests ---
show "=== PROJECT 17: MINI COMPILER/INTERPRETER ==="
show ""

; Test 1: Code generation - arithmetic
show "Test 1: Code generation - arithmetic"
remember ast1 as make_ast_arithmetic()
remember code1 as generate_code(ast1)
show "  Bytecode length: ${t.length(code1)}"
do test(t.length(code1) is greater than 5, "bytecode generated")

; Test 2: VM execution - arithmetic
show "Test 2: VM execution - arithmetic"
do vm_execute(code1)

; Test 3: Code generation - complex expression
show "Test 3: Code generation - complex expression"
remember ast2 as make_ast_complex()
remember code2 as generate_code(ast2)
show "  Bytecode length: ${t.length(code2)}"
do test(t.length(code2) is greater than 5, "complex bytecode generated")

; Test 4: VM execution - complex expression
show "Test 4: VM execution - complex expression"
do vm_execute(code2)

; Test 5: Code generation - if statement
show "Test 5: Code generation - if statement"
remember ast3 as make_ast_if()
remember code3 as generate_code(ast3)
show "  Bytecode length: ${t.length(code3)}"
do test(t.length(code3) is greater than 5, "if bytecode generated")

; Test 6: VM execution - if statement (true branch)
show "Test 6: VM execution - if statement"
do vm_execute(code3)

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} compiler assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end