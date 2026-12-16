"""Print palm normal and wrist angle for candidate rolls at run f0/f6/f18."""
import bpy, math
from mathutils import Quaternion, Vector

rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
rig.animation_data.action = None


def world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    q = Quaternion((0, 0, 1), math.radians(rz)) @ Quaternion((0, 1, 0), math.radians(ry)) @ Quaternion((1, 0, 0), math.radians(rx))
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


def arm_pose(side, lower, swing=0.0, twist=0.0, hand_ry=0.0):
    s = 1.0 if side == "L" else -1.0
    q = Quaternion((1, 0, 0), math.radians(swing)) @ Quaternion((0, 1, 0), math.radians(lower * s))
    pb = rig.pose.bones["upper_arm." + side]
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()
    if twist:
        pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion((0, 1, 0), math.radians(twist * s))
    world_rot(rig.pose.bones["hand." + side], ry=hand_ry * s)


def pose(t, twist):
    clear_pose()
    p = 3.0 * t
    s = math.sin(2 * p)
    thigh_l = 2.0 - 44.0 * s
    thigh_r = 2.0 + 44.0 * s
    shin_l = 8.0 + 55.0 * max(0.0, -math.sin(2 * p + 0.6))
    shin_r = 8.0 + 55.0 * max(0.0, -math.sin(2 * p + math.pi + 0.6))
    world_move(rig.pose.bones["hips"], z=-0.018 + 0.018 * math.cos(4 * p))
    world_rot(rig.pose.bones["hips"], rz=-7.0 * s, ry=2.5 * s)
    world_rot(rig.pose.bones["spine"], rx=10.0 + 1.2 * math.sin(4 * p), rz=2.5 * s)
    world_rot(rig.pose.bones["chest"], rx=4.5 + 1.2 * math.sin(4 * p + 0.3), rz=4.5 * s)
    world_rot(rig.pose.bones["neck"], rx=-4.5)
    world_rot(rig.pose.bones["head"], rx=-8.0 - 1.5 * math.sin(4 * p), ry=-1.5 * s, rz=2.0 * s)
    world_rot(rig.pose.bones["thigh.L"], rx=thigh_l, ry=-3.0)
    world_rot(rig.pose.bones["shin.L"], rx=shin_l)
    world_rot(rig.pose.bones["foot.L"], rx=max(-15.0, min(8.0, -0.30 * (thigh_l + shin_l))))
    world_rot(rig.pose.bones["thigh.R"], rx=thigh_r, ry=3.0)
    world_rot(rig.pose.bones["shin.R"], rx=shin_r)
    world_rot(rig.pose.bones["foot.R"], rx=max(-15.0, min(8.0, -0.30 * (thigh_r + shin_r))))
    arm_pose("L", 58 + 8.0 * s, swing=-15.0 + 35.0 * s, twist=twist)
    arm_pose("R", 58 - 8.0 * s, swing=-15.0 - 35.0 * s, twist=twist)
    bpy.context.view_layer.update()


def palm_and_thumb(side):
    hand = rig.pose.bones["hand." + side]
    rest = hand.bone.matrix_local.to_3x3()
    d = hand.matrix.to_3x3() @ rest.inverted()
    palm = (d @ Vector((0, -1, 0))).normalized()
    thumb = (d @ Vector((0, 0, 1))).normalized()
    up = rig.pose.bones["upper_arm." + side]
    rel = (up.matrix.to_3x3().inverted() @ hand.matrix.to_3x3()).to_quaternion()
    return palm, thumb, math.degrees(rel.angle)


for twist in (-90, 0, 60, 75, 90):
    for frame in (0, 6, 18):
        pose(2 * math.pi * frame / 144, twist)
        palm, thumb, ang = palm_and_thumb("L")
        print(f"T{twist:+04d} f{frame:03d} palm=({palm.x:+.2f},{palm.y:+.2f},{palm.z:+.2f}) "
              f"thumb=({thumb.x:+.2f},{thumb.y:+.2f},{thumb.z:+.2f}) wrist={ang:.3f}")
print("END")
