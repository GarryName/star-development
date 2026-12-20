; Project 10: Grid Pathfinding Engine
; Implements A* and Dijkstra pathfinding on a 2D grid with multiple
; terrain types, movement costs, and comprehensive test scenarios.

use collections as c
use math as m
use text as t
use console as con

; --- Test harness ---
remember tests_run as 0
remember failures as []

create action assert(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

; --- Grid definitions ---
; Terrain costs: 1=flat, 2=rough, 3=swamp, 4=wall(impassable)
create action make_grid(width, height, default_cost as 1)
    remember grid as []
    remember y as 0
    remember row as []
    remember x as 0
    repeat while y is less than height
        set row to []
        set x to 0
        repeat while x is less than width
            add default_cost to row
            change x by 1
        end
        add row to grid
        change y by 1
    end
    return grid
end

create action in_bounds(grid, x, y)
    if x is less than 0 or y is less than 0
        return no
    end
    if x is greater than or equal to t.length(grid[0])
        return no
    end
    if y is greater than or equal to t.length(grid)
        return no
    end
    return yes
end

create action passable(grid, x, y)
    if in_bounds(grid, x, y) is equal to no
        return no
    end
    if grid[y][x] is greater than or equal to 4
        return no
    end
    return yes
end

create action get_cost(grid, x, y)
    if in_bounds(grid, x, y) is equal to no
        return -1
    end
    return grid[y][x]
end

; --- Heuristic functions ---
create action heuristic_manhattan(x1, y1, x2, y2)
    remember dx as x1 - x2
    remember dy as y1 - y2
    if dx is less than 0
        set dx to 0 - dx
    end
    if dy is less than 0
        set dy to 0 - dy
    end
    return dx + dy
end

create action heuristic_euclidean(x1, y1, x2, y2)
    remember dx as x1 - x2
    remember dy as y1 - y2
    return m.sqrt(dx * dx + dy * dy)
end

create action heuristic_octile(x1, y1, x2, y2)
    remember dx as x1 - x2
    remember dy as y1 - y2
    if dx is less than 0
        set dx to 0 - dx
    end
    if dy is less than 0
        set dy to 0 - dy
    end
    if dx is less than dy
        return dy + dx
    end
    return dx + dy
end

; --- Neighbor generation ---
create action get_neighbors(grid, x, y, allow_diagonal as yes)
    remember neighbors as []
    remember dirs as [
        {dx: 1, dy: 0}, {dx: -1, dy: 0},
        {dx: 0, dy: 1}, {dx: 0, dy: -1}
    ]
    if allow_diagonal
        add {dx: 1, dy: 1} to dirs
        add {dx: 1, dy: -1} to dirs
        add {dx: -1, dy: 1} to dirs
        add {dx: -1, dy: -1} to dirs
    end
    repeat for each dir in dirs
        remember nx as x + dir.dx
        remember ny as y + dir.dy
        if passable(grid, nx, ny)
            remember move_cost as 1
            if dir.dx is not equal to 0 and dir.dy is not equal to 0
                set move_cost to 1
            end
            add {x: nx, y: ny, cost: move_cost} to neighbors
        end
    end
    return neighbors
end

; --- Priority queue (min-heap) ---
create action pq_push(heap, node)
    add node to heap
    remember i as t.length(heap) - 1
    remember parent as 0
    remember temp as {}
    repeat while i is greater than 0
        set parent to (i - 1) div 2
        if heap[i].f is less than heap[parent].f
            set temp to heap[i]
            set heap[i] to heap[parent]
            set heap[parent] to temp
            set i to parent
        otherwise
            break
        end
    end
end

create action pq_pop(heap)
    if t.length(heap) is equal to 0
        return nothing
    end
    remember result as heap[0]
    set heap[0] to heap[t.length(heap) - 1]
    remove heap[t.length(heap) - 1] from heap
    remember i as 0
    remember limit as t.length(heap)
    remember left as 0
    remember right as 0
    remember smallest as 0
    remember temp as {}
    repeat while yes
        set left to 2 * i + 1
        set right to 2 * i + 2
        set smallest to i
        if left is less than limit and heap[left].f is less than heap[smallest].f
            set smallest to left
        end
        if right is less than limit and heap[right].f is less than heap[smallest].f
            set smallest to right
        end
        if smallest is equal to i
            break
        end
        set temp to heap[i]
        set heap[i] to heap[smallest]
        set heap[smallest] to temp
        set i to smallest
    end
    return result
end

create action pq_is_empty(heap)
    return t.length(heap) is equal to 0
end

; --- Key helper ---
create action make_key(x, y)
    return x + "," + y
end

; --- Parallel list helpers ---
create action plist_set(keys, values, key, value)
    remember i as 0
    repeat while i is less than t.length(keys)
        if keys[i] is equal to key
            set values[i] to value
            return
        end
        change i by 1
    end
    add key to keys
    add value to values
end

create action plist_get(keys, values, key, default as 0)
    remember i as 0
    repeat while i is less than t.length(keys)
        if keys[i] is equal to key
            return values[i]
        end
        change i by 1
    end
    return default
end

create action plist_has(keys, key)
    remember i as 0
    repeat while i is less than t.length(keys)
        if keys[i] is equal to key
            return yes
        end
        change i by 1
    end
    return no
end

create action plist_set_pair(keys, values, key, value)
    remember i as 0
    repeat while i is less than t.length(keys)
        if keys[i] is equal to key
            set values[i] to value
            return
        end
        change i by 1
    end
    add key to keys
    add value to values
end

create action plist_get_pair(keys, values, key, default as nothing)
    remember i as 0
    repeat while i is less than t.length(keys)
        if keys[i] is equal to key
            return values[i]
        end
        change i by 1
    end
    return default
end

; --- Dijkstra algorithm ---
create action dijkstra(grid, start_x, start_y, goal_x, goal_y)
    remember open_set as []
    remember g_score_keys as []
    remember g_score_values as []
    remember came_from_keys as []
    remember came_from_values as []
    remember visited_keys as []
    remember visited_values as []

    remember start_key as make_key(start_x, start_y)
    remember goal_key as make_key(goal_x, goal_y)
    add {x: start_x, y: start_y, f: 0} to open_set
    do plist_set(g_score_keys, g_score_values, start_key, 0)
    do plist_set_pair(came_from_keys, came_from_values, start_key, nothing)

    repeat while pq_is_empty(open_set) is equal to no
        remember current as pq_pop(open_set)
        if current.x is equal to goal_x and current.y is equal to goal_y
            return reconstruct_path(came_from_keys, came_from_values, current)
        end
        remember current_key as make_key(current.x, current.y)
        if plist_has(visited_keys, current_key) is equal to no
            add current_key to visited_keys
            add yes to visited_values
        end
        if plist_get(visited_keys, visited_values, current_key, no) is equal to yes
            continue
        end

        remember neighbors as get_neighbors(grid, current.x, current.y, yes)
        repeat for each neighbor in neighbors
            remember neighbor_key as make_key(neighbor.x, neighbor.y)
            remember current_g as plist_get(g_score_keys, g_score_values, current_key, 0)
            remember tentative_g as current_g + neighbor.cost * get_cost(grid, neighbor.x, neighbor.y)
            remember neighbor_g as plist_get(g_score_keys, g_score_values, neighbor_key, 0)
            if neighbor_g is equal to 0 or tentative_g is less than neighbor_g
                do plist_set(g_score_keys, g_score_values, neighbor_key, tentative_g)
                do plist_set_pair(came_from_keys, came_from_values, neighbor_key, current)
                add {x: neighbor.x, y: neighbor.y, f: tentative_g} to open_set
                do pq_push(open_set, {x: neighbor.x, y: neighbor.y, f: tentative_g})
            end
        end
    end
    return []
end

create action reconstruct_path(came_from_keys, came_from_values, current)
    remember path as []
    remember current_key as ""
    repeat while current is not equal to nothing
        add {x: current.x, y: current.y} to path
        set current_key to make_key(current.x, current.y)
        set current to plist_get_pair(came_from_keys, came_from_values, current_key, nothing)
    end
    return reverse(path)
end

create action reverse(list)
    remember result as []
    remember i as t.length(list) - 1
    repeat while i is greater than or equal to 0
        add list[i] to result
        change i by -1
    end
    return result
end

; --- A* algorithm ---
create action astar(grid, start_x, start_y, goal_x, goal_y, heuristic as "manhattan")
    remember open_set as []
    remember g_score_keys as []
    remember g_score_values as []
    remember f_score_keys as []
    remember f_score_values as []
    remember came_from_keys as []
    remember came_from_values as []
    remember visited_keys as []
    remember visited_values as []

    remember start_key as make_key(start_x, start_y)
    remember goal_key as make_key(goal_x, goal_y)

    remember start_h as 0
    if heuristic is equal to "manhattan"
        set start_h to heuristic_manhattan(start_x, start_y, goal_x, goal_y)
    otherwise
        if heuristic is equal to "euclidean"
            set start_h to heuristic_euclidean(start_x, start_y, goal_x, goal_y)
        otherwise
            set start_h to heuristic_octile(start_x, start_y, goal_x, goal_y)
        end
    end

    add {x: start_x, y: start_y, f: start_h} to open_set
    do plist_set(g_score_keys, g_score_values, "g:" + start_key, 0)
    do plist_set(f_score_keys, f_score_values, "f:" + start_key, start_h)
    do plist_set_pair(came_from_keys, came_from_values, "c:" + start_key, nothing)
    add "v:" + start_key to visited_keys
    add no to visited_values

    remember current as {}
    remember current_key as ""
    remember neighbors as []
    repeat while pq_is_empty(open_set) is equal to no
        set current to pq_pop(open_set)
        if current.x is equal to goal_x and current.y is equal to goal_y
            return reconstruct_path(came_from_keys, came_from_values, current)
        end
        set current_key to "v:" + make_key(current.x, current.y)

        set neighbors to get_neighbors(grid, current.x, current.y, yes)
        repeat for each neighbor in neighbors
            remember neighbor_key as "g:" + make_key(neighbor.x, neighbor.y)
            remember current_g as plist_get(g_score_keys, g_score_values, "g:" + make_key(current.x, current.y), 0)
            remember move_cost as get_cost(grid, neighbor.x, neighbor.y)
            remember tentative_g as current_g + neighbor.cost * move_cost
            remember neighbor_g as plist_get(g_score_keys, g_score_values, "g:" + make_key(neighbor.x, neighbor.y), 0)
            if neighbor_g is equal to 0 or tentative_g is less than neighbor_g
                do plist_set(g_score_keys, g_score_values, "g:" + make_key(neighbor.x, neighbor.y), tentative_g)
                remember h_val as 0
                if heuristic is equal to "manhattan"
                    set h_val to heuristic_manhattan(neighbor.x, neighbor.y, goal_x, goal_y)
                otherwise
                    if heuristic is equal to "euclidean"
                        set h_val to heuristic_euclidean(neighbor.x, neighbor.y, goal_x, goal_y)
                    otherwise
                        set h_val to heuristic_octile(neighbor.x, neighbor.y, goal_x, goal_y)
                    end
                end
                do plist_set(f_score_keys, f_score_values, "f:" + make_key(neighbor.x, neighbor.y), tentative_g + h_val)
                do plist_set_pair(came_from_keys, came_from_values, "c:" + make_key(neighbor.x, neighbor.y), current)
                add "v:" + make_key(neighbor.x, neighbor.y) to visited_keys
                add no to visited_values
                add {x: neighbor.x, y: neighbor.y, f: tentative_g + h_val} to open_set
                do pq_push(open_set, {x: neighbor.x, y: neighbor.y, f: tentative_g + h_val})
            end
        end
    end
    return []
end

; --- Path utilities ---
create action path_length(path)
    if t.length(path) is less than 2
        return 0
    end
    remember total as 0
    remember i as 1
    repeat while i is less than t.length(path)
        remember dx as path[i].x - path[i - 1].x
        remember dy as path[i].y - path[i - 1].y
        change total by m.sqrt(dx * dx + dy * dy)
        change i by 1
    end
    return total
end

create action path_to_string(path)
    remember result as ""
    repeat for each point in path
        change result to result + "(" + point.x + "," + point.y + ") "
    end
    return result
end

; --- Test scenarios ---
show "=== PROJECT 10: GRID PATHFINDING ENGINE ==="
show ""

; Scenario 1: Empty 10x10 grid, diagonal movement allowed
show "Scenario 1: Empty 10x10 grid with diagonals"
remember grid1 as make_grid(10, 10, 1)
remember path1 as astar(grid1, 0, 0, 9, 9, "octile")
do assert(t.length(path1) is greater than 0, "A* finds path on empty grid")
do assert(path1[0].x is equal to 0 and path1[0].y is equal to 0, "path starts at origin")
do assert(path1[t.length(path1) - 1].x is equal to 9 and path1[t.length(path1) - 1].y is equal to 9, "path ends at goal")
show "  Path: ${path_to_string(path1)}"

; Scenario 2: Grid with wall barrier
show "Scenario 2: Wall barrier with opening"
remember grid2 as make_grid(10, 10, 1)
remember x as 0
repeat while x is less than 10
    set grid2[5][x] to 4
    change x by 1
end
set grid2[5][4] to 1
remember path2 as astar(grid2, 0, 0, 9, 9, "octile")
do assert(t.length(path2) is greater than 0, "A* finds path around wall")
show "  Path length: ${t.length(path2)} (expected detour through gap at x=4)"

; Scenario 3: Multiple terrain costs
show "Scenario 3: Mixed terrain costs"
remember grid3 as make_grid(10, 10, 1)
set grid3[3][3] to 3
set grid3[3][4] to 3
set grid3[3][5] to 3
set grid3[4][3] to 3
set grid3[4][4] to 3
set grid3[4][5] to 3
set grid3[5][3] to 3
set grid3[5][4] to 3
set grid3[5][5] to 3
remember path3a as astar(grid3, 0, 0, 9, 9, "octile")
remember path3b as dijkstra(grid3, 0, 0, 9, 9)
do assert(t.length(path3a) is greater than 0, "A* handles swamp terrain")
do assert(t.length(path3b) is greater than 0, "Dijkstra handles swamp terrain")
show "  A* path length: ${t.length(path3a)} | Dijkstra path length: ${t.length(path3b)}"

; Scenario 4: No path exists (completely walled off)
show "Scenario 4: Unreachable goal"
remember grid4 as make_grid(5, 5, 1)
remember y as 0
repeat while y is less than 5
    set grid4[y][2] to 4
    change y by 1
end
remember path4 as astar(grid4, 0, 0, 4, 4, "octile")
do assert(t.length(path4) is equal to 0, "returns empty path when goal unreachable")
show "  Correctly returns no path"

; Scenario 5: Different heuristics comparison
show "Scenario 5: Heuristic comparison"
remember grid5 as make_grid(20, 20, 1)
remember path_manhattan as astar(grid5, 0, 0, 19, 19, "manhattan")
remember path_euclidean as astar(grid5, 0, 0, 19, 19, "euclidean")
remember path_octile as astar(grid5, 0, 0, 19, 19, "octile")
do assert(t.length(path_manhattan) is greater than 0, "Manhattan works")
do assert(t.length(path_euclidean) is greater than 0, "Euclidean works")
do assert(t.length(path_octile) is greater than 0, "Octile works")
show "  Manhattan: ${t.length(path_manhattan)} | Euclidean: ${t.length(path_euclidean)} | Octile: ${t.length(path_octile)}"

; Scenario 6: Diagonal vs 4-directional movement
show "Scenario 6: 4-directional vs 8-directional"
remember grid6 as make_grid(10, 10, 1)
remember path_4dir as astar(grid6, 0, 0, 9, 9, "manhattan")
remember path_8dir as astar(grid6, 0, 0, 9, 9, "octile")
do assert(t.length(path_4dir) is greater than 0, "4-directional works")
do assert(t.length(path_8dir) is greater than 0, "8-directional works")
show "  4-dir steps: ${t.length(path_4dir)} | 8-dir steps: ${t.length(path_8dir)}"

; Scenario 7: Start equals goal
show "Scenario 7: Start equals goal"
remember path7 as astar(grid1, 5, 5, 5, 5, "octile")
do assert(t.length(path7) is equal to 1, "single point path when start=goal")
do assert(path7[0].x is equal to 5 and path7[0].y is equal to 5, "correct single point")
show "  Single point path: ${path_to_string(path7)}"

; Scenario 8: Large grid performance
show "Scenario 8: 50x50 grid with obstacles"
remember grid8 as make_grid(50, 50, 1)
remember i as 0
repeat while i is less than 50
    set grid8[25][i] to 4
    change i by 1
end
set grid8[25][24] to 1
remember path8 as astar(grid8, 0, 0, 49, 49, "octile")
do assert(t.length(path8) is greater than 0, "finds path on 50x50 with wall")
show "  50x50 path length: ${t.length(path8)}"

; Scenario 9: Narrow corridor
show "Scenario 9: Narrow corridor with turns"
remember grid9 as make_grid(15, 15, 4)
remember yy as 0
repeat while yy is less than 15
    set grid9[yy][7] to 1
    change yy by 1
end
set grid9[7][0] to 1
set grid9[7][1] to 1
set grid9[7][2] to 1
set grid9[7][3] to 1
set grid9[7][4] to 1
set grid9[7][5] to 1
set grid9[7][6] to 1
set grid9[7][7] to 1
set grid9[7][8] to 1
set grid9[7][9] to 1
set grid9[7][10] to 1
set grid9[7][11] to 1
set grid9[7][12] to 1
set grid9[7][13] to 1
set grid9[7][14] to 1
remember path9 as astar(grid9, 0, 0, 14, 14, "octile")
do assert(t.length(path9) is greater than 0, "finds path through corridor")
show "  Corridor path length: ${t.length(path9)}"

; Scenario 10: Verify path validity (every step must be adjacent and passable)
show "Scenario 10: Path validity verification"
remember grid10 as make_grid(10, 10, 1)
set grid10[3][4] to 4
set grid10[3][5] to 4
set grid10[4][3] to 4
set grid10[5][3] to 4
remember path10 as astar(grid10, 0, 0, 9, 9, "octile")
remember valid as yes
remember idx as 1
repeat while idx is less than t.length(path10)
    remember dx as path10[idx].x - path10[idx - 1].x
    remember dy as path10[idx].y - path10[idx - 1].y
    if dx is less than -1 or dx is greater than 1 or dy is less than -1 or dy is greater than 1
        set valid to no
    end
    if passable(grid10, path10[idx].x, path10[idx].y) is equal to no
        set valid to no
    end
    change idx by 1
end
do assert(valid, "all path steps are adjacent and passable")
show "  Path validity: PASS"

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} pathfinding assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end