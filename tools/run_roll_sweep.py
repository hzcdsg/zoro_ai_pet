"""Front close-up sweep of the run fist at many palm rolls."""
import bpy
import math
import os
from mathutils import Quaternion, Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\run_roll_sweep"
rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = None
os.makedirs(OUT, exist_ok=True)


def world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    q = Quaternion((0, 0, 1), math.radians(rz)) @ \
        Quaternion((0, 1, 0), math.radians(ry)) @ \
        Quaternion((1, 0, 0), math.radians(rx))
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()


def world_move(pb, x=0.0, y=0.0, z=0.0):
    m = pb.bone.matrix_local.to_3x3()
    pb.location = m.inverted() @ Vector((x, y, z))


def clear_pose():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def arm_pose(side, lower, swing=0.0, twist=0.0, hand_ry=4.0):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((1, 0, 0), math.radians(swing)) @ \
        Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    if twist:
        pb.rotation_quaternion = pb.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(twist * s))
    world_rot(rig.pose.bones["hand." + side], ry=hand_ry * s)


def run_upper(t, twist, hand_ry):
    s = math.sin(2 * t)
    world_move(rig.pose.bones["hips"], z=-0.018 + 0.018 * math.cos(4 * t))
    world_rot(rig.pose.bones["hips"], rz=-7.0 * s)
    world_rot(rig.pose.bones["spine"], rx=10.0 + 1.2 * math.sin(4 * t), rz=2.5 * s)
    world_rot(rig.pose.bones["chest"], rx=4.5 + 1.2 * math.sin(4 * t + 0.3), rz=4.5 * s)
    world_rot(rig.pose.bones["neck"], rx=-4.5)
    world_rot(rig.pose.bones["head"], rx=-8.0 - 1.5 * math.sin(4 * t),
              ry=-1.5 * s, rz=2.0 * s)
    arm_pose("L", 58 + 8.0 * s, swing=-15.0 + 35.0 * s, twist=twist,
             hand_ry=hand_ry)
    arm_pose("R", 58 - 8.0 * s, swing=-15.0 - 35.0 * s, twist=twist,
             hand_ry=hand_ry)


scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 12
scene.render.film_transparent = True
scene.render.resolution_x = 640
scene.render.resolution_y = 640
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

cam = scene.camera
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.36
cam.location = (0.235, -4.0, 0.44)
cam.rotation_euler = (math.pi / 2, 0.0, 0.0)
rig.rotation_euler = (0.0, 0.0, 0.0)

for twist in (-180, -150, -120, -90, -60, 180, 150, 90):
    for frame in (0, 6, 18):
        clear_pose()
        bpy.context.view_layer.update()
        run_upper(2 * math.pi * frame / 48.0, float(twist), 4.0)
        bpy.context.view_layer.update()
        scene.render.filepath = os.path.join(
            OUT, f"t{twist:+04d}_f{frame:02d}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", twist, frame)
print("DONE")
