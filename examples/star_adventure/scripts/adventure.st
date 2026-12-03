use host game as game
use host transform as transform
use host input as input
use host graphics as graphics
use host camera as camera
use host particles as particles
use host scene as scene

remember player as null
remember gem1 as null
remember gem2 as null
remember gem3 as null
remember gem4 as null
remember gem5 as null
remember gem1_active as true
remember gem2_active as true
remember gem3_active as true
remember gem4_active as true
remember gem5_active as true
remember collected as 0
remember sparkle as null

create action make_gem(name, x, y)
remember gem as game.create_object(name)
do transform.set_position(gem, x, y)
do graphics.set_sprite(gem, "star_gem.png")
do graphics.set_opacity(gem, 0.95)
return gem
end

create action on_create
set player to game.create_object("player")
do transform.set_position(player, 400, 300)
do graphics.set_sprite(player, "adventurer.png")

set gem1 to make_gem("gem-1", 150, 150)
set gem2 to make_gem("gem-2", 650, 130)
set gem3 to make_gem("gem-3", 690, 470)
set gem4 to make_gem("gem-4", 130, 480)
set gem5 to make_gem("gem-5", 400, 520)

do camera.follow(player, 5)
do camera.set_zoom(1)
set sparkle to particles.create_emitter(game.self(), 18, 120, 110, 1.0, [255, 220, 90, 255], 5)
do particles.stop(sparkle)
end

create action collect(gem)
if gem is not equal to null
do particles.burst(sparkle, 12)
do game.destroy_object(gem)
change collected by 1
end
end

create action on_update(delta_time)
remember dx as 0
remember dy as 0
if input.is_key_down("w")
change dy by -220 * delta_time
end
if input.is_key_down("s")
change dy by 220 * delta_time
end
if input.is_key_down("a")
change dx by -220 * delta_time
end
if input.is_key_down("d")
change dx by 220 * delta_time
end
do transform.move(player, dx, dy)

remember position as transform.position(player)
remember x as position at 0
remember y as position at 1
if x is less than 20
do transform.set_position(player, 20, y)
end
if x is greater than 780
do transform.set_position(player, 780, y)
end
if y is less than 20
do transform.set_position(player, x, 20)
end
if y is greater than 580
do transform.set_position(player, x, 580)
end

set position to transform.position(player)
remember px as position at 0
remember py as position at 1
if gem1_active
remember gp1 as transform.position(gem1)
if px is greater than gp1 at 0 - 28 AND px is less than gp1 at 0 + 28 AND py is greater than gp1 at 1 - 28 AND py is less than gp1 at 1 + 28
do collect(gem1)
set gem1_active to false
end
end
if gem2_active
remember gp2 as transform.position(gem2)
if px is greater than gp2 at 0 - 28 AND px is less than gp2 at 0 + 28 AND py is greater than gp2 at 1 - 28 AND py is less than gp2 at 1 + 28
do collect(gem2)
set gem2_active to false
end
end
if gem3_active
remember gp3 as transform.position(gem3)
if px is greater than gp3 at 0 - 28 AND px is less than gp3 at 0 + 28 AND py is greater than gp3 at 1 - 28 AND py is less than gp3 at 1 + 28
do collect(gem3)
set gem3_active to false
end
end
if gem4_active
remember gp4 as transform.position(gem4)
if px is greater than gp4 at 0 - 28 AND px is less than gp4 at 0 + 28 AND py is greater than gp4 at 1 - 28 AND py is less than gp4 at 1 + 28
do collect(gem4)
set gem4_active to false
end
end
if gem5_active
remember gp5 as transform.position(gem5)
if px is greater than gp5 at 0 - 28 AND px is less than gp5 at 0 + 28 AND py is greater than gp5 at 1 - 28 AND py is less than gp5 at 1 + 28
do collect(gem5)
set gem5_active to false
end
end

do graphics.draw_text("Star gems", 20, 20, 24, [255, 225, 120])
if collected is equal to 5
do scene.switch("complete")
end
end
