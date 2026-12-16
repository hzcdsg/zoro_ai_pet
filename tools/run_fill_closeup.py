"""Render run wrist close-ups from the rebuilt blend at the wrist_new framing."""
import bpy
import json
import math
import os
from bpy_extras.object_utils import world_to_camera_view

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_fill\closeup"
os.makedirs(OUT, exist_ok=True)
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 20
scene.render.film_transparent = True
scene.render.resolution_x = 1440
scene.render.resolution_y = 1800
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

rig.animation_data.action = bpy.data.actions["Run"]
meta = {}
for frame in (0, 6, 18):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    crops = {}
    for side in ("L", "R"):
        co = world_to_camera_view(scene, scene.camera,
                                  rig.pose.bones["hand." + side].head.copy())
        crops[side] = [co.x * scene.render.resolution_x,
                       (1.0 - co.y) * scene.render.resolution_y]
    meta[str(frame)] = crops
    scene.render.filepath = os.path.join(OUT, f"fill_f{frame:03d}_front.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", frame, crops)

with open(os.path.join(OUT, "crops.json"), "w") as fh:
    json.dump(meta, fh)
print("DONE")
