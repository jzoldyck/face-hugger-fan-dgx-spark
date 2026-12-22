#!/usr/bin/env python3
"""Generate MSI EdgeXpert MS-C931 compatible arms for the original Face Hugger body.

The unmodified upstream body (face-hugger-fan-dgx-spark-body.stl) has a
157.7 x 55.5 mm flat front mating face (147.0 x 45.4 mm inner air opening) that
seals directly against both the original NVIDIA DGX Spark (150 x 150 x 50.5 mm)
and the MSI EdgeXpert MS-C931 (151 x 151 x 52.0 mm).

The upstream arm set (face-hugger-fan-dgx-spark-arms.stl) is too narrow
(149.47 mm inner gap) and too short (142.18 mm from the body front face to the
rear hook) for the flat-faced 151 x 151 mm MSI EdgeXpert MS-C931. This script
builds a drop-in arm set that locks into the exact original body slots while
stepping outward by ~1.1 mm per side and extending rear hook reach to 151.5 mm.

Outputs (next to this script):
  - face-hugger-fan-msi-edgexpert-arms.stl  (exported flat on Z=0 for printing)
  - preview-msi-edgexpert-fit.png           (assembled fit preview with original body)
"""
import hashlib
import os
from collections import Counter
import numpy as np
import trimesh
from shapely.geometry import Polygon
from trimesh.transformations import rotation_matrix, translation_matrix
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- Original body slot & mating reference (measured from body STL, mm) ----
Y_SLOT_L = -75.859          # left slot inner bridge outer face
Y_SLOT_R =  73.607          # right slot inner bridge outer face
CY_SLOT = (Y_SLOT_L + Y_SLOT_R) / 2.0   # -1.126 mm
X_BODY_FRONT = -67.654      # flat front mating face of original body
X_SLOT_BACK = -85.120       # rear edge of side arm slot
X_SLOT_FRONT = -75.476      # front bearing wall of side arm slot
Z_SLOT_BOT = 25.400         # bottom of side arm slot
Z_SLOT_TOP = 31.064         # top of side arm slot

# ---- MSI EdgeXpert MS-C931 target chassis dimensions (mm) ------------------
MSI_W = 151.0               # chassis width
MSI_D = 151.0               # chassis depth (flat front & rear faces)
MSI_H = 52.0                # chassis height

# ---- FDM print clearances & arm dimensions (mm) ----------------------------
CLEAR_W = 0.60              # total side clearance -> 151.60 mm inner arm gap
CLEAR_D = 0.50              # depth clearance -> 151.50 mm body-face to rear hook
CLEAR_SLOT_Z = 0.20         # top & bottom slot clearance -> 5.26 mm arm height
CLEAR_SLOT_X = 0.90         # rear lug X clearance against slanted body slot wall
CLEAR_NECK_Y = 0.25         # clearance outside body side bridge in channel

ARM_SHAFT_W = 6.00          # arm shaft thickness (matches original 6.02 mm)
LUG_INWARD = 4.00           # front lug inward hook inside body slot
REAR_HOOK_REACH = 8.00      # rear corner hook inward reach (clear of rear I/O)
REAR_HOOK_T = 5.50          # rear hook thickness along X (matches original 5.45 mm)
CORNER_R = 1.20             # outer corner fillet radius

Z_ASM_BOT = Z_SLOT_BOT + CLEAR_SLOT_Z
Z_ASM_TOP = Z_SLOT_TOP - CLEAR_SLOT_Z
ARM_H = Z_ASM_TOP - Z_ASM_BOT

HALF_MSI_IN = (MSI_W + CLEAR_W) / 2.0
X_HOOK_IN = X_BODY_FRONT + MSI_D + CLEAR_D
X_HOOK_OUT = X_HOOK_IN + REAR_HOOK_T


def build_single_arm(side):
    """Build one watertight arm at Z=0..ARM_H (side=-1 left/-Y, side=+1 right/+Y)."""
    # Local u = outward offset from body slot bridge face (Y_SLOT_L / Y_SLOT_R)
    step_out = HALF_MSI_IN - (Y_SLOT_R - CY_SLOT)   # +1.067 mm outward step for MSI width
    u_outer = step_out + ARM_SHAFT_W
    u_lug_in = -LUG_INWARD
    u_hook_in = step_out - REAR_HOOK_REACH

    x_lug0 = X_SLOT_BACK + CLEAR_SLOT_X
    x_lug1 = X_SLOT_FRONT - 0.25
    x_step0 = X_BODY_FRONT - 1.50
    x_step1 = X_BODY_FRONT + 0.50

    pts = [
        (x_lug0, u_outer),
        (X_HOOK_OUT, u_outer),
        (X_HOOK_OUT, u_hook_in),
        (X_HOOK_IN, u_hook_in),
        (X_HOOK_IN, step_out),
        (x_step1, step_out),
        (x_step0, CLEAR_NECK_Y),
        (x_lug1, CLEAR_NECK_Y),
        (x_lug1, u_lug_in),
        (x_lug0, u_lug_in),
    ]
    poly = Polygon(pts)
    # Round convex outer corners cleanly while preserving tight clamping faces
    poly_r = poly.buffer(-CORNER_R, join_style=1, quad_segs=8).buffer(
        CORNER_R, join_style=1, quad_segs=8
    )
    assert poly_r.is_valid and not poly_r.is_empty

    coords = np.array(poly_r.exterior.coords)
    if side == -1:
        xy = np.column_stack([coords[:, 0], Y_SLOT_L - coords[:, 1]])
    else:
        xy = np.column_stack([coords[:, 0], Y_SLOT_R + coords[:, 1]])
    poly_xy = Polygon(xy)
    if not poly_xy.exterior.is_ccw:
        poly_xy = Polygon(xy[::-1])

    mesh = trimesh.creation.extrude_polygon(poly_xy, height=ARM_H)
    if mesh.volume < 0:
        mesh.invert()
    assert mesh.is_watertight
    return mesh


def verify_assembly(orig_body, arms_flat):
    """Verify watertightness, manifold edges, print-bed flatness, and zero collision
    against both the unmodified original body and a 151 x 151 x 52 mm MSI chassis."""
    assert arms_flat.is_watertight, 'arms STL must be watertight'
    assert arms_flat.volume > 0, 'arms must have positive outward volume'
    comps = arms_flat.split(only_watertight=False)
    assert len(comps) == 2, f'expected 2 arms, got {len(comps)}'
    assert all(c.is_watertight for c in comps), 'both arms must be watertight'
    _, counts = np.unique(arms_flat.edges_sorted, axis=0, return_counts=True)
    assert set(counts.tolist()) == {2}, f'non-manifold edges found: {Counter(counts.tolist())}'
    assert abs(arms_flat.bounds[0][2]) < 1e-5, f'arms must sit flat on Z=0, got {arms_flat.bounds[0][2]}'

    # Assemble arms at exact slot Z height inside unmodified original body
    arms_asm = arms_flat.copy()
    arms_asm.apply_translation([0.0, 0.0, Z_ASM_BOT])

    msi_box = trimesh.creation.box(
        extents=[MSI_D, MSI_W, MSI_H],
        transform=translation_matrix([X_BODY_FRONT + MSI_D / 2.0 + 0.05, CY_SLOT, MSI_H / 2.0 + 1.0]),
    )

    arm_samples = arms_asm.sample(50000)
    hit_body = int(orig_body.contains(arm_samples).sum())
    hit_msi = int(msi_box.contains(arm_samples).sum())
    assert hit_body == 0, f'arms intersect original body ({hit_body} samples)'
    assert hit_msi == 0, f'arms intersect MSI chassis ({hit_msi} samples)'

    # Verify exact inner shaft gap at X = 0 and depth reach
    sl_mid = arms_flat.section(plane_origin=[0.0, 0.0, ARM_H / 2.0], plane_normal=[1.0, 0.0, 0.0])
    ys = sl_mid.vertices[:, 1]
    inner_gap = float(ys[ys > CY_SLOT].min() - ys[ys < CY_SLOT].max())
    assert abs(inner_gap - (MSI_W + CLEAR_W)) < 0.05, f'unexpected inner gap: {inner_gap:.3f}'
    print(f'Verified: watertight=True, non_manifold=0, collisions=0/50000, '
          f'inner_gap={inner_gap:.2f} mm, depth_reach={X_HOOK_IN - X_BODY_FRONT:.2f} mm')
    return arms_asm, msi_box


def render_preview(orig_body, arms_asm, msi_box, out_png):
    """Render a 3-view assembly preview matching the original Face Hugger build."""
    n_fan = np.array([-0.5942, 0.0, 0.8043])
    n_fan /= np.linalg.norm(n_fan)
    d_max = (orig_body.vertices @ n_fan).max()
    fan_center = orig_body.vertices[(orig_body.vertices @ n_fan) > (d_max - 1.0)].mean(axis=0)
    rot_y = rotation_matrix(-np.arccos(n_fan[2]), [0, 1, 0])
    fan_ref = trimesh.creation.box(extents=[140.0, 140.0, 25.0])
    fan_ref.apply_translation([0.0, 0.0, 12.5])
    fan_ref.apply_transform(rot_y)
    fan_ref.apply_translation(fan_center)

    def shaded(mesh, rgb, alpha, ec=(0, 0, 0, 0.06)):
        light = np.array([-0.4, -0.5, 0.75])
        light /= np.linalg.norm(light)
        diff = np.clip(mesh.face_normals @ light, -1.0, 1.0)
        sh = 0.55 + 0.45 * np.clip(diff * 0.6 + 0.4, 0.0, 1.0)
        c = np.clip(np.asarray(rgb)[None, :] * sh[:, None], 0.0, 1.0)
        rgba = np.column_stack([c, np.full(len(c), alpha)])
        return Poly3DCollection(
            mesh.vertices[mesh.faces], facecolors=rgba, edgecolors=ec, linewidths=0.10
        )

    fig = plt.figure(figsize=(16, 5.6))
    views = [
        (22, -130, 'persp', 'Isometric: Original Body + MSI Arms + 140 mm Fan'),
        (90,  -90, 'ortho', 'Top view: 151.6 mm inner arm gap, 151.5 mm reach'),
        ( 0,  -90, 'ortho', 'Side profile: 52 mm MSI chassis seated on front rim'),
    ]
    pts = np.vstack([orig_body.vertices, arms_asm.vertices, msi_box.vertices, fan_ref.vertices])
    lo, hi = pts.min(axis=0), pts.max(axis=0)
    center = (lo + hi) / 2.0
    radius = (hi - lo).max() * 0.52

    for idx, (elev, azim, proj, title) in enumerate(views):
        ax = fig.add_subplot(1, 3, idx + 1, projection='3d')
        if proj == 'ortho':
            ax.set_proj_type('ortho')
        ax.add_collection3d(shaded(orig_body, (0.93, 0.93, 0.91), 0.95, (0.3, 0.3, 0.3, 0.07)))
        ax.add_collection3d(shaded(arms_asm,  (0.20, 0.55, 0.90), 0.98, (0.1, 0.2, 0.4, 0.18)))
        ax.add_collection3d(shaded(msi_box,   (0.28, 0.30, 0.33), 0.88, (0.1, 0.1, 0.1, 0.20)))
        ax.add_collection3d(shaded(fan_ref,   (0.82, 0.72, 0.58), 0.50, (0.4, 0.3, 0.2, 0.22)))
        ax.set_xlim(center[0] - radius, center[0] + radius)
        ax.set_ylim(center[1] - radius, center[1] + radius)
        ax.set_zlim(0.0, max(2.0 * radius, hi[2] * 1.15))
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel('X (depth, mm)')
        ax.set_ylabel('Y (width, mm)')
        ax.set_zlabel('Z (height, mm)')

    plt.tight_layout()
    plt.savefig(out_png, dpi=125)
    plt.close()
    print(f'Rendered: {out_png}')


def main():
    orig_body = trimesh.load(os.path.join(HERE, 'face-hugger-fan-dgx-spark-body.stl'))
    arms_flat = trimesh.util.concatenate([build_single_arm(-1), build_single_arm(+1)])
    arms_asm, msi_box = verify_assembly(orig_body, arms_flat)

    out_stl = os.path.join(HERE, 'face-hugger-fan-msi-edgexpert-arms.stl')
    arms_flat.export(out_stl)
    with open(out_stl, 'rb') as f:
        data = f.read()
    sha = hashlib.sha256(data).hexdigest()

    print(f'Exported: {out_stl}')
    print(f'  triangles: {len(arms_flat.faces)}, bytes: {len(data)}, volume: {arms_flat.volume/1000:.2f} cm^3')
    print(f'  extents XYZ: {np.round(arms_flat.extents, 2)} mm')
    print(f'  sha256: {sha}')

    render_preview(orig_body, arms_asm, msi_box, os.path.join(HERE, 'preview-msi-edgexpert-fit.png'))


if __name__ == '__main__':
    main()
