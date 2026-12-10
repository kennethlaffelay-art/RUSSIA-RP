def f32(a):
    return np.asarray(a, dtype=np.float32).astype(float)

def normalized(v):
    largest = float(np.max(np.abs(v)))
    if largest <= 1e-20:
        return None
    u = v / largest
    return u / math.sqrt(sum(float(x) ** 2 for x in u))

def area(a, b, c):
    return float((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))

def independent_oracle(case, quality, flags):
    # All inputs are freshly rounded from the recorded fixture case, rather than
    # importing any author data(), oracle(), cases() or solve implementation.
    translation = f32(case.get('translation', [0, 0, 0]))
    matrix = f32(case.get('linear', np.eye(3)))
    position = f32(case.get('positions', [[-.8, -.7, 0], [.8, -.7, 0], [0, .8, 0]]))
    local = f32(position @ matrix.T)
    world = f32(local + translation)
    camera = f32(translation + [0, 0, 3])
    origin = f32(translation - camera)
    relative = f32(local + origin)
    screen = f32(f32(world - translation) * f32(case.get('projectionScale', [1, 1, 1])))[:, :2]
    pixel_screen = np.array([1 / 64, -15 / 64])
    determinant = area(screen[0], screen[1], screen[2])
    weights = np.array([area(pixel_screen, screen[1], screen[2]),
                        area(screen[0], pixel_screen, screen[2]),
                        area(screen[0], screen[1], pixel_screen)]) / determinant
    assert weights.min() > .025 and abs(weights.sum() - 1) < 1e-12
    absolute_pixel = weights @ world
    relative_pixel = weights @ relative
    old_normal = normalized(np.cross(world[1] - world[0], world[2] - world[0]))
    new_normal = normalized(np.cross(relative[1] - relative[0], relative[2] - relative[0]))
    if determinant < 0:
        old_normal = None if old_normal is None else -old_normal
        new_normal = None if new_normal is None else -new_normal
    points = f32(np.asarray(case['points']) + translation)
    axes = f32(case['axes'])
    radii, inner, outer = map(f32, (case['radii'], case['inner'], case['outer']))
    colors = f32(case.get('rgb', [[1.1, .7, .4], [.25, .7, .9], [.8, .3, .15]]))
    code = -128 * float(f32(case['tag']))
    nearest = math.floor(code + .5)
    encoded = 1 <= nearest <= 64 and abs(code - nearest) < .001
    dynamic = (nearest - 1) % 8 if encoded else 0
    valid = (nearest - 1) // 8 if encoded else 0
    enabled = encoded and not (dynamic & ~valid) and np.linalg.det(matrix) > 1e-12
    raw_spots = float(f32(case['spotMask']))
    spots = math.floor(raw_spots + .5)
    spots_ok = 0 <= spots <= 7 and abs(raw_spots - spots) < .001
    accumulated = np.zeros(3)
    detail = []
    for i in range(3):
        is_spot = spots_ok and bool(spots & (1 << i))
        use_relative = True
        displacement = f32(points[i] - camera) - relative_pixel if use_relative else points[i] - absolute_pixel
        normal = new_normal if use_relative else old_normal
        length = math.sqrt(sum(float(v) ** 2 for v in displacement))
        response = 0.
        cone = 0.
        if enabled and dynamic & (1 << i) and normal is not None and 1e-4 < radii[i] <= 4096 and 1e-4 < length < radii[i]:
            radial = ((radii[i] - length) * (radii[i] + length) / radii[i] ** 2) ** 2
            diffuse = max(0., float(normal @ displacement) / length)
            cone = 1. if spots_ok else 0.
            if is_spot:
                largest_axis = float(np.max(np.abs(axes[i])))
                cone = 0.
                if 1e-12 < largest_axis <= 1e12 and outer[i] >= -1 and inner[i] <= 1 and inner[i] - outer[i] >= 1e-4:
                    axis = normalized(axes[i])
                    cosine = -float(axis @ displacement) / length
                    edge_fraction = min(1., max(0., (cosine - outer[i]) / (inner[i] - outer[i])))
                    cone = 3 * edge_fraction ** 2 - 2 * edge_fraction ** 3
            response = diffuse * radial * cone
            accumulated += response * np.maximum(colors[i], 0)
        detail.append({'spot': is_spot, 'displacement': displacement.tolist(),
                       'response': response, 'cone': cone})

    def tone(rgb):
        def channel(value):
            if quality and value > .75:
                u = value - .75
                value = .75 + u / (1 + 1.6 * u)
            return min(1., max(0., value))
        return np.array([channel(float(v)) for v in rgb])

    base = f32([.15, .16, .17]) * f32([.4, .3, .2]) + f32([.2, .25, .3])
    texture = np.array([170, 140, 110, case.get('textureAlpha', 171)]) / 255.
    alpha = float(f32(.85)) * float(f32(.8))
    modulate = float(f32(case.get('alphaModulate', .7))) if flags == '0x42e' else 1.
    coverage = min(1., max(0., texture[3] * alpha * modulate))
    color = np.clip(tone(base) + (tone(base + accumulated * f32([.8, .7, .6])) - tone(base)) * coverage, 0, 1)
    rgba = np.r_[texture[:3] * color, texture[3] * alpha]
    if flags != '0x2a':
        camera_distance = np.sqrt(np.sum((world - camera) ** 2, axis=1))
        fog_distance = np.minimum(1., camera_distance * float(f32(.2)))
        fog_height = np.clip((160 - world[:, 2]) / 155, 0, 1) ** 1.6
        fog = float(weights @ (fog_distance * fog_height)) * .92
        rgba[:3] = rgba[:3] * (1 - fog) + f32([.12, .16, .2]) * fog
    rgba[3] *= modulate
    return rgba * 255, {'weights': weights.tolist(), 'objectOriginRelative': origin.tolist(),
                        'camera': camera.tolist(), 'relativePixel': relative_pixel.tolist(),
                        'absolutePixel': absolute_pixel.tolist(), 'slots': detail}
