"""Render the rest-pose wrist from several angles at high zoom."""
import bpy
import math
import os
from mathutils import Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\arm_full"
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

cam_data = bpy.data.cameras.new("WristCam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.34
cam = bpy.data.objects.new("WristCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

target = Vector((0.265, -0.02, 0.60))
views = {
    "front": Vector((0.265, -1.0, 0.60)),
    "back": Vector((0.265, 1.0, 0.60)),
    "top": Vector((0.265, -0.02, 1.60)),
    "bottom": Vector((0.265, -0.02, -0.40)),
    "out": Vector((1.265, -0.02, 0.60)),
    "diag": Vector((0.965, -1.0, 0.95)),
}

for name, loc in views.items():
    cam.location = loc
    d = (target - loc).normalized()
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y")
    scene.render.filepath = os.path.join(OUT, f"arm_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)
print("DONE")
