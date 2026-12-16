"""Render the wrist from the pristine zoro.blend for reference.

Run: blender -b D:/pydemo/zoro.blend --factory-startup --python tools/wrist_reference.py
"""
import os

import bpy
from mathutils import Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_fill\ref"
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

cam_data = bpy.data.cameras.new("RefCam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.22
cam = bpy.data.objects.new("RefCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

lights = []
for name, loc, energy, size in (
    ("key", (0.45, -0.75, 1.25), 260, 1.2),
    ("fill", (-0.55, -0.55, 0.75), 90, 1.5),
    ("rim", (0.15, 0.75, 1.05), 140, 1.0),
):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy = energy
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_mode = "QUATERNION"
    lo.rotation_quaternion = (Vector((0.27, -0.02, 0.552)) - Vector(loc)).normalized().to_track_quat("-Z", "Y")
    scene.collection.objects.link(lo)
    lights.append(lo)

target = Vector((0.272, -0.02, 0.552))
for name, d in {
    "front": Vector((0, -1, 0)),
    "q34": Vector((-0.75, -0.9, 0.3)),
    "top": Vector((0, 0, 1)),
}.items():
    loc = target + d.normalized() * 1.2
    cam.location = loc
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (target - loc).normalized().to_track_quat("-Z", "Y")
    scene.render.filepath = os.path.join(OUT, f"rest_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)
print("DONE")
