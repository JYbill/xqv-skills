"""Simple supply case and camera rig demo only. box() is specific to box-shaped parts."""
import sys
from math import cos, sin, tau
from pathlib import Path

import bpy
from mathutils import Vector

target = Path(sys.argv[sys.argv.index("--") + 1]).absolute()
if target.suffix != ".blend" or target.exists() or bpy.data.filepath:
    raise ValueError("Start without an input file and specify a new .blend path")
target.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
asset = bpy.data.collections.new("Prop")
scene.collection.children.link(asset)


def material(name, color, metallic):
    mat = bpy.data.materials.new(name)
    if bpy.app.version < (5, 0, 0):
        mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.38
    return mat


def box(name, center, size, mat, radius=0.015):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(mat)
    bevel = obj.modifiers.new("Edge", "BEVEL")
    bevel.width, bevel.segments = radius, 3
    asset.objects.link(obj)
    scene.collection.objects.unlink(obj)
    obj.parent = root


root = bpy.data.objects.new("SupplyCase", None)
asset.objects.link(root)
shell = material("Enamel", (0.025, 0.24, 0.31), 0.25)
trim = material("Graphite", (0.035, 0.05, 0.07), 0.55)
accent = material("Amber", (1, 0.36, 0.025), 0.18)
box("Body", (0, 0, 0.32), (1.2, 0.76, 0.60), shell, 0.055)
box("Base", (0, 0, 0.045), (1.23, 0.79, 0.09), trim)
box("Seal", (0, 0, 0.6), (1.23, 0.79, 0.055), trim)
box("Lid", (0, 0, 0.69), (1.24, 0.8, 0.13), shell, 0.035)
for side in (-1, 1):
    x = side * 0.39
    box("Latch", (x, -0.406, 0.58), (0.13, 0.06, 0.22), accent)
    box("Rail", (x, 0, 0.765), (0.12, 0.68, 0.05), trim)
    box("Post", (side * 0.16, 0, 0.81), (0.06, 0.09, 0.13), trim)
box("Grip", (0, 0, 0.875), (0.38, 0.09, 0.06), accent)

aim = Vector((0, 0, 0.4))
scene.world = bpy.data.worlds.new("Studio")
scene.world.color = (0.14, 0.17, 0.21)
for position, watts in [((-3, -4, 5), 600), ((4, -1, 3), 350), ((0, 3, 4), 700)]:
    bpy.ops.object.light_add(type="AREA", location=position)
    light = bpy.context.object
    light.data.energy, light.data.size = watts, 3
    light.rotation_euler = (aim - light.location).to_track_quat("-Z", "Y").to_euler()

bpy.ops.object.camera_add()
camera = scene.camera = bpy.context.object
camera.data.type, camera.data.ortho_scale = "ORTHO", 2.1
camera.rotation_mode = "XYZ"
scene.frame_start, scene.frame_end = 1, 96
# Key each sampled pose, including the loop endpoint outside the rendered range.
for i in range(scene.frame_end + 1):
    angle = 0.55 + tau * i / scene.frame_end
    camera.location = (4 * sin(angle), -4 * cos(angle), 2.6)
    camera.rotation_euler = (aim - camera.location).to_track_quat("-Z", "Y").to_euler(
        "XYZ", camera.rotation_euler)
    for field in ("location", "rotation_euler"):
        camera.keyframe_insert(data_path=field, frame=i + 1)
scene.frame_set(1)
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"
scene.cycles.samples = 16
scene.render.resolution_x = scene.render.resolution_y = 768
scene.render.resolution_percentage = 100
scene.render.fps = 24
bpy.ops.wm.save_as_mainfile(filepath=str(target))
