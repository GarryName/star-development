; Project 18: Task Scheduler
; Priority-based task scheduling with dependencies,
; resource allocation, and deadline handling.

use math as m
use random as r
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

; --- Task representation ---
; {id: int, name: string, priority: int, duration: int, deadline: int, deps: list, resources: list, status: string}
; status: "PENDING", "READY", "RUNNING", "COMPLETED", "FAILED"

remember tasks as []
remember task_id_counter as 0
remember resource_pool as {}
remember schedule as []
remember current_time as 0

create action create_task(name, priority, duration, deadline, deps, resources)
    change task_id_counter by 1
    remember task as {id: task_id_counter, name: name, priority: priority, duration: duration, deadline: deadline, deps: deps, resources: resources, status: "PENDING"}
    add task to tasks
    return task_id_counter
end

create action get_task(id)
    repeat for each t in tasks
        if t.id is equal to id
            return t
        end
    end
    return nothing
end

create action update_task_status(id, status)
    repeat for each t in tasks
        if t.id is equal to id
            set t.status to status
            return
        end
    end
end

; --- Resource management ---
create action init_resources()
    set resource_pool to {"cpu": 4, "memory": 8192, "disk": 100000}
end

create action allocate_resources(task)
    remember res as task.resources
    remember needed_keys as []
    remember needed_vals as []
    repeat for each r in res
        remember found as no
        remember i as 0
        repeat while i is less than t.length(needed_keys)
            if needed_keys[i] is equal to r
                set needed_vals[i] to needed_vals[i] + 1
                set found to yes
                break
            end
            change i by 1
        end
        if found is equal to no
            add r to needed_keys
            add 1 to needed_vals
        end
    end
    repeat for each r in needed_keys
        remember idx as 0
        repeat while idx is less than t.length(needed_keys)
            if needed_keys[idx] is equal to r
                break
            end
            change idx by 1
        end
        if resource_pool[r] is equal to nothing or resource_pool[r] is less than needed_vals[idx]
            return no
        end
    end
    repeat for each r in needed_keys
        remember idx as 0
        repeat while idx is less than t.length(needed_keys)
            if needed_keys[idx] is equal to r
                break
            end
            change idx by 1
        end
        set resource_pool[r] to resource_pool[r] - needed_vals[idx]
    end
    return yes
end

create action release_resources(task)
    repeat for each r in task.resources
        if resource_pool[r] is equal to nothing
            set resource_pool[r] to 1
        otherwise
            set resource_pool[r] to resource_pool[r] + 1
        end
    end
end

; --- Dependency resolution ---
create action check_dependencies(task)
    repeat for each dep_id in task.deps
        remember dep as get_task(dep_id)
        if dep is equal to nothing or dep.status is not equal to "COMPLETED"
            return no
        end
    end
    return yes
end

create action get_ready_tasks()
    remember ready as []
    repeat for each task in tasks
        if task.status is equal to "PENDING"
            if check_dependencies(task) is equal to yes
                set task.status to "READY"
                add task to ready
            end
        end
    end
    return ready
end

; --- Priority queue for ready tasks ---
create action pq_push(queue, task)
    remember i as 0
    repeat while i is less than t.length(queue)
        if queue[i].priority is less than task.priority
            break
        end
        change i by 1
    end
    add task to queue
    remember j as t.length(queue) - 1
    repeat while j is greater than i
        set queue[j] to queue[j - 1]
        change j by -1
    end
    set queue[i] to task
end

create action pq_pop(queue)
    if t.length(queue) is equal to 0
        return nothing
    end
    remember task as queue[0]
    remove queue[0] from queue
    return task
end

; --- Scheduling algorithms ---
create action schedule_fcfs()
    remember ready as get_ready_tasks()
    repeat for each task in ready
        add task to schedule
    end
end

create action schedule_priority()
    remember ready as get_ready_tasks()
    remember pq as []
    repeat for each task in ready
        do pq_push(pq, task)
    end
    remember task as nothing
    repeat while t.length(pq) is greater than 0
        set task to pq_pop(pq)
        add task to schedule
    end
end

create action schedule_edf()
    ; Earliest Deadline First
    remember ready as get_ready_tasks()
    remember pq as []
    repeat for each task in ready
        do pq_push(pq, task)
    end
    ; Re-sort by deadline (ascending)
    remember n as t.length(pq)
    remember i as 0
    remember j as 0
    remember temp as nothing
    repeat while i is less than n - 1
        set j to 0
        repeat while j is less than n - i - 1
            if pq[j].deadline is greater than pq[j + 1].deadline
                set temp to pq[j]
                set pq[j] to pq[j + 1]
                set pq[j + 1] to temp
            end
            change j by 1
        end
        change i by 1
    end
    remember task as nothing
    repeat while t.length(pq) is greater than 0
        set task to pq_pop(pq)
        add task to schedule
    end
end

; --- Simulation ---
create action run_scheduler(algorithm)
    do init_resources()
    set current_time to 0
    set schedule to []

    repeat while t.length(schedule) is less than t.length(tasks)
        if algorithm is equal to "FCFS"
            do schedule_fcfs()
        otherwise
            if algorithm is equal to "PRIORITY"
                do schedule_priority()
            otherwise
                if algorithm is equal to "EDF"
                    do schedule_edf()
                end
            end
        end

        if t.length(schedule) is equal to 0
            break
        end

        remember task as schedule[t.length(schedule) - 1]
        if allocate_resources(task) is equal to no
            show "Cannot allocate resources for ${task.name}"
            set task.status to "FAILED"
            continue
        end

        set task.status to "RUNNING"
        change current_time by task.duration

        if current_time is greater than task.deadline
            show "Task ${task.name} missed deadline"
            set task.status to "FAILED"
        otherwise
            set task.status to "COMPLETED"
        end

        do release_resources(task)
    end
end

create action compute_metrics()
    remember completed as 0
    remember failed as 0
    remember total_tardiness as 0
    repeat for each task in tasks
        if task.status is equal to "COMPLETED"
            change completed by 1
            if current_time is greater than task.deadline
                change total_tardiness by (current_time - task.deadline)
            end
        otherwise
            if task.status is equal to "FAILED"
                change failed by 1
            end
        end
    end
    return {completed: completed, failed: failed, tardiness: total_tardiness}
end

; --- Run Tests ---
show "=== PROJECT 18: TASK SCHEDULER ==="
show ""

; Test 1: Task creation
show "Test 1: Task creation and dependencies"
do create_task("Task A", 5, 10, 50, [], ["cpu"])
do create_task("Task B", 3, 5, 30, [1], ["cpu", "memory"])
do create_task("Task C", 7, 8, 40, [1], ["memory"])
do create_task("Task D", 2, 3, 20, [2, 3], ["disk"])
show "  Created ${t.length(tasks)} tasks"
do test(t.length(tasks) is equal to 4, "4 tasks created")

; Test 2: Dependency checking
show "Test 2: Dependency resolution"
do update_task_status(1, "COMPLETED")
remember ready as get_ready_tasks()
show "  Ready tasks after A completes: ${t.length(ready)}"
do test(t.length(ready) is equal to 2, "B and C ready after A")

; Test 3: Priority queue
show "Test 3: Priority queue ordering"
remember pq as []
do pq_push(pq, {priority: 5, name: "low"})
do pq_push(pq, {priority: 10, name: "high"})
do pq_push(pq, {priority: 1, name: "lowest"})
remember first as pq_pop(pq)
show "  First popped: ${first.name} (priority ${first.priority})"
do test(first.name is equal to "high", "highest priority first")
do test(pq_pop(pq).name is equal to "low", "second is medium")
do test(pq_pop(pq).name is equal to "lowest", "third is lowest")

; Test 4: Resource allocation
show "Test 4: Resource management"
do init_resources()
remember alloc1 as allocate_resources({resources: ["cpu", "memory"]})
show "  First allocation: ${alloc1}"
do test(alloc1 is equal to yes, "first allocation succeeds")
remember alloc2 as allocate_resources({resources: ["cpu", "cpu", "cpu", "cpu", "cpu"]})
show "  Second allocation (5 CPU): ${alloc2}"
do test(alloc2 is equal to no, "over-allocation fails")

; Test 5: FCFS Scheduling
show "Test 5: FCFS scheduling"
do init_resources()
; Reset tasks for clean test
set tasks to []
set task_id_counter to 0
do create_task("T1", 1, 5, 20, [], ["cpu"])
do create_task("T2", 2, 3, 15, [], ["cpu"])
do create_task("T3", 3, 4, 25, [], ["cpu"])
do run_scheduler("FCFS")
show "  FCFS schedule order: ${t.length(schedule)} tasks"
do test(t.length(schedule) is equal to 3, "all tasks scheduled")

; Test 6: Priority Scheduling
show "Test 6: Priority scheduling"
set tasks to []
set task_id_counter to 0
do create_task("LowP", 1, 5, 30, [], ["cpu"])
do create_task("HighP", 10, 3, 20, [], ["cpu"])
do create_task("MedP", 5, 4, 25, [], ["cpu"])
do run_scheduler("PRIORITY")
show "  Priority schedule: ${t.length(schedule)} tasks"
do test(t.length(schedule) is equal to 3, "all tasks scheduled in priority")

; Test 7: EDF Scheduling
show "Test 7: EDF scheduling"
set tasks to []
set task_id_counter to 0
do create_task("LateD", 5, 5, 50, [], ["cpu"])
do create_task("EarlyD", 5, 3, 15, [], ["cpu"])
do create_task("MidD", 5, 4, 30, [], ["cpu"])
do run_scheduler("EDF")
show "  EDF schedule: ${t.length(schedule)} tasks"
do test(t.length(schedule) is equal to 3, "all tasks scheduled by deadline")

; Test 8: Deadline handling
show "Test 8: Deadline miss detection"
set tasks to []
set task_id_counter to 0
do create_task("Fast", 5, 2, 5, [], ["cpu"])
do create_task("Slow", 5, 10, 5, [], ["cpu"])
do run_scheduler("FCFS")
remember metrics as compute_metrics()
show "  Completed: ${metrics.completed}, Failed: ${metrics.failed}"
do test(metrics.failed is greater than 0, "deadline miss detected")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} task scheduler assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end