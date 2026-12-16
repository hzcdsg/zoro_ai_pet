"""Render the posed run wrist from several angles to check the fillet in 3D."""
import bpy
import math
import os
from mathutils import Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\wrist_fill\angles"
os.makedirs(OUT, exist_ok=True)

rig = bpy.data.objects["ZoroRig"]
rig.animation_data.action = bpy.data.actions["Run"]
scene = bpy.context.scene
scene.frame_set(0)
bpy.context.view_layer.update()

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 800
scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

cam_data = bpy.data.cameras.new("WristCam2")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 0.24
cam = bpy.data.objects.new("WristCam2", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

target = rig.matrix_world @ rig.pose.bones["hand.L"].head
print("TARGET", target)
dirs = {
    "front": Vector((0, -1, 0)),
    "q34": Vector((-0.8, -0.9, 0.25)),
    "side": Vector((-1, 0, 0.15)),
    "top": Vector((0, 0, 1)),
}
for name, d in dirs.items():
    loc = target + d.normalized() * 1.2
    cam.location = loc
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (target - loc).normalized().to_track_quat("-Z", "Y")
    scene.render.filepath = os.path.join(OUT, f"run_f0_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("SHOT", name)
print("DONE")
