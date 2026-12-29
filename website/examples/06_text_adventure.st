; STAR Language Text Adventure Game
; A complete mini text adventure demonstrating all language features

show "=== STAR TEXT ADVENTURE ==="
show ""
show "Welcome to the Dungeon of STAR!"
show "Commands: look, go <dir>, take <item>, use <item>, inventory, stats, help, quit"
show ""

use random as r
use text as t
use console as c

; Game state
remember player as {
    name: "Hero"
    hp: 20
    max_hp: 20
    attack: 5
    defense: 2
    gold: 0
    inventory: []
    location: "entrance"
}

remember world as {
    entrance: {
        description: "You stand at the dungeon entrance. A dark corridor leads north."
        exits: {north: "corridor"}
        items: ["torch"]
        enemy: nothing
    }
    corridor: {
        description: "A long stone corridor. Doors lead east and west."
        exits: {south: "entrance", east: "armory", west: "library"}
        items: []
        enemy: nothing
    }
    armory: {
        description: "An old armory. Rusty weapons line the walls."
        exits: {west: "corridor"}
        items: ["sword", "shield"]
        enemy: {name: "Skeleton", hp: 15, attack: 4, gold: 10}
    }
    library: {
        description: "A dusty library. Ancient books fill the shelves."
        exits: {east: "corridor"}
        items: ["spellbook"]
        enemy: {name: "Ghost", hp: 12, attack: 6, gold: 15}
    }
    throne_room: {
        description: "The throne room! A dragon guards the treasure."
        exits: {west: "armory"}
        items: ["crown", "gold_coins"]
        enemy: {name: "Dragon", hp: 30, attack: 8, gold: 50}
    }
}

; Helper functions
create action show_location()
    remember loc as world[player.location]
    remember exit_list as []
    remember sep as ", "
    repeat for each exit_name in loc.exits
        add exit_name to exit_list
    end
    show ""
    show "=== ${t.uppercase(player.location)} ==="
    show loc.description
    show ""
    show "Exits: ${t.join(sep, exit_list)}"
    if t.length(loc.items) is greater than 0
        show "Items here: ${t.join(sep, loc.items)}"
    end
    if loc.enemy is not equal to nothing
        show "ENEMY: ${loc.enemy.name} (HP: ${loc.enemy.hp})"
    end
    show ""
end

create action show_stats()
    show "=== STATS ==="
    show "HP: ${player.hp}/${player.max_hp}"
    show "Attack: ${player.attack}"
    show "Defense: ${player.defense}"
    show "Gold: ${player.gold}"
    show ""
end

create action show_inventory()
    show "=== INVENTORY ==="
    if t.length(player.inventory) is equal to 0
        show "Empty"
    otherwise
        repeat for each item in player.inventory
            show "  - ${item}"
        end
    end
    show ""
end

create action take_item(item_name)
    remember loc as world[player.location]
    remember found as no
    remember i as 0
    repeat while i is less than t.length(loc.items)
        if loc.items at i is equal to item_name
            set found to yes
            break
        end
        change i by 1
    end
    if found
        add item_name to player.inventory
        remove item_name from loc.items
        show "You took the ${item_name}."
        ; Item effects
        if item_name is equal to "sword"
            change player.attack by 5
            show "Your attack increased to ${player.attack}!"
        end
        if item_name is equal to "shield"
            change player.defense by 3
            show "Your defense increased to ${player.defense}!"
        end
        if item_name is equal to "spellbook"
            change player.attack by 3
            show "You learned a fire spell! Attack increased to ${player.attack}!"
        end
        if item_name is equal to "crown"
            show "You found the Crown of STAR! You win!"
            set player.location to "victory"
        end
        if item_name is equal to "gold_coins"
            change player.gold by 100
            show "You found 100 gold! Total: ${player.gold}"
        end
    otherwise
        show "No ${item_name} here."
    end
end

create action combat(enemy)
    show "=== COMBAT: ${enemy.name} ==="
    remember enemy_hp as enemy.hp
    remember fighting as yes
    repeat while fighting
        show "Your HP: ${player.hp}/${player.max_hp} | ${enemy.name} HP: ${enemy_hp}"
        show "Actions: attack, heal, flee"
        remember cmd_action as t.lowercase(c.ask("> "))
        if cmd_action is equal to "attack"
            remember dmg as player.attack - enemy.defense
            if dmg is less than 1
                set dmg to 1
            end
            change enemy_hp by -dmg
            show "You deal ${dmg} damage!"
        otherwise
            if cmd_action is equal to "heal"
                if player.hp is less than player.max_hp
                    remember heal_amt as 5
                    change player.hp by heal_amt
                    if player.hp is greater than player.max_hp
                        set player.hp to player.max_hp
                    end
                    show "You heal ${heal_amt} HP. Now at ${player.hp}."
                otherwise
                    show "Already at full health!"
                end
            otherwise
                if cmd_action is equal to "flee"
                    remember chance as r.integer(1, 100)
                    if chance is less than or equal to 50
                        show "You fled successfully!"
                        set fighting to no
                    otherwise
                        show "Failed to flee!"
                    end
                otherwise
                    show "Unknown cmd_action."
                end
            end
        end
        if enemy_hp is less than or equal to 0
            show "You defeated the ${enemy.name}!"
            change player.gold by enemy.gold
            show "You gained ${enemy.gold} gold! Total: ${player.gold}"
            set world[player.location].enemy to nothing
            set fighting to no
        otherwise
            if fighting
                remember edmg as enemy.attack - player.defense
                if edmg is less than 1
                    set edmg to 1
                end
                change player.hp by -edmg
                show "${enemy.name} deals ${edmg} damage!"
                if player.hp is less than or equal to 0
                    show "YOU DIED! Game Over."
                    set player.hp to 0
                    set fighting to no
                end
            end
        end
    end
end

create action process_command(cmd)
    remember parts as t.split(cmd, " ")
    remember verb as t.lowercase(parts at 0)
    remember noun as ""
    if t.length(parts) is greater than 1
        set noun to t.lowercase(parts at 1)
    end

    if verb is equal to "look"
        do show_location()
    otherwise
        if verb is equal to "go"
            if noun is equal to ""
                show "Go where?"
            otherwise
                remember loc as world[player.location]
                if loc.exits[noun] is not equal to nothing
                    set player.location to loc.exits[noun]
                    show "You go ${noun}."
                    do show_location()
                otherwise
                    show "You can't go ${noun}."
                end
            end
        otherwise
            if verb is equal to "take"
                if noun is equal to ""
                    show "Take what?"
                otherwise
                    do take_item(noun)
                end
            otherwise
                if verb is equal to "inventory"
                    do show_inventory()
                otherwise
                    if verb is equal to "stats"
                        do show_stats()
                    otherwise
                        if verb is equal to "help"
                            show "Commands: look, go <dir>, take <item>, inventory, stats, help, quit"
                        otherwise
                            if verb is equal to "quit"
                                show "Thanks for playing!"
                                set player.location to "quit"
                            otherwise
                                show "Unknown command. Type 'help' for commands."
                            end
                        end
                    end
                end
            end
        end
    end
end

; Main game loop
remember name as c.ask("Enter your name: ")
if t.length(name) is greater than 0
    set player.name to name
end
show "Welcome, ${player.name}!"

do show_location()

remember loc as world[player.location]
remember cmd as ""
repeat while player.location is not equal to "victory" AND player.location is not equal to "quit" AND player.hp is greater than 0
    if loc.enemy is not equal to nothing
        do combat(loc.enemy)
        if player.hp is less than or equal to 0
            break
        end
    end
    if player.location is equal to "victory" OR player.location is equal to "quit"
        break
    end
    set loc to world[player.location]
    set cmd to c.ask("> ")
    do process_command(cmd)
end

if player.location is equal to "victory"
    show ""
    show "=== VICTORY ==="
    show "${player.name} has conquered the Dungeon of STAR!"
    show "Final score: ${player.gold} gold"
    show "Thanks for playing!"
end