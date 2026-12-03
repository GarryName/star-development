use math as m
use text as t
create action greet(name as "World", greeting as "Hello")
    return "${greeting}, ${t.uppercase(name)}!"
end
show greet()
show greet("STAR", "Welcome")
remember values as [3, 1, 2]
show m.max(values[0], values[1], values[2])
try
    show values[9]
handle error as problem
    show "Handled: ${problem.message}"
end
remember count as 0
repeat for each value in values
    if value is equal to 1
        continue repeating
    end
    change count by 1
end
show "Processed ${count} values"
