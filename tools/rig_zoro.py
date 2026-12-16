"""Build an armature for the chibi Zoro, skin it procedurally, save a rigged copy.

Run: blender -b D:/pydemo/zoro.blend --python tools/rig_zoro.py
Outputs D:/pydemo/zoro_rigged.blend plus two pose check renders in docs/.
"""
import bpy
import math
import os
from mathutils import Vector, Quaternion

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
os.makedirs(DOCS, exist_ok=True)

obj = bpy.data.objects.get("Zoro")
assert obj, "Zoro mesh missing"
scene = bpy.context.scene

# ---------------------------------------------------------------- armature
for o in list(bpy.data.objects):
    if o.type == "ARMATURE":
        bpy.data.objects.remove(o, do_unlink=True)

arm_data = bpy.data.armatures.new("ZoroRigData")
rig = bpy.data.objects.new("ZoroRig", arm_data)
scene.collection.objects.link(rig)
rig.show_in_front = True
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")

BONES = [
    # name, head, tail, parent, deform
    ("root", (0, 0, 0.0), (0, 0, 0.12), None, False),
    ("hips", (0, 0, 0.30), (0, 0, 0.40), "root", True),
    ("spine", (0, 0, 0.40), (0, 0, 0.48), "hips", True),
    ("chest", (0, 0, 0.48), (0, 0, 0.61), "spine", True),
    ("neck", (0, 0, 0.61), (0, 0, 0.66), "chest", True),
    ("head", (0, 0, 0.66), (0, 0, 0.97), "neck", True),
    ("upper_arm.L", (0.155, -0.02, 0.552), (0.272, -0.02, 0.552), "chest", True),
    ("hand.L", (0.272, -0.02, 0.552), (0.365, -0.02, 0.552), "upper_arm.L", True),
    ("upper_arm.R", (-0.155, -0.02, 0.552), (-0.272, -0.02, 0.552), "chest", True),
    ("hand.R", (-0.272, -0.02, 0.552), (-0.365, -0.02, 0.552), "upper_arm.R", True),
    ("thigh.L", (0.085, 0.0, 0.30), (0.085, 0.0, 0.16), "hips", True),
    ("shin.L", (0.085, 0.0, 0.16), (0.085, 0.0, 0.055), "thigh.L", True),
    ("foot.L", (0.085, 0.0, 0.055), (0.085, -0.11, 0.025), "shin.L", True),
    ("thigh.R", (-0.085, 0.0, 0.30), (-0.085, 0.0, 0.16), "hips", True),
    ("shin.R", (-0.085, 0.0, 0.16), (-0.085, 0.0, 0.055), "thigh.R", True),
    ("foot.R", (-0.085, 0.0, 0.055), (-0.085, -0.11, 0.025), "shin.R", True),
]

ebs = arm_data.edit_bones
for name, head, tail, parent, deform in BONES:
    eb = ebs.new(name)
    eb.head = head
    eb.tail = tail
    eb.use_deform = deform
    if parent:
        eb.parent = ebs[parent]
    eb.use_connect = False

bpy.ops.object.mode_set(mode="OBJECT")
if rig.animation_data is None:
    rig.animation_data_create()

# ---------------------------------------------------------------- weights
import numpy as np
from numpy import clip

me = obj.data
n = len(me.vertices)
co = np.empty(n * 3, dtype=np.float64)
me.vertices.foreach_get("co", co)
co = co.reshape(n, 3)
x, y, z = co[:, 0], co[:, 1], co[:, 2]


def smoothstep(v, a, b):
    t = clip((v - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def gauss(v, c, s):
    return np.exp(-((v - c) / s) ** 2)


ax = np.abs(x)
front = 1.0 - smoothstep(y, 0.025, 0.105)
side_L = smoothstep(x, -0.02, 0.02)

# hands are rigid: everything past the wrist belongs to the hand bone only.
# In the T-pose the thumb top reaches z=0.63, where the neck/head masks start,
# so without this override the thumb gets torn between hand and neck.
# The wrist band is wider than the bone joint so small wrist motion bends over
# the forearm instead of creasing at a single ring of vertices.
hand_zone = (
    smoothstep(ax, 0.220, 0.290)
    * smoothstep(z, 0.445, 0.475)
    * (1.0 - smoothstep(z, 0.640, 0.665))
    * front
)

# ear / earrings sit on the side of the head with a small gap above the
# shoulder line; force them onto the head so arm motion cannot drag them.
head_side = (
    smoothstep(ax, 0.115, 0.140)
    * smoothstep(z, 0.622, 0.632)
    * (1.0 - smoothstep(ax, 0.240, 0.252))
    * (1.0 - hand_zone)
)

head_w = clip(smoothstep(z, 0.612, 0.674) * (1.0 - hand_zone) + head_side, 0.0, 1.0)
neck_w = (
    gauss(z, 0.628, 0.020)
    * (1.0 - smoothstep(ax, 0.085, 0.135))
    * (1.0 - head_w)
    * (1.0 - hand_zone)
)
base = clip(1.0 - head_w - neck_w, 0.0, 1.0) * (1.0 - head_side)

# arms: sideways band, excluding head, hand and anything behind the back
arm_gate = (
    smoothstep(ax, 0.120, 0.195)
    * smoothstep(z, 0.435, 0.480)
    * (1.0 - smoothstep(z, 0.635, 0.690))
    * front
    * (1.0 - head_w)
    * (1.0 - neck_w)
    * (1.0 - hand_zone)
    * (1.0 - head_side)
)
arm_gate = clip(arm_gate, 0.0, 1.0)

w_upper_L = arm_gate * side_L
w_hand_L = hand_zone * side_L
w_upper_R = arm_gate * (1.0 - side_L)
w_hand_R = hand_zone * (1.0 - side_L)

# legs
leg_gate = (1.0 - smoothstep(z, 0.255, 0.355)) * (1.0 - arm_gate)
foot_mix = 1.0 - smoothstep(z, 0.045, 0.085)
thigh_mix = smoothstep(z, 0.170, 0.240)
shin_mix = clip(1.0 - foot_mix - thigh_mix, 0.0, 1.0)
thigh_mix *= leg_gate
shin_mix *= leg_gate
foot_mix *= leg_gate

# torso gets whatever the limbs and head do not claim
torso_rest = base * (1.0 - arm_gate) * (1.0 - leg_gate) * (1.0 - hand_zone)
w_hips = gauss(z, 0.32, 0.07)
w_spine = gauss(z, 0.42, 0.06)
w_chest = gauss(z, 0.53, 0.07)
torso_sum = w_hips + w_spine + w_chest + 1e-9
w_hips = torso_rest * w_hips / torso_sum
w_spine = torso_rest * w_spine / torso_sum
w_chest = torso_rest * w_chest / torso_sum

w_thigh_L = thigh_mix * side_L
w_shin_L = shin_mix * side_L
w_foot_L = foot_mix * side_L
w_thigh_R = thigh_mix * (1.0 - side_L)
w_shin_R = shin_mix * (1.0 - side_L)
w_foot_R = foot_mix * (1.0 - side_L)

weights = {
    "hips": w_hips,
    "spine": w_spine,
    "chest": w_chest,
    "neck": neck_w,
    "head": head_w,
    "upper_arm.L": w_upper_L, "hand.L": w_hand_L,
    "upper_arm.R": w_upper_R, "hand.R": w_hand_R,
    "thigh.L": w_thigh_L, "shin.L": w_shin_L, "foot.L": w_foot_L,
    "thigh.R": w_thigh_R, "shin.R": w_shin_R, "foot.R": w_foot_R,
}

# ---------------------------------------------------------------- geometry
# The mesh keeps the reference zoro.blend shape, arm and wrist included. An
# earlier wrist-fill pass widened |x| = 0.236 ... 0.306 by 10-16% to hide the
# moulded pinch between cuff and palm, but its mask only looked at |x| tied to
# the arm axis, so the hair, earrings and sword hilts sitting in the same X
# band were inflated by up to 6.3 cm and the arm itself read as bloated.
# tools/restore_reference_arms.py puts those vertices back; do not scale the
# wrist here again - the weights below are authored on the reference shape.

mat = np.zeros((n, len(weights)))
names = list(weights)
for i, name in enumerate(names):
    mat[:, i] = weights[name]

# keep at most 4 influences per vertex
if mat.shape[1] > 4:
    order = np.argsort(mat, axis=1)
    keep = order[:, -4:]
    mask = np.zeros_like(mat, dtype=bool)
    rows = np.arange(n)[:, None]
    mask[rows, keep] = True
    mat[~mask] = 0.0

mat[mat < 0.004] = 0.0
sums = mat.sum(axis=1, keepdims=True)
sums[sums < 1e-8] = 1.0
mat /= sums

for name in names:
    vg = obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
    idx = names.index(name)
    col = np.round(mat[:, idx], 2)
    for val in np.unique(col):
        if val <= 0:
            continue
        ids = np.nonzero(col == val)[0].tolist()
        vg.add(ids, float(val), "REPLACE")

obj.parent = rig
obj.matrix_parent_inverse = rig.matrix_world.inverted()
mod = obj.modifiers.new("Armature", "ARMATURE")
mod.object = rig
mod.use_vertex_groups = True

print("WEIGHT_SUMS min/max", float(mat.sum(1).min()), float(mat.sum(1).max()))
print("UNWEIGHTED", int((mat.sum(1) < 0.5).sum()))

me.vertices.foreach_set("co", co.ravel())
me.update()

# ---------------------------------------------------------------- pose test
def world_rot(pb, rx=0.0, ry=0.0, rz=0.0):
    """Rotate a pose bone by world-space axis angles (degrees)."""
    q = Quaternion((0, 0, 1), math.radians(rz)) @ \
        Quaternion((0, 1, 0), math.radians(ry)) @ \
        Quaternion((1, 0, 0), math.radians(rx))
    m = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = (m.inverted() @ q.to_matrix() @ m).to_quaternion()


for name in ("upper_arm.L", "upper_arm.R", "hand.L", "hand.R"):
    rig.pose.bones[name].rotation_mode = "QUATERNION"

world_rot(rig.pose.bones["upper_arm.L"], ry=54)
world_rot(rig.pose.bones["upper_arm.R"], ry=-54)
# hands keep only a slight wrist bend, matching the animation limit
world_rot(rig.pose.bones["hand.L"], ry=5, rz=-2)
world_rot(rig.pose.bones["hand.R"], ry=-5, rz=2)
world_rot(rig.pose.bones["head"], rx=-3, rz=8)

# ---------------------------------------------------------------- lights/camera
def ensure_light(name, loc, energy, size, color=(1, 1, 1)):
    data = bpy.data.lights.get(name) or bpy.data.lights.new(name, "AREA")
    data.type = "AREA"
    data.energy = energy
    data.size = size
    data.color = color
    ob = bpy.data.objects.get(name)
    if ob is None:
        ob = bpy.data.objects.new(name, data)
        scene.collection.objects.link(ob)
    ob.data = data
    ob.location = loc
    direction = Vector((0, 0, 0.58)) - Vector(loc)
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return ob


ensure_light("Key", (-1.6, -2.4, 2.3), 220, 3.0, (1.0, 0.97, 0.92))
ensure_light("Fill", (2.2, -1.6, 1.3), 80, 3.0, (0.88, 0.94, 1.0))
ensure_light("Rim", (0.3, 2.2, 2.0), 130, 2.5, (0.95, 1.0, 0.95))
ensure_light("Bounce", (0, -1.2, 0.1), 45, 2.0, (0.95, 1.0, 0.95))

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.05, 0.055, 0.06, 1)
bg.inputs[1].default_value = 0.6

cam_data = bpy.data.cameras.get("PetCam") or bpy.data.cameras.new("PetCam")
cam = bpy.data.objects.get("PetCam")
if cam is None:
    cam = bpy.data.objects.new("PetCam", cam_data)
    scene.collection.objects.link(cam)
cam.data = cam_data
cam.data.type = "ORTHO"
cam.data.ortho_scale = 1.30
cam.location = (0, -4.0, 0.5675)
cam.rotation_euler = (math.radians(90), 0, 0)
scene.camera = cam

scene.render.engine = "BLENDER_EEVEE"
scene.eevee.taa_render_samples = 24
scene.render.film_transparent = True
scene.render.resolution_x = 480
scene.render.resolution_y = 600
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.render.image_settings.color_depth = "8"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.0

scene.render.filepath = os.path.join(DOCS, "rig_check_front.png")
bpy.ops.render.render(write_still=True)

cam.location = (2.6, -3.2, 1.05)
cam.rotation_euler = (math.radians(82), 0, math.radians(38))
cam.data.ortho_scale = 1.32
scene.render.filepath = os.path.join(DOCS, "rig_check_34.png")
bpy.ops.render.render(write_still=True)

# restore front camera for later animation work
cam.location = (0, -4.0, 0.5675)
cam.rotation_euler = (math.radians(90), 0, 0)
cam.data.ortho_scale = 1.30

bpy.ops.wm.save_as_mainfile(filepath=r"D:\pydemo\zoro_rigged.blend", compress=True)
print("SAVED zoro_rigged.blend")
