use host game as game
use host input as input
use host scene as scene
use host graphics as graphics

remember started as false

create action on_create
remember title as game.create_object("menu-title")
end

create action on_update(delta_time)
do graphics.draw_text("STAR ADVENTURE", 280, 150, 42, [255, 225, 120])
do graphics.draw_text("Collect 5 star gems", 305, 220, 24, [220, 220, 240])
do graphics.draw_text("WASD to move - Enter to begin", 250, 270, 22, [170, 220, 255])
if input.was_key_pressed("enter")
do scene.switch("adventure")
end
end
