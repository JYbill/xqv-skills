"""Small independent scene for check.py. Only uses temporary, generated test images."""
import sys
from pathlib import Path

import bpy
import numpy as np
import OpenImageIO as oiio

root = Path(sys.argv[sys.argv.index("--") + 1])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = .01
area = bpy.data.collections.new("Demo")
other = bpy.data.collections.new("Other")
scene.collection.children.link(area)
scene.collection.children.link(other)


def surface(name, material=None, cylinder=False):
    if cylinder:
        bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=15., depth=125.)
    else:
        bpy.ops.mesh.primitive_cube_add(size=100.)
    item = bpy.context.object
    area.objects.link(item)
    scene.collection.objects.unlink(item)
    item.name = name
    item.scale = (.5, 1.5, 2.)
    item.rotation_euler[1] = .332
    if material:
        mat = bpy.data.materials.new(material)
        item.data.materials.append(mat)
    return item


def texture(folder, stem, kind):
    path = folder / (stem + ".png")
    w, h = 64, 32
    if folder.parent.parent.name == "materials" and folder.parent.name == "smooth_concrete_floor":
        w, h = 4096, 512
    a = np.full((h, w, 3), 127, dtype=np.uint8)
    if kind == "normal":
        a[:, :, 2] = 255
    elif kind == "diff":
        a[:, :, 0] = 170
        a[:, :, 1] = 20
    writer = oiio.ImageOutput.create(str(path))
    assert writer.open(str(path), oiio.ImageSpec(w, h, 3, oiio.UINT8))
    assert writer.write_image(a) and writer.close()


for name in ["worn_concrete_floor", "smooth_concrete_floor", "blue_metal_plate",
             "rough_wood", "broken", "unscaled", "torn", "doubled"]:
    folder = root / "assets" / "materials" / name / "textures"
    folder.mkdir(parents=True)
    for channel in ["diff", "rough", "normal", "height"]:
        if name == "broken" and channel == "normal":
            continue
        texture(folder, name + "_" + channel, channel)
    if name == "torn":
        (folder / "torn_diff.png").write_bytes(b"no pixels")
    if name == "doubled":
        texture(folder, "second_diff", "diff")

wall = surface("Wall.003")
outside = wall.copy()
other.objects.link(outside)
outside.name = "Wall.100"
outside.location.x = 1300.
wood = surface("一块木板", "Timber")
wood.data.materials.append(bpy.data.materials.new("Label"))
wood.data.polygons[0].material_index = 1
wood.data.uv_layers.active.name = "Manual"
wood.data.uv_layers.new(name="PBR metres", do_init=True)
wood.data.uv_layers["Manual"].active_render = True
surface("Deck", "地坪")
surface("Object.024", "steel", True)
surface("Large floor", "wood")
surface("Glass floor")
surface("userSelected", "Pine")["pbr_keep"] = True
surface("Manual Metal", "Painted").active_material.node_tree.nodes.new("ShaderNodeNormalMap")
surface("Detail Metal", "Tinted").active_material.node_tree.nodes.new("ShaderNodeTexNoise")
surface("No ID")
surface("Cross")
surface("Missing")
surface("Torn")
surface("UnknownScale")
surface("Duplicate")
surface("ManualFloor")
surface("远墙").location.x = 400
surface("Wall.009").location.x = 500
layers = surface("Plank", "Oak").data.uv_layers
layers.remove(layers.active)
surface("Old finish", "Old").active_material.node_tree.nodes.new("ShaderNodeTexNoise")
surface("Metal Beam", "Old paint").active_material.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value = .9
surface("Wall.222").hide_render = True
surface("Floor", "thin plastic")
surface("Shared", "glass")
surface("木地板")
surface("墙面_涂鸦")
surface("floor_stain")
surface("门扇_木")
surface("门框_钢")
surface("地坪_积水", "手工积水")
other.objects.link(surface("钢板_双属"))
hidden = bpy.data.collections.new("Hidden")
area.children.link(hidden)
hidden.hide_render = True
hidden_part = surface("墙面_不渲染")
hidden.objects.link(hidden_part)
area.objects.unlink(hidden_part)
bpy.context.view_layer.update()
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(root / "Demo.blend"))
