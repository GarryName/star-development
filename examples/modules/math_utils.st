; Math utilities module

remember PI as 3.141592653589793

create action circle_area(radius)
    return PI * radius * radius
end

create action factorial(n)
    if n is less than or equal to 1
        return 1
    otherwise
        return n * factorial(n - 1)
    end
end

create action fibonacci(n)
    if n is less than or equal to 1
        return n
    otherwise
        return fibonacci(n - 1) + fibonacci(n - 2)
    end
end