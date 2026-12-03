create action greet(name)
show "Hello, " + name
end

create action square(value)
return value * value
end

do greet("STAR")
remember result as square(6)
show result
