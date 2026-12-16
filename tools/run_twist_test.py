"""One-off: actual run pose at a few palm rolls, cropped by the preview step."""
import bpy
import math
import os
from mathutils import Quaternion, Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\run_twist"
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = None


def world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    q = Quaternion((0, 0, 1), math.radians(rz)) @ \
        Quaternion((0, 1, 0), math.radians(ry)) @ \
        Quaternion((1, 0, 0), math.radians(rx))
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()


def clear_pose():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)


def arm(side, lower, swing, twist):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    hand = rig.pose.bones["hand." + side]
    world_rot(hand, ry=3.0 * s)
    hand.rotation_quaternion = hand.rotation_quaternion @ \
        Quaternion((0, 1, 0), math.radians(twist * s))


scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 960
scene.render.resolution_y = 1200
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
os.makedirs(OUT, exist_ok=True)

s = 1.0
for twist in (55, 65, 75):
    clear_pose()
    world_rot(rig.pose.bones["spine"], rx=10.0, rz=2.5 * s)
    world_rot(rig.pose.bones["chest"], rx=4.5, rz=4.5 * s)
    world_rot(rig.pose.bones["head"], rx=-8.0, rz=2.0 * s)
    arm("L", 58 + 8.0 * s, -15.0 + 35.0 * s, twist)
    arm("R", 58 - 8.0 * s, -15.0 - 35.0 * s, twist)
    rig.rotation_euler = (0.0, 0.0, 0.0)
    scene.render.filepath = os.path.join(OUT, f"t{twist:02d}_front.png")
    bpy.ops.render.render(write_still=True)
    print("T", twist)
print("DONE")
