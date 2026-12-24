"""Inspect the active scene or export a self-contained static collection as GLB."""
import argparse
import json
import sys
from pathlib import Path

import bpy

parser = argparse.ArgumentParser()
parser.add_argument("--collection")
parser.add_argument("--glb", type=Path)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
if not bpy.data.filepath:
    parser.error("Load a .blend file before running this script")
scene = bpy.context.scene
objects = list(scene.objects)
if args.collection:
    group = bpy.data.collections.get(args.collection)
    if not group or group not in list(scene.collection.children_recursive):
        parser.error("Collection not found in active scene")
    objects = list(group.all_objects)
graph = bpy.context.evaluated_depsgraph_get()
meshes = []
for obj in objects:
    if obj.type != "MESH":
        continue
    evaluated = obj.evaluated_get(graph)
    mesh = evaluated.data
    mesh.calc_loop_triangles()
    meshes.append(dict(name=obj.name, triangles=len(mesh.loop_triangles),
                       size=list(evaluated.dimensions), scale=list(obj.scale),
                       uv=list(mesh.uv_layers.keys()), materials=list(mesh.materials.keys())))
print("ASSET", json.dumps(dict(scene=scene.name, camera=scene.camera and scene.camera.name,
                              frames=[scene.frame_start, scene.frame_end, scene.frame_step],
                              fps=scene.render.fps / scene.render.fps_base,
                              collections=list(c.name for c in scene.collection.children_recursive),
                              triangles=sum(m["triangles"] for m in meshes), meshes=meshes),
                          ensure_ascii=False))
if args.glb:
    path = args.glb.absolute()
    if not args.collection or not meshes or path.suffix != ".glb" or path.exists():
        parser.error("Specify a collection containing meshes and a new .glb path")
    for obj in objects:
        if (obj.type not in {"MESH", "EMPTY"} or obj.instance_type != "NONE"
                or obj.animation_data or obj.constraints or (obj.parent and obj.parent not in objects)
                or (obj.type == "MESH" and (obj.data.shape_keys or obj.data.animation_data
                                           or any(m.type == "ARMATURE" for m in obj.modifiers)))):
            parser.error(f"{obj.name}: expected independent static meshes and empties only")
    path.parent.mkdir(parents=True, exist_ok=True)
    result = bpy.ops.export_scene.gltf(filepath=str(path), collection=args.collection,
                                       export_format="GLB", export_apply=True, export_yup=True,
                                       export_animations=False, export_cameras=False, export_lights=False)
    if "FINISHED" not in result or not path.stat().st_size:
        raise RuntimeError("GLB export failed")
