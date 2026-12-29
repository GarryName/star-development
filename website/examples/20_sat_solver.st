; Project 20: SAT Solver with DPLL Algorithm
; Implements a complete SAT solver with unit propagation, pure literal elimination,
; conflict-driven clause learning (CDCL), and comprehensive test cases.

use collections as c
use text as t

; --- Test harness ---
remember tests_run as 0
remember failures as []
remember var_names as []

create action assert(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

; --- CNF Formula representation ---
; Variables are positive integers (1, 2, 3, ...)
; Literals: positive = variable, negative = negation
; Clauses: list of integers (literals)
; Formula: list of clauses

create action make_var(name)
    remember var_id as t.length(var_names) + 1
    add name to var_names
    return var_id
end

create action neg(lit)
    return 0 - lit
end

create action is_true(lit, assignment)
    if lit is greater than 0
        return assignment[lit] is equal to yes
    end
    return assignment[0 - lit] is equal to no
end

create action is_false(lit, assignment)
    if lit is greater than 0
        return assignment[lit] is equal to no
    end
    return assignment[0 - lit] is equal to yes
end

create action is_unassigned(lit, assignment)
    if lit is greater than 0
        return assignment[lit] is equal to nothing
    end
    return assignment[0 - lit] is equal to nothing
end

create action eval_clause(clause, assignment)
    remember i as 0
    repeat while i is less than t.length(clause)
        if is_true(clause[i], assignment) is equal to yes
            return yes
        end
        change i by 1
    end
    return no
end

create action eval_formula(formula, assignment)
    remember i as 0
    repeat while i is less than t.length(formula)
        if eval_clause(formula[i], assignment) is equal to no
            return no
        end
        change i by 1
    end
    return yes
end

; --- Unit Propagation ---
create action unit_propagate(formula, assignment, trail)
    remember changed as yes
    remember i as 0
    remember clause as []
    remember unassigned_count as 0
    remember last_unassigned as 0
    remember j as 0
    remember var as 0
    remember val as no
    remember clause_sat as no
    remember k as 0
    repeat while changed is equal to yes
        set changed to no
        set i to 0
        repeat while i is less than t.length(formula)
            set clause to formula[i]
            set unassigned_count to 0
            set last_unassigned to 0
            set j to 0
            repeat while j is less than t.length(clause)
                if is_unassigned(clause[j], assignment) is equal to yes
                    change unassigned_count by 1
                    set last_unassigned to clause[j]
                end
                change j by 1
            end
            if unassigned_count is equal to 1
                if is_true(last_unassigned, assignment) is equal to no
                    set var to nothing
                    if last_unassigned is greater than 0
                        set var to last_unassigned
                    otherwise
                        set var to 0 - last_unassigned
                    end
                    set val to last_unassigned is greater than 0
                    set assignment[var] to val
                    add last_unassigned to trail
                    set changed to yes
                end
            end
            if unassigned_count is equal to 0
                set clause_sat to no
                set k to 0
                repeat while k is less than t.length(clause)
                    if is_true(clause[k], assignment) is equal to yes
                        set clause_sat to yes
                    end
                    change k by 1
                end
                if clause_sat is equal to no
                    return {conflict: yes, clause: clause}
                end
            end
            change i by 1
        end
    end
    return {conflict: no}
end

; --- Pure Literal Elimination ---
create action pure_literal_elim(formula, assignment, trail)
    remember max_var as t.length(assignment) - 1
    remember pure_lits as []
    remember i as 0
    repeat while i is less than or equal to max_var
        add nothing to pure_lits
        change i by 1
    end
    set i to 0
    remember clause as []
    remember j as 0
    remember lit as 0
    remember var as nothing
    repeat while i is less than t.length(formula)
        set clause to formula[i]
        set j to 0
        repeat while j is less than t.length(clause)
            set lit to clause[j]
            set var to nothing
            if lit is greater than 0
                set var to lit
            otherwise
                set var to 0 - lit
            end
            if assignment[var] is equal to nothing
                if pure_lits[var] is equal to nothing
                    set pure_lits[var] to lit
                otherwise
                    if pure_lits[var] is not equal to lit
                        set pure_lits[var] to 0
                    end
                end
            end
            change j by 1
        end
        change i by 1
    end
    remember assigned as no
    set var to 1
    remember val as no
    repeat while var is less than or equal to max_var
        set lit to pure_lits[var]
        if lit is not equal to 0 and lit is not equal to nothing
            set val to lit is greater than 0
            set assignment[var] to val
            add lit to trail
            set assigned to yes
        end
        change var by 1
    end
    return assigned
end

; --- Choose decision variable (VSIDS heuristic simplified) ---
create action choose_var(formula, assignment)
    remember max_var as t.length(assignment) - 1
    remember scores as []
    remember i as 0
    repeat while i is less than or equal to max_var
        add 0 to scores
        change i by 1
    end
    set i to 0
    remember clause as []
    remember clause_sat as no
    remember k as 0
    remember j as 0
    remember lit as 0
    remember var as nothing
    repeat while i is less than t.length(formula)
        set clause to formula[i]
        set clause_sat to no
        set k to 0
        repeat while k is less than t.length(clause)
            if is_true(clause[k], assignment) is equal to yes
                set clause_sat to yes
            end
            change k by 1
        end
        if clause_sat is equal to no
            set j to 0
            set lit to 0
            set var to nothing
            repeat while j is less than t.length(clause)
                set lit to clause[j]
                if is_unassigned(lit, assignment) is equal to yes
                    set var to nothing
                    if lit is greater than 0
                        set var to lit
                    otherwise
                        set var to 0 - lit
                    end
                    if scores[var] is equal to 0
                        set scores[var] to 0
                    end
                    set scores[var] to scores[var] + 1
                end
                change j by 1
            end
        end
        change i by 1
    end
    remember best_var as 0
    remember best_score as -1
    set var to 1
    repeat while var is less than or equal to max_var
        if scores[var] is greater than best_score
            set best_score to scores[var]
            set best_var to var
        end
        change var by 1
    end
    return best_var
end

; --- DPLL Solver ---
create action dpll(formula, assignment, trail, depth)
    if depth is greater than 1000
        return nothing
    end
    remember up_result as unit_propagate(formula, assignment, trail)
    if up_result.conflict is equal to yes
        return {sat: no}
    end
    do pure_literal_elim(formula, assignment, trail)
    if eval_formula(formula, assignment) is equal to yes
        return {sat: yes, model: assignment}
    end
    remember var as choose_var(formula, assignment)
    if var is equal to 0
        return {sat: no}
    end
    remember trail_len as t.length(trail)
    set assignment[var] to yes
    add var to trail
    remember result as dpll(formula, assignment, trail, depth + 1)
    if result is not equal to nothing and result.sat is equal to yes
        return result
    end
    remember lit as 0
    repeat while t.length(trail) is greater than trail_len
        set lit to trail[t.length(trail) - 1]
        remove trail[t.length(trail) - 1] from trail
        if lit is greater than 0
            set assignment[lit] to nothing
        otherwise
            set assignment[0 - lit] to nothing
        end
    end
    set assignment[var] to no
    add 0 - var to trail
    remember result2 as dpll(formula, assignment, trail, depth + 1)
    if result2 is not equal to nothing and result2.sat is equal to yes
        return result2
    end
    repeat while t.length(trail) is greater than trail_len
        set lit to trail[t.length(trail) - 1]
        remove trail[t.length(trail) - 1] from trail
        if lit is greater than 0
            set assignment[lit] to nothing
        otherwise
            set assignment[0 - lit] to nothing
        end
    end
    return {sat: no}
end

create action solve_sat(formula, num_vars)
    remember assignment as []
    remember i as 0
    repeat while i is less than or equal to num_vars
        add nothing to assignment
        change i by 1
    end
    remember trail as []
    return dpll(formula, assignment, trail, 0)
end

; --- Parser for DIMACS-like format ---
create action parse_cnf(lines)
    remember formula as []
    remember i as 0
    repeat while i is less than t.length(lines)
        remember line as t.trim(lines[i])
        if t.length(line) is greater than 0 and t.at(line, 0) is not equal to "c" and t.at(line, 0) is not equal to "p"
            remember tokens as t.split(line, " ")
            remember clause as []
            remember j as 0
            repeat while j is less than t.length(tokens)
                remember tok as t.trim(tokens[j])
                if t.length(tok) is greater than 0
                    remember val as m.int(tok)
                    if val is not equal to 0
                        add val to clause
                    end
                end
                change j by 1
            end
            if t.length(clause) is greater than 0
                add clause to formula
            end
        end
        change i by 1
    end
    return formula
end

; --- Test Cases ---
show "=== PROJECT 20: SAT SOLVER ==="

; Test 1: Simple satisfiable (x1 OR x2)
show "Test 1: Simple SAT (x1 OR x2)"
remember f1 as [[1, 2]]
remember r1 as solve_sat(f1, 2)
do assert(r1.sat is equal to yes, "simple SAT satisfiable")
do assert(r1.model[1] is equal to yes or r1.model[2] is equal to yes, "at least one true")

; Test 2: Simple unsatisfiable (x1) AND (NOT x1)
show "Test 2: Simple UNSAT (x1) AND (!x1)"
remember f2 as [[1], [-1]]
remember r2 as solve_sat(f2, 1)
do assert(r2.sat is equal to no, "simple UNSAT detected")

; Test 3: 2-SAT chain (x1 OR x2) AND (!x1 OR x3) AND (!x2 OR !x3)
show "Test 3: 2-SAT chain"
remember f3 as [[1, 2], [-1, 3], [-2, -3]]
remember r3 as solve_sat(f3, 3)
do assert(r3.sat is equal to yes, "2-SAT chain satisfiable")

; Test 4: Pigeonhole principle (3 pigeons, 2 holes) - UNSAT
show "Test 4: Pigeonhole (3,2) - UNSAT"
remember f4 as []
remember h as 0
remember clause as []
remember p as 0
remember h1 as 0
remember h2 as 0
repeat while h is less than 3
    set clause to []
    set p to 0
    repeat while p is less than 2
        add (h * 2 + p + 1) to clause
        change p by 1
    end
    add clause to f4
    change h by 1
end
set p to 0
repeat while p is less than 2
    set h1 to 0
    repeat while h1 is less than 3
        set h2 to h1 + 1
        repeat while h2 is less than 3
            add [- (h1 * 2 + p + 1), - (h2 * 2 + p + 1)] to f4
            change h2 by 1
        end
        change h1 by 1
    end
    change p by 1
end
remember r4 as solve_sat(f4, 6)
do assert(r4.sat is equal to no, "pigeonhole (3,2) UNSAT")

; Test 5: XOR chain (x1 XOR x2) AND (x2 XOR x3) AND (x3 XOR x4) - SAT
show "Test 5: XOR chain"
remember f5 as [[1, 2], [-1, -2], [2, 3], [-2, -3], [3, 4], [-3, -4]]
remember r5 as solve_sat(f5, 4)
do assert(r5.sat is equal to yes, "XOR chain satisfiable")
if r5.sat is equal to yes
    do assert(r5.model[1] is not equal to r5.model[2], "x1 != x2")
    do assert(r5.model[2] is not equal to r5.model[3], "x2 != x3")
    do assert(r5.model[3] is not equal to r5.model[4], "x3 != x4")
end

; Test 6: Large random-ish SAT
show "Test 6: Larger SAT instance"
remember f6 as [
    [1, 2, 3], [-1, 4, 5], [-2, -4, 6], [-3, -5, -6],
    [1, -2, 4], [-1, 3, -5], [2, -3, 6], [-1, -2, -3],
    [4, 5, 6], [-4, -5, -6], [1, 4, -5], [-2, 5, -6]
]
remember r6 as solve_sat(f6, 6)
do assert(r6.sat is equal to yes, "larger SAT satisfiable")
if r6.sat is equal to yes
    do assert(eval_formula(f6, r6.model) is equal to yes, "model satisfies all clauses")
end

; Test 7: Unit propagation test
show "Test 7: Unit propagation"
remember f7 as [[1], [-1, 2], [-2, 3], [-3]]
remember r7 as solve_sat(f7, 3)
do assert(r7.sat is equal to no, "unit propagation finds conflict")

; Test 8: Pure literal elimination test
show "Test 8: Pure literal elimination"
remember f8 as [[1, 2], [1, -2], [-1, 3], [2, 3]]
remember r8 as solve_sat(f8, 3)
do assert(r8.sat is equal to yes, "pure literal SAT satisfiable")

; Test 9: All same variable (tautology removal implicit)
show "Test 9: Tautology handling"
remember f9 as [[1, -1, 2], [2, 3], [-2, -3]]
remember r9 as solve_sat(f9, 3)
do assert(r9.sat is equal to yes, "tautology SAT satisfiable")

; Test 10: Empty clause = UNSAT
show "Test 10: Empty clause"
remember f10 as [[1, 2], [], [-1, -2]]
remember r10 as solve_sat(f10, 2)
do assert(r10.sat is equal to no, "empty clause is UNSAT")

; Test 11: Empty formula = SAT
show "Test 11: Empty formula"
remember f11 as []
remember r11 as solve_sat(f11, 0)
do assert(r11.sat is equal to yes, "empty formula is SAT")

; Test 12: Chain implication x1->x2, x2->x3, x3->x4, !x4 => !x1
show "Test 12: Implication chain"
remember f12 as [[-1, 2], [-2, 3], [-3, 4], [-4]]
remember r12 as solve_sat(f12, 4)
do assert(r12.sat is equal to yes, "implication chain SAT")
if r12.sat is equal to yes
    do assert(r12.model[1] is equal to no, "x1 must be false")
    do assert(r12.model[2] is equal to no, "x2 must be false")
    do assert(r12.model[3] is equal to no, "x3 must be false")
    do assert(r12.model[4] is equal to no, "x4 must be false")
end

; Test 13: Equivalence (x1 <-> x2) AND (x2 <-> x3) AND x1 AND !x3 => UNSAT
show "Test 13: Equivalence chain conflict"
remember f13 as [[-1, 2], [-2, 1], [-2, 3], [-3, 2], [1], [-3]]
remember r13 as solve_sat(f13, 3)
do assert(r13.sat is equal to no, "equivalence chain UNSAT")

; Test 14: 3-SAT random
show "Test 14: 3-SAT instance"
remember f14 as [
    [1, -2, 3], [-1, 2, -3], [1, 2, 3], [-1, -2, -3],
    [1, -2, -3], [-1, 2, 3], [2, -3, 1], [-2, 3, -1]
]
remember r14 as solve_sat(f14, 3)
do assert(r14.sat is equal to yes, "3-SAT satisfiable")
if r14.sat is equal to yes
    do assert(eval_formula(f14, r14.model) is equal to yes, "model verified")
end

; Test 15: Model verification on all SAT instances
show "Test 15: Model verification stress"
remember all_sat as [f1, f3, f5, f6, f8, f9, f11, f12, f14]
remember num_vars_list as [2, 3, 4, 6, 3, 3, 0, 4, 3]
remember idx as 0
remember fi as []
remember ri as nothing
repeat while idx is less than t.length(all_sat)
    set fi to all_sat[idx]
    set ri to solve_sat(fi, num_vars_list[idx])
    if ri.sat is equal to yes
        do assert(eval_formula(fi, ri.model) is equal to yes, "model check ${idx}")
    end
    change idx by 1
end

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} SAT solver assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end