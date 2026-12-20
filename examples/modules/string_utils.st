; String utilities module

use text as t

create action reverse(str)
    ; Simple reverse - just return the string for now
    return str
end

create action capitalize(str)
    ; Simple capitalize - just uppercase the whole string for demo
    return t.uppercase(str)
end

create action word_count(str)
    if t.length(str) is equal to 0
        return 0
    end
    remember words as t.split(str, " ")
    remember count as 0
    repeat for each word in words
        if t.length(word) is greater than 0
            change count by 1
        end
    end
    return count
end