"""Render wrist close-ups straight from the delivered zoro_animated.blend.

Run: blender -b D:/pydemo/zoro_animated.blend --factory-startup --python tools/wrist_deliverable.py
"""
import os

import bpy
from mathutils import Vector

OUT = os.environ.get(
    "WRIST_OUT", r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_fill\deliverable")
SUFFIX = os.environ.get("WRIST_SUFFIX", "")
os.makedirs(OUT, exist_ok=True)

rig = bpy.data.objects["ZoroRig"]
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

cam_data = bpy.data.cameras.new("DelCam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.22
cam = bpy.data.objects.new("DelCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam


def shot(name, action, frame, d, target=None):
    rig.animation_data.action = bpy.data.actions[action]
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    t = target if target is not None else rig.matrix_world @ rig.pose.bones["hand.L"].head
    d = Vector(d).normalized()
    loc = t + d * 1.2
    cam.location = loc
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (t - loc).normalized().to_track_quat("-Z", "Y")
    scene.render.filepath = os.path.join(OUT, name + SUFFIX + ".png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, tuple(round(c, 3) for c in t))


shot("idle_f000_front", "Idle", 0, (0, -1, 0))
shot("run_f000_front", "Run", 0, (0, -1, 0))
shot("run_f000_q34", "Run", 0, (-0.75, -0.9, 0.3))
shot("run_f000_top", "Run", 0, (0, 0, 1))
print("BLEND_MTIME", os.path.getmtime(bpy.data.filepath))
print("DONE")
