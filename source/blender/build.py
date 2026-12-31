# Builds the new kitchen / dining / family room from the DA plans (A-05),
# optionally bakes lightmaps with Cycles, and exports a GLB for the web viewer.
# Coordinates (Blender): X = east, Y = north, Z = up, metres.
# Origin = inside face of the west (deck) wall x inside face of the south wall.
import bpy, bmesh, math, os, sys, json, glob
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    for a in ARGS:
        if a.startswith(name + '='): return a.split('=', 1)[1]
    return default
OUT = arg('out', '/home/user/reno3d/out/scene.glb')
BAKE = int(arg('bake', '0'))          # samples; 0 = no bake
LMRES = int(arg('lmres', '1024'))
ROOT = '/home/user/reno3d'
XMAS = arg('xmas', '0') == '1'        # the Christmas version of the room (viewer toggle): long table, decorations
LMDIR = arg('lmdir', ROOT + '/out')    # where the baked lightmap EXRs go
PH = ROOT + '/assets/ph'

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

# ----------------------------------------------------------------- dimensions
H = 3.0                 # ceiling
T = 0.28                # external brick cavity wall
TI = 0.11               # internal stud wall
XK = 7.78               # east face of kitchen (bath/laundry wall)
XF = 8.15               # east face of family (stair wall)
YR = 3.73               # line of the return wall between the two
D = 9.02                # north wall inside face
BENCH = 0.92

# ----------------------------------------------------------------- materials
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i+2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]

MATS = {}
def mat(name, color='#ffffff', rough=0.8, metal=0.0, alpha=1.0):
    if name in MATS: return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = srgb(color)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
    MATS[name] = m
    return m

# Base colours here only matter for light bounces in the bake; the web viewer
# re-creates every M_ material with real textures and the chosen colours.
mat('M_Wall', '#f1efea', 0.9)
mat('M_Ceiling', '#f4f3f0', 0.9)
mat('M_Trim', '#f3f2ee', 0.5)
mat('M_Frame', '#eeeeea', 0.35)
mat('M_Glass', '#ffffff', 0.0, 0.0, 0.15)
mat('M_Floor', '#bc8a5c', 0.35)
mat('M_Brick', '#6e3d2c', 0.9)
mat('M_WallCut', '#3a3836', 0.9)
mat('M_Cab', '#cfcdc8', 0.45)
mat('M_Island', '#cfcdc8', 0.45)
mat('M_CabShadow', '#5a5957', 0.6)
mat('M_Kick', '#2c2b2a', 0.6)
mat('M_Bench', '#e9e7e3', 0.15)
mat('M_Tile', '#f2f2ef', 0.15)
mat('M_Brass', '#c9a76a', 0.3, 1.0)
mat('M_Steel', '#c4c4c4', 0.3, 1.0)
mat('M_BlackGlass', '#0b0b0c', 0.05)
mat('M_BlackMetal', '#1b1b1b', 0.4, 0.6)
mat('M_Opal', '#f7f5f0', 0.3)
mat('M_Sofa', '#cdc6ba', 0.9)
mat('M_Boucle', '#ebe7df', 0.95)
mat('M_ChairFab', '#c9c6bf', 0.9)
mat('M_Rug', '#c9bea6', 0.95)
mat('M_Oak', '#b48e66', 0.5)
mat('M_Walnut', '#5f4230', 0.5)
mat('M_TableTop', '#ecebe7', 0.2)
mat('M_TableWood', '#c08a50', 0.45)
mat('M_Skin', '#d7a98d', 0.55)
mat('M_HairRed', '#a8471f', 0.6)
mat('M_HairBrown', '#4a2d1d', 0.6)
mat('M_HairBaby', '#9b7652', 0.7)
mat('M_ManTop', '#2f4158', 0.85)
mat('M_ManPants', '#646a70', 0.85)
mat('M_WomanTop', '#c49a3a', 0.9)
mat('M_WomanPants', '#2a2a2d', 0.8)
mat('M_Shoe', '#eeebe5', 0.6)
mat('M_Baby', '#4f8fd6', 0.85)
mat('M_ChairWood', '#5a2e1c', 0.45)
mat('M_SeatFab', '#b3b8a4', 0.9)
mat('M_Fridge', '#c9cacb', 0.35, 1.0)
mat('M_Deck', '#9d7859', 0.7)
mat('M_Louvre', '#4a4c4e', 0.5, 0.3)
mat('M_Fence', '#7a6550', 0.85)
mat('M_Screen', '#060606', 0.08)
mat('M_Downlight', '#f2f2f2', 0.4)
mat('M_Cord', '#151515', 0.6)
mat('M_Soil', '#3a2c22', 1.0)
mat('M_Carpet', '#e3d7c1', 0.95)
# Christmas (white, gold and red, a little green)
for n_, c_, r_, m_ in (('M_Cloth', '#f7f6f2', 0.85, 0), ('M_GoldSatin', '#c9a227', 0.45, 0.3), ('M_Gold', '#d4af37', 0.3, 1.0),
                       ('M_Plate', '#f5f5f2', 0.15, 0), ('M_Red', '#a3162a', 0.8, 0), ('M_Greenery', '#2f5a2e', 0.8, 0),
                       ('M_Candle', '#f3ecdc', 0.6, 0), ('M_GlassWare', '#ffffff', 0.05, 0), ('M_Card', '#fbfaf6', 0.7, 0),
                       ('M_Fairy', '#ffd9a0', 0.4, 0), ('M_Ginger', '#a5642f', 0.7, 0)):
    mat(n_, c_, r_, m_)

# ----------------------------------------------------------------- collections
COLS = {}
def col(name):
    if name not in COLS:
        c = bpy.data.collections.new(name); scene.collection.children.link(c); COLS[name] = c
    return COLS[name]
for n in ('LM_FLOOR', 'LM_SHELL', 'LM_KITCHEN', 'LM_MISC', 'LM_EXT', 'LM_FURN', 'NOLM'):
    col(n)

# ----------------------------------------------------------------- box builder
FACES = {  # name: (axis, sign)
    'px': (0, 1), 'nx': (0, -1), 'py': (1, 1), 'ny': (1, -1), 'pz': (2, 1), 'nz': (2, -1)}

def box(name, x0, x1, y0, y1, z0, z1, m, group='LM_MISC', skip=(), facemats=None, bevel=0.0, seg=2):
    """Axis-aligned box with world-metre box-mapped UVs (UV0)."""
    if x1 < x0: x0, x1 = x1, x0
    if y1 < y0: y0, y1 = y1, y0
    if z1 < z0: z0, z1 = z1, z0
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    v = {}
    for ix, x in enumerate((x0, x1)):
        for iy, y in enumerate((y0, y1)):
            for iz, z in enumerate((z0, z1)):
                v[(ix, iy, iz)] = bm.verts.new((x, y, z))
    quads = {
        'nx': [(0,0,0),(0,0,1),(0,1,1),(0,1,0)], 'px': [(1,0,0),(1,1,0),(1,1,1),(1,0,1)],
        'ny': [(0,0,0),(1,0,0),(1,0,1),(0,0,1)], 'py': [(0,1,0),(0,1,1),(1,1,1),(1,1,0)],
        'nz': [(0,0,0),(0,1,0),(1,1,0),(1,0,0)], 'pz': [(0,0,1),(1,0,1),(1,1,1),(0,1,1)]}
    mats = [m] if not isinstance(m, list) else m
    matlist = list(dict.fromkeys(mats + (list(facemats.values()) if facemats else [])))
    for k, q in quads.items():
        if k in skip: continue
        f = bm.faces.new([v[c] for c in q])
        fm = facemats.get(k, mats[0]) if facemats else mats[0]
        f.material_index = matlist.index(fm)
    bm.normal_update()
    uvl = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            if ax == 0: uv = (co.y, co.z)
            elif ax == 1: uv = (co.x, co.z)
            else: uv = (co.x, co.y)
            l[uvl].uv = uv
    bm.to_mesh(me); bm.free()
    for mm in matlist: me.materials.append(MATS[mm] if isinstance(mm, str) else mm)
    ob = bpy.data.objects.new(name, me)
    col(group).objects.link(ob)
    if bevel > 0:
        b = ob.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = seg
        b.limit_method = 'ANGLE'; b.harden_normals = False
    return ob

def mesh_from_bm(name, bm, m, group, smooth=False):
    me = bpy.data.meshes.new(name)
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    bm.normal_update()
    for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda i: abs(n[i]))
        for l in f.loops:
            co = l.vert.co
            l[uvl].uv = (co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y))
        f.smooth = smooth
    bm.to_mesh(me); bm.free()
    me.materials.append(MATS[m])
    ob = bpy.data.objects.new(name, me); col(group).objects.link(ob)
    return ob

def cyl(name, cx, cy, z0, z1, r, m, group='NOLM', seg=24, axis='Z', smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=abs(z1 - z0))
    if axis == 'X': bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi/2, 3, 'Y'))
    if axis == 'Y': bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi/2, 3, 'X'))
    if axis == 'Z': bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, (z0 + z1) / 2))
    elif axis == 'X': bmesh.ops.translate(bm, verts=bm.verts, vec=(cx + (z0 + z1) / 2, cy, 0))
    else: bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy + (z0 + z1) / 2, 0))
    ob = mesh_from_bm(name, bm, m, group, smooth)
    return ob

def sphere(name, c, r, m, group='NOLM'):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=c)
    return mesh_from_bm(name, bm, m, group, True)

def ring(name, cx, cy, z0, z1, r_in, r_out, a0, a1, m, group='NOLM', seg=40, rot=0.0):
    """Partial thick cylinder ring (tub chair backs). Angles in degrees, 0 = +X."""
    bm = bmesh.new()
    n = seg; rings = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n + rot)
        ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((cx + r * ca, cy + r * sa, z)) for (r, z) in
                      ((r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1))])
    for i in range(n):
        a, b = rings[i], rings[i + 1]
        for k in range(4):
            bm.faces.new([a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, group, True)

def add_bevel(ob, w, seg=3):
    b = ob.modifiers.new('bevel', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'
    return ob

def rotate_about(obs, cx, cy, deg):
    R = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation((-cx, -cy, 0))
    for o in obs: o.matrix_world = R @ o.matrix_world

# ----------------------------------------------------------------- walls with openings
WALLFACE = dict(inner='M_Wall', outer='M_Brick', top='M_WallCut')

def wall_x(prefix, x0, x1, y_in, y_out, openings, group='LM_SHELL', inner='M_Wall', outer='M_Brick', z_top=H):
    """Wall running along X between x0..x1; inner face at y_in, outer at y_out. openings: (a,b,z0,z1)."""
    ins = 'py' if y_in > y_out else 'ny'; outs = 'ny' if ins == 'py' else 'py'
    fm = {ins: inner, outs: outer, 'pz': 'M_WallCut', 'nz': 'M_WallCut', 'px': 'M_Wall', 'nx': 'M_Wall'}
    obs = []; cur = x0; k = 0
    for (a, b, z0, z1) in sorted(openings):
        if a > cur: obs.append(box(f'{prefix}_p{k}', cur, a, y_in, y_out, 0, z_top, inner, group, facemats=fm)); k += 1
        if z0 > 0: obs.append(box(f'{prefix}_s{k}', a, b, y_in, y_out, 0, z0, inner, group, facemats=fm)); k += 1
        if z1 < z_top: obs.append(box(f'{prefix}_h{k}', a, b, y_in, y_out, z1, z_top, inner, group, facemats=fm)); k += 1
        cur = b
    if cur < x1: obs.append(box(f'{prefix}_p{k}', cur, x1, y_in, y_out, 0, z_top, inner, group, facemats=fm))
    return obs

def wall_y(prefix, y0, y1, x_in, x_out, openings, group='LM_SHELL', inner='M_Wall', outer='M_Brick', z_top=H):
    ins = 'px' if x_in > x_out else 'nx'; outs = 'nx' if ins == 'px' else 'px'
    fm = {ins: inner, outs: outer, 'pz': 'M_WallCut', 'nz': 'M_WallCut', 'py': 'M_Wall', 'ny': 'M_Wall'}
    obs = []; cur = y0; k = 0
    for (a, b, z0, z1) in sorted(openings):
        if a > cur: obs.append(box(f'{prefix}_p{k}', x_in, x_out, cur, a, 0, z_top, inner, group, facemats=fm)); k += 1
        if z0 > 0: obs.append(box(f'{prefix}_s{k}', x_in, x_out, a, b, 0, z0, inner, group, facemats=fm)); k += 1
        if z1 < z_top: obs.append(box(f'{prefix}_h{k}', x_in, x_out, a, b, z1, z_top, inner, group, facemats=fm)); k += 1
        cur = b
    if cur < y1: obs.append(box(f'{prefix}_p{k}', x_in, x_out, cur, y1, 0, z_top, inner, group, facemats=fm))
    return obs

PORTALS = []
def window_x(prefix, a, b, z0, z1, y_face, y_out, panes=2, door=False):
    """Aluminium window/door in a wall running along X. y_face = inner face; frame sits 60mm in from outer face."""
    s = 1 if y_out > y_face else -1
    yc = y_out - s * 0.07           # frame centre plane
    fw, fd = 0.045, 0.06
    obs = []
    obs.append(box(f'{prefix}_fl', a, a + fw, yc - fd/2, yc + fd/2, z0, z1, 'M_Frame', 'NOLM'))
    obs.append(box(f'{prefix}_fr', b - fw, b, yc - fd/2, yc + fd/2, z0, z1, 'M_Frame', 'NOLM'))
    obs.append(box(f'{prefix}_ft', a, b, yc - fd/2, yc + fd/2, z1 - fw, z1, 'M_Frame', 'NOLM'))
    obs.append(box(f'{prefix}_fb', a, b, yc - fd/2, yc + fd/2, z0, z0 + (0.02 if door else fw), 'M_Frame', 'NOLM'))
    for i in range(1, panes):
        x = a + (b - a) * i / panes
        obs.append(box(f'{prefix}_m{i}', x - fw/2, x + fw/2, yc - fd/2 - (0.01 if door and i % 2 else 0), yc + fd/2, z0, z1, 'M_Frame', 'NOLM'))
    g = box(f'{prefix}_glass', a + fw, b - fw, yc - 0.004, yc + 0.004, z0 + fw, z1 - fw, 'M_Glass', 'NOLM')
    obs.append(g)
    # reveal lining (plaster returns) are part of the wall boxes; add a sill on windows
    if not door:
        obs.append(box(f'{prefix}_sill', a, b, y_face - s * 0.02, yc - s * fd / 2, z0 - 0.025, z0, 'M_Trim', 'NOLM'))
    PORTALS.append(('x', a, b, z0, z1, y_out + s * 0.05, s))
    return obs

def window_y(prefix, a, b, z0, z1, x_face, x_out, panes=2, door=False, mullions=None):
    s = 1 if x_out > x_face else -1
    xc = x_out - s * 0.07
    fw, fd = 0.045, 0.06
    obs = []
    obs.append(box(f'{prefix}_fl', xc - fd/2, xc + fd/2, a, a + fw, z0, z1, 'M_Frame', 'NOLM'))
    obs.append(box(f'{prefix}_fr', xc - fd/2, xc + fd/2, b - fw, b, z0, z1, 'M_Frame', 'NOLM'))
    obs.append(box(f'{prefix}_ft', xc - fd/2, xc + fd/2, a, b, z1 - fw, z1, 'M_Frame', 'NOLM'))
    obs.append(box(f'{prefix}_fb', xc - fd/2, xc + fd/2, a, b, z0, z0 + (0.02 if door else fw), 'M_Frame', 'NOLM'))
    ms = mullions if mullions is not None else [a + (b - a) * i / panes for i in range(1, panes)]
    for i, y in enumerate(ms):
        obs.append(box(f'{prefix}_m{i}', xc - fd/2 - (0.012 if i % 2 else 0), xc + fd/2, y - fw/2, y + fw/2, z0, z1, 'M_Frame', 'NOLM'))
    obs.append(box(f'{prefix}_glass', xc - 0.004, xc + 0.004, a + fw, b - fw, z0 + fw, z1 - fw, 'M_Glass', 'NOLM'))
    if not door:
        obs.append(box(f'{prefix}_sill', x_face - s * 0.02, xc - s * fd / 2, a, b, z0 - 0.025, z0, 'M_Trim', 'NOLM'))
    PORTALS.append(('y', a, b, z0, z1, x_out + s * 0.05, s))
    return obs

# ----------------------------------------------------------------- the shell
# Openings (from A-05 plan + elevations)
W01 = (0.53, 2.55, 0.40, 2.20)    # north, new
EW01 = (5.67, 6.94, 0.90, 2.20)   # north, existing window retained
W03 = (0.65, 2.40, 0.90, 2.10)    # south, dining
W02 = (5.19, 6.37, 1.05, 2.10)    # south, over sink
D01 = (0.84, 2.84, 0.0, 2.40)     # west, 2.0m slider
D0203 = (3.83, 8.71, 0.0, 2.40)   # west, 4.0m stacker + 900 hinged (D-03)
DLIV = (4.53, 5.30, 0.0, 2.10)    # east, doorway to living (under the top of the stair)

shell = []
shell += wall_x('W_N_wall', -T, XF + TI, D, D + T, [W01, EW01])
shell += wall_x('W_S_wall', -T, XK + TI, 0, -T, [W03, W02])
shell += wall_y('W_W_wall', 0, D, 0, -T, [D01, D0203])
shell += wall_y('W_EK_wall', 0, YR - TI, XK, XK + TI, [], outer='M_Wall')
shell += [box('W_EK_ret', XK, XF + TI, YR - TI, YR, 0, H, 'M_Wall', 'LM_SHELL',
              facemats={'pz': 'M_WallCut', 'py': 'M_Wall', 'ny': 'M_Wall'})]
shell += wall_y('W_E_wall', YR - TI, D, XF, XF + TI, [DLIV], outer='M_Wall')
# windows + doors
window_x('W_N_W01', *W01, D, D + T, panes=3)
window_x('W_N_EW01', *EW01, D, D + T, panes=2)
window_x('W_S_W03', *W03, 0, -T, panes=3)
window_x('W_S_W02', *W02, 0, -T, panes=2)
window_y('W_W_D01', *D01, 0, -T, door=True, panes=2)
window_y('W_W_D02', *D0203, 0, -T, door=True, mullions=[4.83, 5.83, 6.83, 7.82])
# door architrave to living room
box('W_E_arch_l', XF - 0.015, XF, DLIV[0] - 0.07, DLIV[0], 0, 2.17, 'M_Trim', 'NOLM')
box('W_E_arch_r', XF - 0.015, XF, DLIV[1], DLIV[1] + 0.07, 0, 2.17, 'M_Trim', 'NOLM')
box('W_E_arch_t', XF - 0.015, XF, DLIV[0] - 0.07, DLIV[1] + 0.07, 2.10, 2.17, 'M_Trim', 'NOLM')

# floor (board direction is set in the viewer: they run north-south, window wall to window wall)
box('FLOOR_a', 0, XK, 0, YR, -0.05, 0, 'M_Floor', 'LM_FLOOR', skip=('nz', 'nx', 'px', 'ny', 'py'))
box('FLOOR_b', 0, XF, YR, D, -0.05, 0, 'M_Floor', 'LM_FLOOR', skip=('nz', 'nx', 'px', 'ny', 'py'))
box('FLOOR_thr1', -T, 0, D01[0], D01[1], -0.05, 0, 'M_Floor', 'LM_FLOOR', skip=('nz', 'px', 'ny', 'py'))
box('FLOOR_thr2', -T, 0, D0203[0], D0203[1], -0.05, 0, 'M_Floor', 'LM_FLOOR', skip=('nz', 'px', 'ny', 'py'))
box('FLOOR_thr3', XF, XF + TI, DLIV[0], DLIV[1], -0.05, 0, 'M_Floor', 'LM_FLOOR', skip=('nz', 'nx', 'ny', 'py'))

# skirting (140mm) and a simple cove cornice
SK = 0.14; SKT = 0.018
def skirting_x(name, x0, x1, y, s, gaps=()):
    cur = x0; i = 0
    for (a, b) in sorted(gaps) + [(x1, x1)]:
        if a > cur:
            box(f'{name}{i}', cur, a, y, y + s * SKT, 0, SK, 'M_Trim', 'LM_SHELL', skip=('nz', 'pz')); i += 1
        cur = max(cur, b)
def skirting_y(name, y0, y1, x, s, gaps=()):
    cur = y0; i = 0
    for (a, b) in sorted(gaps) + [(y1, y1)]:
        if a > cur:
            box(f'{name}{i}', x, x + s * SKT, cur, a, 0, SK, 'M_Trim', 'LM_SHELL', skip=('nz', 'pz')); i += 1
        cur = max(cur, b)
skirting_x('W_N_sk', 0, 7.22, D, -1)
skirting_x('W_S_sk', 0, 2.93, 0, 1, gaps=[])
skirting_y('W_W_sk', 0, D, 0, 1, gaps=[(D01[0], D01[1]), (D0203[0], D0203[1])])
skirting_y('W_E_sk', YR, 4.45, XF, -1, gaps=[(DLIV[0], DLIV[1])])
skirting_y('W_E_sk2', DLIV[1], 5.6, XF, -1)
CN = 0.09
def cornice(name, x0, x1, y0, y1):
    box(name, x0, x1, y0, y1, H - CN, H, 'M_Trim', 'LM_SHELL', skip=('pz', 'nz'))
cornice('W_N_cor', 0, 7.22, D - 0.06, D)
cornice('W_S_cor', 0, XK, 0, 0.06)
cornice('W_W_cor', 0, 0.06, 0, D)
cornice('W_EK_cor', XK - 0.06, XK, 0, YR)
cornice('W_E_cor', XF - 0.06, XF, YR, 4.45)

# ceiling with stair void
CEIL_Z = H
box('CEIL_a', 0, XK, 0, YR, H, H + 0.05, 'M_Ceiling', 'LM_SHELL', skip=('pz', 'nx', 'px', 'ny', 'py'))
box('CEIL_b', 0, 7.22, YR, D, H, H + 0.05, 'M_Ceiling', 'LM_SHELL', skip=('pz', 'nx', 'ny', 'py'))
box('CEIL_c', 7.22, XF, YR, 4.45, H, H + 0.05, 'M_Ceiling', 'LM_SHELL', skip=('pz', 'nx', 'px', 'ny'))
box('CEIL_d', 7.22, XF, 7.6, D, H, H + 0.05, 'M_Ceiling', 'LM_SHELL', skip=('pz', 'nx', 'px', 'py'))
# stair void (open to the first floor)
VZ = 5.4
box('CEIL_void_e', XF, XF + TI, 4.45, 7.6, H, VZ, 'M_Wall', 'LM_SHELL', skip=('px',))
box('CEIL_void_n', 7.22, XF, 7.6, 7.71, H, VZ, 'M_Wall', 'LM_SHELL', skip=('py',))
box('CEIL_void_s', 7.22, XF, 4.34, 4.45, H, VZ, 'M_Wall', 'LM_SHELL', skip=('ny',))
box('CEIL_void_w', 7.11, 7.22, 4.45, 7.6, H + 0.9, VZ, 'M_Wall', 'LM_SHELL', skip=('nx',))
box('CEIL_void_w2', 7.11, 7.22, 4.45, 7.6, H + 0.05, H + 0.9, 'M_Wall', 'LM_SHELL', skip=())
box('CEIL_void_top', 7.11, XF + TI, 4.34, 7.71, VZ, VZ + 0.05, 'M_Ceiling', 'LM_SHELL', skip=('pz',))

# downlights (off - daytime)
DL = [(x, y) for x in (1.6, 3.6, 5.6) for y in (5.6, 7.7)] + [(4.08, 2.0), (4.88, 2.0), (5.68, 2.0), (1.47, 1.45), (1.47, 2.8), (4.3, 0.45), (5.62, 0.45), (6.9, 0.45), (7.35, 1.4), (7.35, 2.3), (3.0, 3.6), (6.4, 3.5)]
for i, (x, y) in enumerate(DL):
    cyl(f'CEIL_dl{i}', x, y, H - 0.006, H, 0.045, 'M_Downlight', 'NOLM', seg=20)

# ----------------------------------------------------------------- stair (rises from the north-east corner, south to the first floor)
# Cream carpet. At the bottom, four winders turn about a newel (as drawn on A-05) so the first step faces
# west, towards the back door; then a straight flight of 13. 18 risers over 3.3 m.
# West side: a solid painted wall up to the string, with a white balustrade (square balusters + handrail) above.
RISE = 3.3 / 18
SX0, SX1 = 7.22, XF
WY = 8.09                     # south edge of the winder square = the newel / pivot line
NW = 4                        # winders
GO = (WY - 4.45) / 13         # going of the straight flight (0.28)
def zstair(y): return ((WY - y) / GO + NW) * RISE      # line through the back corners of the straight treads
def znose(y): return zstair(y) + RISE                   # pitch line through the nosings
def y_nose(z): return WY - (z / RISE - NW - 1) * GO     # inverse of znose
PIV = Vector((SX0, WY))
WANG = (90, 64, 45, 26, 0)    # winder lines, degrees from east about the pivot (from the plan)
def wpt(a):
    d = Vector((math.cos(math.radians(a)), math.sin(math.radians(a))))
    t = (D - WY) / d.y if a >= 45 else (XF - SX0) / d.x
    return PIV + t * d
def winder(k):
    a0, a1 = WANG[k - 1], WANG[k]            # front edge (towards the step below) and back edge
    z1 = k * RISE; z0 = z1 - RISE
    pts = [PIV, wpt(a0)] + ([Vector((XF, D))] if a0 > 45 > a1 else []) + [wpt(a1)]
    bm = bmesh.new()
    tread = bm.faces.new([bm.verts.new((p.x, p.y, z1)) for p in pts])
    p0, p1 = pts[0], pts[1]
    riser = bm.faces.new([bm.verts.new(v) for v in ((p0.x, p0.y, z0), (p1.x, p1.y, z0), (p1.x, p1.y, z1), (p0.x, p0.y, z1))])
    bm.normal_update()
    if tread.normal.z < 0: tread.normal_flip()
    a = math.radians(a0)
    if riser.normal.dot(Vector((-math.sin(a), math.cos(a), 0))) < 0: riser.normal_flip()
    return mesh_from_bm(f'STAIR_w{k}', bm, 'M_Carpet', 'LM_MISC')
for k in range(1, NW + 1):
    winder(k)
for j in range(13):           # straight flight: each step is a tread + riser shell (the space below is closed off)
    y1 = WY - j * GO; y0 = y1 - GO; top = (NW + 1 + j) * RISE
    box(f'STAIR_t{j}', SX0, SX1, y0, y1, top - RISE, top, 'M_Carpet', 'LM_MISC', skip=('px', 'nx', 'ny', 'nz'))
def slab_yz(name, x0, x1, ya, zab, zat, yb, zbb, zbt, m, group='LM_MISC'):
    bm = bmesh.new()
    V = [bm.verts.new(p) for p in ((x0, ya, zab), (x1, ya, zab), (x1, ya, zat), (x0, ya, zat),
                                    (x0, yb, zbb), (x1, yb, zbb), (x1, yb, zbt), (x0, yb, zbt))]
    for f in ((0, 1, 2, 3), (4, 7, 6, 5), (0, 3, 7, 4), (1, 5, 6, 2), (3, 2, 6, 7), (0, 4, 5, 1)):
        bm.faces.new([V[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, group)
YS = WY - 9 * GO              # south edge of the closed under-stair cupboard (5.57)
# sloped soffit under the high part (walk-through to the living room door)
slab_yz('STAIR_soffit', SX0, SX1, 4.45, zstair(4.45) - 0.32, zstair(4.45) - 0.03, YS, zstair(YS) - 0.32, zstair(YS) - 0.03, 'M_Wall')
box('STAIR_endwall', SX0, SX1, YS - 0.12, YS, 0, zstair(YS) - 0.3, 'M_Wall', 'LM_MISC', skip=('nz',))
# west side: solid wall up to the string (just above the nosings), white balustrade above
th = 0.09; SW0 = SX0 - th; BX = SX0 - th / 2      # wall faces and centre line
ST = 0.03                     # string top above the nosing line
HR = 0.78                     # handrail top above the nosing line (about the old wall height)
HW, HH = 0.065, 0.055         # handrail width / depth
CZ = 3.02                     # balustrade parts stop just inside the ceiling / void bulkhead
slab_yz('STAIR_stringA', SW0, SX0, WY, 0, znose(WY) + ST, YS, 0, znose(YS) + ST, 'M_Wall')
slab_yz('STAIR_stringB', SW0, SX0, YS, zstair(YS) - 0.32, znose(YS) + ST, 4.45, zstair(4.45) - 0.32, znose(4.45) + ST, 'M_Wall')
yc = y_nose(CZ - ST - 0.02)   # string capping disappears into the ceiling here
slab_yz('STAIR_scap', SW0 - 0.007, SX0 + 0.007, WY, znose(WY) + ST, znose(WY) + ST + 0.02, yc, znose(yc) + ST, znose(yc) + ST + 0.02, 'M_Trim', 'NOLM')
yh = y_nose(CZ + 0.03 - HR + HH)
slab_yz('STAIR_hrail', BX - HW / 2, BX + HW / 2, WY, znose(WY) + HR - HH, znose(WY) + HR, yh, znose(yh) + HR - HH, znose(yh) + HR, 'M_Trim', 'NOLM')
for j in range(13):           # two square balusters per tread
    for f in (0.25, 0.75):
        y = WY - (j + f) * GO
        zb = znose(y) + ST + 0.01; zt = min(znose(y) + HR - HH + 0.01, CZ)
        if zb < CZ - 0.05:
            box(f'STAIR_bal{j}_{int(f * 100)}', BX - 0.016, BX + 0.016, y - 0.016, y + 0.016, zb, zt, 'M_Trim', 'NOLM', skip=('nz',))
NZ = znose(WY) + HR + 0.06    # newel at the pivot of the winders
box('STAIR_newel', SW0 - 0.01, SX0, WY - 0.05, WY + 0.05, 0, NZ, 'M_Trim', 'NOLM', skip=('nz',))
box('STAIR_newel_cap', SW0 - 0.025, SX0 + 0.015, WY - 0.065, WY + 0.065, NZ, NZ + 0.03, 'M_Trim', 'NOLM')

# living room glimpse (stub room beyond the doorway)
box('LIV_floor', XF + TI, XF + 4.0, 3.2, 8.0, -0.05, 0, 'M_Floor', 'LM_FLOOR', skip=('nz', 'nx', 'px', 'ny', 'py'))
box('LIV_wall_e', XF + 4.0, XF + 4.1, 3.2, 8.0, 0, H, 'M_Wall', 'LM_MISC')
box('LIV_wall_s', XF + TI, XF + 4.1, 3.1, 3.2, 0, H, 'M_Wall', 'LM_MISC')
box('LIV_wall_n', XF + TI, XF + 4.1, 8.0, 8.1, 0, H, 'M_Wall', 'LM_MISC')
box('CEIL_liv', XF + TI, XF + 4.1, 3.1, 8.1, H, H + 0.05, 'M_Ceiling', 'LM_MISC', skip=('pz',))

# ----------------------------------------------------------------- kitchen
KICK = 0.15; CARC = 0.88; TOP = BENCH; GAP = 0.003; FT = 0.019; CABH = 2.40
def fronts_y(prefix, x0, x1, y_face, s, z0, z1, rows, m, handle='h', group='LM_KITCHEN', hlen=0.32, hpos='top'):
    """Fronts on a run whose fronts face +-Y. rows = list of heights fractions (top->bottom) for drawers or None for door."""
    yo = y_face + s * FT
    n = len(rows); zs = [z1]
    for r in rows: zs.append(zs[-1] - (z1 - z0) * r)
    obs = []
    for i in range(n):
        za, zb = zs[i + 1] + GAP / 2, zs[i] - GAP / 2
        o = box(f'{prefix}_{i}', x0 + GAP / 2, x1 - GAP / 2, y_face, yo, za, zb, m, group, bevel=0.0015, seg=1)
        obs.append(o)
        if handle == 'h':
            hz = za + 0.06 if hpos == 'bottom' else (zb - 0.045 if n > 1 else zb - 0.06)
            cx = (x0 + x1) / 2; L = min(hlen, (x1 - x0) * 0.6)
            cyl(f'{prefix}_hd{i}', cx - L / 2, yo + s * 0.025, 0, L, 0.006, 'M_Brass', 'NOLM', seg=12, axis='X')
            for px in (cx - L / 2 + 0.02, cx + L / 2 - 0.02):
                cyl(f'{prefix}_hp{i}{int(px*1000)}', px, yo, 0, 0.025 * s, 0.004, 'M_Brass', 'NOLM', seg=8, axis='Y').location.z = hz
            bpy.data.objects[f'{prefix}_hd{i}'].location.z = hz
    return obs

def fronts_x(prefix, y0, y1, x_face, s, z0, z1, rows, m, handle='h', group='LM_KITCHEN', hlen=0.32, vertical=False, hside=1, hpos='top'):
    xo = x_face + s * FT
    n = len(rows); zs = [z1]
    for r in rows: zs.append(zs[-1] - (z1 - z0) * r)
    for i in range(n):
        za, zb = zs[i + 1] + GAP / 2, zs[i] - GAP / 2
        box(f'{prefix}_{i}', x_face, xo, y0 + GAP / 2, y1 - GAP / 2, za, zb, m, group, bevel=0.0015, seg=1)
        if handle == 'h':
            hz = za + 0.06 if hpos == 'bottom' else (zb - 0.045 if n > 1 else zb - 0.06)
            cy = (y0 + y1) / 2; L = min(hlen, (y1 - y0) * 0.6)
            o = cyl(f'{prefix}_hd{i}', xo + s * 0.025, cy - L / 2, 0, L, 0.006, 'M_Brass', 'NOLM', seg=12, axis='Y')
            o.location.z = hz
            for py in (cy - L / 2 + 0.02, cy + L / 2 - 0.02):
                p = cyl(f'{prefix}_hp{i}{int(py*1000)}', xo, py, 0, 0.025 * s, 0.004, 'M_Brass', 'NOLM', seg=8, axis='X'); p.location.z = hz
        elif handle == 'v':
            L = min(0.9, (zb - za) * 0.5)
            hy = y1 - 0.06 if hside > 0 else y0 + 0.06
            hz0 = (za + zb) / 2 - L / 2 if n == 1 else (za + 0.15 if i == 0 else zb - 0.15 - L)
            cyl(f'{prefix}_hd{i}', xo + s * 0.025, hy, hz0, hz0 + L, 0.007, 'M_Brass', 'NOLM', seg=12)
            for pz in (hz0 + 0.03, hz0 + L - 0.03):
                p = cyl(f'{prefix}_hp{i}{int(pz*1000)}', xo, hy, 0, 0.025 * s, 0.005, 'M_Brass', 'NOLM', seg=8, axis='X'); p.location.z = pz

# --- south run (along south wall, fronts face +Y at y = 0.60)
SY = 0.60
SXW = 2.93                    # west (dining) end of the run: bench all the way, no tall pantry
box('K_south_end', SXW, SXW + FT, 0, SY + FT, 0, CARC, 'M_Cab', 'LM_KITCHEN', skip=('ny',))   # finished end panel
# base carcass south run (SXW -> XK), corner shared with east run
box('K_south_carc', SXW + FT, XK, 0, SY, KICK, CARC, 'M_CabShadow', 'NOLM', skip=('ny', 'px'))
box('K_south_kick', SXW + FT, XK - 0.60, 0, SY - 0.06, 0, KICK, 'M_Kick', 'NOLM', skip=('ny', 'nz'))
cols_s = [(SXW + FT, 3.68, [0.28, 0.36, 0.36]), (3.68, 4.58, [0.28, 0.36, 0.36]), (4.58, 5.18, [0.28, 0.72]), (5.18, 6.38, [1.0]), (6.38, 6.98, [1.0]), (6.98, 7.04, None)]
for k, (a, b, rows) in enumerate(cols_s):
    if rows is None: continue
    if (a, b) == (5.18, 6.38):   # sink cabinet: pair of doors
        fronts_y(f'K_s{k}a', a, (a + b) / 2, SY, 1, KICK, CARC, rows, 'M_Cab', handle=None)
        fronts_y(f'K_s{k}b', (a + b) / 2, b, SY, 1, KICK, CARC, rows, 'M_Cab', handle=None)
        for xx in ((a + b) / 2 - 0.05, (a + b) / 2 + 0.05):
            o = cyl(f'K_s{k}_hd{int(xx*100)}', xx, SY + FT + 0.025, CARC - 0.32, CARC - 0.06, 0.006, 'M_Brass', 'NOLM', seg=12)
    else:
        fronts_y(f'K_s{k}', a, b, SY, 1, KICK, CARC, rows, 'M_Cab', handle='h' if (a, b) != (6.38, 6.98) else 'h')
box('K_s_filler', 6.98, XK - 0.60, SY, SY + FT, KICK, CARC, 'M_Cab', 'LM_KITCHEN')
# --- east run (fronts face -X at x = 7.04)
EX = XK - 0.60                # east run fronts (600 carcass + 20 overhang = 620 bench)
FX = 7.04                     # fridge enclosure front line (freestanding fridge is deeper)
FY0 = 2.646                  # south side of the fridge cavity
box('K_east_carc', EX, XK, SY, FY0, KICK, CARC, 'M_CabShadow', 'NOLM', skip=('px',))
box('K_east_kick', EX + 0.06, XK, 0.0, FY0, 0, KICK, 'M_Kick', 'NOLM', skip=('px', 'nz'))
box('K_corner_fill', EX - FT, EX, 0.6, 0.95, KICK, CARC, 'M_Cab', 'LM_KITCHEN')
# oven under cooktop
box('K_oven_carc', EX - FT, EX, 0.95, 1.85, KICK, CARC, 'M_CabShadow', 'NOLM')
box('K_oven_door', EX - FT - 0.01, EX - FT, 1.0, 1.80, 0.33, 0.80, 'M_BlackGlass', 'NOLM')
box('K_oven_panel', EX - FT - 0.01, EX - FT, 1.0, 1.80, 0.80, 0.865, 'M_Steel', 'NOLM')
cyl('K_oven_hd', EX - FT - 0.045, 1.05, 0, 0.70, 0.008, 'M_Steel', 'NOLM', axis='Y').location.z = 0.77
fronts_x('K_oven_dr', 0.95, 1.85, EX, -1, KICK, 0.325, [1.0], 'M_Cab', handle='h', hlen=0.5)
fronts_x('K_e1', 1.85, FY0, EX, -1, KICK, CARC, [0.28, 0.36, 0.36], 'M_Cab', hlen=0.4)
# tall integrated fridge + cupboard over, north end of the east run
FY1 = YR - TI - FT          # north side panel
box('K_fridge_side', FX - FT, XK, FY1, YR - TI, 0, CABH, 'M_Cab', 'LM_KITCHEN', skip=('px',))
box('K_fridge_side2', FX - FT, XK, FY0, FY0 + FT, 0, CABH, 'M_Cab', 'LM_KITCHEN', skip=('px',))
box('K_fridge_cav', FX, XK, FY0 + FT, FY1, 1.84, CABH, 'M_CabShadow', 'NOLM', skip=('px',))
box('K_fridge_cavback', XK - 0.01, XK, FY0 + FT, FY1, 0, 1.84, 'M_CabShadow', 'NOLM')
fronts_x('K_fridge_up', FY0 + FT, FY1, FX, -1, 1.86, CABH, [1.0], 'M_Cab', handle='h', hpos='bottom')
# freestanding stainless fridge, double doors (900 wide)
FW0, FW1 = (FY0 + FY1) / 2 + FT / 2 - 0.45, (FY0 + FY1) / 2 + FT / 2 + 0.45
add_bevel(box('K_frg_body', FX + 0.06, XK - 0.02, FW0, FW1, 0.0, 1.80, 'M_Fridge', 'NOLM'), 0.01, 2)
box('K_frg_grille', FX + 0.035, FX + 0.06, FW0 + 0.02, FW1 - 0.02, 0.01, 0.07, 'M_Kick', 'NOLM')
FM = (FW0 + FW1) / 2
for j, (a, b) in enumerate(((FW0, FM - 0.003), (FM + 0.003, FW1))):
    add_bevel(box(f'K_frg_door{j}', FX + 0.005, FX + 0.06, a, b, 0.08, 1.80, 'M_Fridge', 'NOLM'), 0.012, 3)
    hy = FM - 0.045 if j == 0 else FM + 0.045
    cyl(f'K_frg_hd{j}', FX - 0.03, hy, 0.62, 1.52, 0.011, 'M_Steel', 'NOLM', seg=16)
    for pz in (0.66, 1.48):
        p = cyl(f'K_frg_hp{j}{int(pz*100)}', FX - 0.03, hy, 0, 0.035, 0.008, 'M_Steel', 'NOLM', seg=10, axis='X'); p.location.z = pz
# benchtops (40mm, 20mm overhang)
box('K_bench_s1', SXW, 5.40, 0, SY + 0.02, CARC, TOP, 'M_Bench', 'LM_KITCHEN', skip=('ny',))
box('K_bench_s2', 5.40, 6.16, 0, 0.08, CARC, TOP, 'M_Bench', 'LM_KITCHEN', skip=('ny',))
box('K_bench_s3', 5.40, 6.16, 0.50, SY + 0.02, CARC, TOP, 'M_Bench', 'LM_KITCHEN')
box('K_bench_s4', 6.16, XK, 0, SY + 0.02, CARC, TOP, 'M_Bench', 'LM_KITCHEN', skip=('ny', 'px'))
box('K_bench_e', EX - 0.02, XK, SY + 0.02, FY0, CARC, TOP, 'M_Bench', 'LM_KITCHEN', skip=('px',))
# undermount sink
def basin(name, x0, x1, y0, y1, depth):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, depth), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, CARC - depth / 2), verts=bm.verts)
    top = [f for f in bm.faces if f.normal.z > 0.9]; bmesh.ops.delete(bm, geom=top, context='FACES')
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    mesh_from_bm(name, bm, 'M_Steel', 'NOLM')
# facing the window: small prep bowl on the right (west), main bowl + tap on the left (east)
basin('K_sink_prep', 5.40, 5.67, 0.08, 0.50, 0.17)
basin('K_sink_main', 5.70, 6.16, 0.08, 0.50, 0.22)
box('K_sink_div', 5.668, 5.702, 0.08, 0.50, CARC - 0.17, CARC + 0.005, 'M_Steel', 'NOLM')   # stainless bridge between the bowls
# tap (square gooseneck, brushed brass) behind the main bowl
TPX, TPY = 5.93, 0.05
cyl('K_tap_base', TPX, TPY, TOP, TOP + 0.03, 0.026, 'M_Brass')
cyl('K_tap_col', TPX, TPY, TOP + 0.03, TOP + 0.40, 0.014, 'M_Brass')
cyl('K_tap_arm', TPX, TPY, 0, 0.24, 0.013, 'M_Brass', axis='Y').location.z = TOP + 0.40
cyl('K_tap_spout', TPX, TPY + 0.24, TOP + 0.31, TOP + 0.40, 0.013, 'M_Brass')
cyl('K_tap_lever', TPX + 0.05, TPY, 0, 0.07, 0.006, 'M_Brass', axis='X').location.z = TOP + 0.12
# cooktop (900 induction, black glass)
box('K_cooktop', EX + 0.06, EX + 0.58, 0.99, 1.81, TOP, TOP + 0.006, 'M_BlackGlass', 'NOLM')
for i, (cy_, r) in enumerate(((1.17, 0.10), (1.40, 0.13), (1.63, 0.10), (1.17, 0.10), (1.63, 0.10))):
    cx_ = EX + (0.22 if i < 3 else 0.42)
    if i == 1: cx_ = EX + 0.32
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=False, segments=40, radius=r)
    bmesh.ops.translate(bm, vec=(cx_, cy_, TOP + 0.0065), verts=bm.verts)
    ob = mesh_from_bm(f'K_ring{i}', bm, 'M_Steel', 'NOLM')
    mod = ob.modifiers.new('w', 'WIREFRAME'); mod.thickness = 0.003
# splashback tiles (white vertical stack) to 1.55m, window cut-out
TZ = 1.55
box('K_tile_s1', SXW, W02[0], 0, 0.012, TOP, TZ, 'M_Tile', 'LM_KITCHEN', skip=('ny',))
box('K_tile_s2', W02[0], W02[1], 0, 0.012, TOP, W02[2] - 0.025, 'M_Tile', 'LM_KITCHEN', skip=('ny',))
box('K_tile_s3', W02[1], XK, 0, 0.012, TOP, TZ, 'M_Tile', 'LM_KITCHEN', skip=('ny',))
box('K_tile_e', XK - 0.012, XK, 0.012, FY0, TOP, TZ, 'M_Tile', 'LM_KITCHEN', skip=('px',))
# overhead cupboards on the east wall, stacked to the ceiling, rangehood in the middle
OD = 0.36; OX = XK - OD
box('K_over_carc', OX, XK, 0.0, FY0, TZ + 0.05, CABH, 'M_CabShadow', 'NOLM', skip=('px',))
box('K_over_top', OX - FT, XK, 0.0, FY0, CABH - 0.001, CABH, 'M_Cab', 'LM_KITCHEN', skip=('px', 'nz'))
box('K_over_end', OX - FT, XK, FY0 - 0.001, FY0, TZ + 0.05, CABH, 'M_Cab', 'NOLM', skip=('px',))
box('K_over_carc_hood', OX, XK, 0.95, 1.85, TZ + 0.05, TZ + 0.06, 'M_Steel', 'NOLM')
for k, (a, b) in enumerate(((0.012, 0.95), (0.95, 1.85), (1.85, FY0))):
    z0 = TZ + 0.05 if k != 1 else TZ + 0.06
    if k == 1:
        box('K_hood_visor', OX - 0.04, OX + 0.02, a + 0.01, b - 0.01, z0 - 0.0, z0 + 0.07, 'M_Steel', 'NOLM')
        z0 += 0.07
    fronts_x(f'K_ov{k}', a, b, OX, -1, z0, CABH, [1.0], 'M_Cab', handle='h', hpos='bottom')
# under-cabinet strip lights (soft) - just a thin opal line
box('K_ledstrip', OX + 0.02, OX + 0.04, 0.05, FY0 - 0.05, TZ + 0.045, TZ + 0.05, 'M_Opal', 'NOLM')
# 1.5 m of overheads on the south wall, from the dining end of the bench (same depth / height as the east wall)
SO0, SO1 = SXW, SXW + 1.5
box('K_sov_carc', SO0 + FT, SO1 - FT, 0.0, OD, TZ + 0.05, CABH, 'M_CabShadow', 'NOLM', skip=('ny',))
box('K_sov_top', SO0, SO1, 0.0, OD + FT, CABH - 0.001, CABH, 'M_Cab', 'LM_KITCHEN', skip=('ny', 'nz'))
box('K_sov_endW', SO0, SO0 + FT, 0.0, OD + FT, TZ + 0.05, CABH, 'M_Cab', 'LM_KITCHEN', skip=('ny',))
box('K_sov_endE', SO1 - FT, SO1, 0.0, OD + FT, TZ + 0.05, CABH, 'M_Cab', 'LM_KITCHEN', skip=('ny',))
SOW = (SO1 - SO0 - 2 * FT) / 3
for k in range(3):
    a = SO0 + FT + k * SOW
    fronts_y(f'K_sov{k}', a, a + SOW, OD, 1, TZ + 0.05, CABH, [1.0], 'M_Cab', handle='h', hpos='bottom', hlen=0.30)
box('K_sov_led', SO0 + 0.05, SO1 - 0.05, OD - 0.04, OD - 0.02, TZ + 0.045, TZ + 0.05, 'M_Opal', 'NOLM')

# --- island 3.2m x 1.0m, waterfall ends, seating overhang to the north
IX0, IX1, IY0, IY1 = 3.63, 6.13, 1.50, 2.50
box('K_isl_top', IX0, IX1, IY0, IY1, CARC, TOP, 'M_Bench', 'LM_KITCHEN')
box('K_isl_wfl', IX0, IX0 + 0.04, IY0, IY1, 0, CARC, 'M_Bench', 'LM_KITCHEN', skip=('nz',))
box('K_isl_wfr', IX1 - 0.04, IX1, IY0, IY1, 0, CARC, 'M_Bench', 'LM_KITCHEN', skip=('nz',))
box('K_isl_carc', IX0 + 0.04, IX1 - 0.04, IY0 + FT, IY0 + 0.65, KICK, CARC, 'M_CabShadow', 'NOLM')
box('K_isl_kick', IX0 + 0.04, IX1 - 0.04, IY0 + 0.07, IY0 + 0.6, 0, KICK, 'M_Kick', 'NOLM', skip=('nz',))
box('K_isl_back', IX0 + 0.04, IX1 - 0.04, IY0 + 0.65, IY0 + 0.65 + FT, 0.0, CARC, 'M_Island', 'LM_KITCHEN', skip=('nz',))
cols_i = [(IX0 + 0.04, 4.57, [0.28, 0.36, 0.36]), (4.57, 5.17, [0.28, 0.72]), (5.17, IX1 - 0.04, [0.28, 0.36, 0.36])]
for k, (a, b, rows) in enumerate(cols_i):
    fronts_y(f'K_i{k}', a, b, IY0 + FT, -1, KICK, CARC, rows, 'M_Island')
# island fronts were generated facing -Y but offset from IY0+FT: move them onto the face
# (fronts_y places them between y_face and y_face - FT)

# ----------------------------------------------------------------- lights (pendants) - opal globes
def pendant(name, x, y, zb, r):
    sphere(name + '_g', (x, y, zb + r), r, 'M_Opal', 'NOLM')
    cyl(name + '_cap', x, y, zb + 2 * r - 0.01, zb + 2 * r + 0.035, 0.035, 'M_Brass', 'NOLM')
    cyl(name + '_cord', x, y, zb + 2 * r + 0.035, H, 0.003, 'M_Cord', 'NOLM', seg=8)
    cyl(name + '_rose', x, y, H - 0.02, H, 0.05, 'M_Brass', 'NOLM')
# (no pendants - all lighting is recessed downlights)

# ----------------------------------------------------------------- furniture (procedural, contemporary)
def sofa(name, cx, cy, rot, L=2.2, Dp=0.95, n=3, cm=('M_Boucle', 'M_ChairFab')):
    obs = []
    x0, x1 = cx - L / 2, cx + L / 2; y0, y1 = cy - Dp / 2, cy + Dp / 2  # back at y1 before rotation
    for i, lx in enumerate((x0 + 0.06, x1 - 0.06)):
        for ly in (y0 + 0.06, y1 - 0.06):
            obs.append(cyl(f'{name}_leg{i}{int(ly*100)}', lx, ly, 0, 0.12, 0.018, 'M_Oak', 'NOLM', seg=12))
    obs.append(add_bevel(box(f'{name}_base', x0, x1, y0, y1, 0.12, 0.40, 'M_Sofa', 'NOLM'), 0.03, 3))
    arm = 0.2
    obs.append(add_bevel(box(f'{name}_armL', x0, x0 + arm, y0, y1, 0.40, 0.62, 'M_Sofa', 'NOLM'), 0.07, 5))
    obs.append(add_bevel(box(f'{name}_armR', x1 - arm, x1, y0, y1, 0.40, 0.62, 'M_Sofa', 'NOLM'), 0.07, 5))
    obs.append(add_bevel(box(f'{name}_back', x0 + arm, x1 - arm, y1 - 0.2, y1, 0.40, 0.66, 'M_Sofa', 'NOLM'), 0.06, 4))
    w = (L - 2 * arm) / n
    for i in range(n):
        a = x0 + arm + i * w
        obs.append(add_bevel(box(f'{name}_seat{i}', a + 0.004, a + w - 0.004, y0 + 0.02, y1 - 0.2, 0.40, 0.52, 'M_Sofa', 'NOLM'), 0.05, 5))
        o = add_bevel(box(f'{name}_bk{i}', a + 0.006, a + w - 0.006, y1 - 0.38, y1 - 0.2, 0.52, 0.86, 'M_Sofa', 'NOLM'), 0.07, 5)
        # tilt the back cushion
        piv = Vector((0, y1 - 0.2, 0.52))
        o.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-10), 4, 'X') @ Matrix.Translation(-piv) @ o.matrix_world
        obs.append(o)
    # two scatter cushions
    for j, (a, tilt) in enumerate(((x0 + arm + 0.05, 12), (x1 - arm - 0.5, -10))):
        o = add_bevel(box(f'{name}_cush{j}', a, a + 0.45, y1 - 0.48, y1 - 0.36, 0.52, 0.94, cm[j], 'NOLM'), 0.05, 5)
        piv = Vector((a + 0.22, y1 - 0.42, 0.52))
        o.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(tilt), 4, 'Z') @ Matrix.Rotation(math.radians(-12), 4, 'X') @ Matrix.Translation(-piv) @ o.matrix_world
        obs.append(o)
    rotate_about(obs, cx, cy, rot)
    return obs

def tub_chair(name, cx, cy, rot):
    obs = []
    obs.append(add_bevel(cyl(f'{name}_base', cx, cy, 0.10, 0.38, 0.36, 'M_Boucle', 'NOLM', seg=40), 0.05, 4))
    obs.append(add_bevel(cyl(f'{name}_seat', cx, cy + 0.03, 0.38, 0.47, 0.30, 'M_Boucle', 'NOLM', seg=40), 0.045, 4))
    obs.append(add_bevel(ring(f'{name}_back', cx, cy, 0.38, 0.74, 0.26, 0.38, -40, 220, 'M_Boucle', 'NOLM', seg=48, rot=0), 0.05, 4))
    for a in (45, 135, 225, 315):
        r = 0.27
        obs.append(cyl(f'{name}_leg{a}', cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a)), 0, 0.10, 0.015, 'M_BlackMetal', 'NOLM', seg=10))
    # cushion
    o = add_bevel(box(f'{name}_cush', cx - 0.2, cx + 0.2, cy + 0.2, cy + 0.32, 0.47, 0.82, 'M_Sofa', 'NOLM'), 0.05, 5)
    piv = Vector((cx, cy + 0.26, 0.47))
    o.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-14), 4, 'X') @ Matrix.Translation(-piv) @ o.matrix_world
    obs.append(o)
    rotate_about(obs, cx, cy, rot)   # rot: back faces +Y at 0 -> chair faces -Y
    return obs

def tube(name, pts, radii, m, group='NOLM', seg=10):
    """Swept round tube along a polyline (cabriole legs etc.)."""
    bm = bmesh.new(); rings = []
    P = [Vector(p) for p in pts]
    for i, p in enumerate(P):
        t = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = t.orthogonal().normalized(); v = t.cross(u)
        rings.append([bm.verts.new(p + radii[i] * (math.cos(2 * math.pi * k / seg) * u + math.sin(2 * math.pi * k / seg) * v)) for k in range(seg)])
    for i in range(len(rings) - 1):
        for k in range(seg):
            bm.faces.new([rings[i][k], rings[i][(k + 1) % seg], rings[i + 1][(k + 1) % seg], rings[i + 1][k]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, group, True)

def profile_xz(name, outline, y0, y1, m, group='NOLM'):
    """Flat board: outline in the XZ plane extruded between y0..y1."""
    bm = bmesh.new()
    f0 = [bm.verts.new((x, y0, z)) for (x, z) in outline]; f1 = [bm.verts.new((x, y1, z)) for (x, z) in outline]
    n = len(outline)
    bm.faces.new(f0); bm.faces.new(list(reversed(f1)))
    for i in range(n):
        bm.faces.new([f0[i], f1[i], f1[(i + 1) % n], f0[(i + 1) % n]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, group)

def dining_chair(name, cx, cy, rot):
    """Queen Anne style: dark timber frame, vase splat, yoke top rail, cabriole front legs, sage upholstered seat.
    Built facing -Y (back towards +Y)."""
    obs = []; W = 0.46; Dp = 0.43; SZ = 0.43
    yb = cy + Dp / 2 - 0.02; yf = cy - Dp / 2 + 0.03
    # seat rails + upholstered pad
    obs.append(box(f'DCH_{name}_rail', cx - W / 2, cx + W / 2, cy - Dp / 2, cy + Dp / 2, SZ - 0.07, SZ, 'M_ChairWood', 'NOLM'))
    obs.append(add_bevel(box(f'{name}_pad', cx - W / 2 + 0.01, cx + W / 2 - 0.01, cy - Dp / 2 + 0.005, cy + Dp / 2 - 0.02, SZ, SZ + 0.065, 'M_SeatFab', 'NOLM'), 0.03, 4))
    # cabriole front legs
    for sx in (-1, 1):
        x = cx + sx * (W / 2 - 0.03)
        pts = [(x, yf, SZ - 0.04), (x + sx * 0.004, yf - 0.03, SZ - 0.12), (x, yf - 0.012, SZ - 0.24), (x - sx * 0.004, yf + 0.008, SZ - 0.34), (x, yf - 0.002, 0.05), (x, yf - 0.03, 0.01)]
        obs.append(tube(f'DCH_{name}_fl{sx}', pts, [0.024, 0.028, 0.02, 0.014, 0.014, 0.02], 'M_ChairWood'))
    # back legs rising into the back posts, raked back
    for sx in (-1, 1):
        x = cx + sx * (W / 2 - 0.035)
        pts = [(x, yb + 0.05, 0.0), (x, yb + 0.01, SZ - 0.05), (x, yb + 0.0, SZ), (x * 0.0 + x - sx * 0.01, yb + 0.05, 0.80), (x - sx * 0.02, yb + 0.07, 0.97)]
        obs.append(tube(f'DCH_{name}_bl{sx}', pts, [0.016, 0.019, 0.019, 0.016, 0.016], 'M_ChairWood', seg=8))
    # yoke top rail (gently curved), shoe rail and vase-shaped splat
    o = ring(f'DCH_{name}_top', cx, yb - 0.50, 0.93, 0.99, 0.60, 0.625, 68, 112, 'M_ChairWood', 'NOLM', seg=16)
    obs.append(o)
    obs.append(box(f'DCH_{name}_shoe', cx - 0.09, cx + 0.09, yb - 0.005, yb + 0.03, SZ, SZ + 0.03, 'M_ChairWood', 'NOLM'))
    half = [(0.06, 0.0), (0.045, 0.06), (0.04, 0.12), (0.075, 0.22), (0.085, 0.3), (0.06, 0.4), (0.05, 0.45), (0.09, 0.5)]
    outline = [(cx + w, SZ + 0.03 + h) for (w, h) in half] + [(cx - w, SZ + 0.03 + h) for (w, h) in reversed(half)]
    sp = profile_xz(f'DCH_{name}_splat', outline, yb + 0.012, yb + 0.03, 'M_ChairWood')
    piv = Vector((cx, yb + 0.02, SZ + 0.03))
    sp.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-8), 4, 'X') @ Matrix.Translation(-piv) @ sp.matrix_world
    obs.append(sp)
    rotate_about(obs, cx, cy, rot)
    return obs

def bar_stool(name, cx, cy, rot):
    """Backless solid timber stool: round seat, four splayed legs, footrest rungs."""
    obs = []; SZ = 0.65
    obs.append(add_bevel(cyl(f'{name}_seat', cx, cy, SZ - 0.04, SZ, 0.18, 'M_Oak', 'NOLM', seg=40), 0.008, 2))
    tops, bots = [], []
    for a in (45, 135, 225, 315):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        t = (cx + 0.12 * ca, cy + 0.12 * sa, SZ - 0.04); f = (cx + 0.18 * ca, cy + 0.18 * sa, 0.0)
        tops.append(t); bots.append(f)
        obs.append(tube(f'DCH_{name}_leg{a}', [t, f], [0.018, 0.015], 'M_Oak', seg=10))
    zr = 0.26; k = (SZ - 0.04 - zr) / (SZ - 0.04)
    ring_pts = [(t[0] + (f[0] - t[0]) * k, t[1] + (f[1] - t[1]) * k, zr) for t, f in zip(tops, bots)]
    for i in range(4):
        obs.append(tube(f'DCH_{name}_rung{i}', [ring_pts[i], ring_pts[(i + 1) % 4]], [0.011, 0.011], 'M_Oak', seg=8))
    return obs

# family zone
def tilt(o, piv, axis, deg):
    o.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-piv) @ o.matrix_world
def lsofa(name, x0, x1, y0, yr, dp=0.95):
    # main run x0..x1 facing north (back along y0) with 4 seats; L return at the WEST end (x0) running north to yr
    xr = x0 + dp; yf = y0 + dp; bk = 0.2; arm = 0.2
    for (lx, ly) in ((x0 + 0.06, y0 + 0.06), (x0 + 0.06, yr - 0.06), (x1 - 0.06, y0 + 0.06), (x1 - 0.06, yf - 0.06), (xr - 0.06, yr - 0.06), (xr - 0.06, yf - 0.06), ((x0 + x1) / 2, y0 + 0.06)):
        cyl(f'{name}_leg{int(lx*100)}{int(ly*100)}', lx, ly, 0, 0.12, 0.018, 'M_Oak', 'NOLM', seg=12)
    add_bevel(box(f'{name}_base1', x0, x1, y0, yf, 0.12, 0.40, 'M_Sofa', 'NOLM'), 0.03, 3)
    add_bevel(box(f'{name}_base2', x0, xr, yf - 0.05, yr, 0.12, 0.40, 'M_Sofa', 'NOLM'), 0.03, 3)
    add_bevel(box(f'{name}_backS', x0, x1, y0, y0 + bk, 0.40, 0.66, 'M_Sofa', 'NOLM'), 0.06, 4)
    add_bevel(box(f'{name}_backW', x0, x0 + bk, y0, yr, 0.40, 0.66, 'M_Sofa', 'NOLM'), 0.06, 4)
    add_bevel(box(f'{name}_armE', x1 - arm, x1, y0 + bk - 0.02, yf, 0.40, 0.62, 'M_Sofa', 'NOLM'), 0.07, 5)
    add_bevel(box(f'{name}_armN', x0 + bk - 0.02, xr, yr - arm, yr, 0.40, 0.62, 'M_Sofa', 'NOLM'), 0.07, 5)
    # four seats along the main run: the corner seat plus three
    sx = [x0 + bk, xr] + [xr + (x1 - arm - xr) * k / 3 for k in (1, 2, 3)]
    for i in range(4):
        add_bevel(box(f'{name}_seat{i}', sx[i] + 0.004, sx[i + 1] - 0.004, y0 + bk, yf - 0.02, 0.40, 0.52, 'M_Sofa', 'NOLM'), 0.05, 5)
        o = add_bevel(box(f'{name}_bkS{i}', sx[i] + 0.006, sx[i + 1] - 0.006, y0 + bk, y0 + bk + 0.18, 0.52, 0.86, 'M_Sofa', 'NOLM'), 0.07, 5)
        tilt(o, Vector((0, y0 + bk, 0.52)), 'X', 10)
    add_bevel(box(f'{name}_seatR', x0 + bk, xr - 0.02, yf + 0.004, yr - arm, 0.40, 0.52, 'M_Sofa', 'NOLM'), 0.05, 5)
    ya = y0 + bk + 0.18
    for i, (a, b) in enumerate(((ya, ya + (yr - arm - ya) / 2), (ya + (yr - arm - ya) / 2, yr - arm))):
        o = add_bevel(box(f'{name}_bkW{i}', x0 + bk, x0 + bk + 0.18, a + 0.006, b - 0.006, 0.52, 0.86, 'M_Sofa', 'NOLM'), 0.07, 5)
        tilt(o, Vector((x0 + bk, 0, 0.52)), 'Y', -10)
    # scatter cushions in the corner and at the far end
    for j, (cx, m, rz) in enumerate(((x0 + bk + 0.3, 'M_Boucle', -8), (x1 - arm - 0.28, 'M_ChairFab', 6))):
        o = add_bevel(box(f'{name}_cush{j}', cx - 0.22, cx + 0.22, y0 + bk + 0.18, y0 + bk + 0.3, 0.52, 0.94, m, 'NOLM'), 0.05, 5)
        tilt(o, Vector((cx, y0 + bk + 0.24, 0.52)), 'X', 12); tilt(o, Vector((cx, y0 + bk + 0.24, 0.52)), 'Z', rz)
    return sx
def lsofa_e(name, x0, x1, y0, yr, dp=0.95, cm=('M_Boucle', 'M_ChairFab')):
    # main run x0..x1 facing north (back along y0) with 4 seats; short L return at the EAST (stairs) end running north
    # to yr, facing west
    xr = x1 - dp; yf = y0 + dp; bk = 0.2; arm = 0.2
    for (lx, ly) in ((x0 + 0.06, y0 + 0.06), (x0 + 0.06, yf - 0.06), (x1 - 0.06, y0 + 0.06), (x1 - 0.06, yr - 0.06), (xr + 0.06, yr - 0.06), (xr + 0.06, yf - 0.06), ((x0 + x1) / 2, y0 + 0.06)):
        cyl(f'{name}_leg{int(lx*100)}{int(ly*100)}', lx, ly, 0, 0.12, 0.018, 'M_Oak', 'NOLM', seg=12)
    add_bevel(box(f'{name}_base1', x0, x1, y0, yf, 0.12, 0.40, 'M_Sofa', 'NOLM'), 0.03, 3)
    add_bevel(box(f'{name}_base2', xr + 0.003, x1 - 0.003, yf, yr, 0.12, 0.40, 'M_Sofa', 'NOLM'), 0.03, 3)   # parts butt, never overlap
    add_bevel(box(f'{name}_backS', x0, x1, y0, y0 + bk, 0.40, 0.66, 'M_Sofa', 'NOLM'), 0.06, 4)
    add_bevel(box(f'{name}_backE', x1 - bk, x1 - 0.003, y0 + bk, yr, 0.40, 0.66, 'M_Sofa', 'NOLM'), 0.06, 4)
    add_bevel(box(f'{name}_armW', x0 + 0.003, x0 + arm, y0 + bk, yf, 0.40, 0.62, 'M_Sofa', 'NOLM'), 0.07, 5)
    add_bevel(box(f'{name}_armN', xr + 0.003, x1 - bk, yr - arm, yr - 0.003, 0.40, 0.62, 'M_Sofa', 'NOLM'), 0.07, 5)
    # four seats along the main run: three plus the corner seat
    sx = [x0 + arm + (xr - x0 - arm) * k / 3 for k in (0, 1, 2, 3)] + [x1 - bk]
    for i in range(4):
        add_bevel(box(f'{name}_seat{i}', sx[i] + 0.004, sx[i + 1] - 0.004, y0 + bk, yf - 0.02, 0.40, 0.52, 'M_Sofa', 'NOLM'), 0.05, 5)
        o = add_bevel(box(f'{name}_bkS{i}', sx[i] + 0.006, sx[i + 1] - 0.006, y0 + bk, y0 + bk + 0.18, 0.52, 0.86, 'M_Sofa', 'NOLM'), 0.07, 5)
        tilt(o, Vector((0, y0 + bk, 0.52)), 'X', 10)
    add_bevel(box(f'{name}_seatR', xr + 0.02, x1 - bk, yf + 0.004, yr - arm, 0.40, 0.52, 'M_Sofa', 'NOLM'), 0.05, 5)
    ya = y0 + bk + 0.18
    for i, (a, b) in enumerate(((ya, ya + (yr - arm - ya) / 2), (ya + (yr - arm - ya) / 2, yr - arm))):
        o = add_bevel(box(f'{name}_bkE{i}', x1 - bk - 0.18, x1 - bk, a + 0.006, b - 0.006, 0.52, 0.86, 'M_Sofa', 'NOLM'), 0.07, 5)
        tilt(o, Vector((x1 - bk, 0, 0.52)), 'Y', 10)
    # scatter cushions at the west end and in the corner
    for j, (cx, rz) in enumerate(((x0 + arm + 0.28, 8), (x1 - bk - 0.3, -6))):
        o = add_bevel(box(f'{name}_cush{j}', cx - 0.22, cx + 0.22, y0 + bk + 0.18, y0 + bk + 0.3, 0.52, 0.94, cm[j], 'NOLM'), 0.05, 5)
        tilt(o, Vector((cx, y0 + bk + 0.24, 0.52)), 'X', 12); tilt(o, Vector((cx, y0 + bk + 0.24, 0.52)), 'Z', rz)
    return sx
STAIR_W = 7.22 - 0.09                      # west face of the stair's dwarf wall
# Lounge (owner's choice): an L-sofa facing the TV, 3.0 m with a 1.75 m return on the stairs end, and a 1.8 m loveseat
# on the deck side facing the stairs; no coffee table. Everyday it sits well back (owner: another 30 cm), eyes about
# 3.4 m from the 80" screen; at Christmas the whole lounge slides 0.85 m towards the TV to clear the 4.3 m table.
LDY = 0.0 if XMAS else -0.85
LB = 6.0 + LDY                             # back of the L-sofa's main run
XCUSH = ('M_Red', 'M_GoldSatin')           # Christmas cushions
SEATS = lsofa_e('FURN_lsofa', 2.6, 5.6, LB, LB + 1.75, cm=XCUSH if XMAS else ('M_Boucle', 'M_ChairFab'))
sofa('FURN_love', 2.075, 7.85 + LDY, 90, L=1.8, n=2, cm=('M_Cloth', 'M_Red') if XMAS else ('M_Boucle', 'M_ChairFab'))

# ---- people (simple figures, sitting on the sofa facing the TV)
def skin_figure(name, joints, edges, radii, m):
    bm = bmesh.new(); lay = bm.verts.layers.skin.verify()
    vs = [bm.verts.new(j) for j in joints]
    for a, b in edges: bm.edges.new((vs[a], vs[b]))
    for v, r in zip(vs, radii):
        v[lay].radius = (r, r) if not isinstance(r, tuple) else r
    vs[0][lay].use_root = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(MATS[m])
    ob = bpy.data.objects.new(name, me); col('NOLM').objects.link(ob)
    sk = ob.modifiers.new('skin', 'SKIN'); sk.use_smooth_shade = True
    sub = ob.modifiers.new('sub', 'SUBSURF'); sub.levels = 2; sub.render_levels = 2
    return ob
def blob(name, c, r, m, scale=(1, 1, 1)):
    ob = sphere(name, (0, 0, 0), r, m, 'NOLM')
    ob.matrix_world = Matrix.Translation(c) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
    return ob
def place(obs, x, y, z, rot):
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z')
    for o in obs: o.matrix_world = M @ o.matrix_world
def adult(name, x, y, zs, h, hair, top, pants, shoe, long_hair=False, rot=0):
    s = h / 1.8; P = lambda a, b, c: (a * s, b * s, c * s)
    obs = []
    tj = [P(0, 0, 0.12), P(0, -0.02, 0.28), P(0, -0.05, 0.45), P(0, -0.07, 0.60),
          P(-0.18, -0.07, 0.565), P(-0.22, 0.02, 0.33), P(-0.15, 0.23, 0.21),
          P(0.18, -0.07, 0.565), P(0.22, 0.02, 0.33), P(0.15, 0.23, 0.21)]
    te = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (3, 7), (7, 8), (8, 9)]
    tr = [(0.16 * s, 0.11 * s), (0.14 * s, 0.10 * s), (0.17 * s, 0.11 * s), (0.11 * s, 0.08 * s), 0.055 * s, 0.045 * s, 0.036 * s, 0.055 * s, 0.045 * s, 0.036 * s]
    obs.append(skin_figure(f'PPL_{name}_top', tj, te, tr, top))
    ank = 0.09 - zs
    lj = [P(0, 0.0, 0.10), P(-0.10, 0.03, 0.08), P(-0.11, 0.46, 0.08), (-0.12 * s, 0.50 * s, ank),
          P(0.10, 0.03, 0.08), P(0.11, 0.46, 0.08), (0.12 * s, 0.50 * s, ank)]
    le = [(0, 1), (1, 2), (2, 3), (0, 4), (4, 5), (5, 6)]
    lr = [(0.17 * s, 0.12 * s), 0.085 * s, 0.058 * s, 0.042 * s, 0.085 * s, 0.058 * s, 0.042 * s]
    obs.append(skin_figure(f'PPL_{name}_legs', lj, le, lr, pants))
    obs.append(skin_figure(f'PPL_{name}_neck', [P(0, -0.07, 0.58), P(0, -0.05, 0.72)], [(0, 1)], [0.05 * s, 0.048 * s], 'M_Skin'))
    obs.append(blob(f'PPL_{name}_head', P(0, -0.035, 0.80), 0.1 * s, 'M_Skin', (0.92, 1.0, 1.18)))
    obs.append(blob(f'PPL_{name}_hair', P(0, -0.055, 0.83), 0.103 * s, hair, (0.97, 1.0, 1.12)))
    if long_hair:
        obs.append(blob(f'PPL_{name}_hairL', P(0, -0.10, 0.70), 0.1 * s, hair, (1.2, 0.6, 1.65)))
    for sx_ in (-1, 1):
        obs.append(blob(f'PPL_{name}_hand{sx_}', P(0.15 * sx_, 0.28, 0.19), 0.045 * s, 'M_Skin', (0.75, 1.15, 0.5)))
        obs.append(blob(f'PPL_{name}_shoe{sx_}', (0.12 * s * sx_, 0.56 * s, 0.045 - zs), 0.06 * s, shoe, (0.75, 1.75, 0.6)))
    place(obs, x, y, zs, rot)
def baby(name, x, y, zs, rot=0):
    obs = []
    bj = [(0, 0, 0.07), (0, -0.01, 0.15), (0, -0.01, 0.24), (0, -0.01, 0.30),
          (-0.08, -0.01, 0.28), (-0.10, 0.06, 0.19), (-0.08, 0.13, 0.14),
          (0.08, -0.01, 0.28), (0.10, 0.06, 0.19), (0.08, 0.13, 0.14),
          (-0.05, 0.03, 0.06), (-0.06, 0.18, 0.07), (-0.065, 0.29, 0.065),
          (0.05, 0.03, 0.06), (0.06, 0.18, 0.07), (0.065, 0.29, 0.065)]
    be = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (3, 7), (7, 8), (8, 9), (0, 10), (10, 11), (11, 12), (0, 13), (13, 14), (14, 15)]
    br = [(0.09, 0.07), (0.085, 0.065), (0.09, 0.065), 0.045, 0.036, 0.03, 0.026, 0.036, 0.03, 0.026, 0.05, 0.04, 0.034, 0.05, 0.04, 0.034]
    obs.append(skin_figure(f'PPL_{name}_suit', bj, be, br, 'M_Baby'))
    obs.append(blob(f'PPL_{name}_head', (0, 0.0, 0.40), 0.075, 'M_Skin', (0.95, 1.0, 1.08)))
    obs.append(blob(f'PPL_{name}_hair', (0, -0.012, 0.42), 0.074, 'M_HairBaby', (0.96, 1.0, 1.0)))
    for sx_ in (-1, 1):
        obs.append(blob(f'PPL_{name}_hand{sx_}', (0.08 * sx_, 0.155, 0.135), 0.024, 'M_Skin'))
        obs.append(blob(f'PPL_{name}_foot{sx_}', (0.065 * sx_, 0.32, 0.07), 0.036, 'M_Baby', (0.85, 1.4, 0.9)))
    place(obs, x, y, zs, rot)
SEAT_Z = 0.52; PY = LB + 0.2 + 0.25       # just in front of the back cushions
if not XMAS:                               # (no people in the Christmas version)
    adult('man', (SEATS[0] + SEATS[1]) / 2, PY, SEAT_Z, 1.80, 'M_HairRed', 'M_ManTop', 'M_ManPants', 'M_Shoe', rot=4)
    baby('baby', (SEATS[1] + SEATS[2]) / 2, PY + 0.02, SEAT_Z)
    adult('woman', (SEATS[2] + SEATS[3]) / 2, PY, SEAT_Z, 1.70, 'M_HairBrown', 'M_WomanTop', 'M_WomanPants', 'M_Shoe', long_hair=True, rot=-4)
box('FURN_rug', 2.3, 5.3, LB + 0.6, LB + 2.3, 0.0, 0.012, 'M_Rug', 'LM_MISC', skip=('nz',), bevel=0.004, seg=1)
# TV + console
TVX, TVW, TVH, TVZ = 4.1, 1.771, 0.996, 0.90       # 80" (16:9), 900 off the floor
box('FURN_tv', TVX - TVW / 2, TVX + TVW / 2, D - 0.04, D - 0.005, TVZ, TVZ + TVH, 'M_Screen', 'NOLM', bevel=0.003, seg=1)
CW = 2.0                                           # TV unit, widened for the 80" TV
box('FURN_console', TVX - CW / 2, TVX + CW / 2, D - 0.45, D - 0.01, 0.14, 0.55, 'M_Oak', 'LM_MISC', bevel=0.004, seg=1)
for i in range(4):
    x = TVX - CW / 2 + 0.012 + i * (CW - 0.024) / 4
    box(f'FURN_console_door{i}', x + 0.002, x + (CW - 0.024) / 4 - 0.002, D - 0.455, D - 0.45, 0.17, 0.53, 'M_Oak', 'LM_MISC')
for (x, y) in ((TVX - CW / 2 + 0.06, D - 0.41), (TVX + CW / 2 - 0.06, D - 0.41), (TVX - CW / 2 + 0.06, D - 0.05), (TVX + CW / 2 - 0.06, D - 0.05)):
    cyl(f'FURN_console_leg{x}{y}', x, y, 0, 0.14, 0.012, 'M_BlackMetal', 'NOLM', seg=10)
# dining table (white stone top, dark oak pedestal) + 8 chairs
DTX, DTY = 1.47, 2.12
DTL, DTW = 2.30, 0.95
add_bevel(box('FURN_dtable_top', DTX - DTW / 2, DTX + DTW / 2, DTY - DTL / 2, DTY + DTL / 2, 0.725, 0.765, 'M_TableWood', 'LM_MISC'), 0.004, 2)
ap = 0.045
for (a, b, c, d) in ((DTX - DTW / 2 + ap, DTX - DTW / 2 + ap + 0.025, DTY - DTL / 2 + ap, DTY + DTL / 2 - ap), (DTX + DTW / 2 - ap - 0.025, DTX + DTW / 2 - ap, DTY - DTL / 2 + ap, DTY + DTL / 2 - ap),
                     (DTX - DTW / 2 + ap, DTX + DTW / 2 - ap, DTY - DTL / 2 + ap, DTY - DTL / 2 + ap + 0.025), (DTX - DTW / 2 + ap, DTX + DTW / 2 - ap, DTY + DTL / 2 - ap - 0.025, DTY + DTL / 2 - ap)):
    box(f'FURN_dtable_apron{int(a*100)}{int(c*100)}', a, b, c, d, 0.615, 0.725, 'M_TableWood', 'LM_MISC', skip=('pz',))
for sx_ in (-1, 1):
    for sy_ in (-1, 1):
        lx = DTX + sx_ * (DTW / 2 - ap - 0.0425); ly = DTY + sy_ * (DTL / 2 - ap - 0.0425)
        add_bevel(box(f'FURN_dtable_leg{sx_}{sy_}', lx - 0.0425, lx + 0.0425, ly - 0.0425, ly + 0.0425, 0.0, 0.725, 'M_TableWood', 'LM_MISC', skip=('nz', 'pz')), 0.004, 1)
if not XMAS:
    for i, yy in enumerate((DTY - 0.72, DTY, DTY + 0.72)):
        dining_chair(f'FURN_dchW{i}', DTX - 0.70, yy, 90)
        dining_chair(f'FURN_dchE{i}', DTX + 0.70, yy, -90)
    dining_chair('FURN_dchS', DTX, DTY - 1.45, 180)
    dining_chair('FURN_dchN', DTX, DTY + 1.45, 0)
# 4 backless timber stools on the north (seating) side of the island
for i, x in enumerate((3.95, 4.57, 5.19, 5.81)):
    bar_stool(f'FURN_stool{i}', x, 2.66, 0)

# ----------------------------------------------------------------- Poly Haven props
def place_ph(asset, name, x, y, z=0.0, rot=0.0, scale=1.0, fit=None):
    path = f'{PH}/{asset}/{asset}.gltf'
    if not os.path.exists(path): print('missing', asset); return []
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None or o.parent not in new]
    # bounding box
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    s = scale
    if fit:  # fit = (axis, size)
        ax, size = fit; s = size / (mx[ax] - mn[ax])
    c = (mn + mx) / 2
    M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation((-c.x, -c.y, -mn.z))
    for o in roots: o.matrix_world = M @ o.matrix_world
    for o in new:
        for c in list(o.users_collection): c.objects.unlink(o)
        col('NOLM').objects.link(o)
        o.name = f'PROP_{name}_{o.name}'
        if o.type == 'MESH':
            for ms in o.material_slots:
                if ms.material and not ms.material.name.startswith('PH_'): ms.material.name = 'PH_' + ms.material.name
    return new

if not XMAS: place_ph('ceramic_vase_01', 'vaseDT', DTX + 0.05, DTY + 0.55, 0.75, 0, fit=(2, 0.30))
# (no vases on the TV unit and no side table by the sofa: removed at the owner's request)
place_ph('hanging_picture_frame_01', 'art1', 0.62, 5.2, 1.45, -90, fit=(2, 0.9)) if False else None

# ----------------------------------------------------------------- outside: deck, louvre roof, fences
DECK_Z = -0.03
box('EXT_deck', -2.28, -T, -T, D + T, DECK_Z - 0.05, DECK_Z, 'M_Deck', 'LM_EXT', skip=('nz',))
box('EXT_deck_bench', -2.28, -T, -T, 0.45, DECK_Z, DECK_Z + 0.45, 'M_Deck', 'LM_EXT', skip=('nz',))
# louvre roof (Colorbond Basalt), blades open at 35 degrees
RZ = 2.75
for (x0, x1, y0, y1) in ((-2.28, -2.16, -T, D + T), (-T - 0.12, -T, -T, D + T), (-2.28, -T, -T, -T + 0.12), (-2.28, -T, D + T - 0.12, D + T)):
    box(f'ROOF_beam{x0}{y0}', x0, x1, y0, y1, RZ - 0.2, RZ, 'M_Louvre', 'NOLM')
for y in (-T + 0.06, D / 2, D + T - 0.06):
    box(f'ROOF_post{y}', -2.28, -2.16, y - 0.06, y + 0.06, DECK_Z, RZ - 0.2, 'M_Louvre', 'NOLM')
nbl = int((D + 2 * T - 0.24) / 0.2)
for i in range(nbl):
    y = -T + 0.12 + 0.1 + i * 0.2
    o = box(f'ROOF_bl{i}', -2.16, -T - 0.12, y - 0.08, y + 0.08, RZ - 0.11, RZ - 0.09, 'M_Louvre', 'NOLM')
    piv = Vector((0, y, RZ - 0.1))
    o.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(35), 4, 'X') @ Matrix.Translation(-piv) @ o.matrix_world
# ground + fences (lot is about 12.4m wide; side setback 1.23m south, ~4m driveway north)
GZ = -0.35
box('EXT_ground', -16, 12, -1.6, 13.6, GZ - 0.1, GZ, 'M_Soil', 'NOLM', skip=('nz',))
def fence_x(name, x0, x1, y, h=1.8):
    box(name, x0, x1, y - 0.02, y + 0.02, GZ, GZ + h, 'M_Fence', 'NOLM')
def fence_y(name, y0, y1, x, h=1.8):
    box(name, x - 0.02, x + 0.02, y0, y1, GZ, GZ + h, 'M_Fence', 'NOLM')
fence_x('EXT_fence_s', -15.5, 12, -1.51)
fence_x('EXT_fence_n', -15.5, 12, 13.3)
fence_y('EXT_fence_w', -1.51, 13.3, -15.5)
# exterior shell boxes so the view out of the side windows hits brick, not void
box('EXT_house_n', XF + TI, 16, D, D + T, 0, H, 'M_Brick', 'NOLM')
box('EXT_house_s', XK + TI, 16, -T, 0, 0, H, 'M_Brick', 'NOLM')

# ----------------------------------------------------------------- Christmas (xmas=1): lunch for 14, decorations (no tree: that's in another room)
# White, gold and red with a little green. A second 2.0 m table at the north end makes the table 4.3 m: white cloth,
# gold runner, 14 matching chairs (6 a side + the ends), place settings with crackers, a garland centrepiece with gold
# candlesticks, gold stars hanging over the table; garlands with fairy lights on the stair balustrade and the
# overheads, stockings on the stair; baubles and gingerbread on the island; poinsettias by the TV unit and candles on it;
# Christmas cards over the dining window; a wreath on the deck doors; fairy lights along the deck's louvre roof.
def lsphere(name, c, r, m, group='NOLM', u=10, v=6):
    """Low-poly sphere for the many small Christmas bits (keeps the scene light)."""
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    bmesh.ops.translate(bm, verts=bm.verts, vec=c)
    return mesh_from_bm(name, bm, m, group, True)
if XMAS:
    import random
    rnd = random.Random(25)
    TY1 = DTY + DTL / 2 + 2.0                                   # the extension's north end (5.27)
    TN = DTY - DTL / 2                                          # south end (0.97)
    add_bevel(box('FURN_dtable_top2', DTX - DTW / 2, DTX + DTW / 2, TY1 - 2.0, TY1, 0.725, 0.765, 'M_TableWood', 'LM_MISC'), 0.004, 2)
    for sx_ in (-1, 1):
        for ly in (TY1 - 2.0 + ap + 0.0425 + 0.05, TY1 - ap - 0.0425):
            lx = DTX + sx_ * (DTW / 2 - ap - 0.0425)
            box(f'FURN_dtable2_leg{sx_}{int(ly * 100)}', lx - 0.0425, lx + 0.0425, ly - 0.0425, ly + 0.0425, 0.0, 0.725, 'M_TableWood', 'LM_MISC', skip=('nz', 'pz'))
    CZ_ = 0.769                                                  # top of the cloth
    add_bevel(box('FURN_xcloth', DTX - DTW / 2 - 0.012, DTX + DTW / 2 + 0.012, TN - 0.012, TY1 + 0.012, 0.47, CZ_, 'M_Cloth', 'NOLM', skip=('nz',)), 0.008, 2)
    box('FURN_xrunner', DTX - 0.15, DTX + 0.15, TN - 0.015, TY1 + 0.015, CZ_, CZ_ + 0.003, 'M_GoldSatin', 'NOLM', skip=('nz',))
    for k, y in enumerate((TN - 0.016, TY1 + 0.013)):          # runner ends hanging over the cloth
        box(f'FURN_xrunner_end{k}', DTX - 0.15, DTX + 0.15, y, y + 0.003, 0.50, CZ_ + 0.003, 'M_GoldSatin', 'NOLM')
    # 14 matching chairs
    SY = [TN + 0.36 + i * 0.718 for i in range(6)]
    for i, yy in enumerate(SY):
        dining_chair(f'FURN_dchW{i}', DTX - 0.70, yy, 90)
        dining_chair(f'FURN_dchE{i}', DTX + 0.70, yy, -90)
    dining_chair('FURN_dchS', DTX, TN - 0.30, 180)
    dining_chair('FURN_dchN', DTX, TY1 + 0.30, 0)
    # place settings: (plate centre, facing direction u, left v)
    seats = [((DTX - DTW / 2 + 0.16, y), (1, 0)) for y in SY] + [((DTX + DTW / 2 - 0.16, y), (-1, 0)) for y in SY] + [((DTX, TN + 0.17), (0, 1)), ((DTX, TY1 - 0.17), (0, -1))]
    Z0 = CZ_ + 0.003
    def L(c, u, a, b):                                         # local (a along u, b to the diner's left) -> world xy
        v = (-u[1], u[0]); return (c[0] + a * u[0] + b * v[0], c[1] + a * u[1] + b * v[1])
    for k, (c, u) in enumerate(seats):
        ang = math.degrees(math.atan2(u[1], u[0]))
        cyl(f'XM_charger{k}', c[0], c[1], Z0, Z0 + 0.006, 0.15, 'M_Gold', seg=40)
        add_bevel(cyl(f'XM_plate{k}', c[0], c[1], Z0 + 0.006, Z0 + 0.02, 0.132, 'M_Plate', seg=40), 0.004, 2)
        nap = box(f'XM_napkin{k}', -0.05, 0.05, -0.09, 0.09, 0, 0.012, 'M_Red', 'NOLM')     # folded red napkin on the plate
        nap.matrix_world = Matrix.Translation((c[0], c[1], Z0 + 0.02)) @ Matrix.Rotation(math.radians(ang), 4, 'Z')
        cr = []                                                  # cracker on the napkin: red body, gold bands, pinched ends
        cr.append(cyl(f'XM_cr{k}_body', 0, 0, -0.07, 0.07, 0.022, 'M_Red', axis='Y', seg=16))
        for e in (-1, 1):
            cr.append(cyl(f'XM_cr{k}_band{e}', 0, e * 0.07, -0.006, 0.006, 0.024, 'M_Gold', axis='Y', seg=16))
            cr.append(cyl(f'XM_cr{k}_end{e}', 0, e * 0.105, -0.03, 0.03, 0.017, 'M_Red', axis='Y', seg=16))
        for o in cr: o.matrix_world = Matrix.Translation((*L(c, u, 0.02, 0.0), Z0 + 0.032 + 0.022)) @ Matrix.Rotation(math.radians(ang), 4, 'Z') @ o.matrix_world
        sp = L(c, u, -0.03, 0.05)                               # a sprig of green with red berries on the napkin
        o = lsphere(f'XM_sprig{k}', (0, 0, 0), 0.03, 'M_Greenery'); o.matrix_world = Matrix.Translation((sp[0], sp[1], Z0 + 0.04)) @ Matrix.Rotation(math.radians(ang + 30), 4, 'Z') @ Matrix.Diagonal((1.6, 0.6, 0.35, 1))
        for bb in range(3):
            q = L(c, u, -0.03 + 0.012 * bb, 0.075 - 0.01 * bb); lsphere(f'XM_berry{k}{bb}', (q[0], q[1], Z0 + 0.05), 0.008, 'M_Red')
        for nm, b_, w_ in (('fork', 0.18, 0.012), ('knife', -0.18, 0.010), ('spoon', -0.21, 0.014)):   # gold cutlery
            o = box(f'XM_{nm}{k}', -0.095, 0.095, -w_, w_, 0, 0.004, 'M_Gold', 'NOLM')
            q = L(c, u, 0.0, b_); o.matrix_world = Matrix.Translation((q[0], q[1], Z0)) @ Matrix.Rotation(math.radians(ang), 4, 'Z')
        for nm, a_, b_, tall in (('wine', 0.19, -0.13, True), ('water', 0.20, -0.03, False)):            # glasses
            q = L(c, u, a_, b_)
            if tall:
                cyl(f'XM_g{nm}{k}_foot', q[0], q[1], Z0, Z0 + 0.004, 0.032, 'M_GlassWare', seg=20)
                cyl(f'XM_g{nm}{k}_stem', q[0], q[1], Z0 + 0.004, Z0 + 0.10, 0.004, 'M_GlassWare', seg=10)
                cyl(f'XM_g{nm}{k}_bowl', q[0], q[1], Z0 + 0.10, Z0 + 0.20, 0.038, 'M_GlassWare', seg=20)
            else:
                cyl(f'XM_g{nm}{k}', q[0], q[1], Z0, Z0 + 0.11, 0.034, 'M_GlassWare', seg=20)
        q = L(c, u, 0.17, 0.10); o = box(f'XM_card{k}', -0.004, 0.004, -0.045, 0.045, 0, 0.05, 'M_Card', 'NOLM')   # name card
        o.matrix_world = Matrix.Translation((q[0], q[1], Z0)) @ Matrix.Rotation(math.radians(ang), 4, 'Z')
    # centrepiece down the runner: greenery garland, red berries, red and gold baubles, gold candlesticks with white tapers
    y = TN + 0.40
    while y < TY1 - 0.40:
        off = 0.035 * math.sin(y * 9.0)
        o = lsphere(f'XM_garl{int(y * 1000)}', (0, 0, 0), 0.055, 'M_Greenery')
        o.matrix_world = Matrix.Translation((DTX + off, y, Z0 + 0.03)) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((1.35, 0.85, 0.55, 1))
        if rnd.random() < 0.35:
            lsphere(f'XM_garb{int(y * 1000)}', (DTX - off * 0.6 + rnd.uniform(-0.03, 0.03), y + 0.02, Z0 + 0.065), 0.011, 'M_Red')
        y += 0.06
    for k, y in enumerate([TN + 0.55 + i * 0.31 for i in range(11)]):
        lsphere(f'XM_baub{k}', (DTX + (0.045 if k % 2 else -0.045), y, Z0 + 0.06), 0.032, 'M_Gold' if k % 3 else 'M_Red')
    for k, y in enumerate([TN + 0.72 + i * 0.6 for i in range(6)]):
        h_ = 0.22 if k % 2 else 0.30
        cyl(f'XM_cs{k}_base', DTX, y, Z0, Z0 + 0.02, 0.045, 'M_Gold', seg=24)
        cyl(f'XM_cs{k}_stem', DTX, y, Z0 + 0.02, Z0 + h_, 0.012, 'M_Gold', seg=12)
        cyl(f'XM_cs{k}_cup', DTX, y, Z0 + h_, Z0 + h_ + 0.03, 0.022, 'M_Gold', seg=16)
        cyl(f'XM_cs{k}_taper', DTX, y, Z0 + h_ + 0.03, Z0 + h_ + 0.27, 0.011, 'M_Candle', seg=12)
    # gold stars hanging over the table on fine threads
    def star(name, x, y, z, R, rot):
        pts = [(R * (1 if i % 2 == 0 else 0.45) * math.sin(math.pi * i / 5), R * (1 if i % 2 == 0 else 0.45) * math.cos(math.pi * i / 5)) for i in range(10)]
        bm = bmesh.new()
        f0 = [bm.verts.new((px, -0.01, pz)) for px, pz in pts]; f1 = [bm.verts.new((px, 0.01, pz)) for px, pz in pts]
        bm.faces.new(f0); bm.faces.new(list(reversed(f1)))
        for i in range(10): bm.faces.new([f0[i], f1[i], f1[(i + 1) % 10], f0[(i + 1) % 10]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        o = mesh_from_bm(name, bm, 'M_Gold', 'NOLM')
        o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, 'Z')
        cyl(name + '_thread', x, y, z + R, H, 0.0015, 'M_Card', seg=6)
    for k, (x, y, z, R) in enumerate(((1.40, 1.55, 2.30, 0.16), (1.60, 2.05, 2.05, 0.22), (1.35, 2.55, 2.45, 0.14), (1.55, 3.05, 2.15, 0.24),
                                      (1.42, 3.55, 2.40, 0.15), (1.62, 4.05, 2.10, 0.20), (1.38, 4.55, 2.35, 0.17), (1.50, 2.80, 2.55, 0.12), (1.52, 4.85, 2.20, 0.14))):
        star(f'XM_star{k}', x, y, z, R * 0.75, rnd.uniform(0, 180))
    # garlands with fairy lights: a draped chain of greenery with warm bulbs and red bows at the ties
    def garland(name, p0, p1, n_swags, sag, r=0.045, bulbs=True, bows=True, wire=False, step=0.05):
        p0, p1 = Vector(p0), Vector(p1); L_ = (p1 - p0).length; N = max(8, int(L_ / step))
        for i in range(N + 1):
            t = i / N; ts = (t * n_swags) % 1.0
            p = p0.lerp(p1, t) - Vector((0, 0, sag * math.sin(math.pi * ts)))
            if wire:                                             # just a string of bulbs
                lsphere(f'{name}_b{i}', p, 0.011, 'M_Fairy', u=6, v=4); continue
            o = lsphere(f'{name}_{i}', (0, 0, 0), r, 'M_Greenery', u=8, v=5)
            o.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(rnd.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((1.25, 1.0, 0.8, 1))
            if bulbs and i % 2 == 0:
                q = p + Vector((rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), rnd.uniform(-0.02, 0.03)))
                lsphere(f'{name}_b{i}', q, 0.009, 'M_Fairy', u=6, v=4)
        if bows:
            for k in range(n_swags + 1):
                p = p0.lerp(p1, k / n_swags)
                for s_ in (-1, 1):
                    o = lsphere(f'{name}_bow{k}{s_}', (0, 0, 0), 0.04, 'M_Red')
                    d = (p1 - p0).normalized()
                    o.matrix_world = Matrix.Translation(p + d * s_ * 0.04 + Vector((0, 0, 0.02))) @ Matrix.Diagonal((0.9, 0.9, 0.5, 1))
    # stair balustrade: along the handrail from the newel up to where it meets the ceiling, on the room side
    def hr(y): return Vector((SW0 - 0.04, y, znose(y) + HR - 0.03))
    garland('XM_gstair', hr(WY - 0.02), hr(6.30), 4, 0.14)
    for k, y in enumerate((WY - 0.15, WY - 0.50, WY - 0.85)):          # stockings hung from the handrail
        zt = znose(y) + HR - 0.10; x0_ = SW0 - 0.075
        prof = [(y - 0.06, zt), (y + 0.06, zt), (y + 0.06, zt - 0.30), (y + 0.02, zt - 0.40), (y - 0.14, zt - 0.40), (y - 0.16, zt - 0.34), (y - 0.06, zt - 0.30)]
        bm = bmesh.new()
        f0 = [bm.verts.new((x0_ - 0.03, py, pz)) for py, pz in prof]; f1 = [bm.verts.new((x0_ + 0.03, py, pz)) for py, pz in prof]
        bm.faces.new(f0); bm.faces.new(list(reversed(f1)))
        for i in range(len(prof)): bm.faces.new([f0[i], f1[i], f1[(i + 1) % len(prof)], f0[(i + 1) % len(prof)]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        add_bevel(mesh_from_bm(f'XM_stocking{k}', bm, 'M_Red', 'NOLM', True), 0.015, 2)
        add_bevel(box(f'XM_stockcuff{k}', x0_ - 0.035, x0_ + 0.035, y - 0.07, y + 0.07, zt - 0.08, zt + 0.01, 'M_Cloth', 'NOLM'), 0.015, 2)
        cyl(f'XM_stockloop{k}', x0_, y, zt + 0.01, znose(y) + HR - 0.04, 0.004, 'M_Gold', seg=6)
    # kitchen: garlands along the tops of the overhead cupboards (south and east walls)
    garland('XM_gsov', (SO0 + 0.02, OD + FT + 0.04, CABH + 0.02), (SO1 - 0.02, OD + FT + 0.04, CABH + 0.02), 3, 0.10)
    garland('XM_gov', (OX - FT - 0.04, 0.05, CABH + 0.02), (OX - FT - 0.04, FY0 - 0.05, CABH + 0.02), 4, 0.10)
    # island: a white bowl of baubles and a cake stand of gingerbread stars
    cyl('XM_bowl', 4.35, 2.00, TOP, TOP + 0.09, 0.17, 'M_Plate', seg=40)
    for k, (dx, dy, dz, m_) in enumerate(((0, 0, 0.12, 'M_Red'), (0.07, 0.05, 0.11, 'M_Gold'), (-0.07, 0.04, 0.11, 'M_Plate'), (0.05, -0.07, 0.11, 'M_Gold'),
                                         (-0.06, -0.06, 0.11, 'M_Red'), (0.0, 0.08, 0.15, 'M_Gold'), (0.02, -0.01, 0.17, 'M_Red'))):
        lsphere(f'XM_ibaub{k}', (4.35 + dx, 2.00 + dy, TOP + dz), 0.042, m_)
    cyl('XM_stand_foot', 5.45, 1.95, TOP, TOP + 0.01, 0.07, 'M_Plate', seg=32)
    cyl('XM_stand_stem', 5.45, 1.95, TOP + 0.01, TOP + 0.08, 0.02, 'M_Plate', seg=16)
    cyl('XM_stand_top', 5.45, 1.95, TOP + 0.08, TOP + 0.095, 0.16, 'M_Plate', seg=40)
    for k in range(6):
        a_ = k * 60 + rnd.uniform(-10, 10); rr = 0.08 if k else 0.0
        px, py = 5.45 + rr * math.cos(math.radians(a_)), 1.95 + rr * math.sin(math.radians(a_))
        pts = [(0.04 * (1 if i % 2 == 0 else 0.5) * math.sin(math.pi * i / 5), 0.04 * (1 if i % 2 == 0 else 0.5) * math.cos(math.pi * i / 5)) for i in range(10)]
        bm = bmesh.new()
        f0 = [bm.verts.new((px + qx, py + qy, TOP + 0.095)) for qx, qy in pts]; f1 = [bm.verts.new((px + qx, py + qy, TOP + 0.108)) for qx, qy in pts]
        bm.faces.new(f0); bm.faces.new(list(reversed(f1)))
        for i in range(10): bm.faces.new([f0[i], f1[i], f1[(i + 1) % 10], f0[(i + 1) % 10]])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh_from_bm(f'XM_ginger{k}', bm, 'M_Ginger', 'NOLM')
    # sofa: a red knit throw over the west arm of the L-sofa
    tx0 = 2.6
    prof = [(tx0 + 0.32, 0.50), (tx0 + 0.32, 0.53), (tx0 + 0.22, 0.65), (tx0 - 0.005, 0.65), (tx0 - 0.035, 0.30), (tx0 - 0.005, 0.30), (tx0 + 0.02, 0.62), (tx0 + 0.20, 0.62)]
    bm = bmesh.new()
    f0 = [bm.verts.new((px, LB + 0.35, pz)) for px, pz in prof]; f1 = [bm.verts.new((px, LB + 0.85, pz)) for px, pz in prof]
    bm.faces.new(f0); bm.faces.new(list(reversed(f1)))
    for i in range(len(prof)): bm.faces.new([f0[i], f1[i], f1[(i + 1) % len(prof)], f0[(i + 1) % len(prof)]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_from_bm('XM_throw', bm, 'M_Red', 'NOLM')
    o = add_bevel(box('XM_cushW', 3.55 - 0.21, 3.55 + 0.21, LB + 0.38, LB + 0.49, 0.52, 0.92, 'M_Cloth', 'NOLM'), 0.05, 5)   # one more cushion
    tilt(o, Vector((3.55, LB + 0.43, 0.52)), 'X', 12)
    # TV unit: poinsettias in gold pots on the floor either side, three white pillar candles on a gold tray
    def poinsettia(name, x, y):
        cyl(f'{name}_pot', x, y, 0, 0.30, 0.17, 'M_Gold', seg=32)
        cyl(f'{name}_soil', x, y, 0.29, 0.305, 0.155, 'M_Kick', seg=24)
        # three tiers: green leaves below, then two rings of red bracts tilting up, a bushy dome about 0.65 m tall
        for k, (n_, z_, r_, sz, up, m_) in enumerate(((8, 0.40, 0.13, 0.13, 10, 'M_Greenery'), (7, 0.50, 0.10, 0.12, 25, 'M_Red'),
                                                      (6, 0.57, 0.06, 0.10, 45, 'M_Red'), (5, 0.62, 0.02, 0.07, 65, 'M_Red'))):
            for i in range(n_):
                a_ = i * 360 / n_ + k * 23
                o = lsphere(f'{name}_l{k}{i}', (0, 0, 0), sz, m_, u=12, v=6)
                o.matrix_world = (Matrix.Translation((x, y, z_)) @ Matrix.Rotation(math.radians(a_), 4, 'Z') @ Matrix.Translation((r_ + sz * 0.8, 0, 0))
                                  @ Matrix.Rotation(math.radians(-up), 4, 'Y') @ Matrix.Diagonal((1.0, 0.45, 0.10, 1)))
    poinsettia('XM_poinW', TVX - CW / 2 - 0.27, D - 0.30)
    poinsettia('XM_poinE', TVX + CW / 2 + 0.27, D - 0.30)
    box('XM_tray', TVX - CW / 2 + 0.10, TVX - CW / 2 + 0.50, D - 0.32, D - 0.12, 0.55, 0.56, 'M_Gold', 'NOLM')
    for k, (dx, h_) in enumerate(((0.17, 0.18), (0.28, 0.24), (0.39, 0.13))):
        cyl(f'XM_pillar{k}', TVX - CW / 2 + dx, D - 0.22, 0.56, 0.56 + h_, 0.045, 'M_Candle', seg=24)
    # Christmas cards on a string above the dining window (south wall)
    sx0, sx1, ztop = 0.45, 2.60, 2.47
    def zs(x): return ztop - 0.13 * math.sin(math.pi * (x - sx0) / (sx1 - sx0))
    N = 24
    for i in range(N):
        xa, xb = sx0 + (sx1 - sx0) * i / N, sx0 + (sx1 - sx0) * (i + 1) / N
        o = box(f'XM_string{i}', 0, xb - xa, -0.001, 0.001, -0.001, 0.001, 'M_Gold', 'NOLM')
        o.matrix_world = Matrix.Translation((xa, 0.03, zs(xa))) @ Matrix.Rotation(math.atan2(zs(xb) - zs(xa), xb - xa), 4, 'Y').inverted()
    for k in range(11):
        x = sx0 + 0.12 + k * (sx1 - sx0 - 0.24) / 10
        m_ = ('M_Card', 'M_Red', 'M_Greenery', 'M_GoldSatin')[k % 4]
        o = box(f'XM_ccard{k}', -0.05, 0.05, 0.0, 0.004, -0.14, 0.0, m_, 'NOLM')
        o.matrix_world = Matrix.Translation((x, 0.04, zs(x) - 0.005)) @ Matrix.Rotation(math.radians(rnd.uniform(-6, 6)), 4, 'Y')
    # wreath on the inside of the deck doors (stacker panel between the mullions at 5.83 and 6.83)
    WX, WYc, WZ = -0.13, 6.33, 1.55
    bm = bmesh.new(); ringv = []
    for i in range(28):
        a_ = 2 * math.pi * i / 28
        ringv.append([bm.verts.new((WX + 0.05 * math.sin(2 * math.pi * j / 8), WYc + (0.21 + 0.05 * math.cos(2 * math.pi * j / 8)) * math.cos(a_), WZ + (0.21 + 0.05 * math.cos(2 * math.pi * j / 8)) * math.sin(a_))) for j in range(8)])
    for i in range(28):
        for j in range(8):
            bm.faces.new([ringv[i][j], ringv[(i + 1) % 28][j], ringv[(i + 1) % 28][(j + 1) % 8], ringv[i][(j + 1) % 8]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh_from_bm('XM_wreath', bm, 'M_Greenery', 'NOLM', True)
    for k in range(10):
        a_ = 2 * math.pi * k / 10 + 0.3
        lsphere(f'XM_wbaub{k}', (WX + 0.04, WYc + 0.22 * math.cos(a_), WZ + 0.22 * math.sin(a_)), 0.028, 'M_Gold' if k % 2 else 'M_Red')
    for s_ in (-1, 1):
        o = lsphere(f'XM_wbow{s_}', (0, 0, 0), 0.06, 'M_Red'); o.matrix_world = Matrix.Translation((WX + 0.05, WYc + s_ * 0.06, WZ - 0.22)) @ Matrix.Diagonal((0.5, 1.0, 0.6, 1))
        box(f'XM_wtail{s_}', WX + 0.04, WX + 0.05, WYc + s_ * 0.03 - 0.02, WYc + s_ * 0.03 + 0.02, WZ - 0.42, WZ - 0.24, 'M_Red', 'NOLM')
    # deck: fairy lights draped along the louvre roof's house-side beam
    garland('XM_gdeck', (-T - 0.16, -T + 0.2, RZ - 0.21), (-T - 0.16, D + T - 0.2, RZ - 0.21), 9, 0.14, bows=False, wire=True, step=0.13)

# ----------------------------------------------------------------- apply modifiers, tidy
dg = bpy.context.evaluated_depsgraph_get()
for ob in list(bpy.data.objects):
    if ob.type == 'MESH' and ob.modifiers:
        ev = ob.evaluated_get(dg)
        me = bpy.data.meshes.new_from_object(ev)
        ob.modifiers.clear(); old = ob.data; ob.data = me
        if old.users == 0: bpy.data.meshes.remove(old)
# smooth shading on bevelled furniture
for ob in bpy.data.objects:
    if ob.type == 'MESH' and (ob.name.startswith('FURN_') and not ob.name.startswith('FURN_console') and not ob.name.startswith('FURN_tv')):
        for p in ob.data.polygons: p.use_smooth = True

if arg('furn', '0') == '1':
    for o in list(COLS['NOLM'].objects):
        if o.name.startswith('FURN_') and o.type == 'MESH' and not o.name.startswith('FURN_tv'):
            COLS['NOLM'].objects.unlink(o); COLS['LM_FURN'].objects.link(o)
# ----------------------------------------------------------------- join per (group, prefix) to keep draw calls low
def join(obs, name):
    obs = [o for o in obs if o.type == 'MESH']
    if not obs: return None
    if len(obs) == 1: obs[0].name = name; return obs[0]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, object=obs[0]):
        bpy.ops.object.join()
    obs[0].name = name
    return obs[0]

def key_for(o):
    n = o.name
    if n.startswith('PROP_'): return None
    for p in ('W_N_', 'W_S_', 'W_W_', 'W_EK_', 'W_E_', 'CEIL_', 'STAIR_', 'LIV_', 'FLOOR_', 'K_', 'LIGHT_', 'ROOF_', 'EXT_', 'FURN_', 'DCH_', 'PPL_', 'XM_'):
        if n.startswith(p): return p
    return None
groups = {}
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    k = key_for(o)
    if not k: continue
    g = o.users_collection[0].name
    groups.setdefault((g, k), []).append(o)
for (g, k), obs in groups.items():
    # glass separately so it can be excluded from bake rays & sorted for transparency
    glass = [o for o in obs if any(ms.material and ms.material.name == 'M_Glass' for ms in o.material_slots)]
    rest = [o for o in obs if o not in glass]
    if rest: join(rest, f'{k}{g}')
    if glass: join(glass, f'{k}GLASS')

for o in bpy.data.objects:
    if o.type == 'MESH' and any(ms.material and ms.material.name == 'M_Glass' for ms in o.material_slots):
        o.visible_diffuse = False; o.visible_glossy = False; o.visible_shadow = False; o.visible_transmission = False

# ----------------------------------------------------------------- lightmap UVs
SPEC = arg('spec', 'LM_FLOOR:2048:96,LM_SHELL:2048:96,LM_KITCHEN:2048:128,LM_MISC:1024:96,LM_EXT:1024:48,LM_FURN:1024:160')
LM_GROUPS = {}; LM_SAMPLES = {}
for part in SPEC.split(','):
    g, r, sm = part.split(':'); LM_GROUPS[g] = int(r); LM_SAMPLES[g] = int(sm)
def lightmap_uvs(gname):
    obs = [o for o in COLS[gname].objects if o.type == 'MESH']
    for o in obs:
        if 'lightmap' not in o.data.uv_layers:
            o.data.uv_layers.new(name='lightmap')
        o.data.uv_layers['lightmap'].active = True
        o.data.uv_layers[0].active_render = True
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=12.0 / LM_GROUPS[gname])
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs: o.data.uv_layers[0].active = True
    return obs

for g in LM_GROUPS: lightmap_uvs(g)

# ----------------------------------------------------------------- world + bake
def setup_world():
    w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    env = nt.nodes.new('ShaderNodeTexEnvironment'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    env.image = bpy.data.images.load(ROOT + '/assets/hdri/meadow_2k.hdr')
    rot = json.load(open(ROOT + '/out/hdri_rot.json'))['blender_rot_z'] if os.path.exists(ROOT + '/out/hdri_rot.json') else 0.0
    mp.inputs['Rotation'].default_value[2] = rot
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    bg.inputs['Strength'].default_value = 1.0
    # portals at every opening
    for (ax, a, b, z0, z1, pos, s) in PORTALS:
        L = bpy.data.lights.new('portal', 'AREA'); L.shape = 'RECTANGLE'; L.cycles.is_portal = True
        L.size = b - a; L.size_y = z1 - z0
        o = bpy.data.objects.new('PORTAL', L); scene.collection.objects.link(o)
        if ax == 'x':
            X, Y, Z = Vector((-s, 0, 0)), Vector((0, 0, 1)), Vector((0, s, 0)); loc = Vector(((a + b) / 2, pos, (z0 + z1) / 2))
        else:
            X, Y, Z = Vector((0, s, 0)), Vector((0, 0, 1)), Vector((s, 0, 0)); loc = Vector((pos, (a + b) / 2, (z0 + z1) / 2))
        M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = loc
        o.matrix_world = M

def bake_group(gname, res, samples):
    """Bake one lightmap group from a single temporary merged copy of its objects (same lightmap UVs): Blender fills each
    baked object's margin on its own, so object-by-object margins paint over or wipe neighbouring islands (streaky seams)."""
    obs = [o for o in COLS[gname].objects if o.type == 'MESH']
    img = bpy.data.images.new(f'LM_{gname}', res, res, float_buffer=True, alpha=False)
    for o in obs:
        for ms in o.material_slots:
            m = ms.material; nt = m.node_tree
            n = nt.nodes.get('BAKE_IMG') or nt.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE_IMG'
            n.image = img; nt.nodes.active = n; n.select = True
    dups = []
    for o in obs:
        d = o.copy(); d.data = o.data.copy(); scene.collection.objects.link(d); dups.append(d)
        o.hide_render = True
    with bpy.context.temp_override(active_object=dups[0], selected_editable_objects=dups, object=dups[0]):
        bpy.ops.object.join()
    Bk = dups[0]; Bk.data.uv_layers['lightmap'].active = True
    bpy.ops.object.select_all(action='DESELECT'); Bk.select_set(True); bpy.context.view_layer.objects.active = Bk
    scene.cycles.samples = samples
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=16, margin_type='EXTEND', use_clear=True)
    os.makedirs(LMDIR, exist_ok=True)
    img.filepath_raw = f'{LMDIR}/lm_{gname}.exr'; img.file_format = 'OPEN_EXR'; img.save()
    me = Bk.data; bpy.data.objects.remove(Bk); bpy.data.meshes.remove(me)
    for o in obs: o.hide_render = False
    print('baked', gname, flush=True)

if BAKE:
    setup_world()
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
    scene.cycles.max_bounces = 6; scene.cycles.diffuse_bounces = 4; scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4; scene.cycles.use_denoising = False
    scene.render.threads_mode = 'AUTO'
    only = arg('bakeonly', '')
    for g in LM_GROUPS:
        if only and g not in only.split(','): continue
        bake_group(g, LM_GROUPS[g], LM_SAMPLES[g])

# ----------------------------------------------------------------- export
for m in bpy.data.materials:   # strip bake nodes
    if m.node_tree and m.node_tree.nodes.get('BAKE_IMG'):
        m.node_tree.nodes.remove(m.node_tree.nodes['BAKE_IMG'])
# record which group each object belongs to (for the viewer)
meta = {}
for g in ('LM_FLOOR', 'LM_SHELL', 'LM_KITCHEN', 'LM_MISC', 'LM_EXT', 'LM_FURN', 'NOLM'):
    for o in COLS[g].objects: meta[o.name] = g
for o in bpy.data.objects:
    o['lmgroup'] = meta.get(o.name, 'NOLM')
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type == 'LIGHT': o.hide_set(True)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_extras=True,
                          export_texcoords=True, export_normals=True, export_lights=False, export_cameras=False,
                          export_image_format='AUTO', export_apply=True, use_visible=True)
print('EXPORTED', OUT, flush=True)
