"""Rest-pose wrist close-up to see whether the notch is modeled or deformed."""
import bpy
import math
import os

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_check"
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
if rig.animation_data:
    rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.location = (0, 0, 0)
os.makedirs(OUT, exist_ok=True)

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 1440
scene.render.resolution_y = 1800
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

rig.rotation_euler = (0.0, 0.0, 0.0)
scene.render.filepath = os.path.join(OUT, "rest_front.png")
bpy.ops.render.render(write_still=True)

rig.rotation_euler = (0.0, 0.0, math.radians(-90))
scene.render.filepath = os.path.join(OUT, "rest_top.png")
bpy.ops.render.render(write_still=True)

rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
