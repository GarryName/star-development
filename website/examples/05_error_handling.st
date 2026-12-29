; STAR Language Error Handling Demo
; Demonstrates: try/catch, error types, error details

show "=== STAR Error Handling Demo ==="
show ""

; Basic try/catch
show "--- Basic Try/Catch ---"
try
    show "About to divide by zero..."
    show 10 / 0
handle error as err
    show "Caught error: ${err.message}"
    show "Error kind: ${err.kind}"
    show "Error line: ${err.line}"
    show "Error column: ${err.column}"
end
show ""

; Try/catch with finally-like behavior
show "--- Multiple Error Types ---"
create action risky_operation(type)
    if type is equal to "div"
        return 10 / 0
    end
    if type is equal to "index"
        remember arr as [1, 2, 3]
        return arr[10]
    end
    if type is equal to "key"
        remember dict as {a: 1}
        return dict["missing"]
    end
    if type is equal to "type"
        return "hello" - 5
    end
    return "unknown"
end

remember error_types as ["div", "index", "key", "type"]
repeat for each et in error_types
    show "Testing ${et} error:"
    try
        do risky_operation(et)
    handle error as err
        show "  Caught: ${err.kind} - ${err.message}"
    end
end
show ""

; Nested try/catch
show "--- Nested Try/Catch ---"
try
    show "Outer try block"
    try
        show "Inner try block"
        show 5 / 0
    handle error as inner_err
        show "Inner caught: ${inner_err.message}"
        ; Re-throw by doing another risky operation
        show 1 / 0
    end
handle error as outer_err
    show "Outer caught: ${outer_err.message}"
end
show ""

; Error stack trace
show "--- Error Stack Trace ---"
create action level1()
    create action level2()
        create action level3()
            return 1 / 0
        end
        do level3()
    end
    do level2()
end

try
    do level1()
handle error as err
    show "Error: ${err.message}"
    show "Stack:"
    repeat for each frame in err.stack
        show "  ${frame}"
    end
end
show ""

; Try/catch doesn't catch syntax errors or control flow
show "--- Try/Catch Limitations ---"
show "Note: try/catch only catches runtime STAR errors, not:"
show "  - Syntax errors (parse errors)"
show "  - Control flow (return, break, continue)"
show "  - Interpreter limits (step limit)"
show ""

; Practical example: safe file reading
use files as f
use json as j

show "--- Practical: Safe Config Loading ---"
remember config as nothing
try
    set config to j.parse(f.read("config.json"))
    show "Loaded config: ${config}"
handle error as err
    show "Config load failed: ${err.message}"
    show "Using defaults..."
    set config to {debug: yes, port: 8080}
end
show "Final config: ${config}"
show ""

show "=== Error Handling Demo Complete ==="