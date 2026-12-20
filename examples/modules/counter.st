; Counter module - demonstrates module-level state

remember count as 0

create action increment()
    change count by 1
    return count
end

create action get_count()
    return count
end

create action reset()
    set count to 0
end