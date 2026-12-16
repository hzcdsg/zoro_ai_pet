"""High-res wrist close-ups from the rebuilt actions (Run f0, Sit f48)."""
import bpy
import math
import os

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_check"
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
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

for name, frame in (("Run", 0), ("Run", 6), ("Sit", 48)):
    rig.animation_data.action = bpy.data.actions[name]
    scene.frame_set(frame)
    for view, angle in (("front", 0), ("q34", 35)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(
            OUT, f"{name.lower()}_f{frame:03d}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", name, frame, view)

rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
