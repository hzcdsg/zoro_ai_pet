"""Add 5 switchable expressions to zoro_animated.blend via a face-plate overlay.

The painted face has no face bones / shape keys, so expressions are done with a
thin curved "face plate" hugging the front of the head, bone-parented to `head`.
Five plates (Face_Neutral/Happy/Angry/Smug/Cry) each carry one transparent RGBA
texture. Switching = show exactly one plate: call set_expression(i) (sets
hide_render/hide_viewport) or toggle the plate objects by name in an engine
after glTF export. rig["expression"] records the current index. Neutral is fully
transparent so the original painted face shows through untouched; the others
first lay an opaque skin-coloured eraser over the original brows/eyes/mouth,
then draw new features (nose / cheek scar / forehead scar stay original).

Run: blender -b D:/pydemo/zoro_animated.blend --factory-startup --python tools/build_expressions.py
Set SAVE=1 to write the plates back into zoro_animated.blend.
"""
import os
import bpy
import numpy as np
from mathutils import Vector

TEXDIR = r"D:\pydemo\assets_faces"
os.makedirs(TEXDIR, exist_ok=True)
SIZE = 1024

# face plate extents in world space (front view, +X = screen right)
X0, X1 = -0.17, 0.17
Z0, Z1 = 0.63, 0.86
OFFSET = 0.006  # plate sits this far in front of the face surface


def w2p(x, z):
    """world (x,z) on the face -> texture pixel (col,row), row0=top."""
    u = (x - X0) / (X1 - X0)
    v = (z - Z0) / (Z1 - Z0)
    return u * SIZE, (1.0 - v) * SIZE

SKIN = (0.90, 0.72, 0.62, 1.0)   # base skin, tuned to the painted face
BROW = (0.36, 0.16, 0.08, 1.0)      # brown brow/line colour
EYE_D = (0.16, 0.10, 0.08, 1.0)     # dark iris
EYE_W = (0.96, 0.96, 0.95, 1.0)     # sclera
TEAR = (0.55, 0.80, 0.95, 1.0)      # tear blue
SCAR = (0.80, 0.30, 0.28, 1.0)      # cheek scar red

EXPRS = ["Neutral", "Happy", "Angry", "Smug", "Cry"]


# ---------------------------------------------------------------- numpy draw
def _grid():
    yy, xx = np.mgrid[0:SIZE, 0:SIZE]
    return xx.astype(np.float64), yy.astype(np.float64)


XX, YY = _grid()


def _blend(A, mask, color):
    m = np.clip(mask, 0, 1)[..., None]
    A[..., :3] = A[..., :3] * (1 - m) + np.array(color[:3])[None, None, :] * m
    A[..., 3:4] = np.maximum(A[..., 3:4], m * color[3])


def ell(A, cx, cy, rx, ry, color, feather=3.0):
    d = np.sqrt(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2)
    _blend(A, np.clip((1.0 - d) * rx / feather, 0, 1), color)


def ring(A, cx, cy, r, w, a0, a1, color, feather=2.0):
    """arc band: radius r, half-width w, angle range [a0,a1] in degrees."""
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    ang = np.degrees(np.arctan2(-(YY - cy), XX - cx)) % 360.0
    rad = np.clip((w - np.abs(d - r)) / feather, 0, 1)
    if a0 <= a1:
        inang = (ang >= a0) & (ang <= a1)
    else:
        inang = (ang >= a0) | (ang <= a1)
    _blend(A, rad * inang, color)


def tear(A, cx, cy, r, color):
    ell(A, cx, cy, r, r * 1.5, color)
    ell(A, cx, cy - r * 1.2, r * 0.7, r * 0.7, color)


# feature anchors in world (x,z), converted to texture pixels
EX, EZ = 0.098, 0.740          # eye centre
BZ = 0.800                     # brow centre height
MZ = 0.659                     # mouth centre height
LE, RE = w2p(-EX, EZ), w2p(EX, EZ)
LB, RB = w2p(-EX, BZ), w2p(EX, BZ)
MO = w2p(0.0, MZ)
NO = w2p(0.0, 0.702)
CS = w2p(0.119, 0.696)
ERX, ERY = 175, 110                      # eye half extents


def eraser(A):
    """opaque skin blobs over the original brows/eyes/mouth so nothing doubles.
    Nose, cheek scar and forehead scar are left untouched (plate transparent)."""
    for (cx, cy) in (LB, RB):
        ell(A, cx, 380, 215, 335, SKIN, feather=8)
    ell(A, MO[0], MO[1], 190, 110, SKIN, feather=8)


def draw_neutral(A):
    pass  # fully transparent: original painted face shows through


def draw_happy(A):
    eraser(A)
    # relaxed raised brows
    for (cx, cy) in (LB, RB):
        ring(A, cx, cy + 60, 150, 26, 20, 160, BROW)
    # closed happy eyes: upward arcs ^ ^
    for (cx, cy) in (LE, RE):
        ring(A, cx, cy + 40, 120, 34, 20, 160, EYE_D)
    # open smile
    ring(A, MO[0], MO[1] - 60, 130, 40, 200, 340, EYE_D)
    ell(A, MO[0], MO[1] + 10, 90, 45, EYE_D)
    # blush
    ell(A, LE[0] - 20, LE[1] + 130, 70, 35, (0.95, 0.55, 0.55, 0.5))
    ell(A, RE[0] + 20, RE[1] + 130, 70, 35, (0.95, 0.55, 0.55, 0.5))


def draw_angry(A):
    eraser(A)
    # brows slanted down-inward
    ring(A, LB[0] + 60, LB[1] - 60, 170, 30, 300, 350, BROW)
    ring(A, RB[0] - 60, RB[1] - 60, 170, 30, 190, 240, BROW)
    # narrowed eyes: flat top lid + small iris
    for (cx, cy) in (LE, RE):
        ell(A, cx, cy, ERX, ERY, EYE_W)
        ell(A, cx, cy, ERX * 0.55, ERY * 0.7, EYE_D)
        ell(A, cx, cy - ERY * 0.55, ERX + 6, ERY * 0.62, SKIN)  # heavy lid
    # gritted frown
    ring(A, MO[0], MO[1] + 60, 120, 34, 20, 160, EYE_D)


def draw_smug(A):
    eraser(A)
    # one brow up, one down
    ring(A, LB[0], LB[1] + 30, 150, 26, 15, 165, BROW)
    ring(A, RB[0], RB[1] - 20, 150, 26, 200, 345, BROW)
    # half-lidded eyes, asymmetric
    for (cx, cy), lid in ((LE, 0.35), (RE, 0.6)):
        ell(A, cx, cy, ERX, ERY, EYE_W)
        ell(A, cx, cy + 10, ERX * 0.6, ERY * 0.75, EYE_D)
        ell(A, cx, cy - ERY * lid, ERX + 6, ERY * 0.7, SKIN)
    # smirk: one corner up
    ring(A, MO[0] - 40, MO[1] + 20, 130, 34, 300, 355, EYE_D)


def draw_cry(A):
    eraser(A)
    # sad brows (inner up)
    ring(A, LB[0] + 40, LB[1] + 40, 150, 26, 200, 340, BROW)
    ring(A, RB[0] - 40, RB[1] + 40, 150, 26, 200, 340, BROW)
    # squeezed shut eyes: downward arcs
    for (cx, cy) in (LE, RE):
        ring(A, cx, cy - 40, 120, 34, 200, 340, EYE_D)
        tear(A, cx - 60, cy + 130, 26, TEAR)
        tear(A, cx + 70, cy + 160, 20, TEAR)
    # wavy open wail
    ell(A, MO[0], MO[1], 80, 60, EYE_D)
    ell(A, MO[0], MO[1] + 20, 60, 30, (0.7, 0.3, 0.3, 1.0))


DRAW = {"Neutral": draw_neutral, "Happy": draw_happy, "Angry": draw_angry,
        "Smug": draw_smug, "Cry": draw_cry}


def make_texture(name):
    A = np.zeros((SIZE, SIZE, 4), dtype=np.float64)
    DRAW[name](A)
    img = bpy.data.images.get("FaceTex_" + name)
    if img is None:
        img = bpy.data.images.new("FaceTex_" + name, SIZE, SIZE, alpha=True)
    buf = np.empty(SIZE * SIZE * 4, dtype=np.float32)
    # numpy row0 = top; blender pixel row0 = bottom -> flip vertically
    buf[:] = A[::-1].transpose(0, 2, 1).reshape(-1) if False else A[::-1].reshape(-1)
    img.pixels.foreach_set(buf)
    img.filepath_raw = os.path.join(TEXDIR, "face_%s.png" % name.lower())
    img.file_format = "PNG"
    img.save()
    try:
        img.pack()  # embed so the blend is self-contained
    except Exception as exc:
        print("PACK_WARN", name, exc)
    return img


# ---------------------------------------------------------------- build plate
def build_plate(name, tex):
    old = bpy.data.objects.get("Face_" + name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)

    scene = bpy.context.scene
    deps = bpy.context.evaluated_depsgraph_get()
    nx, nz = 21, 21
    verts, uvs = [], []
    xs = np.linspace(X0, X1, nx)
    zs = np.linspace(Z0, Z1, nz)
    for iz, z in enumerate(zs):
        for ix, x in enumerate(xs):
            hit, loc, nrm, idx, obj, mw = scene.ray_cast(
                deps, Vector((x, -1.0, z)), Vector((0, 1, 0)))
            y = (loc.y - OFFSET) if hit else -0.245
            verts.append((x, y, z))
            uvs.append((ix / (nx - 1), iz / (nz - 1)))
    faces = []
    for iz in range(nz - 1):
        for ix in range(nx - 1):
            a = iz * nx + ix
            faces.append((a, a + 1, a + nx + 1, a + nx))
    me = bpy.data.meshes.new("FaceMesh_" + name)
    me.from_pydata(verts, [], faces)
    me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        uvl.data[loop.index].uv = uvs[loop.vertex_index]
    ob = bpy.data.objects.new("Face_" + name, me)
    scene.collection.objects.link(ob)

    mat = bpy.data.materials.new("FaceMat_" + name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tnode = nt.nodes.new("ShaderNodeTexImage")
    tnode.image = tex
    nt.links.new(tnode.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(tnode.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.7
    try:
        mat.blend_method = "BLEND"
    except Exception:
        pass
    try:
        mat.surface_render_method = "BLENDED"
    except Exception:
        pass
    try:
        mat.use_backface_culling = False
        mat.show_transparent_back = False
    except Exception:
        pass
    ob.data.materials.append(mat)
    ob.visible_shadow = False
    return ob


def main():
    rig = bpy.data.objects["ZoroRig"]
    rig.animation_data.action = bpy.data.actions["Idle"]
    bpy.context.scene.frame_set(0)
    bpy.context.view_layer.update()

    if "expression" not in rig:
        rig["expression"] = 0

    plates = []
    for i, name in enumerate(EXPRS):
        tex = make_texture(name)
        ob = build_plate(name, tex)
        # bone-parent to head, keep current world transform
        ob.parent = rig
        ob.parent_type = "BONE"
        ob.parent_bone = "head"
        # bone parenting attaches at the bone TAIL, include that offset
        from mathutils import Matrix
        pb = rig.pose.bones["head"]
        bone_world = rig.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))
        ob.matrix_parent_inverse = bone_world.inverted()
        ob.matrix_basis = Matrix.Identity(4)
        plates.append((i, ob))

    # switching: explicit visibility (robust in background + exportable to engines)
    def set_expression(i):
        rig["expression"] = i
        for idx, ob in plates:
            ob.hide_render = (idx != i)
            ob.hide_viewport = (idx != i)
        bpy.context.view_layer.update()
    print("BUILT", [ob.name for _, ob in plates])

    if os.environ.get("DEBUG") == "1":
        zoro = bpy.data.objects["Zoro"]
        hp = bpy.data.objects["Face_Happy"]
        m = hp.data.materials[0]
        nt = m.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        outn = nt.nodes.new("ShaderNodeOutputMaterial")
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (1, 0, 0, 1)
        nt.links.new(em.outputs[0], outn.inputs[0])
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_EEVEE"
        scene.render.resolution_x = 400
        scene.render.resolution_y = 400
        cam_data = bpy.data.cameras.new("DbgCam")
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = 0.4
        cam = bpy.data.objects.new("DbgCam", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
        head_b = rig.pose.bones["head"]
        hw = rig.matrix_world @ head_b.head
        ht = rig.matrix_world @ head_b.tail
        t = Vector((hw.x, hw.y, (hw.z + ht.z) * 0.5 - 0.03))
        loc = t + Vector((0, -1, 0)) * 1.5
        cam.location = loc
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = (t - loc).normalized().to_track_quat("-Z", "Y")
        set_expression(1)
        zoro.hide_render = True
        scene.render.filepath = r"D:\pydemo\_face_probe\dbg_plate_only.png"
        bpy.ops.render.render(write_still=True)
        zoro.hide_render = False
        scene.render.filepath = r"D:\pydemo\_face_probe\dbg_with_zoro.png"
        bpy.ops.render.render(write_still=True)
        print("DEBUG_DONE")
        raise SystemExit(0)

    # ---- preview renders: one per expression ----
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.eevee.taa_render_samples = 32
    scene.render.film_transparent = True
    scene.render.resolution_x = 600
    scene.render.resolution_y = 600
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    cam_data = bpy.data.cameras.new("PrevCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 0.34
    cam = bpy.data.objects.new("PrevCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    head_b = rig.pose.bones["head"]
    hw = rig.matrix_world @ head_b.head
    ht = rig.matrix_world @ head_b.tail
    t = Vector((hw.x, hw.y, (hw.z + ht.z) * 0.5 - 0.03))
    loc = t + Vector((0, -1, 0)) * 1.5
    cam.location = loc
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (t - loc).normalized().to_track_quat("-Z", "Y")
    out = r"D:\pydemo\_face_probe"
    os.makedirs(out, exist_ok=True)
    for i, name in enumerate(EXPRS):
        set_expression(i)
        scene.render.filepath = os.path.join(out, "expr_%s.png" % name.lower())
        bpy.ops.render.render(write_still=True)
        print("PREVIEW", name)

    if os.environ.get("SAVE") == "1":
        set_expression(0)  # saved default = neutral
        bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True)
        print("SAVED", bpy.data.filepath)
    print("BUILD_EXPRESSIONS_DONE")


main()
