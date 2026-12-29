; Project 09: Transactional Mini Database
; A single-table in-memory database with secondary indexes, transactions,
; filtered queries, manual sorting, aggregation, and JSON persistence.

use text as t
use json as j
use files as f

remember rows as []
remember department_index as []
remember next_id as 1
remember changes as 0
remember transaction_active as no
remember transaction_snapshot as ""
remember tests_run as 0
remember failures as []
remember storage_file as "09_database_snapshot.json"

create action check(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

create action clone(value)
    return j.parse(j.encode(value))
end

create action find_row_index(id)
    remember index as 0
    remember limit as t.length(rows)
    repeat while index is less than limit
        if rows[index].id is equal to id
            return index
        end
        change index by 1
    end
    return -1
end

create action insert_record(name, department, salary, score, active)
    if salary is less than 0
        return -1
    end
    if score is less than 0 or score is greater than 100
        return -1
    end
    remember record as {
        id: next_id,
        name: name,
        department: department,
        salary: salary,
        score: score,
        active: active
    }
    add record to rows
    change next_id by 1
    change changes by 1
    return record.id
end

create action update_salary(id, new_salary)
    if new_salary is less than 0
        return no
    end
    remember index as find_row_index(id)
    if index is less than 0
        return no
    end
    set rows[index].salary to new_salary
    change changes by 1
    return yes
end

create action update_score(id, new_score)
    if new_score is less than 0 or new_score is greater than 100
        return no
    end
    remember index as find_row_index(id)
    if index is less than 0
        return no
    end
    set rows[index].score to new_score
    change changes by 1
    return yes
end

create action set_record_active(id, active)
    remember index as find_row_index(id)
    if index is less than 0
        return no
    end
    set rows[index].active to active
    change changes by 1
    return yes
end

create action delete_record(id)
    remember index as find_row_index(id)
    if index is less than 0
        return no
    end
    remember kept as []
    remember position as 0
    remember limit as t.length(rows)
    repeat while position is less than limit
        if position is not equal to index
            add rows[position] to kept
        end
        change position by 1
    end
    set rows to kept
    change changes by 1
    return yes
end

create action begin_transaction()
    if transaction_active
        return no
    end
    remember state as {
        rows: rows,
        next_id: next_id,
        changes: changes
    }
    set transaction_snapshot to j.encode(state)
    set transaction_active to yes
    return yes
end

create action commit_transaction()
    if transaction_active is equal to no
        return no
    end
    set transaction_active to no
    set transaction_snapshot to ""
    return yes
end

create action rollback_transaction()
    if transaction_active is equal to no
        return no
    end
    remember state as j.parse(transaction_snapshot)
    set rows to state.rows
    set next_id to state.next_id
    set changes to state.changes
    set transaction_active to no
    set transaction_snapshot to ""
    return yes
end

create action rebuild_department_index()
    set department_index to []
    repeat for each record in rows
        remember bucket_found as no
        repeat for each bucket in department_index
            if bucket.department is equal to record.department
                set bucket_found to yes
                add record.id to bucket.ids
            end
        end
        if bucket_found is equal to no
            remember bucket as {department: record.department, ids: [record.id]}
            add bucket to department_index
        end
    end
    return t.length(department_index)
end

create action indexed_ids(department)
    repeat for each bucket in department_index
        if bucket.department is equal to department
            return bucket.ids
        end
    end
    return []
end

create action query_records(department, minimum_salary, minimum_score, active_only)
    remember result as []
    remember allowed_ids as indexed_ids(department)
    repeat for each record in rows
        remember matches as yes
        if department is not equal to "*"
            if t.contains(allowed_ids, record.id) is equal to no
                set matches to no
            end
        end
        if record.salary is less than minimum_salary
            set matches to no
        end
        if record.score is less than minimum_score
            set matches to no
        end
        if active_only and record.active is equal to no
            set matches to no
        end
        if matches
            add record to result
        end
    end
    return result
end

create action sort_by_salary_descending(source)
    remember result as clone(source)
    remember outer as 0
    remember inner as 0
    remember temporary as {}
    remember limit as t.length(result)
    repeat while outer is less than limit
        set inner to 0
        repeat while inner is less than limit - outer - 1
            if result[inner].salary is less than result[inner + 1].salary
                set temporary to result[inner]
                set result[inner] to result[inner + 1]
                set result[inner + 1] to temporary
            end
            change inner by 1
        end
        change outer by 1
    end
    return result
end

create action summarize(source)
    remember count as t.length(source)
    remember total_salary as 0
    remember total_score as 0
    remember highest_salary as 0
    repeat for each record in source
        change total_salary by record.salary
        change total_score by record.score
        if record.salary is greater than highest_salary
            set highest_salary to record.salary
        end
    end
    remember average_salary as 0
    remember average_score as 0
    if count is greater than 0
        set average_salary to total_salary / count
        set average_score to total_score / count
    end
    return {
        count: count,
        total_salary: total_salary,
        average_salary: average_salary,
        average_score: average_score,
        highest_salary: highest_salary
    }
end

create action save_database()
    remember state as {
        rows: rows,
        next_id: next_id,
        changes: changes
    }
    try
        do f.write(storage_file, j.encode(state))
        return yes
    handle error as problem
        show "Save error: ${problem.message}"
        return no
    end
end

create action load_database()
    try
        remember state as j.parse(f.read(storage_file))
        set rows to state.rows
        set next_id to state.next_id
        set changes to state.changes
        do rebuild_department_index()
        return yes
    handle error as problem
        show "Load error: ${problem.message}"
        return no
    end
end

show "=== PROJECT 09: TRANSACTIONAL MINI DATABASE ==="

remember id_ada as insert_record("Ada", "Engineering", 95000, 98, yes)
remember id_grace as insert_record("Grace", "Engineering", 92000, 96, yes)
remember id_alan as insert_record("Alan", "Research", 88000, 94, yes)
remember id_edsger as insert_record("Edsger", "Research", 85000, 91, no)
remember id_barbara as insert_record("Barbara", "Systems", 90000, 95, yes)
remember id_donald as insert_record("Donald", "Systems", 99000, 99, yes)

do check(t.length(rows) is equal to 6, "six records inserted")
do check(id_ada is equal to 1 and id_donald is equal to 6, "ids are sequential")
do check(insert_record("Invalid", "Research", -1, 50, yes) is equal to -1, "negative salary rejected")
do check(insert_record("Invalid", "Research", 100, 101, yes) is equal to -1, "invalid score rejected")
do check(t.length(rows) is equal to 6, "invalid inserts leave table unchanged")

do check(update_salary(id_ada, 97000), "salary update succeeds")
do check(update_score(id_alan, 95), "score update succeeds")
do check(update_salary(999, 100) is equal to no, "missing row update fails")

remember bucket_count as rebuild_department_index()
do check(bucket_count is equal to 3, "secondary index has three departments")
do check(t.length(indexed_ids("Systems")) is equal to 2, "systems index contains two ids")

remember engineering as query_records("Engineering", 90000, 90, yes)
do check(t.length(engineering) is equal to 2, "indexed engineering query returns two rows")

remember ranked as sort_by_salary_descending(query_records("*", 0, 0, no))
do check(ranked[0].name is equal to "Donald", "salary sort puts highest earner first")
do check(ranked[5].name is equal to "Edsger", "salary sort puts lowest earner last")

remember stats as summarize(rows)
do check(stats.count is equal to 6, "summary count")
do check(stats.highest_salary is equal to 99000, "summary maximum salary")

do check(begin_transaction(), "transaction begins")
remember temporary_id as insert_record("Temporary", "Engineering", 1, 1, yes)
do update_salary(id_ada, 1)
do check(t.length(rows) is equal to 7, "transaction sees uncommitted insert")
do check(rollback_transaction(), "transaction rolls back")
do check(t.length(rows) is equal to 6, "rollback removes uncommitted insert")
do check(rows[find_row_index(id_ada)].salary is equal to 97000, "rollback restores old salary")
do check(find_row_index(temporary_id) is equal to -1, "temporary row is absent after rollback")

do check(begin_transaction(), "second transaction begins")
do check(delete_record(id_edsger), "delete inside transaction")
do check(commit_transaction(), "transaction commits")
do check(t.length(rows) is equal to 5, "committed delete persists")
do check(find_row_index(id_edsger) is equal to -1, "deleted row cannot be found")

remember before_save as j.encode(rows)
do check(save_database(), "database saves")
do insert_record("Lost", "Research", 100, 10, yes)
do check(load_database(), "database loads")
do check(j.encode(rows) is equal to before_save, "load restores exact saved rows")
do rebuild_department_index()

do check(set_record_active(id_edsger, yes) is equal to no, "cannot activate deleted row")
do check(rollback_transaction() is equal to no, "rollback without transaction rejected")
do check(commit_transaction() is equal to no, "commit without transaction rejected")

show ""
show "Final ranked records:"
repeat for each record in sort_by_salary_descending(rows)
    show "  #${record.id} ${record.name} | ${record.department} | $${record.salary} | score ${record.score} | active ${record.active}"
end

remember final_stats as summarize(rows)
show ""
show "Rows: ${final_stats.count}"
show "Payroll: $${final_stats.total_salary}"
show "Average salary: $${final_stats.average_salary}"
show "Average score: ${final_stats.average_score}"
show "Mutation count: ${changes}"

if f.exists(storage_file)
    do f.delete(storage_file)
end

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} database assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end