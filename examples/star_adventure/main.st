use host game as game
use host scene as scene

create action on_create
do scene.create("menu")
do scene.create("adventure")
do scene.create("complete")

remember menu as game.create_object("menu-controller", "menu")
remember adventure as game.create_object("adventure-controller", "adventure")
remember complete as game.create_object("complete-controller", "complete")

do game.add_script(menu, "scripts/menu.st")
do game.add_script(adventure, "scripts/adventure.st")
do game.add_script(complete, "scripts/complete.st")
do scene.switch("menu")
end
