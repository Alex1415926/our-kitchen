# Builds the new first-floor MASTER BEDROOM + WALK-IN ROBE (A-07, sections A-14 / A-15), optionally bakes its lightmaps
# with Cycles, and exports a GLB for the viewer's third room ("Master bedroom").
# Same coordinates as build.py: X = east, Y = north, Z = up from the ground floor (RL 80950); the first floor is at
# F = 3.30 (RL 84250). The first floor's west face is flush with the ground floor's (X -0.28).
#
# From the plans:
#  - Walls (framed, 128 external / 116 internal) are 2,175 high (spring height); the ceiling is raked to the ridge.
#    The bedroom's ridge runs east-west about 1.2 m in from the south wall: a long 15 degree slope to the north wall
#    (owner: "15 degrees"; the long section agrees) and a short steep slope (~36 degrees) to the south wall.
#    Peak ~3.04 m. The west wall is a gable with W-08 high in it.
#  - Walk-in robe: its own gable (ridge north-south, ~26 degrees like the house's other gables) with W-06 in the north
#    gable; robes both sides, a cavity slider (shown open) from the bedroom passage, full-length mirror inside.
#  - Windows: W-04 / W-05 1500 x 400 high-level over the bed head (north), W-07 3000 wide south (drawn ~1.25 high
#    above the lower roof; the label says 1600), existing EW-18 1430 south (old study), W-08 1200 x 1040 west gable,
#    W-06 680 x 1200 robe.
#  - Bedroom door from the landing: hinged at the robe's corner, swings in against the robe wall (shown open).
# Finishes follow the existing parents' retreat: white walls / ceiling / joinery, cream loop-pile carpet, white
# casement windows with roller blinds, white ceiling fan. Queen bed in the retreat's colours.
#
#   blender -b --factory-startup -noaudio --python blender/build_master.py -- out=.../scene.glb [bake=1]
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    for a in ARGS:
        if a.startswith(name + '='): return a.split('=', 1)[1]
    return default
ROOT = '/home/user/reno3d'
OUT = arg('out', ROOT + '/out/master/scene.glb')
BAKE = int(arg('bake', '0'))
LMDIR = ROOT + '/out/master'

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

# ----------------------------------------------------------------- dimensions (Blender metres; heights above F unless noted)
F = 3.30                    # first floor level
SPR = 2.175                 # wall / spring height
XWo, XW = -0.28, -0.152     # west wall outer / inner
YSo, YS = 1.118, 1.246      # south wall outer / inner (first floor sits 1.4 m in from the ground floor's south wall)
YN, YNo = 5.694, 5.822      # bedroom north wall inner / outer
XA, XA1 = 4.230, 4.358      # robe west wall (bedroom side / robe side)
XE0, XE1 = 7.088, 7.204     # robe east wall and the bedroom-door wall
YWs0, YWs1 = 4.313, 4.429   # robe south wall (passage side / robe side)
YWn0, YWn1 = 7.782, 7.910   # robe north wall
XB = 6.528                  # bathroom west wall (bedroom face; wall to 6.644)
YB = 3.38                   # bathroom north wall (vestibule face; wall from 3.26)
YR = 2.45                   # bedroom ridge line (east-west)
T15 = math.tan(math.radians(15))
PEAK = SPR + (YN - YR) * T15                     # ~3.044
def ceil_z(y):              # bedroom ceiling above F
    if y >= YR: return SPR + (YN - y) * T15
    return SPR + (y - YS) * (PEAK - SPR) / (YR - YS)
def wall_top(y): return max(SPR, ceil_z(y))
XWC = (XA1 + XE0) / 2                            # robe ridge (north-south)
T26 = math.tan(math.radians(26))
def wir_z(x): return SPR + max(0.0, min(x - XA1, XE0 - x)) * T26
WIRP = wir_z(XWC)                                # ~2.84
# windows: (along0, along1, sill, head)
W07 = (0.448, 3.448, 0.90, 2.15)
EW18 = (4.665, 6.095, 0.90, 2.15)
W04 = (0.250, 1.750, 1.68, 2.08)
W05 = (2.080, 3.580, 1.68, 2.08)
W08 = (1.846, 3.046, 1.54, 2.58)
W06 = (5.373, 6.073, 1.20, 2.40)
DOORB = (3.47, 4.29, 0.0, 2.11)                  # bedroom door opening in the X 7.088-7.204 wall
WIRO = (5.30, 6.10, 0.0, 2.11)                   # robe opening (cavity slider) in its south wall

# ----------------------------------------------------------------- materials (bounce colours; the viewer rebuilds every M_)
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
    if alpha < 1: p.inputs['Alpha'].default_value = alpha
    MATS[name] = m
    return m
for n, c, r, mt in (('M_Wall', '#f1efea', 0.9, 0), ('M_WallCut', '#3a3836', 0.9, 0), ('M_Ceiling', '#f4f3f0', 0.9, 0),
                    ('M_Trim', '#f3f2ee', 0.5, 0), ('M_Frame', '#eeeeea', 0.35, 0), ('M_LoopCarpet', '#ddd5c7', 1.0, 0),
                    ('M_Joinery', '#f1f0ec', 0.4, 0), ('M_Linen', '#f2f0eb', 0.95, 0), ('M_Quilt', '#efede8', 0.95, 0),
                    ('M_Throw', '#a8673a', 1.0, 0), ('M_Headboard', '#d8d5ce', 1.0, 0), ('M_BoucleCaramel', '#a86f43', 1.0, 0),
                    ('M_Boucle', '#ebe7df', 0.95, 0), ('M_Sofa', '#cdc6ba', 0.9, 0), ('M_Shade', '#f1eee8', 0.9, 0),
                    ('M_Ceramic', '#f5f5f3', 0.1, 0), ('M_Fan', '#f2f2f0', 0.4, 0), ('M_Opal', '#f7f5f0', 0.3, 0),
                    ('M_Downlight', '#f2f2f2', 0.4, 0), ('M_Brass', '#c9a76a', 0.3, 1), ('M_BlackMetal', '#1b1b1b', 0.4, 0.6),
                    ('M_Mirror', '#d8d8d8', 0.02, 1), ('M_DoorPaint', '#f3f2ee', 0.3, 0), ('M_DoorPanel', '#e6e4de', 0.3, 0),
                    ('M_Kick', '#2c2b2a', 0.6, 0), ('M_RoofTile', '#8c4a33', 0.8, 0), ('M_Soil', '#3a2c22', 1.0, 0),
                    ('M_Fence', '#7a6550', 0.85, 0),
                    # timber bed / bedside tables (honey), desk + chair (light oak), laptop
                    ('M_Pine', '#c98a4a', 0.5, 0), ('M_LightWood', '#c9a57a', 0.5, 0), ('M_Laptop', '#b9bcc0', 0.35, 0.6),
                    ('M_LaptopScreen', '#dfe6ee', 0.2, 0),
                    # the suburb outside
                    ('M_Lawn', '#5e7d3c', 1.0, 0), ('M_Brick', '#8a4b36', 0.9, 0), ('M_Render', '#e6dfd2', 0.9, 0),
                    ('M_RoofGrey', '#4d4f52', 0.8, 0), ('M_HouseWindow', '#202428', 0.1, 0), ('M_Foliage', '#4d6a36', 1.0, 0),
                    ('M_Bark', '#6a5848', 1.0, 0), ('M_Deck', '#8a6a4a', 0.8, 0)):
    mat(n, c, r, mt)
mat('M_Glass', '#ffffff', 0.0, 0.0, 0.15)
CUT = 'M_WallCut'

COLS = {}
def col(name):
    if name not in COLS:
        c = bpy.data.collections.new(name); scene.collection.children.link(c); COLS[name] = c
    return COLS[name]
for n in ('LM_M_SHELL', 'LM_M_FIT', 'LM_M_EXT', 'LM_M_OUT', 'LM_M_GROUND', 'NOLM', 'BAKEONLY'):
    col(n)


# ----------------------------------------------------------------- geometry helpers (as in build.py)
QUADS = {'nx': [(0,0,0),(0,0,1),(0,1,1),(0,1,0)], 'px': [(1,0,0),(1,1,0),(1,1,1),(1,0,1)],
         'ny': [(0,0,0),(1,0,0),(1,0,1),(0,0,1)], 'py': [(0,1,0),(0,1,1),(1,1,1),(1,1,0)],
         'nz': [(0,0,0),(0,1,0),(1,1,0),(1,0,0)], 'pz': [(0,0,1),(1,0,1),(1,1,1),(0,1,1)]}
def box(name, x0, x1, y0, y1, z0, z1, m, group='LM_M_FIT', skip=(), facemats=None, bevel=0.0, seg=2):
    """Axis-aligned box with world-metre box-mapped UVs (UV0)."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    me = bpy.data.meshes.new(name); bm = bmesh.new(); v = {}
    for ix, x in enumerate((x0, x1)):
        for iy, y in enumerate((y0, y1)):
            for iz, z in enumerate((z0, z1)):
                v[(ix, iy, iz)] = bm.verts.new((x, y, z))
    matlist = list(dict.fromkeys([m] + (list(facemats.values()) if facemats else [])))
    for k, q in QUADS.items():
        if k in skip: continue
        f = bm.faces.new([v[c] for c in q])
        f.material_index = matlist.index(facemats.get(k, m) if facemats else m)
    bm.normal_update()
    uvl = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops:
            co = l.vert.co
            l[uvl].uv = (co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y))
    bm.to_mesh(me); bm.free()
    for mm in matlist: me.materials.append(MATS[mm])
    ob = bpy.data.objects.new(name, me); col(group).objects.link(ob)
    if bevel > 0:
        b = ob.modifiers.new('bevel', 'BEVEL'); b.width = bevel; b.segments = seg; b.limit_method = 'ANGLE'
    return ob

def mesh_from_bm(name, bm, m, group, smooth=False, uv=None):
    me = bpy.data.meshes.new(name)
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    bm.normal_update()
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops:
            co = l.vert.co
            l[uvl].uv = uv(co) if uv else ((co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y)))
        f.smooth = smooth
    bm.to_mesh(me); bm.free()
    me.materials.append(MATS[m])
    ob = bpy.data.objects.new(name, me); col(group).objects.link(ob)
    return ob

def cyl(name, cx, cy, z0, z1, r, m, group='NOLM', seg=24, axis='Z', smooth=True):
    """Cylinder. axis Z: z0..z1 are heights. axis X / Y: z0..z1 run along that axis from cx / cy; set .location.z after."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=abs(z1 - z0))
    if axis == 'X': bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'))
    if axis == 'Y': bmesh.ops.rotate(bm, verts=bm.verts, matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))
    if axis == 'Z': bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy, (z0 + z1) / 2))
    elif axis == 'X': bmesh.ops.translate(bm, verts=bm.verts, vec=(cx + (z0 + z1) / 2, cy, 0))
    else: bmesh.ops.translate(bm, verts=bm.verts, vec=(cx, cy + (z0 + z1) / 2, 0))
    return mesh_from_bm(name, bm, m, group, smooth)

def xcyl(name, x0, x1, cy, cz, r, m, group='NOLM', seg=24):
    o = cyl(name, x0, cy, 0, x1 - x0, r, m, group, seg, axis='X'); o.location.z = cz; return o
def ycyl(name, y0, y1, cx, cz, r, m, group='NOLM', seg=24):
    o = cyl(name, cx, y0, 0, y1 - y0, r, m, group, seg, axis='Y'); o.location.z = cz; return o

def add_bevel(ob, w, seg=3):
    b = ob.modifiers.new('bevel', 'BEVEL'); b.width = w; b.segments = seg; b.limit_method = 'ANGLE'
    return ob

def prism_x(name, outline, x0, x1, m, group='NOLM'):
    """Flat plate: outline (y, z) in the YZ plane, extruded from x0 to x1."""
    bm = bmesh.new()
    f0 = [bm.verts.new((x0, y, z)) for (y, z) in outline]; f1 = [bm.verts.new((x1, y, z)) for (y, z) in outline]
    bm.faces.new(f0); bm.faces.new(list(reversed(f1)))
    n = len(outline)
    for i in range(n): bm.faces.new([f0[i], f1[i], f1[(i + 1) % n], f0[(i + 1) % n]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, group)

def prism_y(name, outline, y0, y1, m, group='NOLM'):
    """Flat profile: outline (x, z) in the XZ plane (may be concave), extruded from y0 to y1."""
    bm = bmesh.new()
    f0 = [bm.verts.new((x, y0, z)) for (x, z) in outline]; f1 = [bm.verts.new((x, y1, z)) for (x, z) in outline]
    bm.faces.new(f0); bm.faces.new(list(reversed(f1)))
    n = len(outline)
    for i in range(n): bm.faces.new([f0[i], f1[i], f1[(i + 1) % n], f0[(i + 1) % n]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, group)

def basin(name, x0, x1, y0, y1, ztop, depth, m, group='NOLM', r=0.0):
    """Open-top bowl seen from inside (undermount sink / tub), optional rounded inside edges."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(x1 - x0, y1 - y0, depth), verts=bm.verts)
    bmesh.ops.translate(bm, vec=((x0 + x1) / 2, (y0 + y1) / 2, ztop - depth / 2), verts=bm.verts)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.9], context='FACES')
    if r > 0:
        edges = [e for e in bm.edges if not e.is_boundary]
        bmesh.ops.bevel(bm, geom=edges, offset=r, segments=4, affect='EDGES', profile=0.5)
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, group, smooth=r > 0)

def rotate_about(obs, cx, cy, deg):
    R = Matrix.Translation((cx, cy, 0)) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation((-cx, -cy, 0))
    for o in obs: o.matrix_world = R @ o.matrix_world

def ring(name, cx, cy, z0, z1, r_in, r_out, a0, a1, m, group='NOLM', seg=40, rot=0.0):
    """Partial thick cylinder ring (tub chair back). Angles in degrees, 0 = +X."""
    bm = bmesh.new(); rings = []
    for i in range(seg + 1):
        a = math.radians(a0 + (a1 - a0) * i / seg + rot); ca, sa = math.cos(a), math.sin(a)
        rings.append([bm.verts.new((cx + r * ca, cy + r * sa, z)) for (r, z) in ((r_in, z0), (r_out, z0), (r_out, z1), (r_in, z1))])
    for i in range(seg):
        a, b = rings[i], rings[i + 1]
        for k in range(4): bm.faces.new([a[k], b[k], b[(k + 1) % 4], a[(k + 1) % 4]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, group, True)

def hexa(name, V, fm, group):
    """Six-sided block from 8 corners keyed (i, j, k) like box() (i: x, j: y, k: z order); fm: face -> material (None = skip)."""
    bm = bmesh.new(); v = {k: bm.verts.new(p) for k, p in V.items()}
    mats = list(dict.fromkeys(m for m in fm.values() if m))
    if not mats: bm.free(); return None
    for k, q in QUADS.items():
        if not fm.get(k): continue
        f = bm.faces.new([v[c] for c in q]); f.material_index = mats.index(fm[k])
    bm.normal_update()
    uvl = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        ax = max(range(3), key=lambda i: abs(f.normal[i]))
        for l in f.loops:
            co = l.vert.co; l[uvl].uv = (co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mm in mats: me.materials.append(MATS[mm])
    ob = bpy.data.objects.new(name, me); col(group).objects.link(ob)
    return ob

class Surf:
    """One welded mesh (shared vertices), so a wall / floor / ceiling unwraps as one lightmap island per plane."""
    def __init__(self):
        self.bm = bmesh.new(); self.vc = {}; self.mats = []; self.faces = []
    def v(self, p):
        k = tuple(round(c, 5) for c in p)
        if k not in self.vc: self.vc[k] = self.bm.verts.new(p)
        return self.vc[k]
    def face(self, pts, m, normal):
        for p in pts: self.v(p)
        self.faces.append((pts, m, normal))
    def make(self, name, group):
        bm = self.bm
        allv = list(self.vc.values())
        for pts, m, normal in self.faces:
            ring = []
            for i, p in enumerate(pts):   # walk the outline, picking up every vertex that lies on an edge (no T-junctions)
                a, b = Vector(p), Vector(pts[(i + 1) % len(pts)]); ab = b - a; L2 = ab.length_squared
                ring.append(self.v(p))
                if L2 < 1e-12: continue
                on = []
                for vv in allv:
                    t = (vv.co - a).dot(ab) / L2
                    if 1e-6 < t < 1 - 1e-6 and (a + ab * t - vv.co).length < 1e-5: on.append((t, vv))
                ring += [vv for _, vv in sorted(on, key=lambda e: e[0])]
            f = bm.faces.new(ring); f.normal_update()
            if f.normal.dot(Vector(normal)) < 0: f.normal_flip()
            if m not in self.mats: self.mats.append(m)
            f.material_index = self.mats.index(m)
        bm.normal_update()
        uvl = bm.loops.layers.uv.new('UVMap')
        for f in bm.faces:
            ax = max(range(3), key=lambda i: abs(f.normal[i]))
            for l in f.loops:
                co = l.vert.co; l[uvl].uv = (co.y, co.z) if ax == 0 else ((co.x, co.z) if ax == 1 else (co.x, co.y))
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        for mm in self.mats: me.materials.append(MATS[mm])
        ob = bpy.data.objects.new(name, me); col(group).objects.link(ob)
        return ob

def pwall(name, axis, a0, a1, t0, t1, top, kinks=(), openings=(), m0='M_Wall', m1='M_Wall', group='LM_M_SHELL', ends=(True, True), outer=None, outer_to='LM_M_EXT', hide=()):
    """Framed wall along `axis` ('x' or 'y') from a0 to a1, between t0 < t1 on the other horizontal axis. m0 / m1 are the
    t0 / t1 face materials. top(a) is the wall top above F (straight between kinks: the raked ceiling meets it).
    openings: (b0, b1, sill, head) above F. Built on a grid (every strip split at every sill / head) and welded.
    hide: (side, b0, b1) stretches of the t0 (side 0) or t1 (side 1) face that are buried in a neighbouring wall: left out,
    or their unlit texels bleed into the visible face as a dark line down the corner."""
    cuts = sorted(set([a0, a1] + [k for k in kinks if a0 < k < a1] + [b for o in openings for b in o[:2]] + [b for h in hide for b in h[1:] if a0 < b < a1]))
    levels = sorted(set([0.0] + [z for o in openings for z in o[2:] if z > 1e-6]))
    S = Surf(); SO = Surf()   # SO: the outside face (outer = 0 for the t0 side, 1 for t1), baked into outer_to or left out
    P = (lambda s, t, z: (s, t, F + z)) if axis == 'x' else (lambda s, t, z: (t, s, F + z))
    ns = (1, 0, 0) if axis == 'x' else (0, 1, 0); nt = (0, 1, 0) if axis == 'x' else (1, 0, 0)
    neg = lambda v: tuple(-c for c in v)
    for i in range(len(cuts) - 1):
        s0, s1 = cuts[i], cuts[i + 1]
        op = next((o for o in openings if o[0] <= s0 + 1e-6 and s1 <= o[1] + 1e-6), None)
        lv = [z for z in levels if z < min(top(s0), top(s1)) - 1e-4]
        segs = [(lv[k], lv[k + 1]) for k in range(len(lv) - 1)] + [(lv[-1], None)]
        for zb, zt in segs:
            if op and zb >= op[2] - 1e-6 and zt is not None and zt <= op[3] + 1e-6: continue   # the opening itself
            za0, za1 = (top(s0), top(s1)) if zt is None else (zt, zt)
            for side_i, (t, m, n) in enumerate(((t0, m0, neg(nt)), (t1, m1, nt))):
                if any(h[0] == side_i and h[1] - 1e-6 <= s0 and s1 <= h[2] + 1e-6 for h in hide): continue
                (SO if outer == side_i else S).face([P(s0, t, zb), P(s1, t, zb), P(s1, t, za1), P(s0, t, za0)], m, n)
            if zt is None: S.face([P(s0, t0, za0), P(s1, t0, za1), P(s1, t1, za1), P(s0, t1, za0)], CUT, (0, 0, 1))
            if op and zt is not None and abs(zt - op[2]) < 1e-6: S.face([P(s0, t0, zt), P(s1, t0, zt), P(s1, t1, zt), P(s0, t1, zt)], 'M_Wall', (0, 0, 1))
            if op and abs(zb - op[3]) < 1e-6: S.face([P(s0, t0, zb), P(s1, t0, zb), P(s1, t1, zb), P(s0, t1, zb)], 'M_Wall', (0, 0, -1))
            for s, n, is_end in ((s0, neg(ns), ends[0] and abs(s0 - a0) < 1e-6), (s1, ns, ends[1] and abs(s1 - a1) < 1e-6)):
                if is_end:
                    zz = (za0 if s == s0 else za1)
                    S.face([P(s, t0, zb), P(s, t1, zb), P(s, t1, zz), P(s, t0, zz)], 'M_Wall', n)
        if not op:   # reveals (jambs) of the openings beside this strip
            for s, n, side in ((s0, neg(ns), 1), (s1, ns, 0)):
                for o in openings:
                    if abs(s - o[side]) < 1e-6:
                        S.face([P(s, t0, o[2]), P(s, t1, o[2]), P(s, t1, o[3]), P(s, t0, o[3])], 'M_Wall', n)
    if SO.faces and outer_to: SO.make(name + '_out', outer_to)
    return S.make(name, group)

def grid_surface(name, rects, zf, m, group, normal, xs=(), ys=()):
    """Floor / ceiling over a union of rectangles (x0, x1, y0, y1), on one grid so every cell shares its edges; z = zf(x, y)."""
    X = sorted(set([r[0] for r in rects] + [r[1] for r in rects] + list(xs)))
    Y = sorted(set([r[2] for r in rects] + [r[3] for r in rects] + list(ys)))
    S = Surf()
    for i in range(len(X) - 1):
        for j in range(len(Y) - 1):
            cx, cy = (X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2
            if not any(r[0] < cx < r[1] and r[2] < cy < r[3] for r in rects): continue
            S.face([(x, y, zf(x, y)) for x, y in ((X[i], Y[j]), (X[i + 1], Y[j]), (X[i + 1], Y[j + 1]), (X[i], Y[j + 1]))], m, normal)
    return S.make(name, group)

def quad(name, pts, m, group, up=True):
    """Single face from 4+ points; normal forced up (floor / roof) or down (ceiling)."""
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new(p) for p in pts]); bm.normal_update()
    if (f.normal.z < 0) == up: f.normal_flip()
    return mesh_from_bm(name, bm, m, group)

PORTALS = []
def window(name, axis, b0, b1, z0, z1, t_out, t_in, mull=(), lites=None):
    """White aluminium window in a framed wall: axis 'x' (wall along X; faces at y = t_out / t_in) or 'y'. Frame sits 30
    in from the outside; inner sill board; roller blind rolled up at the head. mull = mullion positions;
    lites = [(a0, a1, cols, rows)] panes with glazing bars."""
    s = 1 if t_in > t_out else -1
    tc = t_out + s * 0.06; fw, fd = 0.045, 0.06
    def bx(nm, a0, a1, za, zb, ta, tb, m, grp='NOLM'):
        if axis == 'x': return box(f'{name}_{nm}', a0, a1, ta, tb, F + za, F + zb, m, grp)
        return box(f'{name}_{nm}', ta, tb, a0, a1, F + za, F + zb, m, grp)
    t0, t1 = tc - fd / 2, tc + fd / 2
    bx('fl', b0, b0 + fw, z0, z1, t0, t1, 'M_Frame'); bx('fr', b1 - fw, b1, z0, z1, t0, t1, 'M_Frame')
    bx('ft', b0 + fw, b1 - fw, z1 - fw, z1, t0, t1, 'M_Frame'); bx('fb', b0 + fw, b1 - fw, z0, z0 + fw, t0, t1, 'M_Frame')
    for k, m_ in enumerate(mull): bx(f'm{k}', m_ - fw / 2, m_ + fw / 2, z0 + fw, z1 - fw, t0 - 0.006, t1 + 0.004, 'M_Frame')
    for k, (a0, a1, nc, nr) in enumerate(lites or []):
        for c in range(1, nc): x = a0 + (a1 - a0) * c / nc; bx(f'gb{k}c{c}', x - 0.011, x + 0.011, z0 + fw, z1 - fw, tc + s * 0.0045, tc + s * 0.0125, 'M_Frame')
        for r in range(1, nr): z = z0 + fw + (z1 - z0 - 2 * fw) * r / nr; bx(f'gb{k}r{r}', a0, a1, z - 0.011, z + 0.011, tc + s * 0.004, tc + s * 0.012, 'M_Frame')
    bx('glass', b0 + fw, b1 - fw, z0 + fw, z1 - fw, tc - 0.004, tc + 0.004, 'M_Glass')
    if z0 > 0.3:   # inner sill board
        bx('sill', b0 - 0.03, b1 + 0.03, z0 - 0.02, z0, min(t_in + s * 0.025, t1), max(t_in + s * 0.025, t1), 'M_Trim')
    # roller blind rolled up at the head, just inside the reveal
    rt = t_in - s * 0.021; rz = F + z1 - fw - 0.024
    if axis == 'x': xcyl(f'{name}_blind', b0 + fw, b1 - fw, rt, rz, 0.021, 'M_Trim', seg=20)
    else: ycyl(f'{name}_blind', b0 + fw, b1 - fw, rt, rz, 0.021, 'M_Trim', seg=20)
    PORTALS.append((axis, b0, b1, F + z0, F + z1, t_out - s * 0.05, s))

def door_leaf(prefix, LA, LB, DF, knob_at_A, sgn=1):
    """820 x 2,100 white 1930s "1 over 3" door lying along X from LA to LB; its face 'a' is at y = DF, the leaf runs
    towards +y (sgn = 1) or -y (sgn = -1). Same design as the laundry door."""
    Z0 = F + 0.01; Z1 = Z0 + 2.10
    def yy(a, b): return (min(DF + sgn * a, DF + sgn * b), max(DF + sgn * a, DF + sgn * b))
    c0, c1 = yy(0.008, 0.043)
    box(prefix + 'core', LA, LB, c0, c1, Z0, Z1, 'M_DoorPanel', 'NOLM')
    ST, TR, LR0, LR1, BR, MU = 0.11, 0.12, 1.08, 1.26, 0.20, 0.08
    xi0, xi1 = LA + ST, LB - ST; pw = (xi1 - xi0 - 2 * MU) / 3
    frame = [('stl', LA, LA + ST, 0, 2.10), ('str', LB - ST, LB, 0, 2.10), ('tr', xi0, xi1, 2.10 - TR, 2.10), ('lr', xi0, xi1, LR0, LR1),
             ('br', xi0, xi1, 0, BR)] + [(f'mu{k}', xi0 + pw * (k + 1) + MU * k, xi0 + pw * (k + 1) + MU * (k + 1), BR, LR0) for k in range(2)]
    panels = [(xi0, xi1, LR1, 2.10 - TR)] + [(xi0 + k * (pw + MU), xi0 + k * (pw + MU) + pw, BR, LR0) for k in range(3)]
    for tag, fr, bd in (('a', (0.0, 0.008), (0.003, 0.008)), ('b', (0.043, 0.051), (0.043, 0.048))):
        for (nm, x0, x1, z0, z1) in frame:
            box(f'{prefix}{tag}{nm}', x0, x1, *yy(*fr), Z0 + z0, Z0 + z1, 'M_DoorPaint', 'NOLM')
        for k, (x0, x1, z0, z1) in enumerate(panels):
            for nm, (bx0, bx1, bz0, bz1) in (('l', (x0, x0 + 0.012, z0, z1)), ('r', (x1 - 0.012, x1, z0, z1)), ('b', (x0, x1, z0, z0 + 0.012)), ('t', (x0, x1, z1 - 0.012, z1))):
                box(f'{prefix}{tag}bead{k}{nm}', bx0, bx1, *yy(*bd), Z0 + bz0, Z0 + bz1, 'M_DoorPaint', 'NOLM')
    kx = LA + 0.065 if knob_at_A else LB - 0.065
    for tag, off, d in (('a', 0.0, -1), ('b', 0.051, 1)):
        yf = DF + sgn * off; out = sgn * d
        box(f'{prefix}{tag}plate', kx - 0.024, kx + 0.024, min(yf, yf + out * 0.006), max(yf, yf + out * 0.006), F + 0.93, F + 1.15, 'M_BlackMetal', 'NOLM')
        ycyl(f'{prefix}{tag}stem', min(yf, yf + out * 0.05), max(yf, yf + out * 0.05), kx, F + 1.07, 0.008, 'M_BlackMetal', seg=12)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.028)
        bmesh.ops.scale(bm, vec=(1, 0.8, 1), verts=bm.verts); bmesh.ops.translate(bm, vec=(kx, yf + out * 0.065, F + 1.07), verts=bm.verts)
        mesh_from_bm(f'{prefix}{tag}knob', bm, 'M_BlackMetal', 'NOLM', smooth=True)

# ----------------------------------------------------------------- walls
TOPF = lambda a: SPR
# south (eave) wall with W-07 and the existing EW-18
pwall('W_S_wall', 'x', XWo, XB + 0.116, YSo, YS, TOPF, openings=[W07, EW18], ends=(True, False), outer=0, hide=((1, XWo, XW), (1, XB, XB + 0.116)))
# bedroom north (eave) wall with the two high windows; robe north gable wall with W-06
pwall('W_N_wall', 'x', XWo, XA, YN, YNo, TOPF, openings=[W04, W05], ends=(True, False), outer=1, hide=((0, XWo, XW),))
pwall('W_N_robe', 'x', XA, XE1, YWn0, YWn1, lambda x: max(SPR, wir_z(x)), kinks=(XA1, XWC, XE0), openings=[W06], outer=1, hide=((0, XA, XA1), (0, XE0, XE1)))
# west gable wall with W-08
pwall('W_W_wall', 'y', YS, YN, XWo, XW, wall_top, kinks=(YR,), openings=[W08], ends=(False, False), outer=0)
# east side: bathroom's west wall (gable-topped), the door wall to the landing, the robe's east wall
pwall('W_E_bath', 'y', YS, YB - 0.12, XB, XB + 0.116, wall_top, kinks=(YR,), ends=(False, False), outer=1, outer_to=None)
pwall('W_E_door', 'y', YB, YWs0, XE0, XE1, wall_top, openings=[DOORB], ends=(False, False), outer=1)
pwall('W_E_robe', 'y', YWs0, YWn0, XE0, XE1, TOPF, ends=(False, False), outer=1, hide=((0, YWs0, YWs1),))
# interior partitions: robe west wall (bedroom face rakes higher south of the north wall), robe south wall, bath north wall
pwall('B_wall_robe_w', 'y', YWs1, YWn0, XA, XA1, lambda y: wall_top(y) if y <= YN else SPR, kinks=(YN,), ends=(False, False), hide=((0, YN, YNo),))
pwall('B_wall_robe_s', 'x', XA, XE0, YWs0, YWs1, lambda x: max(ceil_z(YWs0), wir_z(x)), kinks=(XA1, XWC), openings=[WIRO], ends=(True, False), hide=((1, XA, XA1),))
pwall('B_wall_bath_n', 'x', XB, XE1, YB - 0.12, YB, lambda x: ceil_z(YB - 0.12), ends=(True, False), outer=0, outer_to=None, hide=((1, XE0, XE1),))

# ----------------------------------------------------------------- floor (cream loop-pile carpet) and raked ceilings
grid_surface('FLOOR_room', [(XW, XA, YS, YN), (XA, XB, YS, YWs0), (XB, XE0, YB, YWs0), (WIRO[0], WIRO[1], YWs0, YWs1),
                           (XA1, XE0, YWs1, YWn0), (XE0, XE1, DOORB[0], DOORB[1])], lambda x, y: F, 'M_LoopCarpet', 'LM_M_SHELL', (0, 0, 1))
grid_surface('CEIL_room', [(XW, XB, YS, YR), (XW, XA, YR, YN), (XA, XB, YR, YWs0), (XB, XE0, YB, YWs0)], lambda x, y: F + ceil_z(y),
             'M_Ceiling', 'LM_M_SHELL', (0, 0, -1), ys=(YR,))
grid_surface('CEIL_robe', [(XA1, XE0, YWs1, YWn0)], lambda x, y: F + wir_z(x), 'M_Ceiling', 'LM_M_SHELL', (0, 0, -1), xs=(XWC,))
# skirting (white, 120)
SK = 0.12
for nm, a in (('s', (XW, XB, YS, YS + 0.016)), ('n', (XW, XA, YN - 0.016, YN)), ('w', (XW, XW + 0.016, YS + 0.016, YN - 0.016)),
              ('rw', (XA - 0.016, XA, YWs0 - 0.016, YN - 0.016)), ('rs1', (XA, WIRO[0], YWs0 - 0.016, YWs0)), ('rs2', (WIRO[1], XB - 0.016, YWs0 - 0.016, YWs0)),
              ('bw', (XB - 0.016, XB, YS + 0.016, YB + 0.016)), ('bn', (XB, XE0, YB, YB + 0.016))):
    box(f'B_sk_{nm}', a[0], a[1], a[2], a[3], F, F + SK, 'M_Trim', 'LM_M_SHELL', skip=('nz',))

# ----------------------------------------------------------------- windows (white frames, sash bars like the retreat's)
window('W_S_W07', 'x', *W07[:2], *W07[2:], YSo, YS, mull=(1.198, 2.698, 1.948),
       lites=[(W07[0] + 0.045, 1.198, 2, 3), (2.698, W07[1] - 0.045, 2, 3)])
window('W_S_EW18', 'x', *EW18[:2], *EW18[2:], YSo, YS, mull=(5.38,), lites=[(EW18[0] + 0.045, 5.38, 2, 2), (5.38, EW18[1] - 0.045, 2, 2)])
window('W_N_W04', 'x', *W04[:2], *W04[2:], YNo, YN)
window('W_N_W05', 'x', *W05[:2], *W05[2:], YNo, YN)
window('W_W_W08', 'y', *W08[:2], *W08[2:], XWo, XW, mull=(2.446,))
window('W_N_W06', 'x', *W06[:2], *W06[2:], YWn1, YWn0)

# ----------------------------------------------------------------- doors
# bedroom door from the landing: open, against the robe's south wall (hinged at the robe's corner)
box('W_E_jamb_s', XE0, XE1, DOORB[0], DOORB[0] + 0.02, F, F + DOORB[3] - 0.02, 'M_Trim', 'NOLM')
box('W_E_jamb_n', XE0, XE1, DOORB[1] - 0.02, DOORB[1], F, F + DOORB[3] - 0.02, 'M_Trim', 'NOLM')
box('W_E_jamb_t', XE0, XE1, DOORB[0], DOORB[1], F + DOORB[3] - 0.02, F + DOORB[3], 'M_Trim', 'NOLM')
for nm, a in (('s', (DOORB[0] - 0.09, DOORB[0])), ('t', (DOORB[0] - 0.09, DOORB[1]))):
    zt = (0, DOORB[3]) if nm == 's' else (DOORB[3], DOORB[3] + 0.09)
    box(f'W_E_arch_{nm}', XE0 - 0.02, XE0, a[0], a[1], F + zt[0], F + zt[1], 'M_Trim', 'NOLM')
door_leaf('B_door_', XE0 - 0.82, XE0, DOORB[1] - 0.051, knob_at_A=True, sgn=1)
for z in (0.25, 1.06, 1.86):
    cyl(f'B_door_hinge{int(z * 100)}', XE0 - 0.004, DOORB[1] - 0.004, F + z - 0.05, F + z + 0.05, 0.007, 'M_BlackMetal', seg=12)
rotate_about([o for o in bpy.data.objects if o.name.startswith('B_door_')], XE0, DOORB[1], 8)
# robe: cavity slider pocketed to the east, its edge and flush pull showing; white lining and architraves on the passage side
box('B_robe_jamb_w', WIRO[0], WIRO[0] + 0.02, YWs0, YWs1, F, F + WIRO[3] - 0.02, 'M_Trim', 'NOLM')
box('B_robe_jamb_t', WIRO[0], WIRO[1], YWs0, YWs1, F + WIRO[3] - 0.02, F + WIRO[3], 'M_Trim', 'NOLM')
box('B_robe_slider', WIRO[1] - 0.04, WIRO[1], YWs0 + 0.04, YWs0 + 0.075, F + 0.01, F + WIRO[3] - 0.02, 'M_DoorPaint', 'NOLM')
box('B_robe_pull', WIRO[1] - 0.042, WIRO[1] - 0.038, YWs0 + 0.05, YWs0 + 0.065, F + 0.95, F + 1.10, 'M_Brass', 'NOLM')
for nm, a in (('w', (WIRO[0] - 0.09, WIRO[0])), ('e', (WIRO[1], WIRO[1] + 0.09)), ('t', (WIRO[0] - 0.09, WIRO[1] + 0.09))):
    zt = (0, WIRO[3]) if nm != 't' else (WIRO[3], WIRO[3] + 0.09)
    box(f'B_robe_arch_{nm}', a[0], a[1], YWs0 - 0.02, YWs0, F + zt[0], F + zt[1], 'M_Trim', 'NOLM')

# ----------------------------------------------------------------- walk-in robe fit-out: open white joinery, brass rails
# Both runs (600 deep) go the full length, entrance wall to window wall. Each has a bank of drawers with shelves over it
# (nearest the entrance) and double hanging; the left (west) run starts with a full-length mirror bay by the entrance.
RD, J = 0.60, 0.019
RY0, RY1 = YWs1, YWn0
def robe_run(side, x0, x1, bays):
    s_ = 1 if side == 'w' else -1                       # out of the robe run, towards the walkway
    xf, xb = (x1, x0) if side == 'w' else (x0, x1)      # front face / back (wall) face
    for k, y0 in enumerate((RY0, RY1 - J)):
        box(f'B_rb{side}_end{k}', x0, x1, y0, y0 + J, F, F + 1.975, 'M_Joinery', 'LM_M_FIT')
    box(f'B_rb{side}_top', x0, x1, RY0 + J, RY1 - J, F + 1.95, F + 1.975, 'M_Joinery', 'LM_M_FIT')
    kx0, kx1 = min(xb, xf - s_ * 0.05), max(xb, xf - s_ * 0.05)   # plinth, set back 50; one per bay (none under the drawers' base)
    rx, y = (x0 + x1) / 2, RY0 + J
    for i, (kind, L) in enumerate(bays):
        last = i == len(bays) - 1
        ya, yb = y, (RY1 - J if last else y + L)
        if not last: box(f'B_rb{side}_div{i}', x0, x1, yb, yb + J, F, F + 1.95, 'M_Joinery', 'LM_M_FIT', skip=('nz',))
        box(f'B_rb{side}_kick{i}', kx0, kx1, ya, yb, F, F + 0.10, 'M_Joinery', 'LM_M_FIT', skip=('nz', 'pz') if kind == 'drawers' else ('nz',))
        if kind == 'mirror':      # full-length mirror on the back of the bay, facing the walkway, white frame
            box(f'B_rb{side}_mframe', min(xb, xb + s_ * 0.012), max(xb, xb + s_ * 0.012), ya + 0.03, yb - 0.03, F + 0.14, F + 1.90, 'M_Joinery', 'NOLM')
            box(f'B_rb{side}_mirror', min(xb + s_ * 0.012, xb + s_ * 0.016), max(xb + s_ * 0.012, xb + s_ * 0.016), ya + 0.055, yb - 0.055, F + 0.165, F + 1.875, 'M_Mirror', 'NOLM')
        elif kind == 'drawers':   # four drawers, a bench top and two shelves above
            fr0, fr1 = sorted((xf, xf - s_ * 0.02))
            box(f'B_rb{side}_drawers', min(xb, xf - s_ * 0.02), max(xb, xf - s_ * 0.02), ya, yb, F + 0.10, F + 0.86, 'M_Joinery', 'LM_M_FIT',
                skip=('px', 'nz') if side == 'w' else ('nx', 'nz'))
            ymid = (ya + yb) / 2
            for k in range(4):
                z0 = 0.10 + k * 0.19
                box(f'B_rb{side}_dr{k}', fr0, fr1, ya + 0.003, yb - 0.003, F + z0 + 0.003, F + z0 + 0.187, 'M_Joinery', 'LM_M_FIT')
                ycyl(f'B_rb{side}_h{k}', ymid - 0.12, ymid + 0.12, xf + s_ * 0.012, F + z0 + 0.15, 0.006, 'M_Brass', seg=12)
                for py in (ymid - 0.10, ymid + 0.10):
                    xcyl(f'B_rb{side}_hp{k}{int(py * 1000)}', min(xf, xf + s_ * 0.012), max(xf, xf + s_ * 0.012), py, F + z0 + 0.15, 0.004, 'M_Brass', seg=8)
            box(f'B_rb{side}_bench', x0, x1, ya, yb, F + 0.86, F + 0.885, 'M_Joinery', 'LM_M_FIT')
            for z in (1.25, 1.60):
                box(f'B_rb{side}_shelf{int(z * 100)}', x0, x1, ya, yb, F + z, F + z + 0.02, 'M_Joinery', 'LM_M_FIT')
        else:                     # double hanging
            box(f'B_rb{side}_mid{i}', x0, x1, ya, yb, F + 1.02, F + 1.04, 'M_Joinery', 'LM_M_FIT')
            ycyl(f'B_rb{side}_rail{i}a', ya, yb, rx, F + 0.95, 0.012, 'M_Brass', seg=16)
            ycyl(f'B_rb{side}_rail{i}b', ya, yb, rx, F + 1.88, 0.012, 'M_Brass', seg=16)
        y = yb + J
robe_run('w', XA1, XA1 + RD, [('mirror', 0.55), ('drawers', 1.0), ('hang', 0)])
robe_run('e', XE0 - RD, XE0, [('drawers', 1.0), ('hang', 0)])

# ----------------------------------------------------------------- bed (queen 1,530 x 2,030) in honey timber like the owner's photo: square
# posts, slatted bedhead, low footboard; matching three-drawer bedside tables and small cream lamps. Bedding as before.
BX = (W04[1] + W05[0]) / 2                 # centred between the two high windows
BW, BL = 1.53, 2.03
HB0 = YN - 0.085                           # mattress head end / inside face of the bedhead
bx0, bx1, by0, by1 = BX - BW / 2, BX + BW / 2, HB0 - BL, HB0
P_ = 0.07                                  # post size
px0, px1 = bx0 - 0.05, bx1 + 0.05          # outside faces of the posts
for k, (xa, ya, top) in enumerate(((px0, HB0, 1.25), (px1 - P_, HB0, 1.25), (px0, by0 - P_, 0.52), (px1 - P_, by0 - P_, 0.52))):
    add_bevel(box(f'B_bed_post{k}', xa, xa + P_, ya, ya + P_, F, F + top, 'M_Pine', 'LM_M_FIT'), 0.006, 2)
for k, xa in enumerate((px0 + 0.015, px1 - 0.045)):          # side rails
    box(f'B_bed_rail{k}', xa, xa + 0.03, by0, HB0, F + 0.24, F + 0.42, 'M_Pine', 'LM_M_FIT')
hy0, hy1 = HB0 + 0.015, HB0 + 0.055                           # bedhead: top and bottom rails with vertical slats
box('B_bed_head_top', px0 + P_, px1 - P_, hy0 - 0.005, hy1 + 0.005, F + 1.13, F + 1.21, 'M_Pine', 'LM_M_FIT')
box('B_bed_head_bot', px0 + P_, px1 - P_, hy0, hy1, F + 0.50, F + 0.58, 'M_Pine', 'LM_M_FIT')
NS = 11
for k in range(NS):
    sx = px0 + P_ + (px1 - px0 - 2 * P_) * (k + 0.5) / NS
    box(f'B_bed_slat{k}', sx - 0.02, sx + 0.02, hy0 + 0.01, hy1 - 0.01, F + 0.58, F + 1.13, 'M_Pine', 'LM_M_FIT')
box('B_bed_foot', px0 + P_, px1 - P_, by0 - 0.055, by0 - 0.015, F + 0.28, F + 0.45, 'M_Pine', 'LM_M_FIT')
add_bevel(box('B_bed_matt', bx0, bx1, by0, by1, F + 0.36, F + 0.60, 'M_Linen', 'NOLM'), 0.04, 4)
add_bevel(box('B_bed_quilt', bx0 - 0.03, bx1 + 0.03, by0 - 0.03, by1 - 0.45, F + 0.36, F + 0.635, 'M_Quilt', 'LM_M_FIT'), 0.05, 5)   # ribbed white coverlet
for k, x in enumerate((BX - 0.38, BX + 0.38)):
    add_bevel(box(f'B_pillow{k}', x - 0.35, x + 0.35, by1 - 0.42, by1 - 0.06, F + 0.60, F + 0.74, 'M_Linen', 'NOLM'), 0.06, 5)
    o = add_bevel(box(f'B_euro{k}', x - 0.32, x + 0.32, by1 - 0.26, by1 - 0.12, F + 0.62, F + 1.02, 'M_Quilt', 'NOLM'), 0.06, 5)
    piv = Vector((x, by1 - 0.19, F + 0.62)); o.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-10), 4, 'X') @ Matrix.Translation(-piv) @ o.matrix_world
for k, (x, w, h, m, tilt) in enumerate(((BX - 0.42, 0.46, 0.46, 'M_BoucleCaramel', 8), (BX + 0.02, 0.42, 0.40, 'M_Headboard', -6), (BX + 0.44, 0.46, 0.46, 'M_BoucleCaramel', -10))):
    o = add_bevel(box(f'B_cush{k}', x - w / 2, x + w / 2, by1 - 0.44, by1 - 0.30, F + 0.66, F + 0.66 + h, m, 'NOLM'), 0.07, 5)
    piv = Vector((x, by1 - 0.37, F + 0.66))
    o.matrix_world = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(tilt), 4, 'Y') @ Matrix.Rotation(math.radians(-14), 4, 'X') @ Matrix.Translation(-piv) @ o.matrix_world
# caramel chunky-knit throw across the foot, draped down both sides
TY0, TY1 = by0 + 0.12, by0 + 0.72
tw, tz = 0.03, F + 0.685
outline = [(bx0 - 0.085, F + 0.30), (bx0 - 0.055, F + 0.30), (bx0 - 0.04, tz - tw), (bx1 + 0.04, tz - tw), (bx1 + 0.055, F + 0.30),
           (bx1 + 0.085, F + 0.30), (bx1 + 0.07, tz), (bx0 - 0.07, tz)]
prism_y('B_throw', outline, TY0, TY1, 'M_Throw', 'LM_M_FIT')
# bedside tables: three-drawer chests (450 x 400 x 625) with round wooden knobs; small lamps with cream drum shades
for k, x in enumerate((px0 - 0.27, px1 + 0.27)):
    t0, t1 = YN - 0.42, YN - 0.02
    box(f'B_bst{k}_plinth', x - 0.205, x + 0.205, t0 + 0.03, t1 - 0.01, F, F + 0.06, 'M_Pine', 'LM_M_FIT', skip=('nz',))
    box(f'B_bst{k}_body', x - 0.215, x + 0.215, t0 + 0.018, t1, F + 0.06, F + 0.60, 'M_Pine', 'LM_M_FIT', skip=('ny', 'nz'))
    add_bevel(box(f'B_bst{k}_top', x - 0.225, x + 0.225, t0, t1 + 0.005, F + 0.60, F + 0.625, 'M_Pine', 'LM_M_FIT'), 0.008, 2)
    for d in range(3):
        za, zb = 0.065 + d * 0.178, 0.065 + (d + 1) * 0.178 - 0.006
        box(f'B_bst{k}_dr{d}', x - 0.205, x + 0.205, t0, t0 + 0.018, F + za, F + zb, 'M_Pine', 'LM_M_FIT')
        for kx in (x - 0.105, x + 0.105):
            ycyl(f'B_bst{k}_kn{d}{int(kx * 1000)}', t0 - 0.022, t0, kx, F + (za + zb) / 2, 0.016, 'M_Pine', seg=16)
    cyl(f'B_lamp{k}_base', x, YN - 0.24, F + 0.625, F + 0.77, 0.055, 'M_Ceramic', seg=32)
    cyl(f'B_lamp{k}_stem', x, YN - 0.24, F + 0.77, F + 0.80, 0.009, 'M_Brass', seg=12)
    cyl(f'B_lamp{k}_shade', x, YN - 0.24, F + 0.79, F + 0.95, 0.105, 'M_Shade', seg=40)

# ----------------------------------------------------------------- desk in the corner by the old study window (EW-18), the first thing on
# your left through the bedroom door: light timber desk (1,400 x 600) and chair, an open laptop, a mug and a notebook
DX0, DX1 = XB - 0.02 - 1.40, XB - 0.02
DY0, DY1 = YS + 0.02, YS + 0.62
DZ = F + 0.75
add_bevel(box('B_desk_top', DX0, DX1, DY0, DY1, DZ - 0.03, DZ, 'M_LightWood', 'LM_M_FIT'), 0.004, 2)
for k, (lx, ly) in enumerate(((DX0 + 0.03, DY0 + 0.03), (DX1 - 0.03, DY0 + 0.03), (DX0 + 0.03, DY1 - 0.03), (DX1 - 0.03, DY1 - 0.03))):
    box(f'B_desk_leg{k}', lx - 0.022, lx + 0.022, ly - 0.022, ly + 0.022, F, DZ - 0.03, 'M_LightWood', 'LM_M_FIT')
box('B_desk_apf', DX0 + 0.052, DX1 - 0.052, DY1 - 0.045, DY1 - 0.025, DZ - 0.11, DZ - 0.03, 'M_LightWood', 'LM_M_FIT')
box('B_desk_apb', DX0 + 0.052, DX1 - 0.052, DY0 + 0.025, DY0 + 0.045, DZ - 0.11, DZ - 0.03, 'M_LightWood', 'LM_M_FIT')
for k, ax in enumerate((DX0 + 0.02, DX1 - 0.04)):
    box(f'B_desk_aps{k}', ax, ax + 0.02, DY0 + 0.052, DY1 - 0.052, DZ - 0.11, DZ - 0.03, 'M_LightWood', 'LM_M_FIT')
def place(obs, x, y, deg):
    M = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(deg), 4, 'Z')
    for o in obs: o.matrix_world = M @ o.matrix_world
# timber chair (built facing -Y, i.e. towards the desk and window), pulled out a little and turned slightly
ch = [add_bevel(box('B_chair_seat', -0.215, 0.215, -0.21, 0.21, F + 0.43, F + 0.46, 'M_LightWood', 'NOLM'), 0.006, 2)]
for k, (lx, ly) in enumerate(((-0.19, -0.185), (0.19, -0.185), (-0.19, 0.185), (0.19, 0.185))):
    top = 0.43 if ly < 0 else 0.88
    ch.append(box(f'B_chair_leg{k}', lx - 0.0175, lx + 0.0175, ly - 0.0175, ly + 0.0175, F, F + top, 'M_LightWood', 'NOLM'))
ch.append(box('B_chair_toprail', -0.1725, 0.1725, 0.175, 0.195, F + 0.78, F + 0.86, 'M_LightWood', 'NOLM'))
for k, sx in enumerate((-0.09, 0.0, 0.09)):
    ch.append(box(f'B_chair_slat{k}', sx - 0.02, sx + 0.02, 0.178, 0.192, F + 0.46, F + 0.78, 'M_LightWood', 'NOLM'))
for k, lx in enumerate((-0.19, 0.19)):
    ch.append(box(f'B_chair_rung{k}', lx - 0.012, lx + 0.012, -0.1675, 0.1675, F + 0.15, F + 0.18, 'M_LightWood', 'NOLM'))
place(ch, (DX0 + DX1) / 2 - 0.05, DY1 + 0.26, 7)
# open laptop: base on the desk, lid leaning back towards the window, the screen (a document) facing the chair
LX, LY = (DX0 + DX1) / 2 - 0.05, DY0 + 0.33
box('B_laptop_base', LX - 0.155, LX + 0.155, LY - 0.1075, LY + 0.1075, DZ, DZ + 0.016, 'M_Laptop', 'NOLM')
box('B_laptop_keys', LX - 0.135, LX + 0.135, LY - 0.09, LY + 0.02, DZ + 0.016, DZ + 0.0175, 'M_Kick', 'NOLM')
box('B_laptop_pad', LX - 0.05, LX + 0.05, LY + 0.035, LY + 0.095, DZ + 0.016, DZ + 0.017, 'M_HouseWindow', 'NOLM')
lid = [box('B_laptop_lid', -0.155, 0.155, -0.006, 0.0, 0.0, 0.205, 'M_Laptop', 'NOLM')]
bm = bmesh.new()
for p in ((-0.145, 0.0005, 0.012), (0.145, 0.0005, 0.012), (0.145, 0.0005, 0.195), (-0.145, 0.0005, 0.195)): bm.verts.new(p)
f = bm.faces.new(bm.verts); bm.normal_update()
if f.normal.y < 0: f.normal_flip()
lid.append(mesh_from_bm('B_laptop_screen', bm, 'M_LaptopScreen', 'NOLM', uv=lambda co: ((co.x + 0.145) / 0.29, (co.z - 0.012) / 0.183)))
for o in lid: o.matrix_world = Matrix.Translation((LX, LY - 0.1075, DZ + 0.016)) @ Matrix.Rotation(math.radians(18), 4, 'X') @ o.matrix_world
cyl('B_mug', DX1 - 0.28, DY0 + 0.40, DZ, DZ + 0.095, 0.042, 'M_Ceramic', seg=24)
box('B_mug_handle', DX1 - 0.238, DX1 - 0.222, DY0 + 0.393, DY0 + 0.407, DZ + 0.02, DZ + 0.075, 'M_Ceramic', 'NOLM')
nb = [box('B_notebook', -0.105, 0.105, -0.15, 0.15, DZ, DZ + 0.014, 'M_Kick', 'NOLM')]
place(nb, DX0 + 0.30, DY0 + 0.30, 12)

# white ceiling fan (with light) over the bed, hung from the raked ceiling
FX, FY = BX, 4.10
fc = F + ceil_z(FY); hub = fc - 0.33
cyl('B_fan_canopy', FX, FY, fc - 0.07, fc + 0.03, 0.065, 'M_Fan', seg=24)
cyl('B_fan_rod', FX, FY, hub + 0.08, fc - 0.05, 0.012, 'M_Fan', seg=12)
cyl('B_fan_hub', FX, FY, hub - 0.03, hub + 0.08, 0.10, 'M_Fan', seg=32)
bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.10)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.001], context='VERTS')
bmesh.ops.scale(bm, vec=(1, 1, 0.6), verts=bm.verts); bmesh.ops.translate(bm, vec=(FX, FY, hub - 0.03), verts=bm.verts)
mesh_from_bm('B_fan_light', bm, 'M_Opal', 'NOLM', smooth=True)
for k in range(3):
    o = box(f'B_fan_blade{k}', 0.12, 0.72, -0.065, 0.065, -0.006, 0.006, 'M_Fan', 'NOLM')
    o.matrix_world = Matrix.Translation((FX, FY, hub + 0.02)) @ Matrix.Rotation(math.radians(120 * k + 20), 4, 'Z') @ Matrix.Rotation(math.radians(8), 4, 'X')
# downlights (off) flush with the raked ceiling
for k, (x, y) in enumerate(((0.55, 3.25), (3.30, 3.25), (5.45, 3.35))):
    o = cyl(f'B_dl{k}', 0, 0, -0.006, 0, 0.045, 'M_Downlight', 'NOLM', seg=20)
    o.matrix_world = Matrix.Translation((x, y, F + ceil_z(y) - 0.002)) @ Matrix.Rotation(-math.atan(T15), 4, 'X')
cyl('B_dl_robe', XWC, 6.10, F + WIRP - 0.006, F + WIRP, 0.045, 'M_Downlight', 'NOLM', seg=20)

# ----------------------------------------------------------------- outside: the lower tiled roofs seen from the windows
TILE_Z0, TILE_ZW = 2.88, F + 0.60          # ground-floor eave height / where the roof meets the first-floor walls
quad('ROOF_s', [(XWo - 0.45, -0.73, TILE_Z0), (12.0, -0.73, TILE_Z0), (12.0, YSo, TILE_ZW), (XWo - 0.45, YSo, TILE_ZW)], 'M_RoofTile', 'LM_M_EXT')
quad('ROOF_n', [(XWo - 0.45, YNo, TILE_ZW), (XA, YNo, TILE_ZW), (XA, 9.75, TILE_Z0), (XWo - 0.45, 9.75, TILE_Z0)], 'M_RoofTile', 'LM_M_EXT')
quad('ROOF_n2', [(XA, YWn1, TILE_ZW - (YWn1 - YNo) * (TILE_ZW - TILE_Z0) / (9.75 - YNo)), (XE1 + 1.5, YWn1, TILE_ZW - (YWn1 - YNo) * (TILE_ZW - TILE_Z0) / (9.75 - YNo)),
                 (XE1 + 1.5, 9.75, TILE_Z0), (XA, 9.75, TILE_Z0)], 'M_RoofTile', 'LM_M_EXT')
# landing glimpse through the open bedroom door (carpet, white walls), lit softly
SX1 = 9.0
quad('STUB_floor', [(XE1, YB, F), (SX1, YB, F), (SX1, YWs0, F), (XE1, YWs0, F)], 'M_LoopCarpet', 'LM_M_EXT')
quad('STUB_ceil', [(XE1, YB, F + 2.55), (SX1, YB, F + 2.55), (SX1, YWs0, F + 2.55), (XE1, YWs0, F + 2.55)], 'M_Ceiling', 'LM_M_EXT', up=False)
box('STUB_wall_s', XE1, SX1, YB - 0.12, YB, F, F + 2.55, 'M_Wall', 'LM_M_EXT', skip=('ny', 'nx', 'px', 'pz', 'nz'))
box('STUB_wall_n', XE1, SX1, YWs0, YWs0 + 0.1, F, F + 2.55, 'M_Wall', 'LM_M_EXT', skip=('py', 'nx', 'px', 'pz', 'nz'))
box('STUB_wall_e', SX1, SX1 + 0.1, YB, YWs0, F, F + 2.55, 'M_Wall', 'LM_M_EXT', skip=('px', 'ny', 'py', 'pz', 'nz'))
box('STUB_sk', XE1, SX1, YB, YB + 0.016, F, F + SK, 'M_Trim', 'LM_M_EXT', skip=('nz', 'pz'))
# ----------------------------------------------------------------- the suburb outside (owner: "generic suburban view with some grass and other houses")
# Our backyard runs west to a rear fence at X -18, with side fences at Y -1.5 and 13.3 (as in build.py). Around it:
# single- and two-storey brick and rendered houses with tiled hip roofs, lawns, paling fences and trees. Exported as OUT_
# (hidden in the dollhouse); houses, fences and the deck in LM_M_OUT, the lawn in LM_M_GROUND, trees and windows probe-lit.
GZ = -0.35                                  # garden level
quad('OUT_lawn', [(-48, -48, GZ), (48, -48, GZ), (48, 58, GZ), (-48, 58, GZ)], 'M_Lawn', 'LM_M_GROUND')
box('OUT_deck', XWo - 3.9, XWo, -0.15, 9.17, GZ, -0.05, 'M_Deck', 'LM_M_OUT', skip=('nz',))
def fence(name, x0, x1, y0, y1):
    box(name, x0, x1, y0, y1, GZ, GZ + 1.8, 'M_Fence', 'LM_M_OUT', skip=('nz',))
fence('OUT_fence_s', -18, 16, -1.53, -1.49); fence('OUT_fence_n', -18, 16, 13.28, 13.32)
fence('OUT_fence_w', -18.02, -17.98, -17, 29); fence('OUT_fence_s2', -18, 16, -16.52, -16.48); fence('OUT_fence_n2', -18, 16, 28.28, 28.32)
fence('OUT_fence_r1', -40, -18, 6.98, 7.02); fence('OUT_fence_r2', -40, -18, -9.02, -8.98); fence('OUT_fence_r3', -40, -18, 22.98, 23.02)
def hip_roof(name, X0, X1, Y0, Y1, z, pitch, m):
    W, L = X1 - X0, Y1 - Y0; cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    rz = z + min(W, L) / 2 * math.tan(math.radians(pitch))
    bm = bmesh.new(); A, B, C, D = (bm.verts.new(p) for p in ((X0, Y0, z), (X1, Y0, z), (X1, Y1, z), (X0, Y1, z)))
    if L >= W:
        R0, R1 = bm.verts.new((cx, Y0 + W / 2, rz)), bm.verts.new((cx, Y1 - W / 2, rz))
        fs = [(A, B, R0), (B, C, R1, R0), (C, D, R1), (D, A, R0, R1)]
    else:
        R0, R1 = bm.verts.new((X0 + L / 2, cy, rz)), bm.verts.new((X1 - L / 2, cy, rz))
        fs = [(A, B, R1, R0), (B, C, R1), (C, D, R0, R1), (D, A, R0)]
    for f_ in fs + [(A, D, C, B)]: bm.faces.new(f_)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_from_bm(name, bm, m, 'LM_M_OUT')
def house(name, x0, x1, y0, y1, storeys, wall, roof, pitch=22):
    h = 2.8 if storeys == 1 else 5.7
    box(f'{name}_walls', x0, x1, y0, y1, GZ, GZ + h, wall, 'LM_M_OUT', skip=('nz',))
    hip_roof(f'{name}_roof', x0 - 0.45, x1 + 0.45, y0 - 0.45, y1 + 0.45, GZ + h, pitch, roof)
    for st in range(storeys):                    # windows: white frame, dark glass, every ~3.2 m on every side
        zs = GZ + 0.95 + st * 2.9
        for (a0, a1, t, axis, s_) in ((x0, x1, y0, 'x', -1), (x0, x1, y1, 'x', 1), (y0, y1, x0, 'y', -1), (y0, y1, x1, 'y', 1)):
            n = max(1, int((a1 - a0) / 3.2))
            for k in range(n):
                c = a0 + (a1 - a0) * (k + 0.5) / n
                for nm, (w, z0, z1, d0, d1, m) in (('f', (0.66, zs - 0.05, zs + 1.25, 0.0, 0.025, 'M_Trim')), ('g', (0.6, zs, zs + 1.2, 0.025, 0.032, 'M_HouseWindow'))):
                    ta, tb = sorted((t + s_ * d0, t + s_ * d1))
                    if axis == 'x': box(f'{name}_w{nm}{st}{k}{int(t * 10)}', c - w, c + w, ta, tb, z0, z1, m, 'NOLM')
                    else: box(f'{name}_w{nm}{st}{k}{int(t * 10)}', ta, tb, c - w, c + w, z0, z1, m, 'NOLM')
house('OUT_h_s', 3.5, 16.0, -14.5, -7.0, 1, 'M_Brick', 'M_RoofTile')           # next door, south (towards the street: its lawn is in view)
house('OUT_h_n', -1.0, 12.5, 16.0, 25.0, 2, 'M_Render', 'M_RoofGrey')          # next door, north
house('OUT_h_w1', -33.0, -22.5, -7.5, 5.0, 1, 'M_Brick', 'M_RoofTile')         # over the back fence
house('OUT_h_w2', -34.0, -23.0, 9.0, 21.0, 2, 'M_Render', 'M_RoofGrey')
house('OUT_h_w3', -33.0, -23.0, 25.0, 35.0, 1, 'M_Render', 'M_RoofTile')
house('OUT_h_s2', 1.0, 13.0, -30.0, -20.5, 1, 'M_Render', 'M_RoofTile')
house('OUT_h_s3', -17.0, -6.0, -31.0, -21.0, 1, 'M_Brick', 'M_RoofGrey')
house('OUT_h_n2', 0.0, 12.0, 32.0, 41.0, 1, 'M_Brick', 'M_RoofTile')
house('OUT_h_n3', -18.0, -7.0, 31.0, 41.0, 2, 'M_Render', 'M_RoofTile')
house('OUT_h_w4', -33.0, -22.0, -24.0, -12.0, 1, 'M_Render', 'M_RoofGrey')
import random
rnd = random.Random(7)
def tree(name, x, y, h, r):
    cyl(f'{name}_trunk', x, y, GZ, GZ + h * 0.7, 0.12 + r * 0.03, 'M_Bark', 'NOLM', seg=10)
    for k in range(4):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r * rnd.uniform(0.6, 0.9))
        for v in bm.verts: v.co *= rnd.uniform(0.88, 1.12)
        bmesh.ops.scale(bm, vec=(1, 1, 0.8), verts=bm.verts)
        a = k * 1.7 + rnd.uniform(0, 1); d = r * 0.55 if k else 0
        bmesh.ops.translate(bm, vec=(x + d * math.cos(a), y + d * math.sin(a), GZ + h * (0.62 + 0.12 * (k % 2)) + (0.5 if k == 0 else 0)), verts=bm.verts)
        mesh_from_bm(f'{name}_leaf{k}', bm, 'M_Foliage', 'NOLM', smooth=True)
for k, (x, y, h, r) in enumerate(((-11, 3, 7, 2.2), (-15, 10.5, 9, 2.6), (-12, -9, 8, 2.4), (-10, 21, 7, 2.0), (-26, 7.5, 10, 2.8),
                                  (-40, -10, 12, 3.2), (-42, 18, 11, 3.0), (6, -18, 8, 2.4), (-3, -17.5, 6, 1.8), (20, -9, 9, 2.6),
                                  (-28, -17, 8, 2.2), (4, 29, 9, 2.6), (-14, 28, 7, 2.0))):
    tree(f'OUT_tree{k}', x, y, h, r)

# ----------------------------------------------------------------- apply modifiers, smooth ceramics
dg = bpy.context.evaluated_depsgraph_get()
for ob in list(bpy.data.objects):
    if ob.type == 'MESH' and ob.modifiers:
        ev = ob.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev)
        ob.modifiers.clear(); old = ob.data; ob.data = me
        if old.users == 0: bpy.data.meshes.remove(old)
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.name.startswith(('B_lamp', 'B_fan', 'B_mug', 'B_door_aknob', 'B_door_bknob', 'OUT_tree')):
        for p in ob.data.polygons: p.use_smooth = True

# ----------------------------------------------------------------- join per (group, prefix)
def join(obs, name):
    obs = [o for o in obs if o.type == 'MESH']
    if not obs: return None
    if len(obs) == 1: obs[0].name = name; return obs[0]
    with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, object=obs[0]):
        bpy.ops.object.join()
    obs[0].name = name
    return obs[0]
def key_for(o):
    for p in ('W_N_', 'W_S_', 'W_W_', 'W_E_', 'CEIL_', 'FLOOR_', 'ROOF_', 'STUB_', 'OUT_', 'B_', 'EXT_'):
        if o.name.startswith(p): return p
    return None
GLASSY = ('M_Glass',)
groups = {}
for o in list(bpy.data.objects):
    if o.type != 'MESH': continue
    k = key_for(o)
    if k: groups.setdefault((o.users_collection[0].name, k), []).append(o)
for (g, k), obs in groups.items():
    glass = [o for o in obs if any(ms.material and ms.material.name in GLASSY for ms in o.material_slots)]
    rest = [o for o in obs if o not in glass]
    if rest: join(rest, f'{k}{g}')
    if glass: join(glass, f'{k}GLASS')
for o in bpy.data.objects:   # glass doesn't block bake rays (daylight comes through the frosted window)
    if o.type == 'MESH' and any(ms.material and ms.material.name in GLASSY for ms in o.material_slots):
        o.visible_diffuse = False; o.visible_glossy = False; o.visible_shadow = False; o.visible_transmission = False

# ----------------------------------------------------------------- lightmap UVs
SPEC = arg('spec', 'LM_M_SHELL:2048:128,LM_M_FIT:1024:160,LM_M_EXT:1024:64,LM_M_OUT:1024:48,LM_M_GROUND:512:32')
LM_GROUPS, LM_SAMPLES = {}, {}
for part in SPEC.split(','):
    g, r, sm = part.split(':'); LM_GROUPS[g] = int(r); LM_SAMPLES[g] = int(sm)
def lightmap_uvs(gname):
    obs = [o for o in COLS[gname].objects if o.type == 'MESH']
    for o in obs:
        if 'lightmap' not in o.data.uv_layers: o.data.uv_layers.new(name='lightmap')
        o.data.uv_layers['lightmap'].active = True
        o.data.uv_layers[0].active_render = True
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
    # 12 px gaps between islands; bake_group fills them (one merged object, so one margin pass)
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=12.0 / LM_GROUPS[gname])
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs: o.data.uv_layers[0].active = True
for g in LM_GROUPS: lightmap_uvs(g)

# ----------------------------------------------------------------- world (daylight only: the fan light and downlights are off), bake
def setup_world():
    w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground')
    env = nt.nodes.new('ShaderNodeTexEnvironment'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord')
    env.image = bpy.data.images.load(ROOT + '/assets/hdri/meadow_2k.hdr')
    rot = json.load(open(ROOT + '/out/hdri_rot.json'))['blender_rot_z']
    mp.inputs['Rotation'].default_value[2] = rot
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs['Color'], bg.inputs['Color']); nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    for i, (axis, a, b, z0, z1, pos, s) in enumerate(PORTALS):   # light portals just outside every window, facing in
        L = bpy.data.lights.new(f'portal{i}', 'AREA'); L.shape = 'RECTANGLE'; L.cycles.is_portal = True
        L.size = b - a; L.size_y = z1 - z0
        o = bpy.data.objects.new(f'PORTAL{i}', L); scene.collection.objects.link(o)
        if axis == 'x':
            M = Matrix((Vector((1, 0, 0)), Vector((0, 0, s)), Vector((0, -s, 0)))).transposed().to_4x4()
            M.translation = Vector(((a + b) / 2, pos, (z0 + z1) / 2))
        else:
            M = Matrix((Vector((0, 1, 0)), Vector((0, 0, -s)), Vector((-s, 0, 0)))).transposed().to_4x4()
            M.translation = Vector((pos, (a + b) / 2, (z0 + z1) / 2))
        o.matrix_world = M
    L = bpy.data.lights.new('stublight', 'AREA'); L.shape = 'RECTANGLE'; L.size = 1.2; L.size_y = 0.6   # landing (stair void daylight)
    L.energy = float(arg('stubw', '10')); L.color = (1.0, 0.97, 0.93)
    o = bpy.data.objects.new('STUBLIGHT', L); scene.collection.objects.link(o)
    o.location = ((XE1 + SX1) / 2 + 0.3, (YB + YWs0) / 2, F + 2.53)

def bake_group(gname, res, samples):
    """Bake one lightmap group. Blender fills each baked object's margin on its own, so with several objects in one image the
    margins paint over, or get wiped by, the neighbouring objects' islands (dark / sky-coloured lines along seams). So the
    group is baked from a single temporary merged copy (same lightmap UVs): one object, one margin pass over the atlas."""
    obs = [o for o in COLS[gname].objects if o.type == 'MESH']
    img = bpy.data.images.new(f'LM_{gname}', res, res, float_buffer=True, alpha=False)
    for o in obs:
        for ms in o.material_slots:
            nt = ms.material.node_tree
            n = nt.nodes.get('BAKE_IMG') or nt.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE_IMG'
            n.image = img; nt.nodes.active = n; n.select = True
    dups = []
    for o in obs:
        d = o.copy(); d.data = o.data.copy(); scene.collection.objects.link(d); dups.append(d)
        o.hide_render = True
    with bpy.context.temp_override(active_object=dups[0], selected_editable_objects=dups, object=dups[0]):
        bpy.ops.object.join()
    B = dups[0]; B.data.uv_layers['lightmap'].active = True
    bpy.ops.object.select_all(action='DESELECT'); B.select_set(True); bpy.context.view_layer.objects.active = B
    scene.cycles.samples = samples
    outside = gname in ('LM_M_OUT', 'LM_M_GROUND')      # out in the open: sample the whole sky, not just through the window portals
    for o in bpy.data.objects:
        if o.name.startswith('PORTAL'): o.hide_render = outside
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=16, margin_type='EXTEND', use_clear=True)
    os.makedirs(LMDIR, exist_ok=True)
    img.filepath_raw = f'{LMDIR}/lm_{gname}.exr'; img.file_format = 'OPEN_EXR'; img.save()
    me = B.data; bpy.data.objects.remove(B); bpy.data.meshes.remove(me)
    for o in obs: o.hide_render = False
    print('baked', gname, flush=True)

if BAKE:
    setup_world()
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'
    scene.cycles.max_bounces = 6; scene.cycles.diffuse_bounces = 4; scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4; scene.cycles.use_denoising = False
    scale = float(arg('samplescale', '1'))
    for g in LM_GROUPS:
        bake_group(g, LM_GROUPS[g], max(4, int(LM_SAMPLES[g] * scale)))

# ----------------------------------------------------------------- export (bake-only exterior left out)
for m in bpy.data.materials:
    if m.node_tree and m.node_tree.nodes.get('BAKE_IMG'): m.node_tree.nodes.remove(m.node_tree.nodes['BAKE_IMG'])
meta = {}
for g in ('LM_M_SHELL', 'LM_M_FIT', 'LM_M_EXT', 'LM_M_OUT', 'LM_M_GROUND', 'NOLM'):
    for o in COLS[g].objects: meta[o.name] = g
for o in bpy.data.objects:
    o['lmgroup'] = meta.get(o.name, 'NOLM')
    if o.type == 'LIGHT' or o.name.startswith('EXT_'): o.hide_set(True)
bpy.ops.object.select_all(action='DESELECT')
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_extras=True,
                          export_texcoords=True, export_normals=True, export_lights=False, export_cameras=False,
                          export_image_format='AUTO', export_apply=True, use_visible=True)
print('EXPORTED', OUT, flush=True)