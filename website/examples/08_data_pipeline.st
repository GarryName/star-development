; STAR Language Advanced Project: Data Processing Pipeline
; A CSV/JSON data processor with filtering, transformation, and aggregation

show "=== STAR DATA PIPELINE ==="
show ""

use files as f
use json as j
use text as t
use collections as c
use math as m
use time as time
use console as con

; --- Helper Functions ---
create action get_list_item(list, index)
    return list[index]
end

; --- Configuration ---
remember data_file as "sample_data.json"
remember output_file as "processed_data.json"

; --- Sample Data Generator ---
create action generate_sample_data()
    remember users as []
    remember i as 1
    remember name as ""
    remember age as 0
    remember department as ""
    remember salary as 0
    remember active as yes
    remember user as {}
    repeat while i is less than or equal to 20
        set name to "User" + i
        set age to 20 + (i * 3 % 50)
        set department to get_list_item(["Engineering", "Sales", "Marketing", "HR", "Finance"], i % 5)
        set salary to 40000 + (i * 1500 % 80000)
        set active to yes
        if i % 3 is equal to 0
            set active to no
        end
        set user to {
            id: i,
            name: name,
            age: age,
            department: department,
            salary: salary,
            active: active,
            skills: get_list_item([["Python", "SQL"], ["JavaScript", "React"], ["Java", "Spring"], ["Go", "Docker"], ["Rust", "WASM"]], i % 5)
        }
        add user to users
        change i by 1
    end
    remember data as {users: users, generated: time.current_time()}
    do f.write(data_file, j.encode(data))
    show "Generated sample data: " + t.length(users) + " users"
end

; --- Data Loading ---
create action load_data()
    try
        remember data as j.parse(f.read(data_file))
        show "Loaded data from " + data_file
        return data.users
    handle error as err
        show "Load failed: " + err.message
        return []
    end
end

; --- Filter Helper Functions ---
create action is_active(u)
    return u.active
end

create action is_dept(u)
    return u.department is equal to filter_dept_name
end

create action in_salary_range(u)
    return u.salary is greater than or equal to filter_min_sal and u.salary is less than or equal to filter_max_sal
end

create action in_age_range(u)
    return u.age is greater than or equal to filter_min_age and u.age is less than or equal to filter_max_age
end

; --- Transformation Functions ---
create action filter_active(users)
    remember result as []
    repeat for each u in users
        if u.active
            add u to result
        end
    end
    return result
end

create action filter_department(users, dept)
    remember result as []
    repeat for each u in users
        if u.department is equal to dept
            add u to result
        end
    end
    return result
end

create action filter_salary_range(users, min_sal, max_sal)
    remember result as []
    repeat for each u in users
        if u.salary is greater than or equal to min_sal and u.salary is less than or equal to max_sal
            add u to result
        end
    end
    return result
end

create action filter_age_range(users, min_age, max_age)
    remember result as []
    repeat for each u in users
        if u.age is greater than or equal to min_age and u.age is less than or equal to max_age
            add u to result
        end
    end
    return result
end

create action transform_add_bonus(users, bonus_pct)
    remember result as []
    repeat for each u in users
        remember bonus as u.salary * bonus_pct / 100
        remember new_user as {
            id: u.id,
            name: u.name,
            age: u.age,
            department: u.department,
            salary: u.salary,
            active: u.active,
            skills: u.skills,
            bonus: bonus,
            total_comp: u.salary + bonus
        }
        add new_user to result
    end
    return result
end

create action transform_anonymize(users)
    remember result as []
    repeat for each u in users
        remember new_user as {
            id: u.id,
            age: u.age,
            department: u.department,
            salary: u.salary,
            active: u.active
        }
        add new_user to result
    end
    return result
end

; --- Helper Functions for Aggregation ---
create action extract_salary(u)
    return u.salary
end

create action get_salaries(users, dept_name)
    remember filtered as []
    repeat for each u in users
        if u.department is equal to dept_name
            add u to filtered
        end
    end
    remember result as []
    repeat for each u in filtered
        add u.salary to result
    end
    return result
end

create action sum_list(numbers)
    remember total as 0
    repeat for each n in numbers
        change total by n
    end
    return total
end

create action min_list(numbers)
    if t.length(numbers) is equal to 0
        return 0
    end
    remember min_val as numbers[0]
    repeat for each n in numbers
        if n is less than min_val
            set min_val to n
        end
    end
    return min_val
end

create action max_list(numbers)
    if t.length(numbers) is equal to 0
        return 0
    end
    remember max_val as numbers[0]
    repeat for each n in numbers
        if n is greater than max_val
            set max_val to n
        end
    end
    return max_val
end

; --- Aggregation Functions ---
create action aggregate_by_department(users)
    remember depts as {
        "Engineering": {count: 0, total_salary: 0, ages: []},
        "Sales": {count: 0, total_salary: 0, ages: []},
        "Marketing": {count: 0, total_salary: 0, ages: []},
        "HR": {count: 0, total_salary: 0, ages: []},
        "Finance": {count: 0, total_salary: 0, ages: []}
    }
    repeat for each u in users
        remember dept as u.department
        change depts[dept].count by 1
        change depts[dept].total_salary by u.salary
        add u.age to depts[dept].ages
    end

    remember result as {
        "Engineering": {count: 0, avg_salary: 0, avg_age: 0, min_salary: 0, max_salary: 0},
        "Sales": {count: 0, avg_salary: 0, avg_age: 0, min_salary: 0, max_salary: 0},
        "Marketing": {count: 0, avg_salary: 0, avg_age: 0, min_salary: 0, max_salary: 0},
        "HR": {count: 0, avg_salary: 0, avg_age: 0, min_salary: 0, max_salary: 0},
        "Finance": {count: 0, avg_salary: 0, avg_age: 0, min_salary: 0, max_salary: 0}
    }
    repeat for each dept in depts
        remember stats as depts[dept]
        remember avg_sal as stats.total_salary / stats.count
        remember avg_age as sum_list(stats.ages) / stats.count
        remember salaries as get_salaries(users, dept)
        remember min_sal as 0
        remember max_sal as 0
        if t.length(salaries) is greater than 0
            set min_sal to min_list(salaries)
            set max_sal to max_list(salaries)
        end
        set result[dept] to {
            count: stats.count,
            avg_salary: avg_sal,
            avg_age: avg_age,
            min_salary: min_sal,
            max_salary: max_sal
        }
    end
    return result
end

create action aggregate_skills(users)
    remember skill_counts as []
    repeat for each u in users
        repeat for each skill in u.skills
            remember found as no
            repeat for each sc in skill_counts
                if sc.skill is equal to skill
                    set found to yes
                    change sc.count by 1
                end
            end
            if found is equal to no
                remember new_sc as {skill: skill, count: 1}
                add new_sc to skill_counts
            end
        end
    end
    return skill_counts
end

create action salary_desc(a, b)
    if b.salary is not equal to a.salary
        return b.salary - a.salary
    end
    return 0
end

create action skill_count_desc(a, b)
    if b.count is not equal to a.count
        return b.count - a.count
    end
    return 0
end

create action top_earners(users, n)
    ; Manual sort by salary descending (bubble sort)
    remember sorted as users
    remember n_users as t.length(sorted)
    remember sort_outer as 0
    remember sort_inner as 0
    remember temp as {}
    repeat while sort_outer is less than n_users
        set sort_inner to 0
        repeat while sort_inner is less than n_users - sort_outer - 1
            if sorted[sort_inner].salary is less than sorted[sort_inner + 1].salary
                set temp to sorted[sort_inner]
                set sorted[sort_inner] to sorted[sort_inner + 1]
                set sorted[sort_inner + 1] to temp
            end
            change sort_inner by 1
        end
        change sort_outer by 1
    end
    remember result as []
    remember i as 0
    repeat while i is less than n and i is less than t.length(sorted)
        add sorted[i] to result
        change i by 1
    end
    return result
end

; --- Report Generation ---
create action generate_report(users)
    show ""
    show "=== DATA PIPELINE REPORT ==="
    show "Total users: " + t.length(users)

    remember active_users as filter_active(users)
    show "Active users: " + t.length(active_users)

    remember by_dept as aggregate_by_department(users)
    show ""
    show "By Department:"
    repeat for each dept in by_dept
        remember stats as by_dept[dept]
        show "  " + dept + ": " + stats.count + " users, Avg salary: " + m.round(stats.avg_salary, 0) + ", Avg age: " + m.round(stats.avg_age, 1)
    end

    remember skills as aggregate_skills(users)
    show ""
    show "Top Skills:"
    ; Manual sort by count descending (bubble sort)
    remember n as t.length(skills)
    remember sort_outer as 0
    remember sort_inner as 0
    repeat while sort_outer is less than n
        set sort_inner to 0
        repeat while sort_inner is less than n - sort_outer - 1
            if skills[sort_inner].count is less than skills[sort_inner + 1].count
                remember temp as skills[sort_inner]
                set skills[sort_inner] to skills[sort_inner + 1]
                set skills[sort_inner + 1] to temp
            end
            change sort_inner by 1
        end
        change sort_outer by 1
    end
    repeat for each sc in skills
        if sc.count is greater than 1
            show "  " + sc.skill + ": " + sc.count
        end
    end

    show ""
    show "Top 5 Earners:"
    remember top5 as top_earners(users, 5)
    repeat for each u in top5
        show "  " + u.name + " (" + u.department + "): $" + u.salary
    end
end

; --- Pipeline Execution ---
create action run_pipeline()
    do generate_sample_data()
    remember users as load_data()

    if t.length(users) is equal to 0
        show "No data to process."
        return
    end

    show ""
    show "=== PROCESSING PIPELINE ==="

    ; Step 1: Filter active users
    remember step1 as filter_active(users)
    show "Step 1 - Active users: " + t.length(step1)

    ; Step 2: Filter salary range
    remember step2 as filter_salary_range(step1, 50000, 100000)
    show "Step 2 - Salary 50k-100k: " + t.length(step2)

    ; Step 3: Add bonus
    remember step3 as transform_add_bonus(step2, 10)
    show "Step 3 - Added 10% bonus"

    ; Step 4: Generate report
    do generate_report(step3)

    ; Save processed data
    remember output as {processed: step3, timestamp: time.current_time()}
    try
        do f.write(output_file, j.encode(output))
        show ""
        show "Saved processed data to " + output_file
    handle error as err
        show "Save failed: " + err.message
    end
end

; --- Interactive Menu ---
create action show_menu()
    show ""
    show "=== DATA PIPELINE MENU ==="
    show "1. Generate sample data"
    show "2. Load and process data"
    show "3. Filter by department"
    show "4. Filter by salary range"
    show "5. Filter by age range"
    show "6. Generate full report"
    show "7. Show top earners"
    show "8. Show skill distribution"
    show "9. Anonymize and export"
    show "0. Exit"
    show ""
end

create action handle_filter_dept()
    remember dept as con.ask("Department (Engineering/Sales/Marketing/HR/Finance): ")
    remember users as load_data()
    remember filtered as filter_department(users, dept)
    show "Found " + t.length(filtered) + " users in " + dept
    repeat for each u in filtered
        show "  " + u.name + " - $" + u.salary
    end
end

create action handle_filter_salary()
    remember min_str as con.ask("Min salary: ")
    remember min_sal as min_str + 0
    remember max_str as con.ask("Max salary: ")
    remember max_sal as max_str + 0
    remember users as load_data()
    remember filtered as filter_salary_range(users, min_sal, max_sal)
    show "Found " + t.length(filtered) + " users in range $" + min_sal + "-$" + max_sal
    repeat for each u in filtered
        show "  " + u.name + " (" + u.department + "): $" + u.salary
    end
end

create action handle_filter_age()
    remember min_str as con.ask("Min age: ")
    remember min_age as min_str + 0
    remember max_str as con.ask("Max age: ")
    remember max_age as max_str + 0
    remember users as load_data()
    remember filtered as filter_age_range(users, min_age, max_age)
    show "Found " + t.length(filtered) + " users aged " + min_age + "-" + max_age
    repeat for each u in filtered
        show "  " + u.name + " (age " + u.age + "): $" + u.salary
    end
end

create action handle_top_earners()
    remember n_str as con.ask("How many top earners? [5]: ")
    remember n as 5
    if t.length(n_str) is greater than 0
        set n to n_str + 0
    end
    remember users as load_data()
    remember top as top_earners(users, n)
    show "Top " + n + " Earners:"
    repeat for each u in top
        show "  " + u.name + " (" + u.department + "): $" + u.salary
    end
end

create action handle_skills()
    remember users as load_data()
    remember skills as aggregate_skills(users)
    remember sorted as c.sort(skills, count_desc)
    show "Skill Distribution:"
    repeat for each skill in sorted
        show "  " + skill + ": " + skills[skill]
    end
end

create action handle_anonymize()
    remember users as load_data()
    remember anon as transform_anonymize(users)
    remember output as {users: anon, anonymized: yes, timestamp: time.current_time()}
    try
        do f.write("anonymized_data.json", j.encode(output))
        show "Anonymized data saved to anonymized_data.json"
    handle error as err
        show "Save failed: " + err.message
    end
end

; --- Main Loop ---
do generate_sample_data()

show "Welcome to STAR Data Pipeline!"
show "Sample data generated. Run option 2 to process."

remember choice as ""
repeat while yes
    do show_menu()
    set choice to con.ask("> ")

    if choice is equal to "0" or choice is equal to "exit" or choice is equal to "quit"
        show "Goodbye!"
        break
    end

    if choice is equal to "1"
        do generate_sample_data()
    otherwise
        if choice is equal to "2"
            remember users as load_data()
            do run_pipeline()
        otherwise
            if choice is equal to "3"
                do handle_filter_dept()
            otherwise
                if choice is equal to "4"
                    do handle_filter_salary()
                otherwise
                    if choice is equal to "5"
                        do handle_filter_age()
                    otherwise
                        if choice is equal to "6"
                            remember users as load_data()
                            do generate_report(users)
                        otherwise
                            if choice is equal to "7"
                                do handle_top_earners()
                            otherwise
                                if choice is equal to "8"
                                    do handle_skills()
                                otherwise
                                    if choice is equal to "9"
                                        do handle_anonymize()
                                    otherwise
                                        show "Unknown option. Try 0-9."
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