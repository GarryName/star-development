; STAR Language Collections Demo
; Demonstrates: lists, dictionaries, nested collections, iteration, mutation

show "=== STAR Collections Demo ==="
show ""

; Lists
show "--- Lists ---"
remember fruits as ["apple", "banana", "cherry"]
show "Initial: ${fruits}"

; List indexing
show "fruits at 0: " + fruits at 0
show "fruits[1]: " + fruits[1]
show "fruits at -1: " + fruits at -1  ; Last element
show ""

; List mutation
change fruits at 1 to "blueberry"
show "After change at 1: ${fruits}"

add "date" to fruits
show "After add: ${fruits}"

remove "apple" from fruits
show "After remove: ${fruits}"
show ""

; List iteration
show "Iteration:"
repeat for each fruit in fruits
    show "  - " + fruit
end
show ""

; Dictionaries
show "--- Dictionaries ---"
remember player as {
    name: "Alex"
    level: 10
    class: "warrior"
    stats: {
        strength: 15
        agility: 12
        intelligence: 8
    }
}

show "Player: ${player}"
show "player.name: ${player.name}"
show "player[\"level\"]: ${player[\"level\"]}"
show "player.stats.strength: ${player.stats.strength}"
show ""

; Dictionary mutation
change player.level to 11
change player.stats.agility to 13
show "After level up: ${player}"
show ""

; Dictionary iteration (keys)
show "Dictionary keys:"
repeat for each key in player
    show "  ${key} = ${player[key]}"
end
show ""

; Nested collections
show "--- Nested Collections ---"
remember inventory as [
    {item: "sword", qty: 1, attrs: {damage: 10, type: "melee"}},
    {item: "potion", qty: 5, attrs: {heal: 20, type: "consumable"}},
    {item: "shield", qty: 1, attrs: {defense: 5, type: "armor"}}
]

show "Inventory:"
repeat for each slot in inventory
    show "  ${slot.item} x${slot.qty} (${slot.attrs.type})"
end
show ""

; Collection equality
remember a as [1, 2, [3, 4]]
remember b as [1, 2, [3, 4]]
remember c as [1, 2, [4, 3]]
show "a = ${a}"
show "b = ${b}"
show "c = ${c}"
show "a is equal to b: ${a is equal to b}"
show "a is equal to c: ${a is equal to c}"
show ""

; Aliasing (shared mutable reference)
show "--- Aliasing ---"
remember original as [1, 2, 3]
remember alias as original
show "original: ${original}"
show "alias: ${alias}"

add 4 to alias
show "After add to alias:"
show "original: ${original}"
show "alias: ${alias}"
show ""

; Fresh literals
show "--- Fresh Literals ---"
create action make_list()
    return [1, 2, 3]
end

remember list1 as make_list()
remember list2 as make_list()
add 99 to list1
show "list1: ${list1}"
show "list2: ${list2}"
show ""

; Snapshot iteration
show "--- Snapshot Iteration ---"
remember items as ["a", "b", "c"]
show "Iterating while modifying:"
repeat for each item in items
    show "  Item: " + item
    if item is equal to "b"
        add "d" to items  ; This won't affect current iteration
    end
end
show "Final items: ${items}"
show ""

show "=== Collections Demo Complete ==="