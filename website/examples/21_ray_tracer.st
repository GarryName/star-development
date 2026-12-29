; Project 21: Ray Tracer
; Implements a basic ray tracer with spheres, planes, lighting (Phong model),
; shadows, reflections, and anti-aliasing.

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

; --- Vector operations (3D vectors as lists [x, y, z]) ---
create action vec(x, y, z)
    return [x, y, z]
end

create action vadd(a, b)
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
end

create action vsub(a, b)
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
end

create action vmul(a, s)
    return [a[0] * s, a[1] * s, a[2] * s]
end

create action vdiv(a, s)
    return [a[0] / s, a[1] / s, a[2] / s]
end

create action vdot(a, b)
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
end

create action vcross(a, b)
    return [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0]
    ]
end

create action vlen(a)
    return m.sqrt(vdot(a, a))
end

create action vnorm(a)
    remember l as vlen(a)
    if l is equal to 0
        return [0, 0, 0]
    end
    return vdiv(a, l)
end

create action vneg(a)
    return [-a[0], -a[1], -a[2]]
end

; --- Ray-sphere intersection ---
; Returns distance t or -1 if no intersection
create action intersect_sphere(ray_origin, ray_dir, sphere_center, sphere_radius)
    remember oc as vsub(ray_origin, sphere_center)
    remember a as vdot(ray_dir, ray_dir)
    remember b as 2 * vdot(oc, ray_dir)
    remember c as vdot(oc, oc) - sphere_radius * sphere_radius
    remember disc as b * b - 4 * a * c
    if disc is less than 0
        return -1
    end
    remember t as (-b - m.sqrt(disc)) / (2 * a)
    if t is greater than 0.001
        return t
    end
    remember t2 as (-b + m.sqrt(disc)) / (2 * a)
    if t2 is greater than 0.001
        return t2
    end
    return -1
end

; --- Ray-plane intersection ---
create action intersect_plane(ray_origin, ray_dir, plane_point, plane_normal)
    remember denom as vdot(ray_dir, plane_normal)
    if m.abs(denom) is less than 0.0001
        return -1
    end
    remember t as vdot(vsub(plane_point, ray_origin), plane_normal) / denom
    if t is greater than 0.001
        return t
    end
    return -1
end

; --- Scene objects ---
; Sphere: {type: "sphere", center: [x,y,z], radius: r, color: [r,g,b], specular: s, reflective: rfl}
; Plane: {type: "plane", point: [x,y,z], normal: [x,y,z], color: [r,g,b], specular: s, reflective: rfl}

create action make_sphere(center, radius, color, specular, reflective)
    return {type: "sphere", center: center, radius: radius, color: color, specular: specular, reflective: reflective}
end

create action make_plane(point, normal, color, specular, reflective)
    return {type: "plane", point: point, normal: vnorm(normal), color: color, specular: specular, reflective: reflective}
end

; --- Light sources ---
; Point light: {type: "point", position: [x,y,z], intensity: i}
; Directional light: {type: "directional", direction: [x,y,z], intensity: i}

create action make_point_light(position, intensity)
    return {type: "point", position: position, intensity: intensity}
end

create action make_directional_light(direction, intensity)
    return {type: "directional", direction: vnorm(direction), intensity: intensity}
end

; --- Find closest intersection ---
create action closest_intersection(ray_origin, ray_dir, objects, t_min, t_max)
    remember closest_t as t_max
    remember closest_obj as nothing
    remember i as 0
    remember hit_t as 0
    remember obj as nothing
    repeat while i is less than t.length(objects)
        set obj to objects[i]
        set hit_t to -1
        if obj.type is equal to "sphere"
            set hit_t to intersect_sphere(ray_origin, ray_dir, obj.center, obj.radius)
        end
        if obj.type is equal to "plane"
            set hit_t to intersect_plane(ray_origin, ray_dir, obj.point, obj.normal)
        end
        if hit_t is not equal to -1 and hit_t is greater than t_min and hit_t is less than closest_t
            set closest_t to hit_t
            set closest_obj to obj
        end
        change i by 1
    end
    return {t: closest_t, object: closest_obj}
end

; --- Lighting calculation (Phong model) ---
create action compute_lighting(point, normal, view_dir, specular, lights, objects)
    remember intensity as 0.0
    remember i as 0
    remember light as nothing
    remember light_dir as nothing
    remember light_dist as 0
    remember shadow_hit as nothing
    remember n_dot_l as 0
    remember r_dir as [0, 0, 0]
    remember r_dot_v as 0
    repeat while i is less than t.length(lights)
        set light to lights[i]
        set light_dir to nothing
        set light_dist to 0
        if light.type is equal to "point"
            set light_dir to vnorm(vsub(light.position, point))
            set light_dist to vlen(vsub(light.position, point))
        end
        if light.type is equal to "directional"
            set light_dir to vneg(light.direction)
            set light_dist to 1000000
        end
        ; Shadow check
        set shadow_hit to closest_intersection(point, light_dir, objects, 0.001, light_dist)
        if shadow_hit.object is equal to nothing
            ; Diffuse
            set n_dot_l to vdot(normal, light_dir)
            if n_dot_l is greater than 0
                set intensity to intensity + light.intensity * n_dot_l
            end
            ; Specular
            if specular is not equal to -1
                set r_dir to vsub(vmul(normal, 2 * n_dot_l), light_dir)
                set r_dot_v to vdot(r_dir, view_dir)
                if r_dot_v is greater than 0
                    set intensity to intensity + light.intensity * m.pow(r_dot_v, specular)
                end
            end
        end
        change i by 1
    end
    return intensity
end

; --- Trace ray ---
create action trace_ray(ray_origin, ray_dir, objects, lights, depth)
    if depth is greater than 3
        return [0, 0, 0]
    end
    remember hit as closest_intersection(ray_origin, ray_dir, objects, 0.001, 1000000)
    if hit.object is equal to nothing
        return [0.2, 0.3, 0.5]  ; Sky color
    end
    remember hit_point as vadd(ray_origin, vmul(ray_dir, hit.t))
    remember normal as nothing
    if hit.object.type is equal to "sphere"
        set normal to vnorm(vsub(hit_point, hit.object.center))
    end
    if hit.object.type is equal to "plane"
        set normal to hit.object.normal
    end
    remember view_dir as vneg(ray_dir)
    remember lighting as compute_lighting(hit_point, normal, view_dir, hit.object.specular, lights, objects)
    remember color as [
        hit.object.color[0] * lighting,
        hit.object.color[1] * lighting,
        hit.object.color[2] * lighting
    ]
    ; Reflection
    if hit.object.reflective is greater than 0
        remember r_dir as vsub(vmul(normal, 2 * vdot(normal, view_dir)), view_dir)
        remember reflected_color as trace_ray(hit_point, r_dir, objects, lights, depth + 1)
        set color to [
            color[0] * (1 - hit.object.reflective) + reflected_color[0] * hit.object.reflective,
            color[1] * (1 - hit.object.reflective) + reflected_color[1] * hit.object.reflective,
            color[2] * (1 - hit.object.reflective) + reflected_color[2] * hit.object.reflective
        ]
    end
    return color
end

; --- Render ---
create action render_scene(width, height, fov, camera_pos, camera_target, camera_up, objects, lights)
    remember aspect as width / height
    remember fov_rad as fov * m.pi() / 180
    remember viewport_height as 2 * m.tan(fov_rad / 2)
    remember viewport_width as viewport_height * aspect
    remember forward as vnorm(vsub(camera_target, camera_pos))
    remember right as vnorm(vcross(forward, camera_up))
    remember up as vcross(right, forward)
    remember pixels as []
    remember y as 0
    remember row as []
    remember x as 0
    remember color_sum as [0, 0, 0]
    remember sy as 0
    remember sx as 0
    remember px as 0
    remember py as 0
    remember ray_dir as [0, 0, 0]
    remember color as [0, 0, 0]
    repeat while y is less than height
        set row to []
        set x to 0
        repeat while x is less than width
            ; Anti-aliasing: 4 samples per pixel
            set color_sum to [0, 0, 0]
            set sy to 0
            set sx to 0
            set px to 0
            set py to 0
            set ray_dir to [0, 0, 0]
            set color to [0, 0, 0]
            repeat while sy is less than 2
                set sx to 0
                repeat while sx is less than 2
                    set px to (x + sx * 0.5) / width * 2 - 1
                    set py to (y + sy * 0.5) / height * 2 - 1
                    set ray_dir to vnorm(vadd(vadd(vmul(right, px * viewport_width / 2), vmul(up, -py * viewport_height / 2)), forward))
                    set color to trace_ray(camera_pos, ray_dir, objects, lights, 0)
                    set color_sum to vadd(color_sum, color)
                    change sx by 1
                end
                change sy by 1
            end
            set color_sum to vdiv(color_sum, 4)
            ; Clamp to [0, 1]
            set color_sum to [
                m.min(1, m.max(0, color_sum[0])),
                m.min(1, m.max(0, color_sum[1])),
                m.min(1, m.max(0, color_sum[2]))
            ]
            add color_sum to row
            change x by 1
        end
        add row to pixels
        change y by 1
    end
    return pixels
end

; --- Tests ---
show "=== PROJECT 21: RAY TRACER ==="

; Test 1: Vector operations
show "Test 1: Vector operations"
remember a as [1, 2, 3]
remember b as [4, 5, 6]
remember c_vec as vadd(a, b)
do assert(c_vec[0] is equal to 5 and c_vec[1] is equal to 7 and c_vec[2] is equal to 9, "vector add")
remember d as vdot(a, b)
do assert(d is equal to 32, "vector dot")
remember e as vcross(a, b)
do assert(e[0] is equal to -3 and e[1] is equal to 6 and e[2] is equal to -3, "vector cross")
remember f as vlen([3, 4, 0])
do assert(f is equal to 5, "vector length")
remember g as vnorm([3, 4, 0])
do assert(m.abs(g[0] - 0.6) is less than 0.001 and m.abs(g[1] - 0.8) is less than 0.001, "vector normalize")

; Test 2: Sphere intersection
show "Test 2: Sphere intersection"
remember ray_o as [0, 0, -5]
remember ray_d as [0, 0, 1]
remember sphere_c as [0, 0, 0]
remember sphere_r as 1
remember t_hit as intersect_sphere(ray_o, ray_d, sphere_c, sphere_r)
do assert(m.abs(t_hit - 4) is less than 0.001, "sphere hit at t=4")
remember t_miss as intersect_sphere([0, 0, -5], [0, 0, 1], [0, 0, 0], 0.5)
do assert(t_miss is equal to -1, "sphere miss")

; Test 3: Plane intersection
show "Test 3: Plane intersection"
remember t3 as intersect_plane([0, 0, -5], [0, 0, 1], [0, 0, 0], [0, 0, 1])
do assert(m.abs(t3 - 5) is less than 0.001, "plane hit at t=5")
remember t4 as intersect_plane([0, 0, 5], [0, 0, 1], [0, 0, 0], [0, 0, 1])
do assert(t4 is equal to -1, "plane miss (behind)")

; Test 4: Closest intersection
show "Test 4: Closest intersection"
remember obj1 as make_sphere([0, 0, 0], 1, [1, 0, 0], 10, 0)
remember obj2 as make_sphere([0, 0, 3], 1, [0, 1, 0], 10, 0)
remember objs as [obj1, obj2]
remember hit as closest_intersection([0, 0, -5], [0, 0, 1], objs, 0.001, 1000000)
do assert(hit.object is not equal to nothing, "hit something")
do assert(m.abs(hit.t - 4) is less than 0.001, "hit first sphere at t=4")

; Test 5: Lighting
show "Test 5: Lighting calculation"
remember lights as [make_point_light([0, 10, 0], 1)]
remember pt as [0, 0, 0]
remember nrm as [0, 1, 0]
remember vdir as [0, 0, -1]
remember lights_val as compute_lighting(pt, nrm, vdir, 10, lights, [])
do assert(lights_val is greater than 0, "lighting positive")

; Test 6: Reflection vector
show "Test 6: Reflection calculation"
remember n as [0, 1, 0]
remember v as [0, -1, 0]
remember r_dir as vsub(vmul(n, 2 * vdot(n, v)), v)
do assert(r_dir[0] is equal to 0 and r_dir[1] is equal to 1 and r_dir[2] is equal to 0, "reflection up")

; Test 7: Simple render
show "Test 7: Simple scene render"
remember scene_objects as [
    make_sphere([0, 0, 3], 1, [1, 0, 0], 10, 0.2),
    make_plane([0, -1, 0], [0, 1, 0], [0.5, 0.5, 0.5], 5, 0)
]
remember scene_lights as [
    make_point_light([0, 5, -2], 0.8),
    make_directional_light([0, -1, -1], 0.4)
]
remember img as render_scene(16, 12, 90, [0, 0, -5], [0, 0, 0], [0, 1, 0], scene_objects, scene_lights)
do assert(t.length(img) is equal to 12, "image height")
do assert(t.length(img[0]) is equal to 16, "image width")
do assert(img[6][8][0] is greater than 0, "center pixel has color")

; Test 8: Reflective sphere
show "Test 8: Reflective sphere"
remember refl_objects as [
    make_sphere([0, 0, 3], 1, [1, 0, 0], 100, 0.5),
    make_plane([0, -1, 0], [0, 1, 0], [1, 1, 1], 10, 0)
]
remember refl_img as render_scene(16, 12, 90, [0, 0, -5], [0, 0, 0], [0, 1, 0], refl_objects, scene_lights)
do assert(t.length(refl_img) is equal to 12, "reflective image height")

; Test 9: Shadow test
show "Test 9: Shadow casting"
remember shadow_objects as [
    make_sphere([0, 0, 3], 1, [1, 0, 0], 10, 0),
    make_sphere([2, 0, 3], 1, [0, 1, 0], 10, 0)
]
remember shadow_lights as [make_point_light([0, 5, 0], 1)]
remember shadow_hit as closest_intersection([0, 0, 3], [0, 1, 0], shadow_objects, 0.001, 5)
do assert(shadow_hit.object is not equal to nothing, "shadow ray hits sphere")

; Test 10: Anti-aliasing
show "Test 10: Anti-aliasing reduces jaggies"
remember aa_img as render_scene(32, 24, 90, [0, 0, -5], [0, 0, 0], [0, 1, 0], scene_objects, scene_lights)
do assert(t.length(aa_img) is equal to 24, "aa image height")
do assert(t.length(aa_img[0]) is equal to 32, "aa image width")

show ""
if t.length(failures) is equal to 0
    show "PASS: ${tests_run} ray tracer assertions"
otherwise
    show "FAILED: ${t.length(failures)} of ${tests_run} assertions"
end