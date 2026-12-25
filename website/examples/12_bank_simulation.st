; Project 12: Discrete-Event Bank Simulation
; Event-driven simulation of bank tellers serving customers.
; Models arrivals, service times, queue dynamics, and collects statistics.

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

; --- Configuration ---
remember arrival_rate as 0.5
remember service_rate as 0.7
remember num_tellers as 2
remember sim_duration as 1000
remember seed as 42

; --- State ---
remember clock as 0
remember event_queue_keys as []
remember event_queue_vals as []
remember teller_status as []
remember queue_length as 0
remember total_customers as 0
remember total_wait_time as 0
remember total_service_time as 0
remember completed_customers as 0
remember max_queue as 0

; --- Event types ---
; "ARRIVAL" - customer arrives
; "DEPARTURE" - customer finishes service

; --- Random number generators ---
create action exp_random(rate)
    ; Simple approximation: use uniform for now
    remember u as r.decimal()
    if u is equal to 0
        set u to 0.0001
    end
    ; Approximate -log(u) using series or just use 1/u for heavy tail
    return 1 / (rate * u)
end

create action uniform_random(min, max)
    return min + r.decimal() * (max - min)
end

; --- Event queue operations (priority queue by time) ---
create action pq_push(time, type, data)
    remember i as 0
    repeat while i is less than t.length(event_queue_keys)
        if event_queue_vals[i] is greater than time
            break
        end
        change i by 1
    end
    remember key as "${time}_${type}_${i}"
    add key to event_queue_keys
    add time to event_queue_vals
    ; Insert at position i by shifting
    remember j as t.length(event_queue_keys) - 1
    repeat while j is greater than i
        set event_queue_keys[j] to event_queue_keys[j - 1]
        set event_queue_vals[j] to event_queue_vals[j - 1]
        change j by -1
    end
    set event_queue_keys[i] to key
    set event_queue_vals[i] to time
end

create action pq_pop()
    if t.length(event_queue_keys) is equal to 0
        return nothing
    end
    remember key as event_queue_keys[0]
    remember time as event_queue_vals[0]
    remove event_queue_keys[0] from event_queue_keys
    remove event_queue_vals[0] from event_queue_vals
    return {time: time, type: type, data: data}
end

create action pq_peek()
    if t.length(event_queue_keys) is equal to 0
        return nothing
    end
    return {time: event_queue_vals[0], key: event_queue_keys[0]}
end

; --- Simplified event queue (using parallel lists for time and type) ---
remember eq_times as []
remember eq_types as []
remember eq_datas as []

create action eq_push(time, type, data)
    remember i as 0
    repeat while i is less than t.length(eq_times)
        if eq_times[i] is greater than time
            break
        end
        change i by 1
    end
    ; Insert at position i by appending and rotating
    add time to eq_times
    add type to eq_types
    add data to eq_datas
    remember j as t.length(eq_times) - 1
    repeat while j is greater than i
        set eq_times[j] to eq_times[j - 1]
        set eq_types[j] to eq_types[j - 1]
        set eq_datas[j] to eq_datas[j - 1]
        change j by -1
    end
    set eq_times[i] to time
    set eq_types[i] to type
    set eq_datas[i] to data
end

create action eq_pop()
    if t.length(eq_times) is equal to 0
        return nothing
    end
    remember time as eq_times[0]
    remember type as eq_types[0]
    remember data as eq_datas[0]
    remove eq_times[0] from eq_times
    remove eq_types[0] from eq_types
    remove eq_datas[0] from eq_datas
    return {time: time, type: type, data: data}
end

create action eq_empty()
    return t.length(eq_times) is equal to 0
end

; --- Teller management ---
create action init_tellers()
    remember i as 0
    repeat while i is less than num_tellers
        add "IDLE" to teller_status
        change i by 1
    end
end

create action find_idle_teller()
    remember i as 0
    repeat while i is less than t.length(teller_status)
        if teller_status[i] is equal to "IDLE"
            return i
        end
        change i by 1
    end
    return -1
end

; --- Event handlers ---
create action handle_arrival()
    change total_customers by 1
    remember service_time as exp_random(service_rate)
    remember teller as find_idle_teller()
    if teller is not equal to -1
        set teller_status[teller] to "BUSY"
        remember depart_time as clock + service_time
        do eq_push(depart_time, "DEPARTURE", teller)
        change total_service_time by service_time
    otherwise
        change queue_length by 1
        if queue_length is greater than max_queue
            set max_queue to queue_length
        end
    end
    ; Schedule next arrival
    remember next_arrival as clock + exp_random(arrival_rate)
    if next_arrival is less than sim_duration
        do eq_push(next_arrival, "ARRIVAL", nothing)
    end
end

create action handle_departure(data)
    remember teller as data
    if queue_length is greater than 0
        change queue_length by -1
        remember service_time as exp_random(service_rate)
        remember depart_time as clock + service_time
        do eq_push(depart_time, "DEPARTURE", teller)
        change total_service_time by service_time
    otherwise
        set teller_status[teller] to "IDLE"
    end
    change completed_customers by 1
end

; --- Statistics ---
create action record_wait(arrival_time)
    change total_wait_time by (clock - arrival_time)
end

; --- Main simulation loop ---
create action run_simulation()
    do init_tellers()
    ; Schedule first arrival
    do eq_push(exp_random(arrival_rate), "ARRIVAL", nothing)

    remember event as nothing
    repeat while eq_empty() is equal to no
        set event to eq_pop()
        if event is equal to nothing
            break
        end
        set clock to event.time
        if clock is greater than or equal to sim_duration
            break
        end
        if event.type is equal to "ARRIVAL"
            do handle_arrival()
        otherwise
            if event.type is equal to "DEPARTURE"
                do handle_departure(event.data)
            end
        end
    end
end

; --- Run simulation ---
show "=== PROJECT 12: DISCRETE-EVENT BANK SIMULATION ==="
show "Config: arrival_rate=${arrival_rate}, service_rate=${service_rate}, tellers=${num_tellers}, duration=${sim_duration}"
show ""

do run_simulation()

show "Results:"
show "  Total customers: ${total_customers}"
show "  Completed: ${completed_customers}"
show "  Avg wait time: ${total_wait_time / completed_customers}"
show "  Avg service time: ${total_service_time / completed_customers}"
show "  Max queue length: ${max_queue}"
show "  Final queue: ${queue_length}"
show "  Utilization: ${total_service_time / (num_tellers * sim_duration)}"
show ""

; --- Assertions ---
do test(total_customers is greater than 0, "customers arrived")
do test(completed_customers is greater than 0, "customers served")
do test(completed_customers is less than or equal to total_customers, "served <= arrived")
do test(max_queue is greater than or equal to 0, "max queue non-negative")
do test(total_wait_time is greater than or equal to 0, "wait time non-negative")
do test(total_service_time is greater than 0, "service time positive")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} simulation assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end