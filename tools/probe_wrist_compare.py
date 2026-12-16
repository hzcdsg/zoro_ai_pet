"""Compare the wrist cross-section of the source model and the rigged files."""
import bpy
import sys
import numpy as np

co = np.empty(len(bpy.data.objects["Zoro"].data.vertices) * 3)
bpy.data.objects["Zoro"].data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
x, y, z = co[:, 0], co[:, 1], co[:, 2]
ax = np.abs(x)
r = np.hypot(y + 0.02, z - 0.552)
arm = (ax > 0.212) & (ax < 0.315) & (r < 0.10)

print("FILE", bpy.data.filepath)
print("verts", len(co))
for lo in [0.236, 0.244, 0.252, 0.260, 0.268, 0.276, 0.284, 0.292, 0.300]:
    m = arm & (ax >= lo) & (ax < lo + 0.004)
    if m.sum() < 10:
        print(f"  x {lo:.3f} n={m.sum()}")
        continue
    rr = np.sort(r[m])
    yy = y[m]
    zz = z[m]
    print(f"  x {lo:.3f} n={m.sum():4d} r50={np.percentile(rr,50):.4f} "
          f"r98={np.percentile(rr,98):.4f} dy={yy.max()-yy.min():.4f} "
          f"dz={zz.max()-zz.min():.4f}")
