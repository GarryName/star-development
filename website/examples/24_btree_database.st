; Project 24: B-Tree Indexed Database
; Minimum-degree-2 B-tree index with split-on-descent insertion, replacement,
; ordered traversal, range lookup, and a small record database wrapper.

use text as t

; --- Test harness ---
remember tests_run as 0
remember failures as []

create action check(condition, message)
    change tests_run by 1
    if condition is equal to no
        add message to failures
        show "FAIL: ${message}"
    end
end

; --- B-Tree node and tree constructors ---
create action make_node(is_leaf)
    return {keys: [], values: [], children: [], leaf: is_leaf}
end

create action btree_create()
    return {root: make_node(yes), size: 0, degree: 2}
end

; Insert a value at an existing or end position in a list.
create action insert_at(values, index, value)
    remember old_length as t.length(values)
    add nothing to values
    remember cursor as old_length - 1
    repeat while cursor is greater than or equal to index
        set values[cursor + 1] to values[cursor]
        change cursor by -1
    end
    set values[index] to value
end

; --- Search and update ---
create action btree_find_node(node, key)
    remember index as 0
    repeat while index is less than t.length(node.keys) and key is greater than node.keys[index]
        change index by 1
    end
    if index is less than t.length(node.keys) and key is equal to node.keys[index]
        return {found: yes, value: node.values[index]}
    end
    if node.leaf is equal to yes
        return {found: no, value: nothing}
    end
    return btree_find_node(node.children[index], key)
end

create action btree_find(tree, key)
    return btree_find_node(tree.root, key)
end

create action btree_update_node(node, key, value)
    remember index as 0
    repeat while index is less than t.length(node.keys) and key is greater than node.keys[index]
        change index by 1
    end
    if index is less than t.length(node.keys) and key is equal to node.keys[index]
        set node.values[index] to value
        return yes
    end
    if node.leaf is equal to yes
        return no
    end
    return btree_update_node(node.children[index], key, value)
end

; --- Split a full child of a parent (degree 2: 3 keys -> 1 + promote + 1) ---
create action split_child(parent, child_index)
    remember child as parent.children[child_index]
    remember middle_key as child.keys[1]
    remember middle_value as child.values[1]
    remember left_keys as [child.keys[0]]
    remember left_values as [child.values[0]]
    remember right_keys as [child.keys[2]]
    remember right_values as [child.values[2]]
    remember right as make_node(child.leaf)
    set right.keys to right_keys
    set right.values to right_values
    if child.leaf is equal to no
        remember left_children as [child.children[0], child.children[1]]
        remember right_children as [child.children[2], child.children[3]]
        set child.children to left_children
        set right.children to right_children
    end
    set child.keys to left_keys
    set child.values to left_values
    do insert_at(parent.keys, child_index, middle_key)
    do insert_at(parent.values, child_index, middle_value)
    do insert_at(parent.children, child_index + 1, right)
end

; Insert into a node known not to be full.
create action btree_insert_nonfull(node, key, value)
    remember index as 0
    repeat while index is less than t.length(node.keys) and key is greater than node.keys[index]
        change index by 1
    end
    if node.leaf is equal to yes
        do insert_at(node.keys, index, key)
        do insert_at(node.values, index, value)
        return nothing
    end
    if t.length(node.children[index].keys) is equal to 3
        do split_child(node, index)
        if key is greater than node.keys[index]
            change index by 1
        end
    end
    do btree_insert_nonfull(node.children[index], key, value)
end

create action btree_insert(tree, key, value)
    remember found as btree_find(tree, key)
    if found.found is equal to yes
        do btree_update_node(tree.root, key, value)
        return no
    end
    if t.length(tree.root.keys) is equal to 3
        remember old_root as tree.root
        remember new_root as make_node(no)
        add old_root to new_root.children
        set tree.root to new_root
        do split_child(new_root, 0)
    end
    do btree_insert_nonfull(tree.root, key, value)
    change tree.size by 1
    return yes
end

; --- Ordered traversal ---
create action btree_collect(node, result)
    remember index as 0
    repeat while index is less than t.length(node.keys)
        if node.leaf is equal to no
            do btree_collect(node.children[index], result)
        end
        add {key: node.keys[index], value: node.values[index]} to result
        change index by 1
    end
    if node.leaf is equal to no
        do btree_collect(node.children[t.length(node.keys)], result)
    end
end

create action btree_items(tree)
    remember result as []
    do btree_collect(tree.root, result)
    return result
end

create action btree_range(tree, low_key, high_key)
    remember all_items as btree_items(tree)
    remember result as []
    remember index as 0
    repeat while index is less than t.length(all_items)
        if all_items[index].key is greater than or equal to low_key and all_items[index].key is less than or equal to high_key
            add all_items[index] to result
        end
        change index by 1
    end
    return result
end

; --- Structural validation ---
create action btree_validate(node, low_bound, high_bound, is_root)
    if node.leaf is equal to no and t.length(node.children) is not equal to t.length(node.keys) + 1
        return no
    end
    if node.leaf is equal to yes and t.length(node.children) is not equal to 0
        return no
    end
    if t.length(node.keys) is not equal to t.length(node.values)
        return no
    end
    if t.length(node.keys) is greater than 3
        return no
    end
    remember index as 0
    repeat while index is less than t.length(node.keys)
        if low_bound is not equal to nothing and node.keys[index] is less than or equal to low_bound
            return no
        end
        if high_bound is not equal to nothing and node.keys[index] is greater than or equal to high_bound
            return no
        end
        if index is greater than 0 and node.keys[index] is less than or equal to node.keys[index - 1]
            return no
        end
        change index by 1
    end
    if node.leaf is equal to no
        set index to 0
        remember child_low as nothing
        remember child_high as nothing
        repeat while index is less than t.length(node.children)
            set child_low to nothing
            set child_high to nothing
            if index is greater than 0
                set child_low to node.keys[index - 1]
            otherwise
                set child_low to low_bound
            end
            if index is less than t.length(node.keys)
                set child_high to node.keys[index]
            otherwise
                set child_high to high_bound
            end
            if btree_validate(node.children[index], child_low, child_high, no) is equal to no
                return no
            end
            change index by 1
        end
    end
    return yes
end

; --- Database wrapper ---
create action database_create()
    return {index: btree_create(), rows: 0}
end

create action database_put(database, id, record)
    remember inserted as btree_insert(database.index, id, record)
    if inserted is equal to yes
        change database.rows by 1
    end
    return inserted
end

create action database_get(database, id)
    return btree_find(database.index, id)
end

create action database_range(database, low_id, high_id)
    return btree_range(database.index, low_id, high_id)
end

; --- Tests ---
show "=== PROJECT 24: B-TREE INDEXED DATABASE ==="

; Test 1: Empty tree
show "Test 1: Empty tree"
remember tree as btree_create()
do check(tree.size is equal to 0, "new tree size is zero")
do check(tree.root.leaf is equal to yes, "new root is a leaf")
do check(btree_find(tree, 10).found is equal to no, "empty tree misses key")

; Test 2: Insert enough keys to split root and internal children
show "Test 2: Insert and split"
remember keys as [10, 20, 5, 6, 12, 30, 7, 17, 3, 4, 2, 1, 8, 9, 11, 13, 14, 15, 16, 18, 19, 21]
remember index as 0
repeat while index is less than t.length(keys)
    do btree_insert(tree, keys[index], "record-${keys[index]}")
    change index by 1
end
do check(tree.size is equal to 22, "insert count tracked")
do check(tree.root.leaf is equal to no, "root split into internal node")
do check(btree_validate(tree.root, nothing, nothing, yes) is equal to yes, "tree structure valid after splits")

; Test 3: Search across leaves
show "Test 3: Search records"
remember hit as btree_find(tree, 12)
do check(hit.found is equal to yes, "existing key found")
do check(hit.value is equal to "record-12", "correct value returned")
do check(btree_find(tree, 23).found is equal to no, "missing key reported")
remember hit_low as btree_find(tree, 1)
do check(hit_low.found is equal to yes, "smallest key found")
remember hit_high as btree_find(tree, 30)
do check(hit_high.found is equal to yes, "largest key found")

; Test 4: Duplicate key updates existing value without growing tree
show "Test 4: Duplicate key update"
remember inserted_again as btree_insert(tree, 12, "updated-twelve")
remember updated_hit as btree_find(tree, 12)
do check(inserted_again is equal to no, "replacement is not a new insertion")
do check(tree.size is equal to 22, "replacement does not change size")
do check(updated_hit.value is equal to "updated-twelve", "replacement value visible")

; Test 5: In-order traversal
show "Test 5: Ordered traversal"
remember ordered as btree_items(tree)
do check(t.length(ordered) is equal to 22, "traversal returns every key")
remember sorted_ok as yes
remember cursor as 1
repeat while cursor is less than t.length(ordered)
    if ordered[cursor - 1].key is greater than or equal to ordered[cursor].key
        set sorted_ok to no
    end
    change cursor by 1
end
do check(sorted_ok is equal to yes, "traversal is strictly sorted")
remember first_item as ordered[0]
remember last_item as ordered[t.length(ordered) - 1]
do check(first_item.key is equal to 1, "traversal begins with minimum")
do check(last_item.key is equal to 30, "traversal ends with maximum")

; Test 6: Inclusive range scan
show "Test 6: Range scan"
remember range_items as btree_range(tree, 7, 13)
do check(t.length(range_items) is equal to 7, "inclusive range has seven entries")
do check(range_items[0].key is equal to 7, "range starts at low bound")
do check(range_items[t.length(range_items) - 1].key is equal to 13, "range ends at high bound")
remember empty_range as btree_range(tree, 40, 50)
do check(t.length(empty_range) is equal to 0, "disjoint range is empty")

; Test 7: Database wrapper
show "Test 7: Indexed database records"
remember database as database_create()
remember put1 as database_put(database, 101, {name: "Ada", team: "engine"})
remember put2 as database_put(database, 205, {name: "Grace", team: "systems"})
remember put3 as database_put(database, 150, {name: "Alan", team: "research"})
do check(put1 is equal to yes and put2 is equal to yes and put3 is equal to yes, "new records inserted")
do check(database.rows is equal to 3, "database row count")
remember ada as database_get(database, 101)
do check(ada.found is equal to yes and ada.value.name is equal to "Ada", "lookup returns record")
remember records_range as database_range(database, 120, 180)
do check(t.length(records_range) is equal to 1 and records_range[0].key is equal to 150, "database range filters index")
remember put_update as database_put(database, 101, {name: "Ada Lovelace", team: "math"})
remember ada_updated as database_get(database, 101)
do check(put_update is equal to no and database.rows is equal to 3, "database update preserves row count")
do check(ada_updated.value.name is equal to "Ada Lovelace", "database update replaces record")

; Test 8: Repeated ascending insertion
show "Test 8: Ascending insertion stress"
remember ascending as btree_create()
remember n as 1
repeat while n is less than or equal to 40
    do btree_insert(ascending, n, n * 10)
    change n by 1
end
do check(ascending.size is equal to 40, "ascending inserts counted")
do check(btree_validate(ascending.root, nothing, nothing, yes) is equal to yes, "ascending tree remains valid")
remember ascending_items as btree_items(ascending)
do check(ascending_items[0].key is equal to 1 and ascending_items[39].key is equal to 40, "ascending traversal bounds")
do check(btree_find(ascending, 27).value is equal to 270, "ascending stress lookup")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} B-tree database assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end