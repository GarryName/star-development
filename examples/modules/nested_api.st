; Nested API module - demonstrates nested imports

use "math_utils.st" as math_utils

create action get_message()
    return "Hello from nested API!"
end

create action get_value()
    return math_utils.circle_area(10)
end