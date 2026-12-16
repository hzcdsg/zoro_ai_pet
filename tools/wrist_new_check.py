"""New-run wrist close-ups at 1440x1800 for before/after comparison."""
import bpy
import math
import os

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_new"
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
os.makedirs(OUT, exist_ok=True)

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 20
scene.render.film_transparent = True
scene.render.resolution_x = 1440
scene.render.resolution_y = 1800
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

for frame in (0, 6, 18):
    rig.animation_data.action = bpy.data.actions["Run"]
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    for view, angle in (("front", 0), ("q34", 35)):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"run_f{frame:03d}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", frame, view)
rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
