"""Convert a credited glTF vehicle to CityNav's compact raster mesh format."""

import gzip
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np


def texture_pixels(shader):
    base = shader.inputs["Base Color"]
    if not base.links:
        return None
    node = base.links[0].from_node
    if node.type != "TEX_IMAGE" or node.image is None:
        return None
    w, h = node.image.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    node.image.pixels.foreach_get(pixels)
    return pixels.reshape(h, w, 4)


def exterior_details(result, kind):
    """Grille ribs and fictional registration plates, using the existing material slots."""
    facets = []

    def strip(x, y, w, h, depth, color, slot=17):
        side = np.sign(depth)
        corners = (
            (x - w * 0.5, y - h * 0.5),
            (x + w * 0.5, y - h * 0.5),
            (x + w * 0.5, y + h * 0.5),
            (x - w * 0.5, y + h * 0.5),
        )
        points = [(u, v, depth, *color, 0, 0, side, slot, 0, 0) for u, v in corners]
        if side < 0:
            points.reverse()
        facets.extend(((points[0], points[1], points[2]), (points[2], points[3], points[0])))

    if kind in ("suv", "hatchback"):
        suv = kind == "suv"
        for j in range(8 if suv else 6):
            h = (0.54 if suv else 0.345) + j * 0.033
            for k in range(-4, 5):
                x = k * 0.066
                d = -2.009 + 0.144 * x * x
                strip(x, h, 0.066, 0.011, d, (0.39, 0.4, 0.41), 27)
                strip(x, h - 0.008, 0.066, 0.007, d, (0.086, 0.09, 0.10))
        # Reflective trim on the leading edge of the grille.
        strip(0, 0.747 if suv else 0.478, 0.108, 0.042, -2.013, (0.79, 0.8, 0.82), 27)
        strip(0, 0.747 if suv else 0.478, 0.078, 0.016, -2.015, (0.11, 0.15, 0.18))
    codes = {"suv": "2741", "hatchback": "2804", "family-sedan": "6270"}
    heights = {"suv": (0.55, 0.61), "hatchback": (0.41, 0.56), "family-sedan": (0.458, 0.656)}
    for side, height in zip((-1, 1), heights[kind]):
        base = 1.983 if kind == "family-sedan" and side == 1 else 2.018
        strip(0, height, 0.452, 0.125, side * base, (0.09, 0.102, 0.11))
        strip(0, height, 0.428, 0.103, side * (base + 0.002), (0.85, 0.855, 0.806))
        strip(-0.185 * side, height, 0.045, 0.102, side * (base + 0.004), (0.08, 0.29, 0.55))
        for i, digit in enumerate(codes[kind]):
            segments = (
                "abcdef",
                "bc",
                "abdeg",
                "abcdg",
                "bcfg",
                "acdfg",
                "acdefg",
                "abc",
                "abcdefg",
                "abcdfg",
            )[int(digit)]
            for seg, (dx, dy) in zip(
                "abcdefg", ((0, 2), (1, 1), (1, -1), (0, -2), (-1, -1), (-1, 1), (0, 0))
            ):
                if seg in segments:
                    w, h = (0.009, 0.037) if dx else (0.04, 0.009)
                    strip(
                        side * ((i - 1.5) * 0.071 + 0.016 + 0.018 * dx),
                        height + dy * 0.018,
                        w,
                        h,
                        side * (base + 0.005),
                        (0.055, 0.073, 0.077),
                    )
    result = np.concatenate([result, np.array(facets, np.float32)])
    result[:, :, 2] *= 2.01 / np.max(np.abs(result[:, :, 2]))
    return result


def export(source, output, kind, yaw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    helpers = runpy.run_path(str(Path(__file__).with_name("cycles-worker.py")))
    mesh = helpers["load_actor_asset"](source, yaw)
    lower, upper = helpers["dimensions"](mesh)
    half_width, height, half_length = (1.02, 2.16, 2.33) if kind == "van" else (0.92, 1.48, 2.01)
    scale = np.array([2 * half_width, 2 * half_length, height]) / (upper - lower)
    center = (upper + lower) * 0.5
    center[2] = lower[2]
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active
    surface = []
    factory_lights = kind in ("hatchback", "family-sedan", "suv")
    for mat in mesh.materials:
        shader = (
            next((node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
            if mat.use_nodes
            else None
        )
        name = mat.name.casefold()
        category = (
            10
            if any(word in name for word in ("rim", "metal", "disc", "mirror"))
            else 8
            if any(word in name for word in ("glass", "window"))
            else 16
            if any(word in name for word in ("paint", "coachwork"))
            else 0
        )
        if factory_lights:
            if name.startswith(("lamp_red", "light_rear", "lens_red")):
                category = 13
            elif name.startswith(("light_front", "projector", "lens")):
                category = 12
            elif name.startswith(("chrome", "rim_", "brake_disc")):
                category = 10
            elif name.startswith("trim_"):
                category = 0
        color = np.array(shader.inputs["Base Color"].default_value[:3] if shader else mat.diffuse_color[:3])
        if category == 16:
            color = np.ones(3) * 0.75
        elif category in (12, 13):
            color = np.array([1, 0.95, 0.78] if category == 12 else [0.85, 0.05, 0.02])
        elif category == 8:
            color = np.array([0.026, 0.040, 0.055])
        surface.append(
            (category, color, texture_pixels(shader) if shader and category not in (8, 16) else None)
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    result = np.empty((len(mesh.loop_triangles), 3, 12), dtype=np.float32)
    for i, triangle in enumerate(mesh.loop_triangles):
        category, factor, texture = surface[triangle.material_index]
        for j, index in enumerate(triangle.loops):
            loop = mesh.loops[index]
            point = (np.array(mesh.vertices[loop.vertex_index].co) - center) * scale
            normal = np.array(mesh.corner_normals[index].vector) / scale
            normal /= max(np.linalg.norm(normal), 1.0e-9)
            color = factor
            if uv and texture is not None:
                u, v = uv.data[index].uv
                h, w = texture.shape[:2]
                color = color * texture[int(v * h) % h, int(u * w) % w, :3]
            x, z, y = point
            nx, nz, ny = normal
            material = category if category == 16 else 17 + category
            result[i, j] = (x, y, -z, *np.sqrt(np.clip(color, 0, 1)), nx, ny, -nz, material, 0, 0)
    if factory_lights:
        result = exterior_details(result, kind)
    output.write_bytes(gzip.compress(result.astype("<f4", copy=False).tobytes(), compresslevel=8, mtime=0))
    print(kind, len(result), "triangles", output)


if __name__ == "__main__":
    source, output, kind, yaw = sys.argv[sys.argv.index("--") + 1 :]
    export(Path(source).resolve(), Path(output), kind, float(yaw))
