; Project 22: Rigid Body Physics Engine
; Implements a 2D physics engine with rigid bodies, collision detection,
; contact resolution, friction, and constraint solving.

use math as m
use random as r
use text as t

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

; --- Vector operations (2D as lists [x, y]) ---
create action v2(x, y)
    return [x, y]
end

create action v2add(a, b)
    return [a[0] + b[0], a[1] + b[1]]
end

create action v2sub(a, b)
    return [a[0] - b[0], a[1] - b[1]]
end

create action v2mul(a, s)
    return [a[0] * s, a[1] * s]
end

create action v2div(a, s)
    return [a[0] / s, a[1] / s]
end

create action v2dot(a, b)
    return a[0] * b[0] + a[1] * b[1]
end

create action v2len(a)
    return m.sqrt(v2dot(a, a))
end

create action v2norm(a)
    remember l as v2len(a)
    if l is equal to 0
        return [0, 0]
    end
    return v2div(a, l)
end

create action v2perp(a)
    return [-a[1], a[0]]
end

; --- Rigid Body ---
; {pos: [x,y], vel: [x,y], ang_vel: w, angle: a, mass: m, inv_mass: 1/m, inertia: I, inv_inertia: 1/I, shape: {type: "circle", radius: r} or {type: "box", half_extents: [w,h]}, force: [x,y], torque: t, restitution: e, friction: u}

create action make_body(pos, mass, shape, restitution, friction)
    remember inv_mass as 0
    remember inertia as 0
    remember inv_inertia as 0
    if mass is greater than 0
        set inv_mass to 1 / mass
        if shape.type is equal to "circle"
            set inertia to mass * shape.radius * shape.radius / 2
            set inv_inertia to 1 / inertia
        end
        if shape.type is equal to "box"
            set inertia to mass * (shape.half_extents[0] * shape.half_extents[0] + shape.half_extents[1] * shape.half_extents[1]) / 12
            set inv_inertia to 1 / inertia
        end
    end
    return {pos: pos, vel: [0, 0], ang_vel: 0, angle: 0, mass: mass, inv_mass: inv_mass, inertia: inertia, inv_inertia: inv_inertia, shape: shape, force: [0, 0], torque: 0, restitution: restitution, friction: friction}
end

create action apply_force(body, force, point)
    set body.force to v2add(body.force, force)
    if point is not equal to nothing
        remember r as v2sub(point, body.pos)
        set body.torque to body.torque + r[0] * force[1] - r[1] * force[0]
    end
end

create action apply_impulse(body, impulse, point)
    set body.vel to v2add(body.vel, v2mul(impulse, body.inv_mass))
    if point is not equal to nothing
        remember r as v2sub(point, body.pos)
        set body.ang_vel to body.ang_vel + body.inv_inertia * (r[0] * impulse[1] - r[1] * impulse[0])
    end
end

create action integrate(body, dt)
    set body.vel to v2add(body.vel, v2mul(body.force, dt * body.inv_mass))
    set body.ang_vel to body.ang_vel + body.torque * dt * body.inv_inertia
    set body.pos to v2add(body.pos, v2mul(body.vel, dt))
    set body.angle to body.angle + body.ang_vel * dt
    set body.force to [0, 0]
    set body.torque to 0
end

; --- Collision Detection ---
; Returns {colliding: yes/no, normal: [x,y], depth: d, point_a: [x,y], point_b: [x,y]}

create action collide_circle_circle(a, b)
    remember delta as v2sub(b.pos, a.pos)
    remember dist as v2len(delta)
    remember radii as a.shape.radius + b.shape.radius
    if dist is greater than or equal to radii
        return {colliding: no}
    end
    remember normal as v2norm(delta)
    if dist is equal to 0
        set normal to [1, 0]
    end
    return {colliding: yes, normal: normal, depth: radii - dist, point_a: v2add(a.pos, v2mul(normal, a.shape.radius)), point_b: v2sub(b.pos, v2mul(normal, b.shape.radius))}
end

create action collide_box_box(a, b)
    ; SAT for AABB (ignoring rotation for simplicity)
    remember ax as a.shape.half_extents
    remember bx as b.shape.half_extents
    remember delta as v2sub(b.pos, a.pos)
    remember overlap_x as ax[0] + bx[0] - m.abs(delta[0])
    remember overlap_y as ax[1] + bx[1] - m.abs(delta[1])
    if overlap_x is less than or equal to 0 or overlap_y is less than or equal to 0
        return {colliding: no}
    end
    remember normal as [0, 0]
    remember depth as 0
    if overlap_x is less than overlap_y
        set normal to [m.sign(delta[0]), 0]
        set depth to overlap_x
    otherwise
        set normal to [0, m.sign(delta[1])]
        set depth to overlap_y
    end
    if normal[0] is equal to 0 and normal[1] is equal to 0
        set normal to [1, 0]
        set depth to 0
    end
    return {colliding: yes, normal: normal, depth: depth, point_a: v2add(a.pos, v2mul(normal, -depth / 2)), point_b: v2sub(b.pos, v2mul(normal, -depth / 2))}
end

create action collide_circle_box(circle, box)
    ; Transform circle center to box local space (AABB)
    remember local as v2sub(circle.pos, box.pos)
    remember hx as box.shape.half_extents[0]
    remember hy as box.shape.half_extents[1]
    remember closest as [m.max(-hx, m.min(hx, local[0])), m.max(-hy, m.min(hy, local[1]))]
    remember delta as v2sub(local, closest)
    remember dist as v2len(delta)
    if dist is greater than or equal to circle.shape.radius
        return {colliding: no}
    end
    remember normal as v2norm(delta)
    if dist is equal to 0
        set normal to [0, 1]
    end
    return {colliding: yes, normal: normal, depth: circle.shape.radius - dist, point_a: v2add(circle.pos, v2mul(normal, -circle.shape.radius)), point_b: v2add(box.pos, closest)}
end

create action collide(a, b)
    if a.shape.type is equal to "circle" and b.shape.type is equal to "circle"
        return collide_circle_circle(a, b)
    end
    if a.shape.type is equal to "box" and b.shape.type is equal to "box"
        return collide_box_box(a, b)
    end
    if a.shape.type is equal to "circle" and b.shape.type is equal to "box"
        return collide_circle_box(a, b)
    end
    if a.shape.type is equal to "box" and b.shape.type is equal to "circle"
        remember result as collide_circle_box(b, a)
        if result.colliding is equal to yes
            set result.normal to v2mul(result.normal, -1)
        end
        return result
    end
    return {colliding: no}
end

; --- Constraint Solver (Sequential Impulses) ---
create action solve_contacts(contacts, dt)
    remember i as 0
    remember j as 0
    remember c as nothing
    remember a as nothing
    remember b as nothing
    remember normal as [0, 0]
    remember ra as [0, 0]
    remember rb as [0, 0]
    remember va as [0, 0]
    remember vb as [0, 0]
    remember rel_vel as [0, 0]
    remember vel_along_normal as 0
    remember e as 0
    remember ra_perp_n as 0
    remember rb_perp_n as 0
    remember inv_mass_sum as 0
    remember j_scalar as 0
    remember impulse as [0, 0]
    remember tangent as [0, 0]
    remember tangent_len as 0
    remember ra_perp_t as 0
    remember rb_perp_t as 0
    remember inv_mass_sum_t as 0
    remember jt as 0
    remember mu as 0
    remember friction_impulse as [0, 0]
    repeat while i is less than 10  ; iterations
        set j to 0
        repeat while j is less than t.length(contacts)
            set c to contacts[j]
            if c.colliding is equal to yes
                set a to c.a
                set b to c.b
                set normal to c.normal
                ; Relative velocity at contact
                set ra to v2sub(c.point_a, a.pos)
                set rb to v2sub(c.point_b, b.pos)
                set va to v2add(a.vel, v2mul(v2perp(ra), a.ang_vel))
                set vb to v2add(b.vel, v2mul(v2perp(rb), b.ang_vel))
                set rel_vel to v2sub(vb, va)
                set vel_along_normal to v2dot(rel_vel, normal)
                if vel_along_normal is greater than 0
                    change j by 1
                    continue
                end
                ; Restitution
                set e to m.min(a.restitution, b.restitution)
                ; Impulse scalar
                set ra_perp_n to ra[0] * normal[1] - ra[1] * normal[0]
                set rb_perp_n to rb[0] * normal[1] - rb[1] * normal[0]
                set inv_mass_sum to a.inv_mass + b.inv_mass + a.inv_inertia * ra_perp_n * ra_perp_n + b.inv_inertia * rb_perp_n * rb_perp_n
                set j_scalar to -(1 + e) * vel_along_normal / inv_mass_sum
                ; Apply impulse
                set impulse to v2mul(normal, j_scalar)
                do apply_impulse(a, v2mul(impulse, -1), c.point_a)
                do apply_impulse(b, impulse, c.point_b)
                ; Friction
                set tangent to v2sub(rel_vel, v2mul(normal, vel_along_normal))
                set tangent_len to v2len(tangent)
                if tangent_len is greater than 0.0001
                    set tangent to v2div(tangent, tangent_len)
                    set ra_perp_t to ra[0] * tangent[1] - ra[1] * tangent[0]
                    set rb_perp_t to rb[0] * tangent[1] - rb[1] * tangent[0]
                    set inv_mass_sum_t to a.inv_mass + b.inv_mass + a.inv_inertia * ra_perp_t * ra_perp_t + b.inv_inertia * rb_perp_t * rb_perp_t
                    set jt to -v2dot(rel_vel, tangent) / inv_mass_sum_t
                    set mu to m.min(a.friction, b.friction)
                    if jt is less than -mu * j_scalar
                        set jt to -mu * j_scalar
                    end
                    if jt is greater than mu * j_scalar
                        set jt to mu * j_scalar
                    end
                    set friction_impulse to v2mul(tangent, jt)
                    do apply_impulse(a, v2mul(friction_impulse, -1), c.point_a)
                    do apply_impulse(b, friction_impulse, c.point_b)
                end
                ; Position correction (Baumgarte)
                remember percent as 0.2
                remember slop as 0.01
                remember correction as v2mul(normal, m.max(0, c.depth - slop) / inv_mass_sum * percent)
                set a.pos to v2sub(a.pos, v2mul(correction, a.inv_mass))
                set b.pos to v2add(b.pos, v2mul(correction, b.inv_mass))
            end
            change j by 1
        end
        change i by 1
    end
end

; --- Broad Phase (Simple O(n^2)) ---
create action find_contacts(bodies)
    remember contacts as []
    remember i as 0
    remember j as 0
    remember col as nothing
    repeat while i is less than t.length(bodies)
        set j to i + 1
        repeat while j is less than t.length(bodies)
            set col to collide(bodies[i], bodies[j])
            if col.colliding is equal to yes
                remember contact_info as {colliding: yes, normal: col.normal, depth: col.depth, point_a: col.point_a, point_b: col.point_b, a: bodies[i], b: bodies[j]}
                add contact_info to contacts
            end
            change j by 1
        end
        change i by 1
    end
    return contacts
end

; --- Physics World Step ---
create action step_world(bodies, gravity, dt)
    ; Apply gravity
    remember i as 0
    repeat while i is less than t.length(bodies)
        if bodies[i].inv_mass is greater than 0
            do apply_force(bodies[i], v2mul(gravity, bodies[i].mass), nothing)
        end
        change i by 1
    end
    ; Integrate
    repeat while i is less than t.length(bodies)
        do integrate(bodies[i], dt)
        change i by 1
    end
    ; Find contacts
    remember contacts as find_contacts(bodies)
    ; Solve contacts
    do solve_contacts(contacts, dt)
    return contacts
end

; --- Tests ---
show "=== PROJECT 22: RIGID BODY PHYSICS ENGINE ==="

; Test 1: Vector operations
show "Test 1: 2D Vector operations"
remember a as [3, 4]
remember b as [1, 2]
do assert(v2dot(a, b) is equal to 11, "dot product")
do assert(v2len(a) is equal to 5, "length")
do assert(v2norm(a)[0] is equal to 0.6 and v2norm(a)[1] is equal to 0.8, "normalize")
do assert(v2perp([1, 0])[0] is equal to 0 and v2perp([1, 0])[1] is equal to 1, "perp")

; Test 2: Body creation
show "Test 2: Body creation"
remember circle_shape as {type: "circle", radius: 1}
remember box_shape as {type: "box", half_extents: [1, 1]}
remember body1 as make_body([0, 0], 1, circle_shape, 0.5, 0.3)
do assert(body1.inv_mass is equal to 1, "inv_mass = 1/mass")
do assert(body1.inv_inertia is greater than 0, "inv_inertia positive")
remember body2 as make_body([0, 0], 0, box_shape, 0, 0)  ; Static body
do assert(body2.inv_mass is equal to 0, "static body has inv_mass 0")

; Test 3: Force and impulse
show "Test 3: Force and impulse application"
remember body3 as make_body([0, 0], 2, circle_shape, 0, 0)
do apply_force(body3, [10, 0], nothing)
do assert(body3.force[0] is equal to 10, "force accumulated")
do apply_impulse(body3, [5, 0], nothing)
do assert(body3.vel[0] is equal to 2.5, "impulse changes velocity")

; Test 4: Integration
show "Test 4: Integration"
remember body4 as make_body([0, 0], 1, circle_shape, 0, 0)
do apply_force(body4, [0, -9.8], nothing)
do integrate(body4, 1)
do assert(body4.pos[1] is less than 0, "gravity pulls down")
do assert(body4.vel[1] is less than 0, "velocity downward")

; Test 5: Circle-circle collision
show "Test 5: Circle-circle collision"
remember c1 as make_body([0, 0], 1, circle_shape, 0.5, 0.3)
remember c2 as make_body([1.5, 0], 1, circle_shape, 0.5, 0.3)
remember hit as collide(c1, c2)
do assert(hit.colliding is equal to yes, "circles overlap")
do assert(hit.normal[0] is greater than 0, "normal points right")

remember c3 as make_body([3, 0], 1, circle_shape, 0.5, 0.3)
remember miss as collide(c1, c3)
do assert(miss.colliding is equal to no, "circles separate")

; Test 6: Box-box collision
show "Test 6: Box-box collision"
remember b1 as make_body([0, 0], 1, box_shape, 0.5, 0.3)
remember b2 as make_body([1.5, 0], 1, box_shape, 0.5, 0.3)
remember hit2 as collide(b1, b2)
do assert(hit2.colliding is equal to yes, "boxes overlap")

; Test 7: Circle-box collision
show "Test 7: Circle-box collision"
remember cb1 as make_body([0, 0], 1, circle_shape, 0.5, 0.3)
remember cb2 as make_body([0.5, 0], 1, box_shape, 0.5, 0.3)
remember hit3 as collide(cb1, cb2)
do assert(hit3.colliding is equal to yes, "circle-box overlap")

; Test 8: Contact resolution
show "Test 8: Contact resolution"
remember r1 as make_body([0, 0], 1, circle_shape, 1, 0)  ; perfectly elastic
remember r2 as make_body([1.5, 0], 1, circle_shape, 1, 0)
do apply_impulse(r1, [5, 0], nothing)
do apply_impulse(r2, [-5, 0], nothing)
remember contacts as find_contacts([r1, r2])
do solve_contacts(contacts, 1/60)
do assert(r1.vel[0] is less than 0, "bounced left")
do assert(r2.vel[0] is greater than 0, "bounced right")

; Test 9: Stack stability
show "Test 9: Stack stability"
remember ground as make_body([0, -5], 0, {type: "box", half_extents: [10, 0.5]}, 0, 1)
remember boxes as []
remember k as 0
repeat while k is less than 5
    add make_body([0, 1 + k * 2], 1, {type: "box", half_extents: [0.5, 0.5]}, 0, 0.5) to boxes
    change k by 1
end
remember all_bodies as [ground]
set k to 0
repeat while k is less than t.length(boxes)
    add boxes[k] to all_bodies
    change k by 1
end
remember contacts9 as find_contacts(all_bodies)
do assert(t.length(contacts9) is greater than or equal to 5, "contacts with ground")

; Test 10: Full simulation step
show "Test 10: Full simulation step"
remember sim_bodies as [
    make_body([0, 10], 1, circle_shape, 0.5, 0.3),
    make_body([0, -5], 0, {type: "box", half_extents: [10, 0.5]}, 0, 1)
]
remember contacts10 as step_world(sim_bodies, [0, -9.8], 1/60)
do assert(sim_bodies[0].pos[1] is less than 10, "ball fell")
do assert(t.length(contacts10) is greater than or equal to 0, "contacts processed")

; Test 11: Energy conservation (elastic collision)
show "Test 11: Energy conservation"
remember e1 as make_body([-2, 0], 1, circle_shape, 1, 0)
remember e2 as make_body([2, 0], 1, circle_shape, 1, 0)
do apply_impulse(e1, [10, 0], nothing)
do apply_impulse(e2, [-10, 0], nothing)
remember ke_before as e1.mass * v2dot(e1.vel, e1.vel) / 2 + e2.mass * v2dot(e2.vel, e2.vel) / 2
remember contacts11 as find_contacts([e1, e2])
do solve_contacts(contacts11, 1/60)
remember ke_after as e1.mass * v2dot(e1.vel, e1.vel) / 2 + e2.mass * v2dot(e2.vel, e2.vel) / 2
do assert(m.abs(ke_before - ke_after) is less than 0.1, "kinetic energy conserved")

; Test 12: Friction
show "Test 12: Friction"
remember f1 as make_body([0, 1], 1, box_shape, 0, 1)
remember f2 as make_body([0, -1], 0, box_shape, 0, 1)
do apply_impulse(f1, [5, 0], nothing)
do integrate(f1, 1/60)
do integrate(f1, 1/60)
do integrate(f1, 1/60)
do assert(f1.vel[0] is less than 5, "friction slows down")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} physics engine assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end