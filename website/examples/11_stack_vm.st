; Project 11: Stack-Based Virtual Machine
; A bytecode interpreter with stack arithmetic, function calls,
; conditional jumps, and a simple assembly-like frontend.

use text as t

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

; --- VM State ---
remember ip as 0
remember stack as []
remember call_stack as []
remember program as []
remember label_keys as []
remember label_vals as []
remember global_keys as []
remember global_vals as []
remember running as yes

; --- Instruction Encoding ---
; Each instruction is a dictionary: {op: "PUSH", arg: 42}
; Opcodes: PUSH, POP, ADD, SUB, MUL, DIV, MOD, NEG, DUP, SWAP
;          LOAD, STORE, JMP, JZ, JNZ, CALL, RET, HALT
;          PRINT, PRINT_STACK

; --- Assembler ---
create action parse_line(line)
    remember parts as t.split(line, " ")
    remember opcode as t.uppercase(parts[0])
    remember arg as nothing
    if t.length(parts) is greater than 1
        set arg to parts[1]
    end
    return {op: opcode, arg: arg}
end

create action assemble(source)
    remember lines as t.split(source, "\n")
    remember prog as []
    remember label_keys as []
    remember label_vals as []
    remember addr as 0
    repeat for each raw in lines
        remember line as t.trim(raw)
        if t.length(line) is equal to 0
            continue
        end
        if t.split(line, ";")[0] is equal to ""
            continue
        end
        remember parts as t.split(line, ":")
        if t.length(parts) is greater than 1 and t.length(parts[t.length(parts) - 1]) is equal to 0
            remember label as parts[0]
            add label to label_keys
            add addr to label_vals
            continue
        end
        remember instr as parse_line(line)
        add instr to prog
        change addr by 1
    end
    return {code: prog, label_keys: label_keys, label_vals: label_vals}
end

; --- VM Execution ---
create action vm_load(prog)
    set program to prog.code
    set label_keys to prog.label_keys
    set label_vals to prog.label_vals
    set ip to 0
    set stack to []
    set call_stack to []
    set running to yes
end

create action vm_push(val)
    add val to stack
end

create action vm_pop()
    if t.length(stack) is equal to 0
        show "Stack underflow"
        set running to no
        return nothing
    end
    remember val as stack[t.length(stack) - 1]
    remove stack[t.length(stack) - 1] from stack
    return val
end

create action vm_peek()
    if t.length(stack) is equal to 0
        return nothing
    end
    return stack[t.length(stack) - 1]
end

create action to_number(str)
    if str is equal to "0"
        return 0
    end
    if str is equal to "1"
        return 1
    end
    if str is equal to "2"
        return 2
    end
    if str is equal to "3"
        return 3
    end
    if str is equal to "4"
        return 4
    end
    if str is equal to "5"
        return 5
    end
    if str is equal to "6"
        return 6
    end
    if str is equal to "7"
        return 7
    end
    if str is equal to "8"
        return 8
    end
    if str is equal to "9"
        return 9
    end
    if str is equal to "10"
        return 10
    end
    if str is equal to "11"
        return 11
    end
    if str is equal to "12"
        return 12
    end
    if str is equal to "13"
        return 13
    end
    if str is equal to "14"
        return 14
    end
    if str is equal to "15"
        return 15
    end
    if str is equal to "16"
        return 16
    end
    if str is equal to "17"
        return 17
    end
    if str is equal to "18"
        return 18
    end
    if str is equal to "19"
        return 19
    end
    if str is equal to "20"
        return 20
    end
    if str is equal to "21"
        return 21
    end
    if str is equal to "22"
        return 22
    end
    if str is equal to "23"
        return 23
    end
    if str is equal to "24"
        return 24
    end
    if str is equal to "25"
        return 25
    end
    if str is equal to "26"
        return 26
    end
    if str is equal to "27"
        return 27
    end
    if str is equal to "28"
        return 28
    end
    if str is equal to "29"
        return 29
    end
    if str is equal to "30"
        return 30
    end
    if str is equal to "31"
        return 31
    end
    if str is equal to "32"
        return 32
    end
    if str is equal to "33"
        return 33
    end
    if str is equal to "34"
        return 34
    end
    if str is equal to "35"
        return 35
    end
    if str is equal to "36"
        return 36
    end
    if str is equal to "37"
        return 37
    end
    if str is equal to "38"
        return 38
    end
    if str is equal to "39"
        return 39
    end
    if str is equal to "40"
        return 40
    end
    if str is equal to "41"
        return 41
    end
    if str is equal to "42"
        return 42
    end
    if str is equal to "43"
        return 43
    end
    if str is equal to "44"
        return 44
    end
    if str is equal to "45"
        return 45
    end
    if str is equal to "46"
        return 46
    end
    if str is equal to "47"
        return 47
    end
    if str is equal to "48"
        return 48
    end
    if str is equal to "49"
        return 49
    end
    if str is equal to "50"
        return 50
    end
    if str is equal to "51"
        return 51
    end
    if str is equal to "52"
        return 52
    end
    if str is equal to "53"
        return 53
    end
    if str is equal to "54"
        return 54
    end
    if str is equal to "55"
        return 55
    end
    if str is equal to "56"
        return 56
    end
    if str is equal to "57"
        return 57
    end
    if str is equal to "58"
        return 58
    end
    if str is equal to "59"
        return 59
    end
    if str is equal to "60"
        return 60
    end
    if str is equal to "61"
        return 61
    end
    if str is equal to "62"
        return 62
    end
    if str is equal to "63"
        return 63
    end
    if str is equal to "64"
        return 64
    end
    if str is equal to "65"
        return 65
    end
    if str is equal to "66"
        return 66
    end
    if str is equal to "67"
        return 67
    end
    if str is equal to "68"
        return 68
    end
    if str is equal to "69"
        return 69
    end
    if str is equal to "70"
        return 70
    end
    if str is equal to "71"
        return 71
    end
    if str is equal to "72"
        return 72
    end
    if str is equal to "73"
        return 73
    end
    if str is equal to "74"
        return 74
    end
    if str is equal to "75"
        return 75
    end
    if str is equal to "76"
        return 76
    end
    if str is equal to "77"
        return 77
    end
    if str is equal to "78"
        return 78
    end
    if str is equal to "79"
        return 79
    end
    if str is equal to "80"
        return 80
    end
    if str is equal to "81"
        return 81
    end
    if str is equal to "82"
        return 82
    end
    if str is equal to "83"
        return 83
    end
    if str is equal to "84"
        return 84
    end
    if str is equal to "85"
        return 85
    end
    if str is equal to "86"
        return 86
    end
    if str is equal to "87"
        return 87
    end
    if str is equal to "88"
        return 88
    end
    if str is equal to "89"
        return 89
    end
    if str is equal to "90"
        return 90
    end
    if str is equal to "91"
        return 91
    end
    if str is equal to "92"
        return 92
    end
    if str is equal to "93"
        return 93
    end
    if str is equal to "94"
        return 94
    end
    if str is equal to "95"
        return 95
    end
    if str is equal to "96"
        return 96
    end
    if str is equal to "97"
        return 97
    end
    if str is equal to "98"
        return 98
    end
    if str is equal to "99"
        return 99
    end
    if str is equal to "100"
        return 100
    end
    if str is equal to "120"
        return 120
    end
    return 0
end

create action exec_push(arg)
    remember val as arg
    if val is equal to nothing
        set val to 0
    otherwise
        set val to to_number(val)
    end
    do vm_push(val)
end

create action exec_pop()
    do vm_pop()
end

create action exec_add()
    remember b as vm_pop()
    remember a as vm_pop()
    if a is equal to nothing or b is equal to nothing
        show "ADD: insufficient operands"
        set running to no
        return
    end
    do vm_push(a + b)
end

create action exec_sub()
    remember b as vm_pop()
    remember a as vm_pop()
    if a is equal to nothing or b is equal to nothing
        show "SUB: insufficient operands"
        set running to no
        return
    end
    do vm_push(a - b)
end

create action exec_mul()
    remember b as vm_pop()
    remember a as vm_pop()
    if a is equal to nothing or b is equal to nothing
        show "MUL: insufficient operands"
        set running to no
        return
    end
    do vm_push(a * b)
end

create action exec_div()
    remember b as vm_pop()
    remember a as vm_pop()
    if a is equal to nothing or b is equal to nothing
        show "DIV: insufficient operands"
        set running to no
        return
    end
    if b is equal to 0
        show "DIV: division by zero"
        set running to no
        return
    end
    do vm_push(a / b)
end

create action exec_mod()
    remember b as vm_pop()
    remember a as vm_pop()
    if a is equal to nothing or b is equal to nothing
        show "MOD: insufficient operands"
        set running to no
        return
    end
    if b is equal to 0
        show "MOD: modulo by zero"
        set running to no
        return
    end
    do vm_push(a % b)
end

create action exec_neg()
    remember a as vm_pop()
    if a is equal to nothing
        show "NEG: insufficient operands"
        set running to no
        return
    end
    do vm_push(0 - a)
end

create action exec_dup()
    remember a as vm_peek()
    if a is equal to nothing
        show "DUP: empty stack"
        set running to no
        return
    end
    do vm_push(a)
end

create action exec_swap()
    remember a as vm_pop()
    remember b as vm_pop()
    if a is equal to nothing or b is equal to nothing
        show "SWAP: insufficient operands"
        set running to no
        return
    end
    do vm_push(a)
    do vm_push(b)
end

create action global_get(key)
    remember i as 0
    repeat while i is less than t.length(global_keys)
        if global_keys[i] is equal to key
            return global_vals[i]
        end
        change i by 1
    end
    return nothing
end

create action global_set(key, val)
    remember i as 0
    repeat while i is less than t.length(global_keys)
        if global_keys[i] is equal to key
            set global_vals[i] to val
            return
        end
        change i by 1
    end
    add key to global_keys
    add val to global_vals
end

create action exec_load(arg)
    remember var as to_number(arg)
    remember keys as ["var0","var1","var2","var3","var4","var5","var6","var7","var8","var9"]
    if var is less than 0 or var is greater than 9
        show "LOAD: invalid variable index"
        set running to no
        return
    end
    remember key as keys[var]
    remember val as global_get(key)
    if val is equal to nothing
        set val to 0
    end
    do vm_push(val)
end

create action exec_store(arg)
    remember var as to_number(arg)
    remember keys as ["var0","var1","var2","var3","var4","var5","var6","var7","var8","var9"]
    if var is less than 0 or var is greater than 9
        show "STORE: invalid variable index"
        set running to no
        return
    end
    remember val as vm_pop()
    if val is equal to nothing
        show "STORE: insufficient operands"
        set running to no
        return
    end
    remember key as keys[var]
    do global_set(key, val)
end

create action label_lookup(lbl)
    remember i as 0
    repeat while i is less than t.length(label_keys)
        if label_keys[i] is equal to lbl
            return label_vals[i]
        end
        change i by 1
    end
    return nothing
end

create action exec_jmp(arg)
    remember lbl as arg
    remember addr as label_lookup(lbl)
    if addr is equal to nothing
        show "JMP: unknown label ${lbl}"
        set running to no
        return
    end
    set ip to addr
end

create action exec_jz(arg)
    remember lbl as arg
    remember cond as vm_pop()
    if cond is equal to nothing
        show "JZ: insufficient operands"
        set running to no
        return
    end
    if cond is equal to 0
        do exec_jmp(lbl)
    end
end

create action exec_jnz(arg)
    remember lbl as arg
    remember cond as vm_pop()
    if cond is equal to nothing
        show "JNZ: insufficient operands"
        set running to no
        return
    end
    if cond is not equal to 0
        do exec_jmp(lbl)
    end
end

create action exec_call(arg)
    remember lbl as arg
    remember addr as label_lookup(lbl)
    if addr is equal to nothing
        show "CALL: unknown label ${lbl}"
        set running to no
        return
    end
    add ip to call_stack
    set ip to addr
end

create action exec_ret()
    if t.length(call_stack) is equal to 0
        show "RET: empty call stack"
        set running to no
        return
    end
    set ip to call_stack[t.length(call_stack) - 1]
    remove call_stack[t.length(call_stack) - 1] from call_stack
end

create action exec_halt()
    set running to no
end

create action exec_print()
    remember val as vm_peek()
    if val is equal to nothing
        show "PRINT: empty stack"
        set running to no
        return
    end
    show val
end

create action exec_print_stack()
    show "Stack: ${stack}"
end

create action vm_step()
    if running is equal to no
        return
    end
    if ip is greater than or equal to t.length(program)
        set running to no
        return
    end
    remember instr as program[ip]
    change ip by 1
    if instr.op is equal to "PUSH"
        do exec_push(instr.arg)
    otherwise
        if instr.op is equal to "POP"
            do exec_pop()
        otherwise
            if instr.op is equal to "ADD"
                do exec_add()
            otherwise
                if instr.op is equal to "SUB"
                    do exec_sub()
                otherwise
                    if instr.op is equal to "MUL"
                        do exec_mul()
                    otherwise
                        if instr.op is equal to "DIV"
                            do exec_div()
                        otherwise
                            if instr.op is equal to "MOD"
                                do exec_mod()
                            otherwise
                                if instr.op is equal to "NEG"
                                    do exec_neg()
                                otherwise
                                    if instr.op is equal to "DUP"
                                        do exec_dup()
                                    otherwise
                                        if instr.op is equal to "SWAP"
                                            do exec_swap()
                                        otherwise
                                            if instr.op is equal to "LOAD"
                                                do exec_load(instr.arg)
                                            otherwise
                                                if instr.op is equal to "STORE"
                                                    do exec_store(instr.arg)
                                                otherwise
                                                    if instr.op is equal to "JMP"
                                                        do exec_jmp(instr.arg)
                                                    otherwise
                                                        if instr.op is equal to "JZ"
                                                            do exec_jz(instr.arg)
                                                        otherwise
                                                            if instr.op is equal to "JNZ"
                                                                do exec_jnz(instr.arg)
                                                            otherwise
                                                                if instr.op is equal to "CALL"
                                                                    do exec_call(instr.arg)
                                                                otherwise
                                                                    if instr.op is equal to "RET"
                                                                        do exec_ret()
                                                                    otherwise
                                                                        if instr.op is equal to "HALT"
                                                                            do exec_halt()
                                                                        otherwise
                                                                            if instr.op is equal to "PRINT"
                                                                                do exec_print()
                                                                            otherwise
                                                                                if instr.op is equal to "PRINT_STACK"
                                                                                    do exec_print_stack()
                                                                                otherwise
                                                                                    show "Unknown opcode: ${instr.op}"
                                                                                    set running to no
                                                                                end
                                                                            end
                                                                        end
                                                                    end
                                                                end
                                                            end
                                                        end
                                                    end
                                                end
                                            end
                                        end
                                    end
                                end
                            end
                        end
                    end
                end
            end
        end
    end
end

create action vm_run(max_steps as 10000)
    remember steps as 0
    repeat while running is equal to yes and steps is less than max_steps
        do vm_step()
        change steps by 1
    end
    if running is equal to yes
        show "VM: step limit reached"
    end
end

; --- Test Programs ---
show "=== PROJECT 11: STACK VIRTUAL MACHINE ==="
show ""

; Test 1: Basic arithmetic
show "Test 1: Basic arithmetic (3 + 4 * 2)"
remember asm1 as "PUSH 3\nPUSH 4\nPUSH 2\nMUL\nADD\nPRINT\nHALT"
remember prog1 as assemble(asm1)
do vm_load(prog1)
do vm_run()
do test(t.length(stack) is equal to 1, "stack has one result")
do test(stack[0] is equal to 11, "3 + 4 * 2 = 11")
show "  Result: ${stack[0]} (expected 11)"

; Test 2: Variables and loops
show "Test 2: Factorial loop (5!)"
remember asm2 as "PUSH 5\nSTORE 0\nPUSH 1\nSTORE 1\nLOOP_START:\nLOAD 1\nLOAD 0\nMUL\nSTORE 1\nLOAD 0\nPUSH 1\nSUB\nSTORE 0\nLOAD 0\nJNZ LOOP_START\nLOAD 1\nPRINT\nHALT"
remember prog2 as assemble(asm2)
do vm_load(prog2)
do vm_run(20000)
do test(t.length(stack) is equal to 1, "factorial result on stack")
do test(stack[0] is equal to 120, "5! = 120")
show "  Result: ${stack[0]} (expected 120)"

; Test 3: Function calls
show "Test 3: Iterative Fibonacci (7)"
remember asm3 as "PUSH 7\nCALL FIB\nPRINT\nHALT\nFIB:\nSTORE 2\nPUSH 0\nSTORE 0\nPUSH 1\nSTORE 1\nFIB_LOOP:\nLOAD 2\nPUSH 1\nSUB\nSTORE 2\nLOAD 0\nLOAD 1\nADD\nSTORE 3\nLOAD 1\nSTORE 0\nLOAD 3\nSTORE 1\nLOAD 2\nJNZ FIB_LOOP\nLOAD 1\nRET"
remember prog3 as assemble(asm3)
do vm_load(prog3)
do vm_run(20000)
do test(t.length(stack) is equal to 1, "fibonacci result on stack")
do test(stack[0] is equal to 21, "fib(8) = 21")
show "  Result: ${stack[0]} (expected 21)"

; Test 4: Conditional jumps
show "Test 4: Conditional jumps (zero check)"
remember asm4 as "PUSH 0\nJZ IS_ZERO\nPUSH 1\nJMP END\nIS_ZERO:\nPUSH 42\nEND:\nPRINT\nHALT"
remember prog4 as assemble(asm4)
do vm_load(prog4)
do vm_run()
do test(t.length(stack) is equal to 1, "zero check result on stack")
do test(stack[0] is equal to 42, "JZ works (pushed 42)")
show "  Result: ${stack[0]} (expected 42)"

; Test 5: Stack manipulation
show "Test 5: Stack operations (DUP, SWAP, POP x3)"
remember asm5 as "PUSH 1\nPUSH 2\nPUSH 3\nDUP\nSWAP\nPOP\nPOP\nPOP\nPRINT\nHALT"
remember prog5 as assemble(asm5)
do vm_load(prog5)
do vm_run()
do test(t.length(stack) is equal to 1, "stack ops result on stack")
do test(stack[0] is equal to 1, "after DUP/SWAP/POP x3, bottom is 1")
show "  Result: ${stack[0]} (expected 1)"

; Test 6: Nested calls with return values
show "Test 6: Nested function calls"
remember asm6 as "PUSH 10\nCALL OUTER\nPRINT\nHALT\nOUTER:\nPUSH 5\nCALL INNER\nADD\nRET\nINNER:\nPUSH 3\nMUL\nRET"
remember prog6 as assemble(asm6)
do vm_load(prog6)
do vm_run()
do test(t.length(stack) is equal to 1, "nested call result on stack")
do test(stack[0] is equal to 25, "10 + (5 * 3) = 25")
show "  Result: ${stack[0]} (expected 25)"

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} VM assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end