"""Run at a 120-degree palm roll, sit at 95/110/125."""
import bpy
import math
import os
from mathutils import Quaternion, Vector

OUT = r"D:\pydemo\zoro_ai_pet\docs\preview_new\roll120"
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
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    if twist:
        pb.rotation_quaternion = pb.rotation_quaternion @ \
            Quaternion((0, 1, 0), math.radians(twist * s))
    world_rot(rig.pose.bones["hand." + side], ry=hand_ry * s)


def run():
    world_rot(rig.pose.bones["spine"], rx=10.0, rz=2.5)
    world_rot(rig.pose.bones["chest"], rx=4.5, rz=4.5)
    world_rot(rig.pose.bones["neck"], rx=-4.5)
    world_rot(rig.pose.bones["head"], rx=-8.0, rz=2.0)
    arm_pose("L", 66.0, swing=20.0, twist=120.0)
    arm_pose("R", 50.0, swing=-50.0, twist=120.0)


def sit(twist):
    world_move(rig.pose.bones["hips"], y=0.015, z=-0.235)
    bpy.context.view_layer.update()
    for side, s in (("L", 1.0), ("R", -1.0)):
        world_rot(rig.pose.bones["thigh." + side], rx=-94.0, rz=14.0 * s)
        world_rot(rig.pose.bones["shin." + side], rx=10.0)
        world_rot(rig.pose.bones["foot." + side], rx=-58.0)
    world_rot(rig.pose.bones["spine"], rx=-1.5)
    world_rot(rig.pose.bones["chest"], rx=-1.0)
    world_rot(rig.pose.bones["neck"], rx=0.8)
    world_rot(rig.pose.bones["head"], rx=2.2)
    bpy.context.view_layer.update()
    arm_pose("L", 72.0, swing=3.0, twist=twist)
    arm_pose("R", 72.0, swing=3.0, twist=twist)


CASES = [
    ("run120", run, ("front", "q34", "side")),
    ("sit95", lambda: sit(95.0), ("front",)),
    ("sit110", lambda: sit(110.0), ("front",)),
    ("sit125", lambda: sit(125.0), ("front",)),
]

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 20
scene.render.film_transparent = True
scene.render.resolution_x = 1000
scene.render.resolution_y = 1250
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

for name, fn, views in CASES:
    clear_pose()
    bpy.context.view_layer.update()
    fn()
    for view, angle in (("front", 0), ("q34", 35), ("side", 90)):
        if view not in views:
            continue
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(OUT, f"{name}_{view}.png")
        bpy.ops.render.render(write_still=True)
        print("POSE", name, view)
rig.rotation_euler = (0.0, 0.0, 0.0)
print("DONE")
