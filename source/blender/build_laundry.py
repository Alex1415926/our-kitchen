# Builds the new bath / laundry (A-05 "BATH/L'DRY", behind the kitchen's east wall), optionally bakes its
# lightmaps with Cycles, and exports a GLB for the web viewer's second room.
# Same coordinates as build.py: X = east, Y = north, Z = up, metres; origin = inside SW corner of the extension.
# Finishes match the owner's existing bathroom: white horizontal wall tiles to the ceiling, grey finger mosaic
# on the shower wall, grey stone floor and tops, timber vanity, brushed brass fittings, arched brass mirror.
# Laundry wall (east), shower to door: toilet (visible cistern), 1,000 bench with a deep laundry tub, washer + dryer tower.
# Shower: towel rail with two towels and a quarter-round mosaic step at the end away from the shower head.
#
#   blender -b --factory-startup -noaudio --python blender/build_laundry.py -- out=.../scene.glb [bake=1]
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, default=None):
    for a in ARGS:
        if a.startswith(name + '='): return a.split('=', 1)[1]
    return default
ROOT = '/home/user/reno3d'
OUT = arg('out', ROOT + '/out/laundry/scene.glb')
BAKE = int(arg('bake', '0'))
LMDIR = ROOT + '/out/laundry'

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'

# ----------------------------------------------------------------- dimensions
H = 3.0                    # ceiling (same as the rest of the ground floor)
X0 = 7.89                  # west inner face (the kitchen's east stud wall is 7.78-7.89)
X1 = X0 + 2.097            # east inner face (wall to bed 3)
Y1 = 3.62                  # north inner face (hall wall, in line with the kitchen return wall)
TW, TE, TN, TS = 0.11, 0.136, 0.11, 0.28   # wall thicknesses (west, east, north, south external brick)
KICK, CARC, TOP, FT, GAP, CABH = 0.15, 0.88, 0.92, 0.019, 0.003, 2.40
DEPTH = 0.60               # east cabinets
WIN = (X0 + 0.05, X0 + 1.22, 1.00, 2.10)   # EW-11, existing 1170 x 1100 window (in the shower), frosted
DOOR = (8.497, 9.363, 2.14)  # wall opening for the 820 x 2,100 door from the living room (jambs inside it)
SHOWER_Y = 1.00            # shower glass line (1,000 deep shower across the full width)
VAN = (1.995, 2.895)       # vanity along the west wall: 900 long, centred on the basin (shortened to give the WC room)
# east (laundry) wall, from the shower to the door: toilet, a 1,000 bench with the laundry tub, then the tower by the door
BENCH = (1.94, 2.94)       # laundry tub (north end, next to the tower) + drawers
STACK = (2.94, Y1)         # washer + dryer tower, beside the door

# ----------------------------------------------------------------- materials (base colours only matter for bounce light;
# the viewer rebuilds every M_ material by name with real textures)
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
mat('M_WallTile', '#f2f2ef', 0.15)
mat('M_Mosaic', '#8c8d89', 0.2)
mat('M_StoneFloor', '#8f8d89', 0.4)
mat('M_GreyStone', '#8f8d89', 0.3)
mat('M_Vanity', '#7a4a2e', 0.45)
mat('M_Ceramic', '#f5f5f3', 0.1)
mat('M_Appliance', '#f2f2f0', 0.25)
mat('M_Cab', '#cfcdc8', 0.45)
mat('M_CabShadow', '#5a5957', 0.6)
mat('M_Kick', '#2c2b2a', 0.6)
mat('M_Wall', '#f1efea', 0.9)
mat('M_WallCut', '#3a3836', 0.9)
mat('M_Ceiling', '#f4f3f0', 0.9)
mat('M_Trim', '#f3f2ee', 0.5)
mat('M_Frame', '#eeeeea', 0.35)
mat('M_Glass', '#ffffff', 0.0, 0.0, 0.15)
mat('M_Frosted', '#ffffff', 0.4, 0.0, 0.5)
mat('M_Brass', '#c9a76a', 0.3, 1.0)
mat('M_Steel', '#c4c4c4', 0.3, 1.0)
mat('M_BlackGlass', '#0b0b0c', 0.05)
mat('M_BlackMetal', '#1b1b1b', 0.4, 0.6)
mat('M_Mirror', '#d8d8d8', 0.02, 1.0)
mat('M_DownlightOn', '#ffffff', 0.4)
mat('M_Brick', '#6e3d2c', 0.9)
mat('M_Soil', '#3a2c22', 1.0)
mat('M_Fence', '#7a6550', 0.85)
mat('M_Towel', '#ecebe7', 1.0)
mat('M_DoorPaint', '#f3f2ee', 0.3)
mat('M_DoorPanel', '#e6e4de', 0.3)
mat('M_FloorLiving', '#bc8a5c', 0.35)

COLS = {}
def col(name):
    if name not in COLS:
        c = bpy.data.collections.new(name); scene.collection.children.link(c); COLS[name] = c
    return COLS[name]
for n in ('LM_L_SHELL', 'LM_L_FIT', 'LM_L_LIV', 'NOLM', 'BAKEONLY'):
    col(n)

# ----------------------------------------------------------------- geometry helpers (as in build.py)
QUADS = {'nx': [(0,0,0),(0,0,1),(0,1,1),(0,1,0)], 'px': [(1,0,0),(1,1,0),(1,1,1),(1,0,1)],
         'ny': [(0,0,0),(1,0,0),(1,0,1),(0,0,1)], 'py': [(0,1,0),(0,1,1),(1,1,1),(1,1,0)],
         'nz': [(0,0,0),(0,1,0),(1,1,0),(1,0,0)], 'pz': [(0,0,1),(1,0,1),(1,1,1),(0,1,1)]}
def box(name, x0, x1, y0, y1, z0, z1, m, group='LM_L_FIT', skip=(), facemats=None, bevel=0.0, seg=2):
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

# cabinet fronts (as build.py): facing +-X along the east / west walls
def fronts_x(prefix, y0, y1, x_face, s, z0, z1, rows, m, handle='h', group='LM_L_FIT', hlen=0.32, hpos='top', hside=1):
    xo = x_face + s * FT
    n = len(rows); zs = [z1]
    for r_ in rows: zs.append(zs[-1] - (z1 - z0) * r_)
    for i in range(n):
        za, zb = zs[i + 1] + GAP / 2, zs[i] - GAP / 2
        box(f'{prefix}_{i}', x_face, xo, y0 + GAP / 2, y1 - GAP / 2, za, zb, m, group, bevel=0.0015, seg=1)
        if handle == 'h':
            hz = za + 0.06 if hpos == 'bottom' else (zb - 0.045 if n > 1 else zb - 0.06)
            cy = (y0 + y1) / 2; L = min(hlen, (y1 - y0) * 0.6)
            ycyl(f'{prefix}_hd{i}', cy - L / 2, cy + L / 2, xo + s * 0.025, hz, 0.006, 'M_Brass', seg=12)
            for py in (cy - L / 2 + 0.02, cy + L / 2 - 0.02):
                xcyl(f'{prefix}_hp{i}{int(py * 1000)}', min(xo, xo + s * 0.025), max(xo, xo + s * 0.025), py, hz, 0.004, 'M_Brass', seg=8)
        elif handle == 'v':
            L = min(0.9, (zb - za) * 0.5)
            hy = y1 - 0.06 if hside > 0 else y0 + 0.06
            hz0 = (za + zb) / 2 - L / 2
            cyl(f'{prefix}_hd{i}', xo + s * 0.025, hy, hz0, hz0 + L, 0.007, 'M_Brass', seg=12)
            for pz in (hz0 + 0.03, hz0 + L - 0.03):
                xcyl(f'{prefix}_hp{i}{int(pz * 1000)}', min(xo, xo + s * 0.025), max(xo, xo + s * 0.025), hy, pz, 0.005, 'M_Brass', seg=8)

# ----------------------------------------------------------------- shell
# floor and ceiling run under / over the walls so the room is light-tight for the bake
box('FLOOR_room', X0 - TW, X1 + TE, -TS, Y1 + TN, -0.05, 0, 'M_StoneFloor', 'LM_L_SHELL', skip=('nz', 'nx', 'px', 'ny', 'py'))
box('CEIL_room', X0 - TW, X1 + TE, -TS, Y1 + TN, H, H + 0.05, 'M_Ceiling', 'LM_L_SHELL', skip=('pz', 'nx', 'px', 'ny', 'py'))
CUT = 'M_WallCut'
# west (kitchen side) and east (bed 3 side): white tile
box('W_W_wall', X0 - TW, X0, -TS, Y1 + TN, 0, H, 'M_WallTile', 'LM_L_SHELL', facemats={'nx': 'M_Wall', 'pz': CUT, 'nz': CUT, 'ny': 'M_Wall', 'py': 'M_Wall'})
box('W_E_wall', X1, X1 + TE, -TS, Y1 + TN, 0, H, 'M_WallTile', 'LM_L_SHELL', facemats={'px': 'M_Wall', 'pz': CUT, 'nz': CUT, 'ny': 'M_Wall', 'py': 'M_Wall'})
# south (external brick): grey finger mosaic across the whole shower wall, white-tiled window reveal
def swall(name, a, b, z0, z1, top=CUT, bottom=CUT):
    return box(name, a, b, -TS, 0, z0, z1, 'M_Mosaic', 'LM_L_SHELL',
               facemats={'ny': 'M_Brick', 'pz': top, 'nz': bottom, 'nx': 'M_WallTile', 'px': 'M_WallTile'})
swall('W_S_p0', X0, WIN[0], 0, H)
swall('W_S_sill', WIN[0], WIN[1], 0, WIN[2], top='M_WallTile')
swall('W_S_head', WIN[0], WIN[1], WIN[3], H, bottom='M_WallTile')
swall('W_S_p1', WIN[1], X1, 0, H)
# north (hall): white tile, door opening
def nwall(name, a, b, z0, z1, bottom=CUT):
    return box(name, a, b, Y1, Y1 + TN, z0, z1, 'M_WallTile', 'LM_L_SHELL',
               facemats={'py': 'M_Wall', 'pz': CUT, 'nz': bottom, 'nx': 'M_Trim', 'px': 'M_Trim'})
nwall('W_N_p0', X0, DOOR[0], 0, H)
nwall('W_N_head', DOOR[0], DOOR[1], DOOR[2], H, bottom='M_Trim')
nwall('W_N_p1', DOOR[1], X1, 0, H)
# cove cornice (like the existing house)
CN = 0.09
for nm, a in (('W_W_cor', (X0, X0 + 0.06, 0, Y1)), ('W_E_cor', (X1 - 0.06, X1, 0, Y1)),
              ('W_S_cor', (X0, X1, 0, 0.06)), ('W_N_cor', (X0, X1, Y1 - 0.06, Y1))):
    box(nm, a[0], a[1], a[2], a[3], H - CN, H, 'M_Trim', 'LM_L_SHELL', skip=('pz', 'nz'))

# window EW-11: white frame, 2 x 2 panes, obscure (frosted) glass
fw, fd = 0.045, 0.06; yc = -TS + 0.07
wa, wb, wz0, wz1 = WIN
for nm, a in (('fl', (wa, wa + fw, wz0, wz1)), ('fr', (wb - fw, wb, wz0, wz1)), ('ft', (wa, wb, wz1 - fw, wz1)), ('fb', (wa, wb, wz0, wz0 + fw)),
              ('mv', ((wa + wb) / 2 - fw / 2, (wa + wb) / 2 + fw / 2, wz0, wz1)), ('mh', (wa, wb, (wz0 + wz1) / 2 - fw / 2, (wz0 + wz1) / 2 + fw / 2))):
    box(f'W_S_win_{nm}', a[0], a[1], yc - fd / 2, yc + fd / 2, a[2], a[3], 'M_Frame', 'NOLM')
box('W_S_win_glass', wa + fw, wb - fw, yc - 0.004, yc + 0.004, wz0 + fw, wz1 - fw, 'M_Frosted', 'NOLM')
PORTAL = (wa, wb, wz0, wz1, -TS - 0.05)

# door from the living room, swinging into the laundry: an 820 x 2,100 white-painted 1930s "1 over 3" door (one tall
# panel over a wide lock rail, three tall narrow panels below) with an antique dark-bronze knob on a long backplate.
# Built twice as separate parts with their origin on the hinge axis, so the viewer can swing them and offer both hands:
# DOOR_L is hinged on the vanity (west) side, DOOR_R on the washer (east) side. Both are invisible to the bake rays: the
# room is baked with the doorway open (the closed door is lit by the reflection probe).
DA, DB, DH = DOOR
JT = 0.02                                                       # jamb lining
box('W_N_jamb_l', DA, DA + JT, Y1, Y1 + TN, 0, DH, 'M_Trim', 'NOLM')
box('W_N_jamb_r', DB - JT, DB, Y1, Y1 + TN, 0, DH, 'M_Trim', 'NOLM')
box('W_N_jamb_t', DA, DB, Y1, Y1 + TN, DH - JT, DH, 'M_Trim', 'NOLM')
AW = 0.09                                                       # architraves on the living-room side (none in the tiled room)
for nm, a in (('l', (DA - AW, DA, 0, DH + AW)), ('r', (DB, DB + AW, 0, DH + AW)), ('t', (DA - AW, DB + AW, DH, DH + AW))):
    box(f'W_N_arch_{nm}', a[0], a[1], Y1 + TN, Y1 + TN + 0.02, a[2], a[3], 'M_Trim', 'NOLM')
LW, LH = 0.82, 2.10
LA = (DA + DB) / 2 - LW / 2; LB = LA + LW; LZ0 = 0.01; LZ1 = LZ0 + LH
DF = Y1 + 0.004                                                 # laundry face of the leaf; the hinge axis is on this face
DC0, DC1 = DF + 0.008, DF + 0.043                               # 35 core (panels) between 8 mm raised frames
DOOR_HINGE = {'L': (LA, DF), 'R': (LB, DF)}
def door_leaf(side):
    p = f'DOOR_{side}_'
    box(p + 'core', LA, LB, DC0, DC1, LZ0, LZ1, 'M_DoorPanel', 'NOLM')   # the recessed panels (a touch deeper white so they read)
    ST, TR, LR0, LR1, BR, MU = 0.11, 0.12, 1.08, 1.26, 0.20, 0.08   # stiles, top rail, lock rail, bottom rail, muntins
    xi0, xi1 = LA + ST, LB - ST
    pw = (xi1 - xi0 - 2 * MU) / 3
    frame = [('stl', LA, LA + ST, LZ0, LZ1), ('str', LB - ST, LB, LZ0, LZ1), ('tr', xi0, xi1, LZ1 - TR, LZ1),
             ('lr', xi0, xi1, LR0, LR1), ('br', xi0, xi1, LZ0, LZ0 + BR)] + \
            [(f'mu{k}', xi0 + pw * (k + 1) + MU * k, xi0 + pw * (k + 1) + MU * (k + 1), LZ0 + BR, LR0) for k in range(2)]
    panels = [(xi0, xi1, LR1, LZ1 - TR)] + [(xi0 + k * (pw + MU), xi0 + k * (pw + MU) + pw, LZ0 + BR, LR0) for k in range(3)]
    for tag, fy0, fy1, by0, by1 in (('a', DF, DC0, DC0 - 0.005, DC0), ('b', DC1, DC1 + 0.008, DC1, DC1 + 0.005)):
        for (nm, x0, x1, z0, z1) in frame:                      # raised stiles / rails, both faces
            box(f'{p}{tag}{nm}', x0, x1, fy0, fy1, z0, z1, 'M_DoorPaint', 'NOLM')
        for k, (x0, x1, z0, z1) in enumerate(panels):           # small bead moulding round each panel
            for nm, (bx0, bx1, bz0, bz1) in (('l', (x0, x0 + 0.012, z0, z1)), ('r', (x1 - 0.012, x1, z0, z1)),
                                             ('b', (x0, x1, z0, z0 + 0.012)), ('t', (x0, x1, z1 - 0.012, z1))):
                box(f'{p}{tag}bead{k}{nm}', bx0, bx1, by0, by1, bz0, bz1, 'M_DoorPaint', 'NOLM')
    kx = LB - 0.065 if side == 'L' else LA + 0.065               # knob on the latch edge, both faces
    for tag, yface, sgn in (('a', DF - 0.006, -1), ('b', DC1 + 0.014, 1)):
        box(f'{p}{tag}plate', kx - 0.024, kx + 0.024, min(yface, yface - sgn * 0.006), max(yface, yface - sgn * 0.006), 0.93, 1.15, 'M_BlackMetal', 'NOLM')
        ycyl(f'{p}{tag}stem', min(yface, yface + sgn * 0.05), max(yface, yface + sgn * 0.05), kx, 1.07, 0.008, 'M_BlackMetal', seg=12)
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=12, radius=0.028)
        bmesh.ops.scale(bm, vec=(1, 0.8, 1), verts=bm.verts); bmesh.ops.translate(bm, vec=(kx, yface + sgn * 0.065, 1.07), verts=bm.verts)
        mesh_from_bm(f'{p}{tag}knob', bm, 'M_BlackMetal', 'NOLM', smooth=True)
        box(f'{p}{tag}keyhole', kx - 0.004, kx + 0.004, min(yface, yface + sgn * 0.001), max(yface, yface + sgn * 0.001), 0.97, 0.995, 'M_Kick', 'NOLM')
    hx = LA if side == 'L' else LB                              # three dark-bronze hinges
    for z in (0.25, 1.06, 1.86):
        cyl(f'{p}hinge{int(z * 100)}', hx, DF, z - 0.05, z + 0.05, 0.007, 'M_BlackMetal', seg=12)
door_leaf('L'); door_leaf('R')

# living room glimpse beyond the door (existing floorboards, white walls, skirting, cornice), lit by a soft ceiling panel
# standing in for its windows. Hidden in the dollhouse by the viewer.
LIVX0, LIVX1, LIVY0, LIVY1 = 8.26, 11.5, Y1 + TN, 6.5           # inside faces (x 8.26 = the stair / family-room wall)
box('LIVX_floor', LIVX0 - 0.1, LIVX1 + 0.1, LIVY0, LIVY1 + 0.1, -0.05, 0, 'M_FloorLiving', 'LM_L_LIV', skip=('nz', 'nx', 'px', 'ny', 'py'))
box('LIVX_ceil', LIVX0 - 0.1, LIVX1 + 0.1, LIVY0, LIVY1 + 0.1, H, H + 0.05, 'M_Ceiling', 'LM_L_LIV', skip=('pz', 'nx', 'px', 'ny', 'py'))
box('LIVX_wall_w', LIVX0 - 0.1, LIVX0, Y1, LIVY1 + 0.1, 0, H, 'M_Wall', 'LM_L_LIV', skip=('nx', 'ny', 'py', 'pz', 'nz'))
box('LIVX_wall_e', LIVX1, LIVX1 + 0.1, Y1, LIVY1 + 0.1, 0, H, 'M_Wall', 'LM_L_LIV', skip=('px', 'ny', 'py', 'pz', 'nz'))
box('LIVX_wall_n', LIVX0, LIVX1, LIVY1, LIVY1 + 0.1, 0, H, 'M_Wall', 'LM_L_LIV', skip=('py', 'nx', 'px', 'pz', 'nz'))
box('LIVX_wall_s', X1 + TE, LIVX1, Y1, Y1 + TN, 0, H, 'M_Wall', 'LM_L_LIV', skip=('ny', 'nx', 'px', 'pz', 'nz'))
for nm, a in (('n', (LIVX0, LIVX1, LIVY1 - 0.018, LIVY1)), ('w', (LIVX0, LIVX0 + 0.018, LIVY0, LIVY1)), ('e', (LIVX1 - 0.018, LIVX1, LIVY0, LIVY1)),
              ('s1', (LIVX0, DA - AW, LIVY0, LIVY0 + 0.018)), ('s2', (DB + AW, LIVX1, LIVY0, LIVY0 + 0.018))):
    box(f'LIVX_sk_{nm}', a[0], a[1], a[2], a[3], 0, 0.20, 'M_Trim', 'LM_L_LIV', skip=('nz', 'pz'))
for nm, a in (('n', (LIVX0, LIVX1, LIVY1 - 0.06, LIVY1)), ('w', (LIVX0, LIVX0 + 0.06, LIVY0, LIVY1)), ('e', (LIVX1 - 0.06, LIVX1, LIVY0, LIVY1)),
              ('s', (LIVX0, LIVX1, LIVY0, LIVY0 + 0.06))):
    box(f'LIVX_cor_{nm}', a[0], a[1], a[2], a[3], H - CN, H, 'M_Trim', 'LM_L_LIV', skip=('pz', 'nz'))

# ceiling: three downlights (on) and an exhaust fan
CX = (X0 + X1) / 2
DL = [(CX, 0.50), (CX, 2.05), (CX, 3.10)]
for i, (x, y) in enumerate(DL):
    cyl(f'CEIL_dl{i}', x, y, H - 0.006, H, 0.045, 'M_DownlightOn', 'NOLM', seg=20)
    cyl(f'CEIL_dlr{i}', x, y, H - 0.004, H, 0.055, 'M_Trim', 'NOLM', seg=20)
cyl('CEIL_fan', CX, 1.30, H - 0.012, H, 0.13, 'M_Trim', 'NOLM', seg=32)
cyl('CEIL_fan_grille', CX, 1.30, H - 0.0135, H - 0.012, 0.105, 'M_Kick', 'NOLM', seg=32)
cyl('CEIL_fan_centre', CX, 1.30, H - 0.015, H - 0.0135, 0.07, 'M_Trim', 'NOLM', seg=32)

# ----------------------------------------------------------------- shower: 1,000 deep across the full width, walk-in
# frameless fixed glass both sides with a 640 opening; brass rain head on a wall arm + wall mixer (west wall)
GL0, GL1 = X0 + 0.86, X0 + 1.50
box('L_glassW', X0 + 0.004, GL0, SHOWER_Y - 0.005, SHOWER_Y + 0.005, 0.01, 2.00, 'M_Glass', 'NOLM')
box('L_glassE', GL1, X1 - 0.004, SHOWER_Y - 0.005, SHOWER_Y + 0.005, 0.01, 2.00, 'M_Glass', 'NOLM')
for nm, x in (('w', GL0 - 0.06), ('e', GL1 + 0.06)):     # brass stabiliser bars to the back wall
    ycyl(f'L_stab{nm}', 0.0, SHOWER_Y, x, 1.985, 0.008, 'M_Brass', seg=12)
for nm, x0, x1 in (('w1', X0 + 0.06, X0 + 0.12), ('w2', GL0 - 0.16, GL0 - 0.10), ('e1', GL1 + 0.10, GL1 + 0.16), ('e2', X1 - 0.12, X1 - 0.06)):
    box(f'L_clamp{nm}', x0, x1, SHOWER_Y - 0.012, SHOWER_Y + 0.012, 0.0, 0.03, 'M_Brass', 'NOLM')
SHY = 0.50
xcyl('L_sh_arm', X0, X0 + 0.40, SHY, 2.20, 0.011, 'M_Brass', seg=16)
xcyl('L_sh_flange', X0, X0 + 0.012, SHY, 2.20, 0.032, 'M_Brass', seg=24)
cyl('L_sh_drop', X0 + 0.40, SHY, 2.165, 2.20, 0.011, 'M_Brass', seg=16)
cyl('L_sh_head', X0 + 0.40, SHY, 2.150, 2.165, 0.125, 'M_Brass', seg=48)
xcyl('L_mix_plate', X0, X0 + 0.010, SHY, 1.05, 0.065, 'M_Brass', seg=32)
xcyl('L_mix_body', X0 + 0.010, X0 + 0.040, SHY, 1.05, 0.026, 'M_Brass', seg=24)
ycyl('L_mix_lever', SHY, SHY + 0.09, X0 + 0.035, 1.05, 0.006, 'M_Brass', seg=12)
box('L_waste', X0 + 0.43, X0 + 0.53, 0.45, 0.55, 0.0, 0.002, 'M_Brass', 'NOLM')
# far (east) end of the shower, away from the head: brass towel rail with two striped towels, and a quarter-round
# step / seat in the corner, clad in the grey mosaic with a grey stone top (like the step in the existing bathroom)
RX, RZ, RY0, RY1 = X1 - 0.10, 1.30, 0.20, 0.90          # rail: 100 off the wall, 1,300 high, 700 long
ycyl('L_rail_bar', RY0, RY1, RX, RZ, 0.011, 'M_Brass', seg=16)
for y in (RY0 + 0.04, RY1 - 0.04):
    xcyl(f'L_rail_post{int(y*100)}', RX, X1, y, RZ, 0.009, 'M_Brass', seg=12)
    xcyl(f'L_rail_flange{int(y*100)}', X1 - 0.012, X1, y, RZ, 0.028, 'M_Brass', seg=24)
def towel(name, y0, y1, front, back, t=0.012, ru=0.019, n=10):
    """Towel folded over the rail: U-shaped profile (front leg towards the room, back leg towards the wall)."""
    ro, ri = ru + t / 2, ru - t / 2
    arc = lambda r, a0, a1: [(RX + r * math.cos(a0 + (a1 - a0) * i / n), RZ + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    out = [(RX - ro, RZ - front)] + arc(ro, math.pi, 0) + [(RX + ro, RZ - back)]
    inn = [(RX + ri, RZ - back)] + arc(ri, 0, math.pi) + [(RX - ri, RZ - front)]
    return prism_y(name, out + inn, y0, y1, 'M_Towel', 'LM_L_FIT')
towel('L_towel_a', RY0 + 0.03, RY0 + 0.33, front=0.50, back=0.42)
towel('L_towel_b', RY1 - 0.33, RY1 - 0.03, front=0.44, back=0.50)
SR, SH = 0.42, 0.42                                       # step radius / height (+ 30 stone top)
def quarter(z0, z1, r, cap):
    bm = bmesh.new(); n = 24
    a = [math.pi / 2 + (math.pi / 2) * i / n for i in range(n + 1)]       # 90..180 degrees about the SE corner
    lo = [bm.verts.new((X1 + r * math.cos(t), r * math.sin(t), z0)) for t in a]
    hi = [bm.verts.new((X1 + r * math.cos(t), r * math.sin(t), z1)) for t in a]
    for i in range(n): bm.faces.new([lo[i], lo[i + 1], hi[i + 1], hi[i]])
    if cap: bm.faces.new([bm.verts.new((X1, 0, z1))] + hi)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
mesh_from_bm('L_step_body', quarter(0, SH, SR, False), 'M_Mosaic', 'LM_L_FIT',
             uv=lambda co: (SR * math.atan2(co.y, co.x - X1), co.z))   # mosaic wraps round the curve
mesh_from_bm('L_step_top', quarter(SH, SH + 0.03, SR + 0.012, True), 'M_GreyStone', 'LM_L_FIT')

# ----------------------------------------------------------------- toilet: on the east (laundry) wall, where the tower used to be
# back-to-wall suite with its ceramic cistern on show (not concealed in the wall), rounded in plan, brass push button;
# centred in the 940 between the shower glass and the laundry bench, facing the open west wall
TY = (SHOWER_Y + BENCH[0]) / 2
def rounded(xw, depth, y0, y1, rb, rf, n=8):
    """Plan outline (x, y) of a part standing against the east wall at xw and reaching depth into the room (west):
    corner radius rb on the wall side, rf on the room side."""
    pts = []
    for (cu, cy, r, a0) in ((depth - rf, y0 + rf, rf, -math.pi / 2), (depth - rf, y1 - rf, rf, 0.0),
                            (rb, y1 - rb, rb, math.pi / 2), (rb, y0 + rb, rb, math.pi)):
        pts += [(xw - (cu + r * math.cos(a0 + math.pi / 2 * i / n)), cy + r * math.sin(a0 + math.pi / 2 * i / n)) for i in range(n + 1)]
    return pts
def slab(name, pts, z0, z1, m, bevel, group='NOLM'):
    bm = bmesh.new()
    lo = [bm.verts.new((x, y, z0)) for x, y in pts]; hi = [bm.verts.new((x, y, z1)) for x, y in pts]
    bm.faces.new(list(reversed(lo))); bm.faces.new(hi)
    for i in range(len(pts)): bm.faces.new([lo[i], lo[(i + 1) % len(pts)], hi[(i + 1) % len(pts)], hi[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return add_bevel(mesh_from_bm(name, bm, m, group, smooth=True), bevel, 3)
slab('L_wc_pan', rounded(X1, 0.66, TY - 0.185, TY + 0.185, 0.04, 0.17), 0.0, 0.40, 'M_Ceramic', 0.03)
slab('L_wc_seat', rounded(X1 - 0.19, 0.475, TY - 0.18, TY + 0.18, 0.03, 0.165), 0.40, 0.425, 'M_Ceramic', 0.008)
slab('L_wc_lid', rounded(X1 - 0.20, 0.46, TY - 0.175, TY + 0.175, 0.03, 0.16), 0.425, 0.45, 'M_Ceramic', 0.01)
slab('L_wc_cistern', rounded(X1, 0.18, TY - 0.18, TY + 0.18, 0.03, 0.045), 0.40, 0.80, 'M_Ceramic', 0.02)
cyl('L_wc_button', X1 - 0.09, TY, 0.80, 0.806, 0.032, 'M_Brass', seg=32)
cyl('L_wc_button2', X1 - 0.09, TY, 0.806, 0.809, 0.015, 'M_Brass', seg=24)
# toilet roll holder on the east wall between the pan and the bench
RHY = (TY + 0.185 + BENCH[0]) / 2
xcyl('L_roll_post', X1 - 0.06, X1, RHY, 0.72, 0.008, 'M_Brass', seg=12)
ycyl('L_roll_bar', RHY - 0.08, RHY, X1 - 0.06, 0.72, 0.007, 'M_Brass', seg=12)
xcyl('L_roll_plate', X1 - 0.006, X1, RHY, 0.72, 0.025, 'M_Brass', seg=20)

# ----------------------------------------------------------------- vanity: floating timber drawers, grey stone top,
# undermount basin, brass wall spout + mixer, arched brass mirror
VA, VB = VAN; VD = 0.50; VZ = 0.90; VC = (VA + VB) / 2         # 500 deep (slimmed for the walkway)
BX0, BX1, BY0, BY1 = X0 + 0.09, X0 + 0.43, VC - 0.24, VC + 0.24      # basin cut-out (same 480 x 340 basin)
for nm, a in (('back', (X0, BX0, VA, VB)), ('front', (BX1, X0 + VD, VA, VB)), ('s', (BX0, BX1, VA, BY0)), ('n', (BX0, BX1, BY1, VB))):
    box(f'L_van_top_{nm}', a[0], a[1], a[2], a[3], VZ - 0.04, VZ, 'M_GreyStone', 'LM_L_FIT', skip=('nz',))
box('L_van_apron', X0 + VD - 0.02, X0 + VD, VA, VB, VZ - 0.12, VZ - 0.04, 'M_GreyStone', 'LM_L_FIT')
box('L_van_end_s', X0, X0 + VD - 0.02, VA, VA + 0.02, VZ - 0.12, VZ - 0.04, 'M_GreyStone', 'LM_L_FIT')   # stops at the apron: no overlapping faces
box('L_van_end_n', X0, X0 + VD - 0.02, VB - 0.02, VB, VZ - 0.12, VZ - 0.04, 'M_GreyStone', 'LM_L_FIT')   # stops at the apron: no overlapping faces
basin('L_van_basin', BX0, BX1, BY0, BY1, VZ - 0.04, 0.16, 'M_Ceramic', r=0.04)
box('L_van_carc', X0, X0 + VD - 0.04, VA + 0.01, VB - 0.005, 0.30, VZ - 0.12, 'M_Vanity', 'LM_L_FIT', skip=('nx', 'pz'))   # open top: the basin sits in it
fronts_x('L_van_dr', VA + 0.02, VB - 0.005, X0 + VD - 0.04, 1, 0.30, VZ - 0.125, [0.5, 0.5], 'M_Vanity', handle=None)
xcyl('L_van_spout', X0, X0 + 0.19, VC, 1.03, 0.011, 'M_Brass', seg=16)
xcyl('L_van_spout_fl', X0, X0 + 0.01, VC, 1.03, 0.028, 'M_Brass', seg=24)
xcyl('L_van_mix_plate', X0, X0 + 0.008, VC + 0.17, 1.03, 0.032, 'M_Brass', seg=24)
xcyl('L_van_mix', X0 + 0.008, X0 + 0.05, VC + 0.17, 1.03, 0.012, 'M_Brass', seg=16)
ycyl('L_van_mix_lever', VC + 0.17, VC + 0.24, X0 + 0.045, 1.03, 0.005, 'M_Brass', seg=12)
def arch(yc, w, zb, zs, inset=0.0, n=28):
    r = w / 2 - inset
    pts = [(yc - r, zb + inset), (yc + r, zb + inset)]
    pts += [(yc + r * math.cos(math.pi * i / n), zs + r * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return pts
MW, MZB, MZS = 0.90, 1.16, 1.90
prism_x('L_mirror_frame', arch(VC, MW, MZB, MZS), X0, X0 + 0.022, 'M_Brass')
prism_x('L_mirror', arch(VC, MW, MZB, MZS, inset=0.012), X0 + 0.022, X0 + 0.024, 'M_Mirror')

# (no broom cupboard: removed at the owner's request; the wall north of the vanity is plain tile)

# ----------------------------------------------------------------- east wall: built-in washer/dryer tower, laundry tub bench
EXF = X1 - DEPTH               # cabinet front line (door faces)
SA, SB = STACK
TT = 1.86                      # top of the tower: just above the dryer
for nm, a, b in (('s', SA, SA + FT), ('n', SB - FT, SB)):
    box(f'L_tower_{nm}', EXF, X1, a, b, 0, TT, 'M_Cab', 'LM_L_FIT', skip=('px',))
box('L_tower_back', X1 - 0.01, X1, SA + FT, SB - FT, 0, TT - 0.025, 'M_CabShadow', 'NOLM')
box('L_tower_top', EXF, X1, SA, SB, TT - 0.025, TT, 'M_Cab', 'LM_L_FIT', skip=('px',))   # no cupboard above (owner's request)
AY0, AY1 = SA + FT + 0.02, SB - FT - 0.02          # appliances (600 wide)
AYC = (AY0 + AY1) / 2
AXF = X1 - 0.65                                    # appliance front (600 deep + hoses)
def appliance(pfx, z0, z1, dryer=False):
    box(f'L_{pfx}_body', AXF, X1 - 0.05, AY0, AY1, z0, z1, 'M_Appliance', 'LM_L_FIT', bevel=0.006, seg=2)
    # control panel: dark display, silver dial, programme buttons
    box(f'L_{pfx}_display', AXF - 0.003, AXF, AYC + 0.06, AYC + 0.23, z1 - 0.075, z1 - 0.03, 'M_BlackGlass', 'NOLM')
    xcyl(f'L_{pfx}_dial', AXF - 0.022, AXF, AYC - 0.03, z1 - 0.055, 0.035, 'M_Steel', seg=32)
    box(f'L_{pfx}_panelline', AXF - 0.002, AXF, AY0 + 0.01, AY1 - 0.01, z1 - 0.115, z1 - 0.112, 'M_Steel', 'NOLM')
    if not dryer:
        box(f'L_{pfx}_drawer', AXF - 0.004, AXF, AY0 + 0.02, AYC - 0.10, z1 - 0.10, z1 - 0.025, 'M_Appliance', 'NOLM', bevel=0.003, seg=1)
    else:
        box(f'L_{pfx}_tank', AXF - 0.004, AXF, AY0 + 0.02, AYC - 0.10, z1 - 0.10, z1 - 0.025, 'M_Appliance', 'NOLM', bevel=0.003, seg=1)
    dz = z0 + (z1 - z0) * 0.44
    xcyl(f'L_{pfx}_bezel', AXF - 0.025, AXF, AYC, dz, 0.245, 'M_Appliance', seg=64)
    xcyl(f'L_{pfx}_ring', AXF - 0.045, AXF - 0.025, AYC, dz, 0.215, 'M_BlackGlass', seg=64)
    xcyl(f'L_{pfx}_glass', AXF - 0.05, AXF - 0.045, AYC, dz, 0.165, 'M_BlackGlass', seg=64)
    xcyl(f'L_{pfx}_trim', AXF - 0.048, AXF - 0.044, AYC, dz, 0.175, 'M_Steel', seg=64)
    box(f'L_{pfx}_hatch', AXF - 0.002, AXF, AY1 - 0.15, AY1 - 0.03, z0 + 0.03, z0 + 0.12, 'M_Appliance', 'NOLM')
appliance('washer', 0.02, 0.87)
box('L_stack_shelf', AXF - 0.015, X1 - 0.05, AY0, AY1, 0.875, 0.94, 'M_Appliance', 'NOLM', bevel=0.004, seg=1)
appliance('dryer', 0.945, 1.80, dryer=True)
for (yy) in (AY0 + 0.04, AY1 - 0.04):
    for xx in (AXF + 0.04, X1 - 0.09):
        cyl(f'L_washer_foot{int(xx*100)}{int(yy*100)}', xx, yy, 0, 0.02, 0.018, 'M_Kick', seg=10)

# bench run: deep stainless laundry tub (where the plan's washer was), drawers and cupboards, grey stone top
QA, QB = BENCH
box('L_bench_end', EXF, X1, QA, QA + FT, 0, CARC, 'M_Cab', 'LM_L_FIT', skip=('px',))     # finished end beside the toilet
box('L_bench_carc', EXF + FT, X1, QA + FT, QB, KICK, CARC, 'M_CabShadow', 'NOLM', skip=('px', 'py', 'pz'))
box('L_bench_kick', EXF + 0.06, X1, QA + FT, QB, 0, KICK, 'M_Kick', 'NOLM', skip=('px', 'nz', 'py'))
TUB = (QB - 0.62, QB)                                   # tub next to the washer / dryer
cols = [(QA + FT, TUB[0], [0.28, 0.36, 0.36]), (TUB[0], TUB[1], 'pair')]
for k, (a, b, rows) in enumerate(cols):
    if rows == 'pair':
        fronts_x(f'L_bench{k}a', a, (a + b) / 2, EXF + FT, -1, KICK, CARC, [1.0], 'M_Cab', handle=None)
        fronts_x(f'L_bench{k}b', (a + b) / 2, b, EXF + FT, -1, KICK, CARC, [1.0], 'M_Cab', handle=None)
        for yy in ((a + b) / 2 - 0.05, (a + b) / 2 + 0.05):
            cyl(f'L_bench{k}_hd{int(yy*100)}', EXF - 0.025, yy, CARC - 0.32, CARC - 0.06, 0.006, 'M_Brass', seg=12)
    else:
        fronts_x(f'L_bench{k}', a, b, EXF + FT, -1, KICK, CARC, rows, 'M_Cab')
TC = (TUB[0] + TUB[1]) / 2
TX0, TX1, TY0, TY1 = X1 - 0.52, X1 - 0.10, TC - 0.24, TC + 0.24     # tub opening (420 x 480, 300 deep)
for nm, a in (('front', (EXF - 0.02, TX0, QA, QB)), ('back', (TX1, X1, QA, QB)), ('s', (TX0, TX1, QA, TY0)), ('n', (TX0, TX1, TY1, QB))):
    box(f'L_bench_top_{nm}', a[0], a[1], a[2], a[3], CARC, TOP, 'M_GreyStone', 'LM_L_FIT', skip=('px',) if nm == 'back' else ())
basin('L_tub', TX0, TX1, TY0, TY1, CARC, 0.30, 'M_Steel', r=0.03)
# brass gooseneck tap behind the tub
TPX = X1 - 0.05
cyl('L_tub_tap_base', TPX, TC, TOP, TOP + 0.03, 0.026, 'M_Brass')
cyl('L_tub_tap_col', TPX, TC, TOP + 0.03, TOP + 0.38, 0.014, 'M_Brass')
xcyl('L_tub_tap_arm', TPX - 0.24, TPX, TC, TOP + 0.38, 0.013, 'M_Brass', seg=16)
cyl('L_tub_tap_spout', TPX - 0.24, TC, TOP + 0.30, TOP + 0.38, 0.013, 'M_Brass')
ycyl('L_tub_tap_lever', TC + 0.05, TC + 0.12, TPX, TOP + 0.12, 0.006, 'M_Brass', seg=12)
# (no overhead cupboards above the bench: removed at the owner's request)

# ----------------------------------------------------------------- outside (bake only: shapes the daylight through the window)
GZ = -0.35
box('EXT_ground', X0 - 6, X1 + 6, -8, -TS, GZ - 0.1, GZ, 'M_Soil', 'BAKEONLY', skip=('nz',))
box('EXT_fence_s', X0 - 6, X1 + 6, -1.53, -1.49, GZ, GZ + 1.8, 'M_Fence', 'BAKEONLY')

# ----------------------------------------------------------------- apply modifiers, smooth ceramics
dg = bpy.context.evaluated_depsgraph_get()
for ob in list(bpy.data.objects):
    if ob.type == 'MESH' and ob.modifiers:
        ev = ob.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev)
        ob.modifiers.clear(); old = ob.data; ob.data = me
        if old.users == 0: bpy.data.meshes.remove(old)
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.name.startswith(('L_wc', 'L_van_basin', 'L_tub')):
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
    for p in ('W_N_', 'W_S_', 'W_W_', 'W_E_', 'CEIL_', 'FLOOR_', 'DOOR_L_', 'DOOR_R_', 'LIVX_', 'L_', 'EXT_'):
        if o.name.startswith(p): return p
    return None
GLASSY = ('M_Glass', 'M_Frosted')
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
# door leaves: origin on the hinge axis (the viewer swings them), invisible to the bake (baked with the doorway open)
for side, (hx, hy) in DOOR_HINGE.items():
    ob = bpy.data.objects[f'DOOR_{side}_NOLM']
    ob.data.transform(ob.matrix_world); ob.matrix_world = Matrix.Identity(4)
    ob.data.transform(Matrix.Translation((-hx, -hy, 0))); ob.location = (hx, hy, 0)
    ob.visible_diffuse = False; ob.visible_glossy = False; ob.visible_shadow = False; ob.visible_transmission = False

# ----------------------------------------------------------------- lightmap UVs
SPEC = arg('spec', 'LM_L_SHELL:2048:128,LM_L_FIT:1024:160,LM_L_LIV:1024:96')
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
    bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=10.0 / LM_GROUPS[gname])
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in obs: o.data.uv_layers[0].active = True
for g in LM_GROUPS: lightmap_uvs(g)

# ----------------------------------------------------------------- world, downlights, bake
LIGHT_W = float(arg('lightw', '30'))        # power of each downlight (W), warm white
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
    a, b, z0, z1, pos = PORTAL
    L = bpy.data.lights.new('portal', 'AREA'); L.shape = 'RECTANGLE'; L.cycles.is_portal = True
    L.size = b - a; L.size_y = z1 - z0
    o = bpy.data.objects.new('PORTAL', L); scene.collection.objects.link(o)
    M = Matrix((Vector((1, 0, 0)), Vector((0, 0, 1)), Vector((0, -1, 0)))).transposed().to_4x4()
    M.translation = Vector(((a + b) / 2, pos, (z0 + z1) / 2)); o.matrix_world = M
    for i, (x, y) in enumerate(DL):
        L = bpy.data.lights.new(f'dl{i}', 'SPOT'); L.energy = LIGHT_W; L.spot_size = math.radians(110); L.spot_blend = 0.6
        L.color = (1.0, 0.88, 0.76); L.shadow_soft_size = 0.06
        o = bpy.data.objects.new(f'DL{i}', L); scene.collection.objects.link(o); o.location = (x, y, H - 0.02)
    L = bpy.data.lights.new('livlight', 'AREA'); L.shape = 'RECTANGLE'; L.size = 2.6; L.size_y = 2.0   # living room
    L.energy = float(arg('livw', '25')); L.color = (1.0, 0.96, 0.90)
    o = bpy.data.objects.new('LIVLIGHT', L); scene.collection.objects.link(o)
    o.location = ((LIVX0 + LIVX1) / 2, (LIVY0 + LIVY1) / 2 + 0.3, H - 0.02)

def bake_group(gname, res, samples):
    obs = [o for o in COLS[gname].objects if o.type == 'MESH']
    img = bpy.data.images.new(f'LM_{gname}', res, res, float_buffer=True, alpha=False)
    for o in obs:
        o.data.uv_layers['lightmap'].active = True
        for ms in o.material_slots:
            nt = ms.material.node_tree
            n = nt.nodes.get('BAKE_IMG') or nt.nodes.new('ShaderNodeTexImage'); n.name = 'BAKE_IMG'
            n.image = img; nt.nodes.active = n; n.select = True
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    scene.cycles.samples = samples
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=12, margin_type='EXTEND', use_clear=True)
    os.makedirs(LMDIR, exist_ok=True)
    img.filepath_raw = f'{LMDIR}/lm_{gname}.exr'; img.file_format = 'OPEN_EXR'; img.save()
    for o in obs: o.data.uv_layers[0].active = True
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
for g in ('LM_L_SHELL', 'LM_L_FIT', 'LM_L_LIV', 'NOLM'):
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
