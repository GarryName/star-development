use host game as game
use host transform as transform

remember speed as 100.0

create action on_update(delta_time)
do transform.move(game.self(), speed * delta_time, 0)
end
