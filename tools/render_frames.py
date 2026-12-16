"""Re-render assets/frames and assets/turntable from zoro_animated.blend as-is.

Unlike animate_render.py this does not rebuild actions and never saves the
blend, so manual fixes made in zoro_animated.blend are kept.

Run: blender -b D:/pydemo/zoro_animated.blend --python tools/render_frames.py
RENDER_ONLY=idle,run limits the states; NO_TURNTABLE=1 skips the turntable.
EXPRESSION=happy (or an index 0-4) renders that face expression into
assets/frames_expr/<expr>/<state>/ instead of the default neutral frames.
"""
import math
import os

import bpy

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAMES = os.path.join(PROJECT, "assets", "frames")
TURNTABLE = os.path.join(PROJECT, "assets", "turntable")
RENDER_ONLY = {s.strip() for s in os.environ.get("RENDER_ONLY", "").split(",") if s.strip()}
STATES = ["Idle", "Talk", "Run", "Wave", "Nod", "Sit", "Smug"]
EXPR_NAMES = ["neutral", "happy", "angry", "smug", "cry"]

scene = bpy.context.scene
rig = bpy.data.objects["ZoroRig"]


def apply_expression(tag):
    """Show only the matching Face_* plate; ''/None keeps neutral."""
    if tag in ("", None):
        idx = 0
    elif str(tag).isdigit():
        idx = int(tag)
    else:
        idx = EXPR_NAMES.index(str(tag).lower())
    for i, name in enumerate(EXPR_NAMES):
        ob = bpy.data.objects.get("Face_" + name.capitalize())
        if ob:
            ob.hide_render = (i != idx)
            ob.hide_viewport = (i != idx)
    rig["expression"] = idx
    bpy.context.view_layer.update()
    return EXPR_NAMES[idx]


EXPRESSION = os.environ.get("EXPRESSION", "").strip()
ACTIVE_EXPR = apply_expression(EXPRESSION)
if EXPRESSION:
    FRAMES = os.path.join(PROJECT, "assets", "frames_expr", ACTIVE_EXPR)
    print("EXPRESSION", ACTIVE_EXPR, "->", FRAMES)


def clear_pngs(folder):
    os.makedirs(folder, exist_ok=True)
    for f in os.listdir(folder):
        if f.endswith(".png"):
            os.remove(os.path.join(folder, f))


for name in STATES:
    state = name.lower()
    if RENDER_ONLY and state not in RENDER_ONLY:
        continue
    action = bpy.data.actions[name]
    out = os.path.join(FRAMES, state)
    clear_pngs(out)
    rig.animation_data.action = action
    scene.frame_start = int(action.frame_range[0])
    scene.frame_end = int(action.frame_range[1])
    scene.render.filepath = os.path.join(out, "pet_")
    print("RENDER", state, scene.frame_end - scene.frame_start + 1)
    bpy.ops.render.render(animation=True)

if not RENDER_ONLY and os.environ.get("NO_TURNTABLE") != "1":
    clear_pngs(TURNTABLE)
    rig.animation_data.action = bpy.data.actions["Idle"]
    scene.frame_set(0)
    for angle in range(0, 360, 10):
        rig.rotation_euler = (0.0, 0.0, math.radians(angle))
        scene.render.filepath = os.path.join(TURNTABLE, f"angle_{angle:04d}.png")
        print("TURNTABLE", angle)
        bpy.ops.render.render(write_still=True)
    rig.rotation_euler = (0.0, 0.0, 0.0)

print("DONE")
