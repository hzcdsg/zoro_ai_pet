"""Put the Zoro mesh back on the reference zoro.blend shape.

Only the vertex positions that differ are touched; topology, UVs, vertex
groups, armature modifier and every action/NLA track stay exactly as they are.
The weights in rig_zoro.py were authored on the reference positions, so the
restored mesh skins correctly.

Two runs: the dump has to happen in an empty session, because a blend cannot
append from itself, and apply touches only the file it was opened with.

    blender -b --factory-startup --python tools/restore_reference_arms.py -- dump
    blender -b D:/pydemo/zoro_rigged.blend --python tools/restore_reference_arms.py -- apply
    blender -b D:/pydemo/zoro_animated.blend --python tools/restore_reference_arms.py -- apply
"""
import os
import sys

import bpy
import numpy as np

REF_BLEND = r"D:\pydemo\zoro.blend"
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_reference_co.npy")
TOL = 1e-6

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
mode = args[0] if args else "apply"


def mesh_coords(me):
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    return co.reshape(len(me.vertices), 3)


if mode == "dump":
    assert os.path.abspath(bpy.data.filepath or "") != os.path.abspath(REF_BLEND), \
        "run the dump with no blend file open (blender -b --factory-startup ...)"
    with bpy.data.libraries.load(REF_BLEND, link=False) as (src, dst):
        dst.objects = ["Zoro"]
    ref = dst.objects[0]
    np.save(CACHE, mesh_coords(ref.data))
    print("DUMP %d vertices -> %s" % (len(ref.data.vertices), CACHE))
else:
    ref = np.load(CACHE)
    obj = bpy.data.objects["Zoro"]
    me = obj.data
    co = mesh_coords(me)
    assert ref.shape == co.shape, "vertex count mismatch %s vs %s" % (ref.shape, co.shape)

    d = np.linalg.norm(co - ref, axis=1)
    mask = d > TOL
    print("ARMS %s: restoring %d/%d vertices (max %.5f)"
          % (os.path.basename(bpy.data.filepath), int(mask.sum()), len(co), d.max()))
    if mask.any():
        co[mask] = ref[mask]
        me.vertices.foreach_set("co", co.ravel())
        me.update()

    d2 = np.linalg.norm(co - ref, axis=1)
    print("ARMS remaining %d (max %.7f)" % (int((d2 > TOL).sum()), d2.max()))
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath, compress=True)
    print("SAVED", bpy.data.filepath)
