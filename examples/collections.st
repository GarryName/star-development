remember inventory as ["sword", "shield", "potion"]
add "bow" to inventory
show inventory
show inventory at 0

remember player as {
name: "Alex"
health: 100
inventory: ["map", "key"]
}

change player.health to 90
show player.name
show player.health
show player.inventory at 1

repeat for each item in inventory
show item
end

repeat for each key in player
show key
end
