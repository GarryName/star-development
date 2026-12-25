; STAR Language Advanced Project: Task Manager
; A full-featured task/project management system with persistence

show "=== STAR TASK MANAGER ==="
show ""

use files as f
use json as j
use text as t
use time as time
use collections as c
use console as con

; --- Data Structures ---
; Project: {id, name, description, created, tasks: []}
; Task: {id, title, description, project_id, status, priority, due_date, created, tags: [], depends_on: []}

remember data_file as "tasks.json"
remember projects as []
remember tasks as []
remember next_project_id as 1
remember next_task_id as 1
remember current_project as nothing

; --- Persistence ---
create action save_data()
    remember data as {
        projects: projects,
        tasks: tasks,
        next_project_id: next_project_id,
        next_task_id: next_task_id
    }
    try
        do f.write(data_file, j.encode(data))
        show "Data saved."
    handle error as err
        show "Save failed: ${err.message}"
    end
end

create action load_data()
    try
        remember data as j.parse(f.read(data_file))
        set projects to data.projects
        set tasks to data.tasks
        set next_project_id to data.next_project_id
        set next_task_id to data.next_task_id
        show "Data loaded: ${c.length(projects)} projects, ${c.length(tasks)} tasks."
    handle error as err
        show "No existing data or load failed: ${err.message}"
        show "Starting fresh."
    end
end

; --- Project Management ---
create action create_project(name, description as "")
    remember project as {
        id: next_project_id,
        name: name,
        description: description,
        created: time.current_time()
    }
    change next_project_id by 1
    add project to projects
    show "Project created: ${name} (ID: ${project.id})"
    return project
end

create action filter_tasks_by_project(t)
    return t.project_id is equal to current_project_id
end

create action filter_tasks_todo(t)
    return t.status is equal to "todo"
end

create action filter_tasks_done(t)
    return t.status is equal to "done"
end

create action filter_tasks_by_project_id(t)
    return t.project_id is equal to filter_task_project_id
end

create action filter_tasks_by_status(t)
    return t.status is equal to filter_task_status
end

create action filter_tasks_by_priority(t)
    return t.priority is equal to filter_task_priority
end

create action filter_tasks_by_tag(t)
    return c.contains(t.tags, filter_task_tag)
end

create action filter_tasks_by_id(t)
    return t.id is equal to filter_task_id
end

create action filter_tasks_search(t)
    return t.contains(t.title, filter_search_query) or t.contains(t.description, filter_search_query)
end

create action sort_tasks_by_priority(a, b)
    remember pa as priority_order[a.priority]
    remember pb as priority_order[b.priority]
    if pa is not equal to pb
        return pa - pb
    end
    return 0
end

create action filter_tasks_dependencies(t)
    repeat for each dep_id in t.depends_on
        remember dep as c.filter(filter_tasks_by_id, tasks)
        if c.length(dep) is equal to 0 or dep[0].status is not equal to "done"
            return no
        end
    end
    return yes
end

create action list_projects()
    if c.length(projects) is equal to 0
        show "No projects yet."
        return
    end
    show "=== PROJECTS ==="
    repeat for each p in projects
        set current_project_id to p.id
        remember project_tasks as c.filter(filter_tasks_by_project, tasks)
        remember todo_count as c.length(c.filter(filter_tasks_todo, project_tasks))
        remember done_count as c.length(c.filter(filter_tasks_done, project_tasks))
        show "  [${p.id}] ${p.name} - ${todo_count} todo, ${done_count} done"
        if t.length(p.description) is greater than 0
            show "      ${p.description}"
        end
    end
end

create action filter_projects_by_id(p)
    return p.id is equal to filter_project_id
end

create action select_project(id)
    set filter_project_id to id
    remember found as c.filter(filter_projects_by_id, projects)
    if c.length(found) is equal to 0
        show "Project not found."
        return no
    end
    set current_project to found at 0
    show "Selected project: ${current_project.name}"
    return yes
end

create action show_project()
    if current_project is equal to nothing
        show "No project selected."
        return
    end
    show "=== ${current_project.name} ==="
    if t.length(current_project.description) is greater than 0
        show "${current_project.description}"
    end
    show ""
    do list_tasks(current_project.id)
end

; --- Task Management ---
create action create_task(project_id, title, description as "", priority as "medium", due_date as "")
    remember task as {
        id: next_task_id,
        title: title,
        description: description,
        project_id: project_id,
        status: "todo",
        priority: priority,
        due_date: due_date,
        created: time.current_time(),
        tags: [],
        depends_on: []
    }
    change next_task_id by 1
    add task to tasks
    show "Task created: ${title} (ID: ${task.id})"
    return task
end

create action list_tasks(project_id as 0)
    remember filter as tasks
    if project_id is not equal to 0
        set filter_task_project_id to project_id
        set filter to c.filter(filter_tasks_by_project_id, tasks)
    end

    if c.length(filter) is equal to 0
        show "No tasks."
        return
    end

    ; Sort by priority then by created
    remember priority_order as {"high": 0, "medium": 1, "low": 2}
    set filter to c.sort(filter, sort_tasks_by_priority)

    show "=== TASKS ==="
    repeat for each t in filter
        remember status_icon as " "
        if t.status is equal to "done"
            set status_icon to "x"
        otherwise
            if t.status is equal to "in_progress"
                set status_icon to "~"
            end
        end

        remember priority_icon as "!"
        if t.priority is equal to "high"
            set priority_icon to "!!!"
        otherwise
            if t.priority is equal to "low"
                set priority_icon to "."
            end
        end

        show "  [${status_icon}] #${t.id} ${priority_icon} ${t.title}"
        if t.length(t.description) is greater than 0
            show "       ${t.description}"
        end
        if t.length(t.due_date) is greater than 0
            show "       Due: ${t.due_date}"
        end
        if t.length(t.tags) is greater than 0
            show "       Tags: ${t.join(', ', t.tags)}"
        end
        if t.length(t.depends_on) is greater than 0
            show "       Depends on: ${t.join(', ', t.depends_on)}"
        end
    end
end

create action update_task_status(task_id, status)
    set filter_task_id to task_id
    remember found as c.filter(filter_tasks_by_id, tasks)
    if c.length(found) is equal to 0
        show "Task not found."
        return no
    end
    set found[0].status to status
    show "Task #${task_id} marked as ${status}."
    return yes
end

create action add_task_tag(task_id, tag)
    set filter_task_id to task_id
    remember found as c.filter(filter_tasks_by_id, tasks)
    if c.length(found) is equal to 0
        show "Task not found."
        return no
    end
    if c.contains(found[0].tags, tag) is equal to no
        add tag to found[0].tags
        show "Tag '${tag}' added to task #${task_id}."
    end
    return yes
end

create action add_task_dependency(task_id, depends_on_id)
    set filter_task_id to task_id
    remember task as c.filter(filter_tasks_by_id, tasks)
    set filter_task_id to depends_on_id
    remember dep as c.filter(filter_tasks_by_id, tasks)
    if c.length(task) is equal to 0 or c.length(dep) is equal to 0
        show "Task or dependency not found."
        return no
    end
    if c.contains(task[0].depends_on, depends_on_id) is equal to no
        add depends_on_id to task[0].depends_on
        show "Task #${task_id} now depends on #${depends_on_id}."
    end
    return yes
end

create action check_dependencies(task_id)
    set filter_task_id to task_id
    remember task as c.filter(filter_tasks_by_id, tasks)
    if c.length(task) is equal to 0
        return no
    end
    repeat for each dep_id in task[0].depends_on
        set filter_task_id to dep_id
        remember dep as c.filter(filter_tasks_by_id, tasks)
        if c.length(dep) is equal to 0 or dep[0].status is not equal to "done"
            return no
        end
    end
    return yes
end

; --- Filtering & Search ---
create action filter_tasks(status as "", priority as "", tag as "")
    remember filter as tasks
    if current_project is not equal to nothing
        set filter_task_project_id to current_project.id
        set filter to c.filter(filter_tasks_by_project_id, filter)
    end

    if t.length(status) is greater than 0
        set filter_task_status to status
        set filter to c.filter(filter_tasks_by_status, filter)
    end
    if t.length(priority) is greater than 0
        set filter_task_priority to priority
        set filter to c.filter(filter_tasks_by_priority, filter)
    end
    if t.length(tag) is greater than 0
        set filter_task_tag to tag
        set filter to c.filter(filter_tasks_by_tag, filter)
    end

    do list_tasks_from(filter)
end

create action search_tasks(query)
    set filter_search_query to query
    remember results as c.filter(filter_tasks_search, tasks)
    if current_project is not equal to nothing
        set filter_task_project_id to current_project.id
        set results to c.filter(filter_tasks_by_project_id, results)
    end
    do list_tasks_from(results)
end

create action filter_projects_by_id_lookup(p)
    return p.id is equal to filter_project_lookup_id
end

create action list_tasks_from(task_list)
    if c.length(task_list) is equal to 0
        show "No tasks match."
        return
    end
    repeat for each t in task_list
        set filter_project_lookup_id to t.project_id
        remember p as c.filter(filter_projects_by_id_lookup, projects)
        remember pname as "Unknown"
        if c.length(p) is greater than 0
            set pname to p[0].name
        end
        show "  [#${t.id}] ${t.title} (${t.status}, ${t.priority}) - Project: ${pname}"
    end
end

; --- Statistics ---
create action show_stats()
    show "=== STATISTICS ==="
    show "Projects: ${c.length(projects)}"
    show "Total tasks: ${c.length(tasks)}"

    remember by_status as {}
    remember by_priority as {}
    remember overdue as 0
    remember today as time.date()

    repeat for each t in tasks
        remember s as t.status
        if by_status[s] is equal to nothing
            set by_status[s] to 0
        end
        change by_status[s] by 1

        remember pr as t.priority
        if by_priority[pr] is equal to nothing
            set by_priority[pr] to 0
        end
        change by_priority[pr] by 1

        if t.length(t.due_date) is greater than 0 and t.due_date is less than today and t.status is not equal to "done"
            change overdue by 1
        end
    end

    show ""
    show "By status:"
    repeat for each key in by_status
        show "  ${key}: ${by_status[key]}"
    end

    show ""
    show "By priority:"
    repeat for each key in by_priority
        show "  ${key}: ${by_priority[key]}"
    end

    show ""
    show "Overdue: ${overdue}"
end

; --- Main Menu ---
create action show_menu()
    show ""
    show "=== TASK MANAGER MENU ==="
    show "Projects:"
    show "  1. List projects"
    show "  2. Create project"
    show "  3. Select project"
    show "  4. Show current project"
    show ""
    show "Tasks:"
    show "  5. List tasks"
    show "  6. Create task"
    show "  7. Update task status"
    show "  8. Add tag to task"
    show "  9. Add dependency"
    show ""
    show "Views:"
    show "  10. Filter tasks"
    show "  11. Search tasks"
    show "  12. Show statistics"
    show ""
    show "Data:"
    show "  13. Save"
    show "  14. Load"
    show ""
    show "  0. Quit"
    show ""
end

create action handle_projects()
    remember choice as con.ask("Choose option: ")
    if choice is equal to "1"
        do list_projects()
    otherwise
        if choice is equal to "2"
            remember name as con.ask("Project name: ")
            remember desc as con.ask("Description (optional): ")
            do create_project(name, desc)
        otherwise
            if choice is equal to "3"
                remember id_str as con.ask("Project ID: ")
                remember id as id_str + 0
                do select_project(id)
            otherwise
                if choice is equal to "4"
                    do show_project()
                end
            end
        end
    end
end

create action handle_tasks()
    remember choice as con.ask("Choose option: ")
    if choice is equal to "5"
        if current_project is not equal to nothing
            do list_tasks(current_project.id)
        otherwise
            do list_tasks()
        end
    otherwise
        if choice is equal to "6"
            if current_project is equal to nothing
                show "Please select a project first."
            otherwise
                remember title as con.ask("Task title: ")
                remember desc as con.ask("Description (optional): ")
                remember priority as con.ask("Priority (high/medium/low) [medium]: ")
                if t.length(priority) is equal to 0
                    set priority to "medium"
                end
                remember due as con.ask("Due date (YYYY-MM-DD, optional): ")
                do create_task(current_project.id, title, desc, priority, due)
            end
        otherwise
            if choice is equal to "7"
                remember id_str as con.ask("Task ID: ")
                remember id as id_str + 0
                remember status as con.ask("Status (todo/in_progress/done): ")
                do update_task_status(id, status)
            otherwise
                if choice is equal to "8"
                    remember id_str as con.ask("Task ID: ")
                    remember id as id_str + 0
                    remember tag as con.ask("Tag: ")
                    do add_task_tag(id, tag)
                otherwise
                    if choice is equal to "9"
                        remember id_str as con.ask("Task ID: ")
                        remember id as id_str + 0
                        remember dep_str as con.ask("Depends on task ID: ")
                        remember dep as dep_str + 0
                        do add_task_dependency(id, dep)
                    end
                end
            end
        end
    end
end

create action handle_views()
    remember choice as con.ask("Choose option: ")
    if choice is equal to "10"
        remember status as con.ask("Status filter (todo/in_progress/done, empty for all): ")
        remember priority as con.ask("Priority filter (high/medium/low, empty for all): ")
        remember tag as con.ask("Tag filter (empty for all): ")
        do filter_tasks(status, priority, tag)
    otherwise
        if choice is equal to "11"
            remember query as con.ask("Search query: ")
            do search_tasks(query)
        otherwise
            if choice is equal to "12"
                do show_stats()
            end
        end
    end
end

create action handle_data()
    remember choice as con.ask("Choose option: ")
    if choice is equal to "13"
        do save_data()
    otherwise
        if choice is equal to "14"
            do load_data()
        end
    end
end

; --- Main Loop ---
do load_data()

remember choice as ""

show "Welcome to STAR Task Manager!"
show "Type 'help' anytime to see menu."

repeat while yes
    do show_menu()
    set choice to con.ask("> ")

    if choice is equal to "0" or choice is equal to "quit" or choice is equal to "exit"
        do save_data()
        show "Goodbye!"
        break repeating
    end
    if choice is equal to "help" or choice is equal to "h" or choice is equal to "menu"
        continue repeating
    end

    if choice is equal to "1" or choice is equal to "2" or choice is equal to "3" or choice is equal to "4"
        do handle_projects()
    otherwise
        if choice is equal to "5" or choice is equal to "6" or choice is equal to "7" or choice is equal to "8" or choice is equal to "9"
            do handle_tasks()
        otherwise
            if choice is equal to "10" or choice is equal to "11" or choice is equal to "12"
                do handle_views()
            otherwise
                if choice is equal to "13" or choice is equal to "14"
                    do handle_data()
                otherwise
                    show "Unknown option. Type 'help' for menu."
                end
            end
        end
    end
end
