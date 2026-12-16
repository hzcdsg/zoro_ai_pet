"""Render the rest-pose wrist from several angles at high zoom."""
import bpy
import math
import os
from mathutils import Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_rest_fill"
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
cam_data.ortho_scale = 0.20
cam = bpy.data.objects.new("WristCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

target = Vector((0.30, -0.02, 0.552))
views = {
    "front": Vector((0.30, -1.0, 0.552)),
    "back": Vector((0.30, 1.0, 0.552)),
    "top": Vector((0.30, -0.02, 1.552)),
    "bottom": Vector((0.30, -0.02, -0.448)),
    "out": Vector((1.30, -0.02, 0.552)),
    "diag": Vector((1.0, -1.0, 0.9)),
}

for name, loc in views.items():
    cam.location = loc
    d = (target - loc).normalized()
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = d.to_track_quat("-Z", "Y")
    scene.render.filepath = os.path.join(OUT, f"after_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)
print("DONE")
