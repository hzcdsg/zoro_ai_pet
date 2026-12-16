"""Build the Zoro action set and render frames + turntable.

Run: blender -b D:/pydemo/zoro_rigged.blend --python tools/animate_render.py

Actions live in two NLA groups (循环动作 / 一次性动作) and every action carries
one Action Group per bone. Wave, Nod, Sit and Smug are one-shots that start and
end on the Idle frame-0 pose so the pet can cut back to idle cleanly.

PREVIEW_ONLY=1 renders check stills into docs/preview_new/ instead of the full
frame sets. RENDER_ONLY=sit,run,smug limits the batch render to those states.
"""
import bpy
import math
import os
from mathutils import Quaternion, Vector

PROJECT = r"D:\pydemo\zoro_ai_pet"
FRAMES = os.path.join(PROJECT, "assets", "frames")
TURNTABLE = os.path.join(PROJECT, "assets", "turntable")
DOCS = os.path.join(PROJECT, "docs")
PREVIEW_ONLY = os.environ.get("PREVIEW_ONLY") == "1"
RENDER_ONLY = {s.strip() for s in os.environ.get("RENDER_ONLY", "").split(",") if s.strip()}

rig = bpy.data.objects["ZoroRig"]
scene = bpy.context.scene
scene.render.fps = 24

# Every clip keys every deform bone so switching actions cannot leave stale
# legs or hips behind from a previous clip.
ANIMATED = [
    "hips", "spine", "chest", "neck", "head",
    "upper_arm.L", "hand.L", "upper_arm.R", "hand.R",
    "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R",
]

# A wrist bend beyond ~6 degrees creases the cuff because there is no forearm
# bone; the wave comes from the shoulder and the wrist only adds a hint.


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


def arm_pose(side, lower, swing=0.0, twist=0.0, hand_ry=4.0):
    """Lower the T-pose arm, swing it front/back, then roll the palm inward.

    lower: degrees down from horizontal. swing: + back / - forward (world X).
    twist: degrees around the arm axis; + turns the left palm toward the waist
    (the right side mirrors automatically). The roll happens at the shoulder:
    the forearm has no bone of its own, so rolling only the wrist shears the
    elbow blend and dents the arm.
    """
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
    hand = rig.pose.bones["hand." + side]
    world_rot(hand, ry=hand_ry * s)


def clear_pose():
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
        pb.scale = (1, 1, 1)


def idle_pose(t):
    s1 = math.sin(t)
    world_rot(rig.pose.bones["spine"], rx=0.7 * s1, rz=0.6 * s1)
    world_rot(rig.pose.bones["chest"], rx=-0.9 * s1, rz=0.8 * math.sin(t + 0.6))
    world_rot(rig.pose.bones["neck"], rx=0.7 * math.sin(t + 0.4))
    world_rot(rig.pose.bones["head"],
              rx=-1.6 * math.sin(t + 0.5),
              ry=1.0 * math.sin(t + 2.1),
              rz=2.2 * math.sin(t + 1.1))
    world_rot(rig.pose.bones["upper_arm.L"],
              ry=54 + 2.0 * math.sin(t + 0.3), rz=-1.2 * s1)
    world_rot(rig.pose.bones["hand.L"],
              ry=4 + 1.2 * math.sin(t + 0.9))
    world_rot(rig.pose.bones["upper_arm.R"],
              ry=-54 - 2.0 * math.sin(t + 0.9), rz=1.2 * s1)
    world_rot(rig.pose.bones["hand.R"],
              ry=-4 - 1.2 * math.sin(t + 1.5))


def talk_pose(t):
    s1 = math.sin(t)
    s2 = math.sin(2 * t)
    world_rot(rig.pose.bones["spine"], rx=0.6 * s2, rz=0.8 * s1)
    world_rot(rig.pose.bones["chest"],
              rx=1.2 * s2, rz=2.8 * math.sin(t + 0.4))
    world_rot(rig.pose.bones["neck"], rx=1.8 * math.sin(2 * t + 0.7))
    world_rot(rig.pose.bones["head"],
              rx=-2.0 + 4.2 * math.sin(2 * t + 0.2),
              ry=3.2 * math.sin(t + 1.7),
              rz=7.0 * math.sin(t + 0.6))
    # right arm gestures while talking, left arm stays relaxed
    raise_w = 32.0 * (0.5 + 0.5 * math.sin(2 * t + 0.5))
    world_rot(rig.pose.bones["upper_arm.R"],
              ry=-54 + raise_w, rz=19.0 * math.sin(2 * t + 0.3))
    world_rot(rig.pose.bones["hand.R"],
              ry=-3 - 2.5 * math.sin(2 * t + 0.8),
              rz=2.5 * math.sin(t + 0.2))
    world_rot(rig.pose.bones["upper_arm.L"],
              ry=54 + 2.4 * math.sin(t + 0.6), rz=-2.0 * math.sin(t + 0.2))
    world_rot(rig.pose.bones["hand.L"], ry=4 + 1.4 * math.sin(t + 1.0))


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3.0 - 2.0 * x)


def wave_pose(t):
    """One-shot 3s greeting: raise, sway, lower; ends back at the idle pose."""
    u = t / (2 * math.pi)
    s1 = math.sin(t)
    up = ease(u / 0.22) * (1.0 - ease((u - 0.80) / 0.17))
    sway = math.sin(2 * math.pi * 2 * u) * up
    world_rot(rig.pose.bones["spine"], rx=0.7 * s1, rz=0.6 * s1)
    world_rot(rig.pose.bones["chest"],
              rx=-0.9 * s1, ry=-2.2 * up,
              rz=0.8 * math.sin(t + 0.6)
              + 1.5 * up * math.sin(2 * math.pi * u + 0.5))
    world_rot(rig.pose.bones["neck"], rx=0.7 * math.sin(t + 0.4), ry=-1.5 * up)
    world_rot(rig.pose.bones["head"],
              rx=-1.6 * math.sin(t + 0.5),
              ry=1.0 * math.sin(t + 2.1) - 4.0 * up,
              rz=2.2 * math.sin(t + 1.1)
              + 2.5 * up * math.sin(2 * math.pi * u + 0.8))
    # the raised right arm waves from the shoulder, hand stays nearly straight
    world_rot(rig.pose.bones["upper_arm.R"],
              ry=-54 - 2.0 * math.sin(t + 0.9) + 92 * up + 8 * sway,
              rz=1.2 * s1 - 4.0 * up)
    world_rot(rig.pose.bones["hand.R"],
              ry=-4 - 1.2 * math.sin(t + 1.5)
              + 2.0 * math.sin(2 * math.pi * 2 * u + 0.4) * up,
              rz=1.5 * up)
    world_rot(rig.pose.bones["upper_arm.L"],
              ry=54 + 2.0 * math.sin(t + 0.3), rz=-1.2 * s1)
    world_rot(rig.pose.bones["hand.L"], ry=4 + 1.2 * math.sin(t + 0.9))


def nod_pose(t):
    nod = 0.5 - 0.5 * math.cos(2 * t)  # 0..1, two nods per loop, still at ends
    s1 = math.sin(t)
    world_rot(rig.pose.bones["spine"], rx=0.7 * s1 + 0.6 * nod, rz=0.6 * s1)
    world_rot(rig.pose.bones["chest"],
              rx=-0.9 * s1 + 1.8 * nod, rz=0.8 * math.sin(t + 0.6))
    world_rot(rig.pose.bones["neck"],
              rx=0.7 * math.sin(t + 0.4) + 2.6 * nod)
    world_rot(rig.pose.bones["head"],
              rx=-1.6 * math.sin(t + 0.5) + 9.0 * nod,
              ry=1.0 * math.sin(t + 2.1),
              rz=2.2 * math.sin(t + 1.1))
    world_rot(rig.pose.bones["upper_arm.L"],
              ry=54 + 2.0 * math.sin(t + 0.3), rz=-1.2 * s1)
    world_rot(rig.pose.bones["hand.L"], ry=4 + 1.2 * math.sin(t + 0.9))
    world_rot(rig.pose.bones["upper_arm.R"],
              ry=-54 - 2.0 * math.sin(t + 0.9), rz=1.2 * s1)
    world_rot(rig.pose.bones["hand.R"], ry=-4 - 1.2 * math.sin(t + 1.5))


def sit_pose(t):
    """One-shot 4s: plop down with the legs out front, hands beside the hips."""
    u = t / (2 * math.pi)
    down = ease(u / 0.18) * (1.0 - ease((u - 0.80) / 0.18))
    s1 = math.sin(t)
    sway = math.sin(2 * math.pi * 3 * u)
    world_move(rig.pose.bones["hips"], y=0.015 * down,
               z=-0.235 * down + 0.003 * sway * down)
    world_rot(rig.pose.bones["hips"], rz=1.2 * sway * down)
    world_rot(rig.pose.bones["spine"],
              rx=0.7 * s1 - 1.5 * down, rz=0.6 * s1 + 0.8 * sway * down)
    world_rot(rig.pose.bones["chest"],
              rx=-0.9 * s1 - 1.0 * down,
              rz=0.8 * math.sin(t + 0.6) + 1.5 * sway * down)
    world_rot(rig.pose.bones["neck"],
              rx=0.7 * math.sin(t + 0.4) + 0.8 * down)
    world_rot(rig.pose.bones["head"],
              rx=-1.6 * math.sin(t + 0.5) + 2.2 * down,
              ry=1.0 * math.sin(t + 2.1) + 2.0 * sway * down,
              rz=2.2 * math.sin(t + 1.1) + 3.0 * sway * down)
    # legs straight out front, slight V, soles turned toward the viewer
    world_rot(rig.pose.bones["thigh.L"], rx=-94 * down, rz=14 * down)
    world_rot(rig.pose.bones["shin.L"], rx=10 * down)
    world_rot(rig.pose.bones["foot.L"], rx=-58 * down)
    world_rot(rig.pose.bones["thigh.R"], rx=-94 * down, rz=-14 * down)
    world_rot(rig.pose.bones["shin.R"], rx=10 * down)
    world_rot(rig.pose.bones["foot.R"], rx=-58 * down)
    # hands rest beside the hips, palms angled in toward the body
    arm_pose("L", 54 + 2.0 * math.sin(t + 0.3) + 18.0 * down,
             swing=3.0 * down, twist=105.0 * down,
             hand_ry=4 + 1.2 * math.sin(t + 0.9))
    arm_pose("R", 54 + 2.0 * math.sin(t + 0.9) + 18.0 * down,
             swing=3.0 * down, twist=105.0 * down,
             hand_ry=4 + 1.2 * math.sin(t + 1.5))


def run_pose(t):
    """6s in-place jog: three 2s cycles, six strides (120 steps/min)."""
    p = 3.0 * t  # keeps the old 2s cadence inside the 6s clip
    s = math.sin(2 * p)
    thigh_l = 2.0 - 44.0 * s
    thigh_r = 2.0 + 44.0 * s
    shin_l = 8.0 + 55.0 * max(0.0, -math.sin(2 * p + 0.6))
    shin_r = 8.0 + 55.0 * max(0.0, -math.sin(2 * p + math.pi + 0.6))
    world_move(rig.pose.bones["hips"], z=-0.018 + 0.018 * math.cos(4 * p))
    world_rot(rig.pose.bones["hips"], rz=-7.0 * s, ry=2.5 * s)
    world_rot(rig.pose.bones["spine"], rx=10.0 + 1.2 * math.sin(4 * p),
              rz=2.5 * s)
    world_rot(rig.pose.bones["chest"], rx=4.5 + 1.2 * math.sin(4 * p + 0.3),
              rz=4.5 * s)
    world_rot(rig.pose.bones["neck"], rx=-4.5)
    world_rot(rig.pose.bones["head"],
              rx=-8.0 - 1.5 * math.sin(4 * p),
              ry=-1.5 * s, rz=2.0 * s)
    world_rot(rig.pose.bones["thigh.L"], rx=thigh_l, ry=-3.0)
    world_rot(rig.pose.bones["shin.L"], rx=shin_l)
    world_rot(rig.pose.bones["foot.L"],
              rx=max(-15.0, min(8.0, -0.30 * (thigh_l + shin_l))))
    world_rot(rig.pose.bones["thigh.R"], rx=thigh_r, ry=3.0)
    world_rot(rig.pose.bones["shin.R"], rx=shin_r)
    world_rot(rig.pose.bones["foot.R"],
              rx=max(-15.0, min(8.0, -0.30 * (thigh_r + shin_r))))
    # back arm rides lower, forward arm lifts; the swing is biased forward so
    # the pose reads as a run even when seen head-on. +90 turns both palms
    # inward toward the waist (palm normal x -0.75..-0.92 all cycle); the wrist
    # stays 0 degrees so the forearm runs straight into the fist. A fist with
    # the palm inward has its thumb pointing forward, so the thumb sits on the
    # fist instead of folding the wrist.
    arm_pose("L", 58 + 8.0 * s, swing=-15.0 + 35.0 * s, twist=90.0,
             hand_ry=0.0)
    arm_pose("R", 58 - 8.0 * s, swing=-15.0 - 35.0 * s, twist=90.0,
             hand_ry=0.0)


def smug_pose(t):
    """One-shot 4s: fold both arms in front of the chest, shake head, sway."""
    u = t / (2 * math.pi)
    hold = ease(u / 0.16) * (1.0 - ease((u - 0.82) / 0.16))
    sway = math.sin(2 * math.pi * 2.5 * u)
    s1 = math.sin(t)
    world_rot(rig.pose.bones["hips"], rz=-1.2 * sway * hold)
    world_rot(rig.pose.bones["spine"],
              rx=0.7 * s1 - 1.5 * hold, rz=0.6 * s1 + 1.5 * sway * hold)
    world_rot(rig.pose.bones["chest"],
              rx=-0.9 * s1 - 2.5 * hold,
              rz=0.8 * math.sin(t + 0.6) - 3.0 * sway * hold)
    world_rot(rig.pose.bones["neck"],
              rx=0.7 * math.sin(t + 0.4) - 1.0 * hold,
              rz=-2.0 * sway * hold)
    world_rot(rig.pose.bones["head"],
              rx=-1.6 * math.sin(t + 0.5) - 3.0 * hold,
              ry=1.0 * math.sin(t + 2.1) + 5.0 * sway * hold,
              rz=2.2 * math.sin(t + 1.1) + 11.0 * sway * hold)
    world_rot(rig.pose.bones["upper_arm.L"],
              ry=54 + 2.0 * math.sin(t + 0.3) - 26.0 * hold,
              rz=-1.2 * s1 - 120.0 * hold)
    world_rot(rig.pose.bones["hand.L"],
              ry=4 + 1.2 * math.sin(t + 0.9) - 2.0 * hold,
              rz=-3.0 * hold)
    world_rot(rig.pose.bones["upper_arm.R"],
              ry=-54 - 2.0 * math.sin(t + 0.9) + 26.0 * hold,
              rz=1.2 * s1 + 120.0 * hold)
    world_rot(rig.pose.bones["hand.R"],
              ry=-4 - 1.2 * math.sin(t + 1.5) + 2.0 * hold,
              rz=3.0 * hold)


ACTIONS = [
    ("Idle", 72, idle_pose, "循环动作"),
    ("Talk", 48, talk_pose, "循环动作"),
    ("Run", 144, run_pose, "循环动作"),
    ("Wave", 72, wave_pose, "一次性动作"),
    ("Nod", 48, nod_pose, "一次性动作"),
    ("Sit", 96, sit_pose, "一次性动作"),
    ("Smug", 96, smug_pose, "一次性动作"),
]


def build_action(name, frames, pose_fn):
    if rig.animation_data is None:
        rig.animation_data_create()
    rig.animation_data.action = None
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    action.use_frame_range = True
    action.frame_start = 0
    action.frame_end = frames - 1
    rig.animation_data.action = action
    for f in range(frames):
        clear_pose()
        pose_fn(2 * math.pi * f / frames)
        for bone in ANIMATED:
            pb = rig.pose.bones[bone]
            pb.keyframe_insert("rotation_quaternion", frame=f, group=bone)
            if bone == "hips":
                pb.keyframe_insert("location", frame=f, group=bone)
    return action


built = {}
for name, frames, fn, _group in ACTIONS:
    built[name] = build_action(name, frames, fn)
    print("BUILT", name, frames)

CLIPS = [(name.lower(), built[name], frames) for name, frames, _fn, _g in ACTIONS]


def action_group_summary(action):
    groups = getattr(action, "groups", None)
    if groups:
        return [(g.name, len(g.channels)) for g in groups]
    try:
        bag = action.layers[0].strips[0].channelbag(action.slots[0])
        return [(g.name, len(g.channels)) for g in bag.groups]
    except Exception:
        return []


for name, _frames, _fn, _group in ACTIONS:
    print("GROUPS", name, action_group_summary(built[name]))


def build_nla_groups():
    """Keep one muted NLA track per action so every clip is easy to find."""
    ad = rig.animation_data
    ad.action = None
    for track in list(ad.nla_tracks):
        ad.nla_tracks.remove(track)
    for name, frames, _fn, group in ACTIONS:
        track = ad.nla_tracks.new()
        track.name = f"{group} · {name} ({frames // 24}s)"
        action = built[name]
        strip = track.strips.new(action.name, 0, action)
        strip.name = name
        try:
            if getattr(strip, "action_slot", None) is None and action.slots:
                strip.action_slot = action.slots[0]
        except (AttributeError, TypeError):
            pass
        track.mute = True
    print("NLA", [(t.name, [s.name for s in t.strips]) for t in ad.nla_tracks])


def write_action_notes():
    text = bpy.data.texts.get("动作说明") or bpy.data.texts.new("动作说明")
    text.clear()
    text.write("Zoro 桌宠动作表（24 fps）\n\n")
    for name, frames, _fn, group in ACTIONS:
        text.write(f"{name:<6} {frames:>3} 帧  {frames / 24:.0f} 秒  {group}\n")
    text.write(
        "\n查看方式：选中 ZoroRig → 动画编辑器切到 NLA，"
        "每个动作一条静音轨道；\n"
        "或把某条轨道的静音关掉、把 Action Editor 的动作切到同名 Action。\n"
        "每个 Action 内部按骨骼分好了 Action Group（hips/spine/head/四肢）。\n"
        "Wave / Nod / Sit / Smug 是一次性动作，首尾都回到 Idle 第 0 帧。\n"
    )


build_nla_groups()
write_action_notes()

scene.frame_start = 0
scene.frame_end = 71
scene.frame_set(0)

# render setup
scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 480
scene.render.resolution_y = 600
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.compression = 30
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"


def render_still(action, frame, path):
    rig.animation_data.action = action
    scene.frame_set(frame)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_turntable(out_dir, step):
    os.makedirs(out_dir, exist_ok=True)
    for f in os.listdir(out_dir):
        if f.endswith(".png"):
            os.remove(os.path.join(out_dir, f))
    rig.animation_data.action = built["Idle"]
    scene.frame_set(0)
    for angle in range(0, 360, step):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(out_dir, f"angle_{angle:04d}.png")
        print("TURNTABLE", angle)
        bpy.ops.render.render(write_still=True)
    rig.rotation_euler = (0.0, 0.0, 0.0)


if PREVIEW_ONLY:
    out = os.path.join(DOCS, "preview_new")
    os.makedirs(out, exist_ok=True)
    checks = {
        "sit": (("Sit", 0), ("Sit", 24), ("Sit", 48), ("Sit", 72), ("Sit", 95)),
        "run": (("Run", 0), ("Run", 6), ("Run", 12), ("Run", 18),
                ("Run", 30), ("Run", 42)),
        "smug": (("Smug", 0), ("Smug", 12), ("Smug", 36), ("Smug", 60),
                 ("Smug", 84), ("Smug", 95)),
    }
    for clip, poses in checks.items():
        for idx, (action_name, frame) in enumerate(poses):
            render_still(built[action_name], frame,
                         os.path.join(out, f"{clip}_{idx:02d}_f{frame:03d}.png"))
    # side view of the seated pose to judge hip/leg fold
    rig.rotation_euler = (0.0, 0.0, math.radians(90))
    render_still(built["Sit"], 48, os.path.join(out, "sit_side_f048.png"))
    rig.rotation_euler = (0.0, 0.0, 0.0)
    # one arm-fold close-up from three-quarter
    rig.rotation_euler = (0.0, 0.0, math.radians(35))
    render_still(built["Smug"], 48, os.path.join(out, "smug_34_f048.png"))
    rig.rotation_euler = (0.0, 0.0, 0.0)
else:
    for state, action, count in CLIPS:
        if RENDER_ONLY and state not in RENDER_ONLY:
            continue
        out = os.path.join(FRAMES, state)
        os.makedirs(out, exist_ok=True)
        for f in os.listdir(out):
            if f.endswith(".png"):
                os.remove(os.path.join(out, f))
        rig.animation_data.action = action
        scene.frame_start = 0
        scene.frame_end = count - 1
        scene.render.filepath = os.path.join(out, "pet_")
        print("RENDER", state, count)
        bpy.ops.render.render(animation=True)
    if not RENDER_ONLY:
        render_turntable(TURNTABLE, 10)

rig.animation_data.action = built["Idle"]
scene.frame_start = 0
scene.frame_end = 71
scene.frame_set(0)
rig.rotation_euler = (0.0, 0.0, 0.0)
bpy.ops.wm.save_as_mainfile(filepath=r"D:\pydemo\zoro_animated.blend", compress=True)
print("DONE")


