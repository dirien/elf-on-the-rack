"""The Elf on the Rack: cast portrait in clay.
blender -b -P cast.py -- out.png samples width [x0 x1 y0 y1 crop]
One pebble shape, four characters, one signature feature each."""
import bpy, sys, os, math, random, time, subprocess, tempfile
import numpy as np
from mathutils import Vector, Euler, noise

a = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(a[0]); SPP = int(a[1]); W = int(a[2]); CROP = [float(v) for v in a[3:7]]
T0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; D = bpy.data; R = random.Random(7)

# ---------------------------------------------------------------- clay
_n = [0]
def clay(c, rough=.62, emit=0, prints=1.0):
    """Matte plasticine: faint fingerprints, fine grain, slightly uneven pigment."""
    _n[0] += 1
    m = D.materials.new("clay%d" % _n[0]); m.use_nodes = True
    nt = m.node_tree; n = nt.nodes; L = nt.links; b = n["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Subsurface Weight"].default_value = .12
    b.inputs["Subsurface Radius"].default_value = (1, .5, .35)
    b.inputs["Subsurface Scale"].default_value = .03
    b.inputs["Specular IOR Level"].default_value = .35
    b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    co = n.new("ShaderNodeTexCoord"); mp = n.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (_n[0]*1.7 % 7, _n[0]*2.3 % 7, _n[0]*.9 % 7)
    L.new(co.outputs["Object"], mp.inputs[0])
    def M(op, x, y=None, z=None):
        q = n.new("ShaderNodeMath"); q.operation = op
        for i, v in enumerate((x, y, z)):
            if v is None: continue
            if isinstance(v, (int, float)): q.inputs[i].default_value = v
            else: L.new(v, q.inputs[i])
        return q.outputs[0]
    def N(s, d=2):
        q = n.new("ShaderNodeTexNoise"); q.inputs["Scale"].default_value = s; q.inputs["Detail"].default_value = d
        L.new(mp.outputs[0], q.inputs["Vector"]); return q.outputs[0]
    def ramp(v, lo, hi):
        q = n.new("ShaderNodeMapRange"); q.interpolation_type = "SMOOTHSTEP"
        q.inputs[1].default_value = lo; q.inputs[2].default_value = hi; L.new(v, q.inputs[0]); return q.outputs[0]
    v = n.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 3.0; L.new(mp.outputs[0], v.inputs["Vector"])
    dist = v.outputs["Distance"]
    whorl = M("SINE", M("MULTIPLY_ADD", dist, 105, M("MULTIPLY", N(4, 1), 24)))
    away = M("SUBTRACT", 1, ramp(dist, .30, .46))
    fp = M("MULTIPLY", whorl, M("MULTIPLY", ramp(N(2.2, 1), .50, .62), away))
    h = M("ADD", M("MULTIPLY", fp, .0007*prints), M("ADD", M("MULTIPLY", N(22, 3), .0045), M("MULTIPLY", N(120, 2), .0009)))
    bp = n.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = .8; bp.inputs["Distance"].default_value = 1
    L.new(h, bp.inputs["Height"]); L.new(bp.outputs[0], b.inputs["Normal"])
    x = n.new("ShaderNodeMix"); x.data_type = "RGBA"
    x.inputs[6].default_value = (*[q*.88 for q in c], 1); x.inputs[7].default_value = (*[min(1, q*1.08) for q in c], 1)
    L.new(N(2.5, 4), x.inputs[0]); L.new(x.outputs[2], b.inputs["Base Color"])
    return m

def bead(c, emit=0):
    m = D.materials.new("bead"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = .12
    b.inputs["Coat Weight"].default_value = 1
    b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = emit
    return m

RED = clay((.56, .022, .020)); GREEN = clay((.030, .215, .085)); CREAM = clay((.86, .70, .44))
WHITE = clay((.88, .85, .78)); PEACH = clay((.83, .43, .27)); PINK = clay((.80, .20, .16))
INK = clay((.040, .036, .085)); ORANGE = clay((.72, .20, .025))
YELLOW = clay((1, .56, .06), emit=.35); FIRE = clay((.95, .22, .02), emit=.25)
SLATE = clay((.16, .19, .27)); SLATE2 = clay((.105, .125, .19)); LEAF = clay((.018, .13, .04))
STONE = clay((.42, .45, .52)); LINE = clay((.055, .02, .015), prints=0)
BLACK = bead((.006, .006, .008)); GLOW = bead((1, .93, .72), 5)
IRON = clay((.115, .105, .15)); BRASS = clay((.60, .33, .055)); SKY = clay((.22, .42, .62))
GREY = clay((.27, .28, .30)); BROWN = clay((.17, .065, .025)); RUST = clay((.36, .10, .025)); ICE = bead((.62, .82, .95))

# ---------------------------------------------------------------- hand-made forms
def link(o): S.collection.objects.link(o); return o
def only(o):
    for x in bpy.context.selected_objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
def smooth(o):
    for q in o.data.polygons: q.use_smooth = True
    return o

def press(o, lump=.012, dents=10, dr=.12, dd=.010, seed=0):
    """Hand pressure: slow lumps plus a few real thumb dents."""
    me = o.data; vs = me.vertices; q = random.Random(seed + len(vs)); ns = [v.normal.copy() for v in vs]
    P = [vs[q.randrange(len(vs))].co.copy() for _ in range(dents)]
    Q = [(p, dr*q.uniform(.7, 1.3), dd*q.uniform(.5, 1.2)) for p in P]; off = Vector((seed*3.1, seed*1.7, 0))
    for v, nn in zip(vs, ns):
        c = v.co.copy(); e = lump*noise.noise(c*2.4 + off) + lump*.45*noise.noise(c*6 + off)
        for p, r, dp in Q:
            l = (c - p).length_squared/(r*r)
            if l < 5: e -= dp*math.exp(-l)
        v.co = c + nn*e
    me.update(); return o

def mk(V, F, m):
    me = D.meshes.new("m"); me.from_pydata(V, [], F); me.update(); me.materials.append(m)
    return smooth(link(D.objects.new("m", me)))

def turn(prof, m, at=(0, 0, 0), sy=1, n=128, bend=None, seed=0, lump=.012, dents=12, dr=.13, dd=.012, rows=80, wave=None):
    """Lathe a smooth profile [(r, z)...]; bend(z) -> (dx, dy) leans it."""
    P = [Vector((r, z, 0)) for r, z in prof]; P = [P[0]] + P + [P[-1]]; pts = []; st = rows//(len(P) - 3)
    for i in range(1, len(P) - 2):
        for k in range(st):
            t = k/st; p0, p1, p2, p3 = P[i-1:i+3]
            pts.append(.5*((2*p1) + (p2 - p0)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t*t + (3*p1 - p0 - 3*p2 + p3)*t**3))
    pts.append(P[-2]); V = []; F = []
    for p in pts:
        r = max(.0005, p.x); dx, dy = bend(p.y) if bend else (0, 0)
        for k in range(n):
            t = 2*math.pi*k/n; rr = r*(1 + (wave(t, p.y) if wave else 0))
            V.append((dx + rr*math.cos(t), dy + rr*math.sin(t)*sy, p.y))
    for j in range(len(pts) - 1):
        for k in range(n): F.append((j*n + k, j*n + (k+1) % n, (j+1)*n + (k+1) % n, (j+1)*n + k))
    F.append(tuple(range(n))[::-1]); F.append(tuple((len(pts) - 1)*n + k for k in range(n)))
    o = mk(V, F, m); press(o, lump, dents, dr, dd, seed); o.location = at; return o

def blob(p, r, m, s=(1, 1, 1), rot=(0, 0, 0), lump=None, seed=0, seg=56):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg//2, radius=1); o = bpy.context.object
    for v in o.data.vertices: v.co = Vector((v.co.x*r*s[0], v.co.y*r*s[1], v.co.z*r*s[2]))
    o.data.materials.append(m); smooth(o); o.data.update()
    if not m.name.startswith("bead"): press(o, lump if lump is not None else r*.05, 5, r*.5, r*.05, seed + int(abs(p[0]*77)))
    o.location = p; o.rotation_euler = rot; return o

def roll(pts, r, m, seed=0, res=16):
    """A rolled sausage of clay through pts [(xyz, radius)...]."""
    c = D.curves.new("c", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 8
    c.resolution_u = res; c.use_fill_caps = True; s = c.splines.new("BEZIER"); s.bezier_points.add(len(pts) - 1)
    for b, (p, q) in zip(s.bezier_points, pts):
        b.co = p; b.radius = q; b.handle_left_type = b.handle_right_type = "AUTO"
    o = link(D.objects.new("c", c)); c.materials.append(m); only(o); bpy.ops.object.convert(target="MESH")
    o = smooth(bpy.context.object); press(o, r*.10, 4, r*1.2, r*.08, seed)
    for p, q in (pts[0], pts[-1]): blob(p, r*q, m, seg=24, seed=seed)
    return o

def slab(p, s, m, rot=(0, 0, 0), seed=0, soft=.35):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object
    for v in o.data.vertices: v.co = Vector((v.co.x*s[0], v.co.y*s[1], v.co.z*s[2]))
    b = o.modifiers.new("b", "BEVEL"); b.width = min(s)*soft; b.segments = 6
    r = o.modifiers.new("r", "REMESH"); r.mode = "VOXEL"; r.voxel_size = max(min(s)/9, max(s)/90)
    q = o.modifiers.new("s", "SMOOTH"); q.iterations = 4
    only(o); bpy.ops.object.convert(target="MESH"); o = bpy.context.object
    o.data.materials.clear(); o.data.materials.append(m); smooth(o)
    press(o, min(s)*.07, 8, max(s)*.12, min(s)*.05, seed); o.location = p; o.rotation_euler = rot; return o

def ribbon(path, x, w, m, t=.012):
    """A strip of rolled-out clay following [(y, z)...], w wide around x."""
    P = [Vector((0, *p)) for p in path]; P = [P[0]] + P + [P[-1]]; L = []
    for i in range(1, len(P) - 2):
        for k in range(10): u = k/10; p0, p1, p2, p3 = P[i-1:i+3]; L.append(.5*((2*p1) + (p2 - p0)*u + (2*p0 - 5*p1 + 4*p2 - p3)*u*u + (3*p1 - p0 - 3*p2 + p3)*u**3))
    L.append(P[-1]); n = 14; V = [(x + w*(i/n - .5)*(1 + .03*math.sin(j*.5)), p.y, p.z) for j, p in enumerate(L) for i in range(n + 1)]
    o = mk(V, [(j*(n+1) + i, j*(n+1) + i + 1, (j+1)*(n+1) + i + 1, (j+1)*(n+1) + i) for j in range(len(L) - 1) for i in range(n)], m)
    q = o.modifiers.new("t", "SOLIDIFY"); q.thickness = t; q.offset = 0; only(o); bpy.ops.object.convert(target="MESH"); return smooth(bpy.context.object)

def eyes(x, y, z, gap, r=.036, m=BLACK):
    for s in (-1, 1): blob((x + s*gap, y, z), r, m, (1, .75, 1.12), seg=32)

RING = np.linspace(math.pi/2, 2.5*math.pi, 13)  # seam at the back

def holly(x, y, z, k=1):
    for s in (-1, 1):
        for q in (.0, .55): roll([((x, y, z), .5), ((x + s*.07*k, y - .01, z + (.05 + q*.10)*k), 1.25), ((x + s*.15*k, y, z + (.05 + q*.22)*k), .35)], .036*k, LEAF, int(9 + q*10 + s))
    for a_ in range(3): blob((x + .032*k*math.cos(a_*2.1), y - .045*k, z + .02*k + .032*k*math.sin(a_*2.1)), .028*k, RED, seg=24)

def flower(x, y, z, m, k=1):
    for a_ in range(5): blob((x + .040*k*math.cos(a_*1.257 + .3), y, z + .040*k*math.sin(a_*1.257 + .3)), .028*k, m, (1, .55, 1), seg=24)
    blob((x, y - .016*k, z), .022*k, YELLOW, seg=24)

def snuffer(p, rot=(0, 0, 0), k=1):
    """The book's "great extinguisher": an iron cone with a knob, p is the middle of its rim."""
    o = turn([(0, 0), (.235*k, 0), (.24*k, .02*k), (.19*k, .17*k), (.135*k, .34*k), (.07*k, .53*k), (0, .545*k)], IRON, p, 1, seed=12, dents=7)
    b = blob((0, 0, 0), .070*k, IRON); o.rotation_euler = rot; b.location = Vector(p) + Euler(rot).to_matrix() @ Vector((0, 0, .56*k)); return o

# ---------------------------------------------------------------- 1. the elf: Scrooge's clerk. Top hat, no coat, three feet of white comforter, a quill and the ledger, sitting on the rack
X, Y = -1.86, -.35
LEDS = ((GREEN, YELLOW, GREEN), (YELLOW, GREEN, RED), (GREEN, GREEN, YELLOW))
for k in range(3):
    z = .15 + k*.275
    slab((X + R.uniform(-.02, .02), Y, z), (1.30, .86, .262), SLATE if k % 2 == 0 else SLATE2, (0, 0, R.uniform(-.03, .03)), k, .28)
    for q, c in enumerate(LEDS[k]): blob((X + .24 + q*.125, Y - .435, z), .038, c, (1, .6, 1), seg=28)
    roll([((X - .48, Y - .440, z + .005), 1), ((X - .05, Y - .442, z - .005), 1)], .020, INK, k)
Z = .825
turn([(0, 0), (.27, 0), (.31, .07), (.28, .25), (.20, .42), (.13, .50), (0, .52)], INK, (X, Y, Z), .92, seed=2)
for s in (-1, 1):
    roll([((X + s*.13, Y - .16, Z + .09), 1), ((X + s*.16, Y - .42, Z + .09), 1.02), ((X + s*.17, Y - .50, Z - .16), .95)], .070, GREY, s + 4)
    blob((X + s*.18, Y - .565, Z - .225), .092, BROWN, (.85, 1.45, .72), (.12, 0, 0))
HZ = Z + .70
blob((X, Y - .02, HZ), .30, PEACH, (1.08, .94, .88), seed=3)
for s in (-1, 1): roll([((X + s*.27, Y, HZ), 1.15), ((X + s*.42, Y - .02, HZ + .035), 1.0), ((X + s*.57, Y - .03, HZ + .10), .25)], .072, PEACH, s + 9)
eyes(X, Y - .288, HZ + .045, .098); blob((X, Y - .335, HZ - .035), .088, PINK, (1.05, .95, .95))
roll([((X - .03, Y - .272, HZ - .145), .7), ((X + .06, Y - .272, HZ - .155), 1), ((X + .135, Y - .250, HZ - .112), .6)], .0125, LINE)
for s in (-1, 1): roll([((X + s*.22, Y - .17, HZ + .16), 1), ((X + s*.28, Y - .12, HZ + .06), 1), ((X + s*.285, Y - .08, HZ - .02), .5)], .045, BROWN, 60 + s)
o = turn([(0, 0), (.40, 0), (.43, .03), (.40, .06), (.27, .07), (.255, .14), (.26, .40), (.285, .58), (.27, .61), (0, .60)], INK, (X + .01, Y, HZ + .16), .96, seed=61, dents=12, dd=.016); o.rotation_euler = (0, .07, 0)
roll([((X + .02 + .268*math.cos(t), Y + .258*math.sin(t), HZ + .275), 1) for t in RING], .036, RED, 62); holly(X + .15, Y - .28, HZ + .30, 1.05)
roll([((X + .20*math.cos(t), Y - .02 + .20*math.sin(t), Z + .475 + .02*math.sin(2*t)), 1) for t in RING], .078, WHITE, 63)
for dx, z1 in ((-.20, -.30), (-.31, -.17)):  # the two ends of the comforter, over his knee
    ribbon([(Y - .22, Z + .47), (Y - .30, Z + .36), (Y - .39, Z + .24), (Y - .52, Z + .175), (Y - .60, Z + .05), (Y - .60, Z + z1)], X + dx, .112, WHITE, .035)
    for f in range(3): roll([((X + dx - .038 + f*.038, Y - .60, Z + z1), 1), ((X + dx - .04 + f*.04, Y - .605, Z + z1 - .06), .8)], .012, WHITE)
    for f in range(2): roll([((X + dx - .054, Y - .625, Z + z1 + .05 + f*.05), 1), ((X + dx + .054, Y - .625, Z + z1 + .05 + f*.05), 1)], .011, RED)
# the ledger on his lap, facing him; everyone else sees the cover
slab((X + .05, Y - .488, Z + .232), (.385, .385, .035), BROWN, (-.785, 0, 0), 66, .3); slab((X + .05, Y - .46, Z + .26), (.34, .34, .040), WHITE, (-.785, 0, 0), 67, .3)
slab((X + .05, Y - .506, Z + .214), (.20, .115, .014), CREAM, (-.785, 0, 0), 68, .3); roll([((X - .015, Y - .514, Z + .206), 1), ((X + .115, Y - .514, Z + .206), 1)], .009, RED)
roll([((X - .22, Y - .06, Z + .38), 1), ((X - .37, Y - .28, Z + .23), 1.05), ((X - .145, Y - .44, Z + .235), .95)], .062, INK, 11)
blob((X - .125, Y - .455, Z + .235), .066, PEACH)
roll([((X + .22, Y - .06, Z + .38), 1), ((X + .41, Y - .25, Z + .27), 1.05), ((X + .205, Y - .425, Z + .395), .95)], .062, INK, 12)
blob((X + .187, Y - .442, Z + .404), .066, PEACH)
roll([((X + .100, Y - .474, Z + .316), .25), ((X + .16, Y - .452, Z + .41), .6), ((X + .27, Y - .40, Z + .57), 1.8), ((X + .37, Y - .36, Z + .73), .45)], .021, WHITE, 70)

# ---------------------------------------------------------------- 2. Past: a melting candle, half asleep, with everything Dickens gave him: chamberstick, holly, summer flowers, snuffer
X, Y = -.56, -.10
turn([(0, 0), (.50, 0), (.535, .06), (.44, .17), (.385, .45), (.37, .85), (.36, 1.12), (.30, 1.22), (.16, 1.205), (0, 1.18)], CREAM, (X, Y, 0), .95, seed=8, dents=16)
for t, l, q in ((-2.35, .42, 1), (-1.12, .30, .9), (-.45, .55, 1.1), (-2.95, .62, 1), (.3, .4, 1)):
    c, s = math.cos(t), math.sin(t)
    roll([((X + c*.24, Y + s*.23, 1.205), .9), ((X + c*.355, Y + s*.34, 1.12), 1), ((X + c*.392, Y + s*.372, 1.10 - l*.6), .85), ((X + c*.398, Y + s*.378, 1.10 - l), 1.25)], .046*q, CREAM, int(l*100))
for s in (-1, 1):
    roll([((X + s*.075, Y - .374, .80), .7), ((X + s*.125, Y - .372, .772), 1), ((X + s*.178, Y - .352, .80), .7)], .0135, LINE)
    blob((X + s*.215, Y - .325, .70), .055, PINK, (1, .35, .8), (0, 0, s*.6))
blob((X, Y - .385, .715), .036, PINK)
roll([((X - .03, Y - .386, .625), .7), ((X, Y - .388, .612), 1), ((X + .03, Y - .386, .625), .7)], .0115, LINE)
roll([((X, Y, 1.18), 1), ((X + .01, Y, 1.30), .9)], .020, LINE)
turn([(0, 0), (.085, .05), (.115, .15), (.075, .29), (.028, .40), (0, .45)], FIRE, (X, Y, 1.255), .8, bend=lambda z: (.05*math.sin(z*9), 0), seed=3, dents=4, lump=.006)
turn([(0, 0), (.055, .03), (.068, .10), (.035, .20), (0, .26)], YELLOW, (X - .005, Y - .075, 1.275), .6, bend=lambda z: (.03*math.sin(z*9), 0), seed=4, dents=2, lump=.004)
turn([(0, -.0), (.66, .0), (.72, .04), (.735, .11), (.70, .115), (.66, .065), (0, .06)], BRASS, (X, Y, 0), .95, seed=21, dents=12)
roll([((X - .64, Y - .27, .07), 1), ((X - .80, Y - .36, .13), 1), ((X - .88, Y - .37, .24), 1), ((X - .79, Y - .36, .33), 1), ((X - .67, Y - .32, .27), 1), ((X - .65, Y - .29, .14), 1)], .036, BRASS, 22)
for k, m in enumerate((PINK, YELLOW, SKY, RED, PINK, SKY)): t = -2.62 + k*.42; flower(X + .60*math.cos(t), Y + .60*math.sin(t) - .02, .145 + .02*(k % 2), m, 1.05)
roll([((X - .33, Y - .12, .88), 1), ((X - .54, Y - .24, .74), 1), ((X - .55, Y - .42, .90), .95)], .060, CREAM, 23); blob((X - .55, Y - .44, .93), .074, CREAM); holly(X - .55, Y - .48, 1.00, 1.15)
SNUFF = (X + .600, Y - .30, .37); SNUFFROT = (.06, -.20, 0); snuffer(SNUFF, SNUFFROT)  # tucked under the arm: the arm goes behind it, around it, and the hand closes on the front
roll([((X + .32, Y - .08, .93), 1), ((X + .55, Y - .08, .90), 1), ((X + .73, Y - .24, .80), 1), ((X + .68, Y - .43, .72), 1), ((X + .60, Y - .485, .70), .95)], .062, CREAM, 24); blob((X + .565, Y - .50, .70), .080, CREAM, (1.1, .8, 1))
roll([((X + .55, Y - .50, .74), 1), ((X + .53, Y - .475, .81), 1)], .030, CREAM, 25)

# ---------------------------------------------------------------- 3. Present: round as a pudding, all beard, with what the book hangs on him: holly and icicles, white fur, a torch like a horn, a rusty scabbard with no sword in it
X, Y = .72, .12
turn([(0, 0), (.70, 0), (.78, .12), (.79, .45), (.68, .90), (.50, 1.28), (.30, 1.52), (0, 1.60)], GREEN, (X, Y, 0), .90, seed=13, dents=24, dr=.17, dd=.018)
blob((X, Y - .375, 1.22), .27, PEACH, (1.2, .6, .85), seed=5)
BEARD = [(-.27, 1.10, .150), (.27, 1.10, .150), (-.17, .93, .185), (.17, .93, .185), (0, .86, .215), (-.10, .70, .155), (.11, .71, .150), (.005, .56, .120), (0, 1.09, .125)]
for i, (dx, z, r) in enumerate(BEARD):
    blob((X + dx, Y - .60 - .05*(z < 1) - .04*(z < .8) + .10*abs(dx)/.27, z), r, ORANGE, (1, .62, 1.05), seed=i)
eyes(X, Y - .545, 1.255, .105); blob((X, Y - .655, 1.165), .092, PINK, (1.1, .95, .95))
for s in (-1, 1):
    roll([((X + s*.02, Y - .735, 1.075), 1.0), ((X + s*.13, Y - .745, 1.045), 1.15), ((X + s*.26, Y - .66, 1.095), .45)], .052, ORANGE, s + 20)
    roll([((X + s*.055, Y - .545, 1.345), .8), ((X + s*.12, Y - .540, 1.372), 1.1), ((X + s*.19, Y - .505, 1.342), .7)], .027, ORANGE, s + 30)
roll([((X + .335*math.cos(t), Y - .06 + .30*math.sin(t), 1.475), 1) for t in RING], .074, LEAF, 17)
for k in range(9):
    t = math.pi*1.06 + k*math.pi*.88/8; cx, cy = X + .35*math.cos(t), Y - .06 + .33*math.sin(t)
    if k % 2 == 0: holly(cx, cy - .03, 1.475, .82)
    else: turn([(0, 0), (.004, .01), (.022, .13), (.028, .17), (0, .19)], ICE, (cx, cy - .045, 1.295), 1, n=24, rows=24, lump=0, dents=0)
roll([((X + .775*math.cos(t), Y + .69*math.sin(t), .065), 1) for t in RING], .085, WHITE, 18); roll([((X + .79*math.cos(t), Y + .705*math.sin(t), .42), 1) for t in RING], .045, BROWN, 19)
slab((X - .30, Y - .74, .42), (.15, .06, .14), BRASS, (0, 0, -.35), 20, .3)
SHEATH = Vector((X + .74, Y - .80, .07)); q = Euler((.42, -.62, 0)); o = turn([(0, 0), (.035, .01), (.055, .10), (.075, .35), (.088, .56), (.098, .60), (.088, .615), (.070, .60), (.062, .50), (0, .48)], RUST, SHEATH, .72, n=48, seed=21, dents=8, dd=.006, lump=.006); o.rotation_euler = q
roll([(tuple(SHEATH + q.to_matrix() @ Vector((.092*math.cos(t), .068*math.sin(t), .600))), 1) for t in RING], .021, BRASS, 22); o = blob(SHEATH + q.to_matrix() @ Vector((0, 0, .600)), .080, INK, (1, .72, .10), seg=32); o.rotation_euler = q
roll([((X - .62, Y - .06, 1.02), 1), ((X - .86, Y - .22, .80), 1.1), ((X - .72, Y - .50, .62), 1)], .125, GREEN, 39); blob((X - .665, Y - .575, .60), .108, PEACH); o = blob((X - .70, Y - .525, .612), .128, WHITE, (1, .62, 1)); o.rotation_euler = (.25, 0, -.55)
roll([((X + .60, Y - .06, 1.04), 1), ((X + .92, Y - .16, 1.06), 1.1), ((X + .97, Y - .30, 1.36), 1)], .125, GREEN, 41); blob((X + .97, Y - .33, 1.51), .108, PEACH); blob((X + .97, Y - .31, 1.42), .125, WHITE, (1.1, 1.1, .55))
roll([((X + .955, Y - .40, 1.40), .45), ((X + .965, Y - .39, 1.50), .65), ((X + 1.0, Y - .37, 1.66), 1.0), ((X + 1.05, Y - .37, 1.86), 1.75)], .072, BRASS, 42)
turn([(0, 0), (.098, .06), (.132, .17), (.086, .33), (.032, .46), (0, .52)], FIRE, (X + 1.06, Y - .37, 1.90), .8, bend=lambda z: (.055*math.sin(z*8), 0), seed=3, dents=4, lump=.006)
turn([(0, 0), (.063, .035), (.078, .115), (.040, .23), (0, .30)], YELLOW, (X + 1.055, Y - .455, 1.92), .6, seed=4, dents=2, lump=.004)

# ---------------------------------------------------------------- 4. Yet to Come: a hood, two lights, one arm
X, Y = 2.34, .02
o = turn([(0, 0), (.70, 0), (.73, .06), (.60, .40), (.47, .85), (.385, 1.18), (.405, 1.45), (.385, 1.74), (.26, 2.02), (.125, 2.24), (.05, 2.36), (0, 2.38)], INK, (X, Y, 0), .92, seed=21, dents=16, dr=.15, dd=.012,
         bend=lambda z: (.30*max(0, (z - 1.75)/.63)**2, 0), wave=lambda t, z: .075*max(0, 1 - z/1.15)**1.2*math.sin(7*t + .6))
for v in o.data.vertices:  # thumb the hood hollow in, leaving a raised lip
    if v.co.y < 0:
        q = ((v.co.x + .02)/.245)**2 + ((v.co.z - 1.60)/.295)**2
        if q < 1: v.co.y += .34*(1 - q**2.2)
        v.co.y -= .035*math.exp(-((math.sqrt(q) - 1.06)/.13)**2)
o.data.update()
VOID = D.materials.new("bead_void"); VOID.use_nodes = True; b = VOID.node_tree.nodes["Principled BSDF"]
b.inputs["Base Color"].default_value = (.004, .003, .010, 1); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0
blob((X - .02, Y - .155, 1.60), .20, VOID, (.98, .42, 1.22)); eyes(X - .02, Y - .262, 1.625, .072, .030, GLOW)
roll([((X - .26, Y - .10, 1.13), .9), ((X - .47, Y - .32, 1.10), 1.1), ((X - .62, Y - .50, 1.05), 1.55)], .098, INK, 51)
hx, hy, hz = X - .655, Y - .56, 1.03
blob((hx, hy, hz), .078, WHITE, (1, .9, .85))
roll([((hx - .03, hy - .03, hz), 1), ((hx - .125, hy - .07, hz - .035), .95), ((hx - .165, hy - .09, hz - .165), .7)], .034, WHITE, 52)  # the pointing finger
for k in range(2): roll([((hx + .005 + k*.045, hy - .055, hz - .02), 1), ((hx - .015 + k*.045, hy - .105, hz - .055), 1), ((hx + .005 + k*.045, hy - .070, hz - .085), .8)], .028, WHITE, 53 + k)
# the grave it points at
gx, gy = 1.66, -.95
o = turn([(0, 0), (.30, 0), (.31, .05), (.30, .30), (.265, .46), (.16, .575), (0, .61)], STONE, (gx, gy, 0), .34, seed=33, dents=8, dr=.09, dd=.008)
o.rotation_euler = (-.05, .07, -.10)
c = D.curves.new("t", "FONT"); c.body = "RIP"; c.size = .185; c.align_x = "CENTER"; c.align_y = "CENTER"
c.extrude = .006; c.bevel_depth = .0055; c.bevel_resolution = 3; c.offset = .001; c.space_character = 1.22; c.materials.append(INK)
o = link(D.objects.new("t", c)); o.location = (gx + .022, gy - .128, .36); o.rotation_euler = (math.pi/2 - .05, .07, -.10)

# ---------------------------------------------------------------- studio: one seamless sweep, one big soft key
BG = clay((.235, .42, .50), prints=0); V = []; F = []
prof = [(-6, 0)] + [(q, 0) for q in np.linspace(-4, 3.2, 16)]
prof += [(3.2 + 2.6*math.sin(t), 2.6 - 2.6*math.cos(t)) for t in np.linspace(.08, math.pi/2, 22)] + [(5.8, z) for z in np.linspace(3, 9, 8)]
for y, z in prof: V += [(x, y, z) for x in np.linspace(-12, 12, 40)]
for j in range(len(prof) - 1):
    for i in range(39): q = j*40 + i; F.append((q, q+1, q+41, q+40))
mk(V, F, BG)
for i in range(46): blob((R.uniform(-3.4, 3.4), R.uniform(-2.2, 1.6), .012), R.uniform(.016, .040), WHITE, (1, 1, .75), seg=20)
def soft(p, t, e, c, s):
    l = D.lights.new("l", "AREA"); l.energy = e; l.color = c; l.size = s; o = link(D.objects.new("l", l))
    o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
soft((-4.2, -5.0, 5.6), (0, 0, .9), 620, (1, .90, .77), 2.2)
soft((5.5, -3.5, 2.6), (.4, 0, 1), 85, (.60, .78, 1), 3.5)
soft((2.8, 3.0, 5.4), (.3, 0, 1.2), 330, (1, .84, .66), 2.6)
l = D.lights.new("p", "POINT"); l.energy = 17; l.color = (1, .52, .18); l.shadow_soft_size = .10
link(D.objects.new("p", l)).location = (-.56, -.42, 1.62)
w = D.worlds.new("w"); S.world = w; w.use_nodes = True; bg = w.node_tree.nodes["Background"]
bg.inputs[0].default_value = (.50, .62, .75, 1); bg.inputs[1].default_value = .16
c = D.cameras.new("c"); cam = link(D.objects.new("cam", c)); cam.location = (0, -14, 2.55); c.lens = 75
cam.rotation_euler = (Vector((.14, 0, 1.20)) - cam.location).to_track_quat("-Z", "Y").to_euler(); S.camera = cam
c.dof.use_dof = True; c.dof.focus_distance = 13.65; c.dof.aperture_fstop = .55

# ---------------------------------------------------------------- render, denoise, grade
S.render.engine = "CYCLES"; C = S.cycles; C.samples = SPP; C.use_adaptive_sampling = True; C.adaptive_threshold = .015
C.max_bounces = 6; C.use_denoising = False; C.sample_clamp_indirect = 4
S.render.resolution_x = W; S.render.resolution_y = W*9//16
if CROP:
    S.render.use_border = S.render.use_crop_to_border = True
    S.render.border_min_x, S.render.border_max_x, S.render.border_min_y, S.render.border_max_y = CROP
v = S.view_layers[0]; v.use_pass_diffuse_color = True; v.use_pass_normal = True
tmp = tempfile.mkdtemp(); S.use_nodes = True; nt = S.node_tree; nt.nodes.clear()
rl = nt.nodes.new("CompositorNodeRLayers"); fo = nt.nodes.new("CompositorNodeOutputFile"); fo.base_path = tmp
fo.format.file_format = "OPEN_EXR"; fo.format.color_depth = "32"; fo.file_slots.clear()
for k, s in (("col", "Image"), ("alb", "DiffCol"), ("nrm", "Normal")): fo.file_slots.new(k); nt.links.new(rl.outputs[s], fo.inputs[k])
nt.links.new(rl.outputs["Image"], nt.nodes.new("CompositorNodeComposite").inputs[0])
S.render.filepath = tmp + "/x.png"; print("built", round(time.time() - T0, 1)); bpy.ops.render.render(write_still=True)
for k in ("col", "alb", "nrm"):
    i = D.images.load(f"{tmp}/{k}0001.exr"); i.colorspace_settings.name = "Non-Color"; w_, h_ = i.size
    p = np.empty(w_*h_*4, np.float32); i.pixels.foreach_get(p)
    with open(f"{tmp}/{k}.pfm", "wb") as f: f.write(f"PF\n{w_} {h_}\n-1.0\n".encode() + np.nan_to_num(p.reshape(h_, w_, 4)[..., :3]).astype("<f4").tobytes())
r = subprocess.run([os.path.expanduser("~/.local/oidn/bin/oidnDenoise"), "--hdr", tmp + "/col.pfm", "--alb", tmp + "/alb.pfm", "--nrm", tmp + "/nrm.pfm", "-o", tmp + "/out.pfm"], capture_output=True, text=True)
assert r.returncode == 0, r.stdout + r.stderr
with open(tmp + "/out.pfm", "rb") as f: px = np.frombuffer(f.read()[-w_*h_*12:], "<f4").reshape(h_, w_, 3)
f = np.ones((h_, w_, 4), np.float32); f[..., :3] = px
im = D.images.new("clean", w_, h_, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"; im.pixels.foreach_set(f.ravel()); im.update()
nt.nodes.clear(); n = nt.nodes.new("CompositorNodeImage"); n.image = im
nt.links.new(n.outputs[0], nt.nodes.new("CompositorNodeComposite").inputs[0])
S.render.use_border = False; S.render.resolution_x, S.render.resolution_y = w_, h_
S.view_settings.view_transform = "Khronos PBR Neutral"; S.view_settings.exposure = 0
S.render.filepath = OUT; bpy.ops.render.render(write_still=True); print("total", round(time.time() - T0, 1))
