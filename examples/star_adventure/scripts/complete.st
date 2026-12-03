use host input as input
use host scene as scene
use host graphics as graphics

create action on_update(delta_time)
do graphics.draw_text("All 5 star gems collected!", 210, 220, 34, [255, 225, 120])
do graphics.draw_text("Press Enter to return to menu", 235, 275, 22, [170, 220, 255])
if input.was_key_pressed("enter")
do scene.switch("menu")
end
end
