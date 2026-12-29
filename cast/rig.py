"""Turn the clay cast into game assets: decimate, bake, skeleton, skin, clips, GLB.
blender -b -P rig.py -- elf|past|present|future|props|hands|stage|theatre outdir"""
import bpy, sys, os, re, math, time
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
WHO, OUTD, *ONLY = sys.argv[sys.argv.index("--") + 1:]; os.makedirs(OUTD, exist_ok=True); T0 = time.time()
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24; TEX = 1024; BUDGET = {"elf": 18000, "past": 13000, "present": 17000, "future": 8000}
# ---- run only the modelling half of cast.py, one character at a time, logging every hand-made part
src = open(os.path.join(HERE, "cast.py")).read(); head, *sec = re.split(r"\n# -{20,} (?=[1-4]\. |studio)", src); assert len(sec) == 5
ns = {"__name__": "cast"}; sys.argv = ["x", "--", "x.png", "1", "64"]; exec(head, ns); parts = []; depth = [0]
def hook(f):
    def g(*a, **k):
        n0 = set(bpy.data.objects); depth[0] += 1
        try: o = f(*a, **k)
        finally: depth[0] -= 1
        if not depth[0]: parts.append([x for x in bpy.data.objects if x not in n0])
        return o
    return g
for f in ("turn", "blob", "roll", "slab", "ribbon", "holly", "flower", "snuffer"): ns[f] = hook(ns[f])
P = {}
for k, name in enumerate(("elf", "past", "present", "future")):
    n = len(parts); exec("# " + sec[k], ns); P[name] = parts[n:]
rack, P["elf"] = P["elf"][:15], P["elf"][15:]; grave = [P["future"].pop()]; txt = [o for o in bpy.data.objects if o.type == "FONT"]; grave.append(txt)
print({k: len(v) for k, v in P.items()}); assert [len(P[k]) for k in ("elf", "past", "present", "future")] == [39, 30, 43, 9]
S = bpy.context.scene; D = bpy.data; S.render.fps = FPS
def sel(L):
    for x in bpy.context.selected_objects: x.select_set(False)
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active = L[0]
# ---- skeletons: bone -> (parent, head, tail), in character space; and part -> bones that drive it
def side(d): return {k.replace("#", s): tuple(tuple((v[0]*q,) + v[1:]) if isinstance(v, tuple) else (v.replace("#", s) if v else v) for v in t) for k, t in d.items() for s, q in ((".L", -1), (".R", 1))}
up = lambda x, y, z, l=.08: ((x, y, z), (x, y, z + l))
if WHO == "elf":
    O = (-1.86, -.35, .825); H = .70
    B = {"root": (None, *up(0, 0, 0, .12)), "hips": ("root", (0, 0, .06), (0, 0, .26)), "spine": ("hips", (0, 0, .26), (0, 0, .50)), "head": ("spine", (0, 0, .50), (0, 0, .84)),
         "hat": ("head", (0, .01, .88), (.0, .01, 1.45)), "scarf1": ("spine", (-.25, -.22, .45), (-.25, -.46, .20)), "scarf2": ("scarf1", (-.25, -.46, .20), (-.25, -.60, .04)), "scarf3": ("scarf2", (-.25, -.60, .04), (-.25, -.60, -.30)), "mouth": ("head", *up(.05, -.27, H - .15))}
    B.update(side({"eye#": ("head", (.098, -.288, H + .045), (.098, -.288, H + .125)), "ear#": ("head", (.27, 0, H), (.57, -.03, H + .10)), "thigh#": ("hips", (.13, -.10, .09), (.165, -.47, .06)), "shin#": ("thigh#", (.165, -.47, .06), (.175, -.53, -.17)), "foot#": ("shin#", (.175, -.53, -.17), (.185, -.70, -.22))}))
    for s, sh, el, wr in ((".L", (-.20, -.05, .39), (-.36, -.27, .23), (-.14, -.44, .235)), (".R", (.20, -.05, .39), (.40, -.25, .27), (.20, -.43, .397))):
        B["arm" + s] = ("spine", sh, el); B["fore" + s] = ("arm" + s, el, wr); B["hand" + s] = ("fore" + s, wr, tuple(Vector(wr) + Vector((0, -.08, 0))))
    SC = ["scarf1", "scarf2", "scarf3"]
    M = {0: ["hips", "spine"], 1: ["thigh.L", "shin.L"], 2: ["foot.L"], 3: ["thigh.R", "shin.R"], 4: ["foot.R"], 5: ["head"], 6: ["ear.L", "head"], 7: ["ear.R", "head"], 8: ["eye.L"], 9: ["eye.R"], 10: ["head"], 11: ["mouth"], 12: ["head"], 13: ["head"], 14: ["hat"], 15: ["hat"], 16: ["hat"], 17: ["spine"],
         18: SC, **{i: ["scarf3"] for i in range(19, 24)}, 24: SC, **{i: ["scarf3"] for i in range(25, 30)}, **{i: ["hand.L"] for i in range(30, 34)}, 34: ["arm.L", "fore.L"], 35: ["hand.L"], 36: ["arm.R", "fore.R"], 37: ["hand.R"], 38: ["hand.R"]}
elif WHO == "past":
    O = (-.56, -.10, 0); B = {"root": (None, *up(0, 0, 0, .12)), "body1": ("root", (0, 0, .02), (0, 0, .42)), "body2": ("body1", (0, 0, .42), (0, 0, .82)), "body3": ("body2", (0, 0, .82), (0, 0, 1.18)), "wick": ("body3", (0, 0, 1.18), (0, 0, 1.27)), "flame1": ("wick", (0, 0, 1.27), (0, 0, 1.47)), "flame2": ("flame1", (0, 0, 1.47), (0, 0, 1.70)), "mouth": ("body2", *up(0, -.387, .612))}
    B.update(side({"eye#": ("body2", (.125, -.372, .78), (.125, -.372, .86))})); c3 = ["body1", "body2", "body3"]
    B.update({"arm.L": ("body3", (-.33, -.12, .88), (-.54, -.24, .74)), "fore.L": ("arm.L", (-.54, -.24, .74), (-.55, -.44, .92)), "hand.L": ("fore.L", (-.55, -.44, .92), (-.55, -.47, 1.06)),
              "arm.R": ("body3", (.32, -.08, .93), (.73, -.24, .80)), "fore.R": ("arm.R", (.73, -.24, .80), (.60, -.485, .70)), "hand.R": ("fore.R", (.60, -.485, .70), (.53, -.50, .71))})
    CAP0 = Vector(ns["SNUFF"]) - Vector(O); CAPQ = Euler(ns["SNUFFROT"]).to_quaternion(); B["cap"] = ("body3", tuple(CAP0), tuple(CAP0 + CAPQ@Vector((0, 0, .3))))
    M = {0: c3, **{i: c3 for i in range(1, 6)}, 6: ["eye.L"], 7: ["body2"], 8: ["eye.R"], 9: ["body2"], 10: ["body2"], 11: ["mouth"], 12: ["wick"], 13: ["flame1", "flame2"], 14: ["flame1", "flame2"], **{i: ["root"] for i in range(15, 23)},
         23: ["arm.L", "fore.L"], 24: ["hand.L"], 25: ["hand.L"], 26: ["cap"], 27: ["arm.R", "fore.R"], 28: ["hand.R"], 29: ["hand.R"]}
elif WHO == "present":
    O = (.72, .12, 0); B = {"root": (None, *up(0, 0, 0, .12)), "body1": ("root", (0, 0, .02), (0, 0, .75)), "body2": ("body1", (0, 0, .75), (0, 0, 1.45)), "crown": ("body2", (0, -.06, 1.45), (0, -.06, 1.75)), "beard1": ("body2", (0, -.55, 1.05), (0, -.64, .82)), "beard2": ("beard1", (0, -.64, .82), (0, -.68, .50)), "nose": ("body2", *up(0, -.655, 1.165))}
    B.update(side({"eye#": ("body2", (.105, -.545, 1.255), (.105, -.545, 1.335)), "brow#": ("body2", (.12, -.54, 1.36), (.12, -.54, 1.44)), "tash#": ("body2", (.02, -.735, 1.07), (.26, -.66, 1.09)), "arm#": ("body2", (.62, -.06, 1.02), (.86, -.22, .80)), "fore#": ("arm#", (.86, -.22, .80), (.72, -.50, .62)), "hand#": ("fore#", (.72, -.50, .62), (.62, -.62, .58))}))
    B.update({"arm.R": ("body2", (.60, -.06, 1.04), (.92, -.16, 1.06)), "fore.R": ("arm.R", (.92, -.16, 1.06), (.97, -.31, 1.40)), "hand.R": ("fore.R", (.97, -.31, 1.40), (.97, -.34, 1.58)), "flame1": ("hand.R", (1.06, -.37, 1.91), (1.06, -.37, 2.14)), "flame2": ("flame1", (1.06, -.37, 2.14), (1.06, -.37, 2.42)), "sheath": ("body1", (.42, -.72, .50), (.74, -.80, .07))})
    M = {0: ["body1", "body2"], 1: ["body2"], 2: ["body2"], 3: ["body2"], **{i: ["beard1"] for i in (4, 5, 6)}, **{i: ["beard2"] for i in (7, 8, 9)}, 10: ["body2"], 11: ["eye.L"], 12: ["eye.R"], 13: ["nose"], 14: ["tash.L"], 15: ["brow.L"], 16: ["tash.R"], 17: ["brow.R"], **{i: ["crown"] for i in range(18, 28)}, 28: ["root", "body1"], 29: ["body1"], 30: ["body1"], 31: ["sheath"], 32: ["sheath"], 33: ["sheath"], 34: ["arm.L", "fore.L"], 35: ["hand.L"], 36: ["hand.L"], 37: ["arm.R", "fore.R"], 38: ["hand.R"], 39: ["hand.R"], 40: ["hand.R"], 41: ["flame1", "flame2"], 42: ["flame1", "flame2"]}
elif WHO == "future":
    O = (2.34, .02, 0); B = {"root": (None, *up(0, 0, 0, .12)), "hem": ("root", (0, 0, .02), (0, 0, .45)), "body1": ("hem", (0, 0, .45), (0, 0, .95)), "body2": ("body1", (0, 0, .95), (0, 0, 1.30)), "head": ("body2", (0, 0, 1.30), (0, 0, 1.85)), "hood1": ("head", (0, 0, 1.85), (.08, 0, 2.12)), "hood2": ("hood1", (.08, 0, 2.12), (.29, 0, 2.38)),
         "arm.L": ("body2", (-.26, -.10, 1.13), (-.47, -.32, 1.10)), "fore.L": ("arm.L", (-.47, -.32, 1.10), (-.62, -.50, 1.05)), "hand.L": ("fore.L", (-.62, -.50, 1.05), (-.685, -.59, 1.03)), "point1": ("hand.L", (-.685, -.59, 1.03), (-.78, -.63, .995)), "point2": ("point1", (-.78, -.63, .995), (-.82, -.65, .865)), "eye.L": ("head", *up(-.092, -.262, 1.625)), "eye.R": ("head", *up(.052, -.262, 1.625))}
    M = {0: ["hem", "body1", "body2", "head", "hood1", "hood2"], 1: ["head"], 2: ["eye.L"], 3: ["eye.R"], 4: ["arm.L", "fore.L"], 5: ["hand.L"], 6: ["point1", "point2"], 7: ["hand.L"], 8: ["hand.L"]}
# ---- mesh: decimate, group by finish, bake the clay shader to an atlas
def seg(p, a, b): d = b - a; t = max(0, min(1, (p - a).dot(d)/d.length_squared)); return (p - a - d*t).length
def finish(L, budget, name, origin):
    objs = [o for part in L for o in part]
    for o in list(objs):
        if o.type != "MESH": sel([o]); bpy.ops.object.convert(target="MESH")
    tri = {o: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs}; k = budget/sum(tri.values())
    for o in objs:
        want = max(90, tri[o]*k)
        if want < tri[o]: m = o.modifiers.new("d", "DECIMATE"); m.ratio = want/tri[o]; sel([o]); bpy.ops.object.convert(target="MESH")
    for o in objs:
        for p in o.data.polygons: p.use_smooth = True
    used = {m for o in objs for m in o.data.materials}
    hot = {m for m in used if m.name.startswith("clay") and m.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value > 0 and WHO in ("past", "present")}
    keep = {m for m in used if m.name.startswith("bead")} | hot; clay = [o for o in objs if o.data.materials[0] not in keep]; rest = [o for o in objs if o not in clay]
    sel(clay); bpy.ops.object.join(); body = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004); bpy.ops.object.mode_set(mode="OBJECT")
    S.render.engine = "CYCLES"; S.cycles.samples = 4; S.cycles.use_denoising = False; S.render.bake.margin = 6; im = {}
    for kind, cs in (("color", "sRGB"), ("normal", "Non-Color")):
        i = D.images.new(f"{name}_{kind}", TEX, TEX); i.colorspace_settings.name = cs; im[kind] = i
        for m in body.data.materials: t = m.node_tree.nodes.new("ShaderNodeTexImage"); t.image = i; m.node_tree.nodes.active = t
        if kind == "color": bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
        else: bpy.ops.object.bake(type="NORMAL")
        i.file_format = "PNG"; i.pack()
    m = D.materials.new(name + "_clay"); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]; b.inputs["Roughness"].default_value = .62
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = im["color"]; nt.links.new(t.outputs[0], b.inputs["Base Color"]); t = nt.nodes.new("ShaderNodeTexImage"); t.image = im["normal"]; n = nt.nodes.new("ShaderNodeNormalMap"); nt.links.new(t.outputs[0], n.inputs["Color"]); nt.links.new(n.outputs[0], b.inputs["Normal"])
    for p in body.data.polygons: p.material_index = 0
    body.data.materials.clear(); body.data.materials.append(m)
    for h in keep: # flat materials for eyes, void and fire: glTF can carry these as they are
        b0 = h.node_tree.nodes["Principled BSDF"]; g = D.materials.new(h.name + "_flat"); g.use_nodes = True; b1 = g.node_tree.nodes["Principled BSDF"]
        c = b0.inputs["Emission Color"].default_value[:] if h in hot else b0.inputs["Base Color"].default_value[:]
        b1.inputs["Base Color"].default_value = c; b1.inputs["Roughness"].default_value = b0.inputs["Roughness"].default_value; e = b0.inputs["Emission Strength"].default_value
        if e: b1.inputs["Emission Color"].default_value = c; b1.inputs["Emission Strength"].default_value = 1
        for o in rest:
            if o.data.materials[0] == h: o.data.materials[0] = g
    sel([body] + rest); bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); o = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.data.transform(Matrix.Translation(-Vector(origin))); o.name = name; return o
def export(path, **k): bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_image_format="JPEG", export_jpeg_quality=90, **k)
if WHO == "props":
    BUDGET = {}
    for L, n, o, b in ((rack, "rack", (-1.86, -.35, 0), 5000), (grave, "grave", (1.66, -.95, 0), 2500)): x = finish(L, b, n, o); sel([x]); export(os.path.join(OUTD, n + ".glb"), export_animations=False)
    print("done", round(time.time() - T0, 1)); sys.exit(0)
if WHO == "hands":     # the stagehands: a mitten that pushes props in from the wings, a candy cane that hooks them out. Both reach in from +x.
    BUDGET = {}; N_ = ns
    def fresh(f): n = len(parts); f(); return parts[n:]
    def hand():        # palm at x 0, facing -x, fingers up
        W = N_["WHITE"]; N_["blob"]((.13, 0, 0), .25, W, (.62, .95, 1.05), seed=2)
        for k, (y, h, q) in enumerate(((-.20, .43, .92), (-.065, .52, 1), (.075, .50, 1), (.205, .40, .9))): N_["roll"]([((.13, y*.8, .10), 1.05), ((.085, y*1.05, .30), 1), ((.07, y*1.2, h), .92*q)], .088, W, k + 3)
        N_["roll"]([((.16, -.12, -.04), 1.1), ((.13, -.30, .06), 1), ((.07, -.37, .20), .9)], .085, W, 9)
        N_["roll"]([((.36, .19*math.cos(t), .19*math.sin(t) - .05), 1) for t in np.linspace(0, 2*math.pi, 13)], .075, N_["RED"], 4, 6)
        for k in range(16): N_["roll"]([((.38 + k*.41, 0, -.05), .86), ((.585 + k*.41, 0, -.05), 1.08), ((.79 + k*.41, 0, -.05), .86)], .175, N_["GREEN"] if k % 2 == 0 else N_["CREAM"], k + 20, 4)
    def cane():        # shaft along +x from 0, the crook curls down and away from the audience
        R_, T_ = .50, math.radians(52); path = [(6.6, 0, 0), (4.4, 0, 0), (2.2, 0, 0), (.9, 0, 0), (0, 0, 0)] + [(-R_*math.sin(t), (R_ - R_*math.cos(t))*math.sin(T_), -(R_ - R_*math.cos(t))*math.cos(T_)) for t in np.linspace(.35, 3.5, 10)]
        N_["roll"]([(p, 1) for p in path], .095, N_["WHITE"], 1, 8)
        P_ = [Vector(p) for p in path]; L_ = []                      # a thin red roll wound round it, like on a real one
        for a_, b_ in zip(P_, P_[1:]): n_ = max(2, int((b_ - a_).length/.03)); L_ += [a_ + (b_ - a_)*(i/n_) for i in range(n_)]
        w, d_, up = [], 0, Vector((0, 0, 1))
        for i in range(1, len(L_) - 1):
            t_ = (L_[i+1] - L_[i-1]).normalized(); d_ += (L_[i] - L_[i-1]).length; u_ = (up - t_*up.dot(t_)).normalized(); v_ = t_.cross(u_); q = d_*2*math.pi/.42
            if i % 2: w.append(((*(L_[i] + (u_*math.cos(q) + v_*math.sin(q))*.078),), 1))
        N_["roll"](w, .042, N_["RED"], 6, 3)
    for f, n, b in ((hand, "hand", 5200), (cane, "cane", 5200)): x = finish(fresh(f), b, n, (0, 0, 0)); sel([x]); export(os.path.join(OUTD, n + ".glb"), export_animations=False)
    print("done", round(time.time() - T0, 1)); sys.exit(0)
if WHO == "stage":
    BUDGET = {}; N_ = ns; random_ = __import__("random").Random(3); noise = N_["noise"]
    def fresh(f): n = len(parts); f(); return parts[n:]
    def sheet(nx, nz, fn, m, thick=.05):
        V = [fn(i/nx, j/nz) for j in range(nz + 1) for i in range(nx + 1)]; F = [(j*(nx+1) + i, j*(nx+1) + i + 1, (j+1)*(nx+1) + i + 1, (j+1)*(nx+1) + i) for j in range(nz) for i in range(nx)]
        o = N_["mk"](V, F, m); N_["press"](o, .035, 26, .22, .022, nx); q = o.modifiers.new("t", "SOLIDIFY"); q.thickness = thick; q.offset = 1; sel([o]); bpy.ops.object.convert(target="MESH"); return bpy.context.object
    def fold(x, z): return .15*math.sin(x*9.2 + .5*math.sin(z*1.1 + x)) + .05*math.sin(x*21 + 1.3)
    def curtain():
        N_["roll"]([((x, fold(x, .1) - .02, .10), 1) for x in np.linspace(-2.08, 2.08, 46)], .075, N_["YELLOW"], 3, 4)
    c = [[sheet(210, 60, lambda u, v: (-2.1 + 4.2*u, fold(-2.1 + 4.2*u, 4.8*v), .08 + 4.8*v), N_["RED"])]] + fresh(curtain)
    def swag(k):
        x0 = -5.25 + 2.1*k
        def f(u, v): w = 2*u - 1; d = .42 + .55*(1 - w*w); return (x0 + 1.05 + 1.08*w, -.10 - .20*math.sin(math.pi*min(1, v*1.05))*(1 - .5*w*w) - .035*math.sin(v*17), -d*v)
        L = [[sheet(48, 40, f, N_["RED"], .04)]]
        L += fresh(lambda: N_["roll"]([((x0 + 1.05 + 1.08*w, -.16, -(.42 + .55*(1 - w*w)) + .01), 1) for w in np.linspace(-.97, .97, 11)], .052, N_["YELLOW"], k, 6)); return L
    val = [p for k in range(5) for p in swag(k)]
    WOOD = N_["clay"]((.36, .155, .055)); board = fresh(lambda: N_["slab"]((0, 0, -.08), (10.6, .78, .16), WOOD, (0, 0, 0), 5, .22))
    def tv():
        N_["slab"]((0, 0, .80), (1.75, .62, 1.30), N_["ORANGE"], (0, 0, 0), 2, .20); N_["slab"]((-.20, -.275, .82), (1.20, .14, .96), N_["INK"], (0, 0, 0), 3, .4)
        for z, c_ in ((1.10, N_["WHITE"]), (.84, N_["WHITE"])): N_["blob"]((.63, -.33, z), .095, c_, (1, .55, 1))
        for k in range(3): N_["roll"]([((.53, -.325, .60 - k*.075), 1), ((.73, -.325, .60 - k*.075), 1)], .018, N_["INK"], k)
        for s in (-1, 1): N_["roll"]([((s*.06, 0, 1.42), 1), ((s*.42, 0, 1.92), .8)], .024, N_["INK"], s + 3); N_["blob"]((s*.43, 0, 1.94), .055, N_["RED"]); N_["roll"]([((s*.55, 0, .20), 1.1), ((s*.66, 0, .03), .8)], .062, N_["WOODY"], s + 5)
    ns["WOODY"] = WOOD; t = fresh(tv)
    stone = fresh(lambda: N_["turn"]([(0, 0), (.60, 0), (.62, .08), (.605, .60), (.545, .92), (.34, 1.16), (0, 1.235)], N_["STONE"], (0, 0, 0), .30, seed=35, dents=16, dr=.13, dd=.012, n=160))
    fnt = D.fonts.load(os.path.join(HERE, "fonts", "Chango-Regular.ttf")); CR = N_["CREAM"]; title = []
    for txt_, z, sz in (("The Elf", .62, 1.02), ("on the Rack", -.38, .80)):
        cu = D.curves.new("t", "FONT"); cu.body = txt_; cu.font = fnt; cu.size = sz; cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = .075; cu.bevel_depth = .035; cu.bevel_resolution = 4; cu.space_character = 1.08; o = bpy.data.objects.new("t", cu); S.collection.objects.link(o); o.location = (0, 0, z); o.rotation_euler = (math.pi/2, 0, 0)
        sel([o]); bpy.ops.object.convert(target="MESH"); o = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); q = o.modifiers.new("w", "WELD"); q.merge_threshold = .0008; q = o.modifiers.new("r", "REMESH"); q.mode = "VOXEL"; q.voxel_size = .017; q = o.modifiers.new("s", "SMOOTH"); q.iterations = 5; sel([o]); bpy.ops.object.convert(target="MESH"); o = bpy.context.object; o.data.materials.clear(); o.data.materials.append(CR); N_["smooth"](o); N_["press"](o, .016, 60, .09, .012, 4); title.append([o])
    for L, n, b in ((c, "curtain", 6000), (val, "valance", 7000), (board, "board", 900), (t, "tv", 4500), (stone, "stone", 2500), (title, "title", 15000)): x = finish(L, b, n, (0, 0, 0)); sel([x]); export(os.path.join(OUTD, n + ".glb"), export_animations=False)
    print("done", round(time.time() - T0, 1)); sys.exit(0)
if WHO == "theatre":
    BUDGET = {}; N_ = ns; slab, roll, blob, turn, clay = (N_[k] for k in ("slab", "roll", "blob", "turn", "clay")); rr = __import__("random").Random(5)
    GOLD = clay((.80, .40, .06)); MAROON = clay((.23, .018, .022)); IVORY = clay((.80, .62, .38)); W3 = [clay(c) for c in ((.33, .150, .060), (.27, .115, .045), (.38, .185, .080))]; BULB = N_["bead"]((1, .72, .30), 5); GRN = N_["GREEN"]; RED_ = N_["RED"]
    def fresh(f): n = len(parts); f(); return parts[n:]
    def flat(poly, m, t=.10, y=0, vox=.035, seed=0):
        poly = poly if sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(poly, poly[1:] + poly[:1])) < 0 else poly[::-1]; n = len(poly); V = [(x, y - t/2, z) for x, z in poly] + [(x, y + t/2, z) for x, z in poly]; o = N_["mk"](V, [tuple(range(n))[::-1], tuple(range(n, 2*n))] + [(i, (i+1) % n, n + (i+1) % n, n + i) for i in range(n)], m)
        q = o.modifiers.new("r", "REMESH"); q.mode = "SMOOTH"; q.octree_depth = 6; q.scale = .9; q.use_remove_disconnected = False; q = o.modifiers.new("s", "SMOOTH"); q.iterations = 3; sel([o]); bpy.ops.object.convert(target="MESH"); o = bpy.context.object; o.data.materials.clear(); o.data.materials.append(m); assert len(o.data.vertices) > 400, "remesh did nothing"; N_["smooth"](o); z_ = min(1, (max(p[0] for p in poly) - min(p[0] for p in poly))/.8); N_["press"](o, .014*z_, 10, .2*z_, .02*z_*z_, seed); parts.append([o])
    HOLE = (-2.154, 2.154, -.75, 1.35)   # x0 x1 y0 y1: the trapdoor in the floor, planks 4 to 8
    def lift():   # the platform, its planks level with the stage floor at z 0
        x0, x1, y0, y1 = HOLE; w = 11.2/13
        for i in range(4, 9): x = -5.6 + w*(i + .5); slab((x, (y0 + y1)/2, -.055), (w - .025, y1 - y0 - .10, .11), W3[(i*2) % 3], (0, 0, 0), i, .22); [blob((x + s*w*.28, y, .002), .022, N_["INK"], (1, 1, .4), seg=12) for s in (-1, 1) for y in (y0 + .16, y1 - .16)]
        slab((0, (y0 + y1)/2, -.19), (4.20, y1 - y0 - .08, .18), MAROON, (0, 0, 0), 9, .2)
        for y in (y0 + .05, y1 - .05): roll([((x, y, -.035), 1) for x in np.linspace(-2.10, 2.10, 7)], .036, GOLD, 4, 5); roll([((x, y, -.285), 1) for x in np.linspace(-2.10, 2.10, 7)], .036, GOLD, 5, 5)
        for x in (-2.10, 2.10): roll([((x, y, -.035), 1) for y in np.linspace(y0 + .05, y1 - .05, 5)], .036, GOLD, 6, 5)
        for i in range(8): blob((-1.75 + i*.5, y0 + .035, -.16), .062, BULB, (1, .8, 1), seg=20)
    def liftarm():   # one arm of the scissor, 2 long; the page stacks and angles them
        STEEL = clay((.34, .37, .42)); slab((0, 0, 0), (2.0, .07, .13), STEEL, (0, 0, 0), 1, .4)
        for x in (-.95, 0, .95): blob((x, -.05, 0), .062, GOLD, (1, .6, 1), seg=20)
    def graveyard():   # everything on the platform except the headstones: snow, a fresh grave, fence, dead tree, lantern, crow
        x0, x1, y0, y1 = -2.06, 2.06, -.66, 1.28; WH = N_["WHITE"]; INK_ = N_["INK"]; SOIL = clay((.105, .055, .035)); BARK = clay((.17, .10, .085)); nx, ny = 84, 40; noise = N_["noise"]
        def top(u, v):
            x = x0 + (x1 - x0)*u; y = y0 + (y1 - y0)*v; e = min(u*(x1 - x0), (1 - u)*(x1 - x0), v*(y1 - y0), (1 - v)*(y1 - y0)); k = min(1, e/.16); k = math.sqrt(max(0, 1 - (1 - k)**2))
            return (x, y, .012 + k*(.10 + .06*noise.noise(Vector((x*1.3, y*1.6, 2))) + .13*math.exp(-((x + 1.55)**2 + (y - .85)**2)/.18) + .07*max(0, y - .3)))
        V = [top(i/nx, j/ny) for j in range(ny + 1) for i in range(nx + 1)]; q = N_["mk"](V, [(j*(nx+1) + i, j*(nx+1) + i + 1, (j+1)*(nx+1) + i + 1, (j+1)*(nx+1) + i) for j in range(ny) for i in range(nx)], WH); N_["press"](q, .02, 16, .16, .025, 3); parts.append([q])
        blob((-.80, -.30, .085), .5, SOIL, (1.02, .56, .24), lump=.03, seed=4)                       # the fresh grave
        for i in range(9): blob((-.80 + rr.uniform(-.55, .55), -.30 + rr.uniform(-.30, .20), .17), rr.uniform(.04, .075), SOIL, (1, 1, .8), seed=i, seg=16)
        roll([((-.02, -.36, .16), 1), ((.06, -.30, .62), 1), ((.12, -.26, 1.0), 1)], .030, BARK, 2); roll([((.03, -.27, 1.02), 1), ((.21, -.25, .98), 1)], .034, BARK, 3); slab((-.045, -.375, .17), (.23, .05, .30), clay((.34, .37, .42)), (-.13, .17, 0), 4, .4)   # shovel
        def post(x, y, h=.72): roll([((x, y, .02), 1), ((x, y, h), 1)], .026, INK_, 1, 4); turn([(0, h - .03), (.052, h), (.036, h + .06), (0, h + .15)], INK_, (x, y, 0), n=16, rows=12, dents=0, lump=0); 
        def rail(a, b, z): roll([((*a, z), 1), ((*b, z), 1)], .022, INK_, 2, 6)
        for i in range(17): post(-1.92 + i*.24, 1.18, .72 + (.06 if i % 4 == 0 else 0))
        for s in (-1.92, 1.92):
            for i in range(1, 4): post(s, 1.18 - i*.24)
            for z in (.24, .60): rail((s, 1.18), (s, .42), z)
            slab((s, .40, .42), (.17, .17, .84), N_["STONE"], (0, 0, 0), 3, .2); blob((s, .40, .90), .115, WH, (1.1, 1.1, .7), seg=24)
        for z in (.24, .60): rail((-1.94, 1.18), (1.94, 1.18), z)
        for i in (0, 4, 8, 12, 16): blob((-1.92 + i*.24, 1.18, .94), .06, WH, (1, 1, .7), seg=16)
        tx, ty = -1.55, .82      # the tree, bare, leaning over the grave
        roll([((tx - .06, ty, .05), 1.5), ((tx, ty, .55), 1.05), ((tx - .10, ty, 1.10), .9), ((tx + .05, ty, 1.62), .72), ((tx - .02, ty, 2.12), .42), ((tx + .10, ty, 2.42), .2)], .135, BARK, 6)
        for P_ in ([(tx - .08, 1.12, .7), (tx + .34, 1.55, .6), (tx + .78, 1.62, .5), (tx + 1.12, 1.92, .25)], [(tx + .55, 1.60, .5), (tx + .92, 1.50, .3)], [(tx - .05, 1.40, .6), (tx - .34, 1.78, .45), (tx - .30, 2.16, .2)], [(tx + .02, 1.80, .5), (tx + .36, 2.10, .35), (tx + .42, 2.40, .18)], [(tx - .28, 1.72, .4), (tx - .52, 1.86, .2)]): roll([((x, ty - .02, z), q) for x, z, q in P_], .105, BARK, 7)
        for x, z, q in ((tx + .36, 1.64, .12), (tx + .72, 1.70, .10), (tx + .33, 2.15, .07), (tx - .33, 1.86, .07)): blob((x, ty - .02, z), q, WH, (1.5, .75, .5), seg=24)
        lx, ly, lz = -1.76, -.34, .10      # a lantern left in the snow by the grave
        turn([(0, lz), (.15, lz), (.14, lz + .07), (0, lz + .07)], GOLD, (lx, ly, 0), n=32, rows=12, dents=0); blob((lx, ly, lz + .22), .115, BULB, (1, 1, 1.2), seg=28); turn([(0, lz + .38), (.16, lz + .38), (.05, lz + .52), (0, lz + .54)], GOLD, (lx, ly, 0), n=32, rows=16, dents=0)
        roll([((lx + .10*math.cos(t), ly, lz + .54 + .10*math.sin(t)), 1) for t in np.linspace(0, math.pi, 7)], .014, INK_, 1)
        for k in range(4): a = k*math.pi/2 + .78; roll([((lx + .13*math.cos(a), ly + .13*math.sin(a), lz + .06), 1), ((lx + .13*math.cos(a), ly + .13*math.sin(a), lz + .39), 1)], .013, GOLD, 1, 3)
        cx, cy, cz = 1.92, .38, .97      # the crow, on the right gatepost
        blob((cx, cy, cz + .10), .13, INK_, (.85, 1.15, .95), (-.35, 0, 0)); blob((cx - .03, cy - .11, cz + .27), .085, INK_); turn([(0, 0), (.034, 0), (.020, .07), (0, .12)], GOLD, (cx - .045, cy - .175, cz + .265), n=16, rows=12, dents=0).rotation_euler = (1.65, 0, -.2); roll([((cx + .02, cy + .10, cz + .08), 1), ((cx + .03, cy + .30, cz + .02), .6)], .045, INK_, 1)
        for s in (-1, 1): blob((cx - .03 + s*.045, cy - .180, cz + .30), .017, BULB, seg=16)
    def floor():
        n = 13; w = 11.2/n
        for i in range(n):
            x = -5.6 + w*(i + .5); cut = rr.uniform(-1.4, 1.2)
            trap = 4 <= i <= 8; spans = ((-2.75, HOLE[2] - .012), (HOLE[3] + .012, 2.6)) if trap else ((-2.75, cut - .012), (cut + .012, 2.6))
            for y0, y1 in spans: slab((x, (y0 + y1)/2, -.055), (w - .025, y1 - y0, .11), W3[rr.randrange(3)], (0, 0, 0), i, .22)
            for y in (-2.62, HOLE[2] - .1, HOLE[3] + .1) if trap else (-2.62, cut - .1, cut + .1): blob((x - w*.28, y, .002), .022, N_["INK"], (1, 1, .4), seg=12); blob((x + w*.28, y, .002), .022, N_["INK"], (1, 1, .4), seg=12)
    def lights():
        slab((0, -2.86, -.36), (11.2, .14, .60), MAROON, (0, 0, 0), 3, .3); roll([((x, -2.90, -.045), 1) for x in np.linspace(-5.6, 5.6, 9)], .062, GOLD, 2, 6); roll([((x, -2.93, -.60), 1) for x in np.linspace(-5.6, 5.6, 9)], .045, GOLD, 5, 6)
        for i in range(12): blob((-5.06 + i*.92, -2.945, -.32), .085, GOLD, (1, .35, 1), seg=20)
        for i in range(9): x = -4.0 + i; blob((x, -2.66, .07), .165, GOLD, (1, .42, .95), seg=28); blob((x, -2.54, .135), .095, BULB, (1, .8, 1.1), seg=20)
    def arch():
        for s in (-1, 1):
            x = s*4.62; slab((x, -2.05, .17), (.92, .80, .34), GOLD, (0, 0, 0), 1, .2)
            turn([(0, .30), (.36, .30), (.38, .38), (.29, .52), (.265, .9), (.25, 2.6), (.245, 4.1), (.29, 4.25), (.36, 4.42), (.33, 4.52), (0, 4.55)], IVORY, (x, -2.05, 0), 1, seed=s + 4, wave=lambda t, z: .055*math.cos(12*t)*(.55 < z < 4.15)); slab((x, -2.05, 4.62), (.90, .78, .22), GOLD, (0, 0, 0), 2, .25)
            for z in (.62, 4.12): roll([((x + .285*math.cos(t), -2.05 + .285*math.sin(t), z), 1) for t in N_["RING"]], .045, GOLD, 3, 5)
            roll([((x + .31*math.cos(t), -2.05 + .31*math.sin(t), .9 + 3.0*t/(6*math.pi)), 1) for t in np.linspace(0, 6*math.pi, 40)], .052, GRN, 8, 4)
            for k in range(12): t = (k + .5)/12*6*math.pi; blob((x + .37*math.cos(t), -2.05 + .37*math.sin(t), .9 + 3.0*t/(6*math.pi)), .055, RED_ if k % 2 else GOLD, seg=16)
        slab((0, -2.05, 5.05), (10.2, .55, .66), MAROON, (0, 0, 0), 4, .2); roll([((x, -2.36, 4.78), 1) for x in np.linspace(-5.0, 5.0, 9)], .062, GOLD, 6, 6); roll([((x, -2.36, 5.36), 1) for x in np.linspace(-5.0, 5.0, 9)], .075, GOLD, 7, 6)
        for k in range(6):
            x0 = -4.2 + k*1.4; roll([((x0 + 1.4*u, -2.42, 5.20 - 1.05*u*(1 - u)), 1 + .25*math.sin(u*40)) for u in np.linspace(0, 1, 15)], .070, GRN, k, 4)
            for u in (.2, .5, .8): blob((x0 + 1.4*u, -2.50, 5.17 - 1.05*u*(1 - u)), .060, (RED_, GOLD)[(k + int(u*10)) % 2], seg=18)
        roll([((.44*math.cos(t), -2.46, 5.10 + .44*math.sin(t)), 1 + .16*math.sin(t*9)) for t in np.linspace(-math.pi/2, 1.5*math.pi, 31)], .125, GRN, 9, 4)
        for k in range(9): t = k/9*2*math.pi + .3; blob((.44*math.cos(t), -2.59, 5.10 + .44*math.sin(t)), .058, GOLD if k % 3 else RED_, seg=18)
        for s in (-1, 1): blob((s*.15, -2.63, 4.70), .13, RED_, (1.25, .5, .8), (0, s*.35, 0), seg=24); roll([((0, -2.63, 4.69), 1), ((s*.13, -2.63, 4.50), 1), ((s*.20, -2.62, 4.36), .8)], .045, RED_, s + 2)
        blob((0, -2.68, 4.70), .07, RED_, seg=20)
    def town():
        T_ = [clay(c) for c in ((.115, .155, .245), (.155, .135, .250), (.090, .175, .230), (.185, .150, .215))]; X_ = -4.75
        for k, (w, h, g) in enumerate(((1.15, 1.35, .55), (1.0, 1.95, .60), (1.35, 1.25, .75), (.85, 2.75, .70), (1.30, 1.30, .50), (1.05, 1.80, .65), (1.25, 1.20, .70), (1.05, 2.05, .55), (1.1, 1.4, .6))):
            x0, x1 = X_, X_ + w; X_ += w - .02; y = 2.15 + .10*(k % 2); c = (x0 + x1)/2; ch = x0 + w*.22; zc = h + g*.44
            P_ = [(x0, -.02), (x1, -.02), (x1, h), (c, h + g), (ch + .10, zc + .04), (ch + .10, zc + .30), (ch - .10, zc + .30), (ch - .10, h + g*max(0, (ch - .10 - x0)/(c - x0))), (x0, h)] if k != 3 else [(x0, -.02), (x1, -.02), (x1, h), (c, h + g*1.5), (x0, h)]
            flat(P_, T_[k % 4], .14, y, .035, k); gg = g*1.5 if k == 3 else g
            roll([((x0 - .04, y - .06, h - .02), 1), ((c, y - .06, h + gg + .03), 1.1), ((x1 + .04, y - .06, h - .02), 1)] if False else [((x0 - .05, y - .05, h - .03), .9), (((x0 + c)/2, y - .05, h + gg/2), 1.05), ((c, y - .05, h + gg + .02), 1)], .062, N_["WHITE"], k); roll([((x1 + .05, y - .05, h - .03), .9), (((x1 + c)/2, y - .05, h + gg/2), 1.05), ((c, y - .05, h + gg + .02), 1)], .062, N_["WHITE"], k + 3)
            if k != 3: blob((ch, y - .02, zc + .32), .10, N_["WHITE"], (1.25, 1, .5), seg=20)
            nx = 2 if w > .9 else 1; nz = max(1, int((h - .35)/.55))
            for i in range(nx):
                for j in range(nz):
                    if (i*3 + j*5 + k) % 4 == 3: continue
                    slab((c + (i - (nx - 1)/2)*w*.42, y - .09, .62 + j*.55), (.19, .05, .27), N_["YELLOW"], (0, rr.uniform(-.05, .05), 0), i + j, .25)
            if k == 3: blob((c, y - .10, 2.42), .27, N_["CREAM"], (1, .25, 1)); roll([((c, y - .18, 2.42), 1), ((c, y - .18, 2.60), 1)], .018, N_["INK"]); roll([((c, y - .18, 2.42), 1), ((c + .11, y - .18, 2.36), 1)], .018, N_["INK"])
        a = np.linspace(-1.25, 1.25, 16); flat([(-2.35 - .40*math.cos(t), 3.72 + .40*math.sin(t)) for t in a*1.25] + [(-2.35 + .20 - .33*math.cos(t), 3.72 + .33*math.sin(t)) for t in a[::-1]*1.25], N_["CREAM"], .10, 1.75, .02, 2); roll([((-2.45, 1.75, 4.10), 1), ((-2.45, 1.75, 5.4), 1)], .012, N_["INK"])
        for k, (x, z, q) in enumerate(((-3.5, 3.35, .20), (-.35, 3.65, .22), (.65, 3.15, .17), (1.5, 3.70, .21), (2.5, 3.25, .18), (3.4, 3.75, .22))):
            flat([(x + (q if i % 2 == 0 else q*.48)*math.sin(i*math.pi/5), z + (q if i % 2 == 0 else q*.48)*math.cos(i*math.pi/5)) for i in range(10)], N_["YELLOW"], .07, 1.75, .014, k); roll([((x, 1.75, z + q - .02), 1), ((x, 1.75, 5.4), 1)], .010, N_["INK"])
    def pin():
        CORK = clay((.55, .30, .13)); slab((0, 0, 0), (2.62, .14, 2.22), CORK, (0, 0, 0), 1, .2)
        for z in (-1.12, 1.12): slab((0, -.05, z), (2.86, .24, .17), W3[0], (0, 0, 0), 2, .3)
        for x in (-1.36, 1.36): slab((x, -.05, 0), (.17, .24, 2.36), W3[2], (0, 0, 0), 3, .3)
        for x in (-1.0, 1.0): roll([((x, 0, 1.18), 1), ((x*1.01, 0, 2.4), 1), ((x, 0, 4.2), 1)], .035, N_["CREAM"], 4); blob((x, 0, 1.22), .075, N_["CREAM"], seg=20)
    JOBS = ((floor, "floor", 7000), (lights, "footlights", 7000), (arch, "arch", 17000), (town, "town", 19000), (pin, "pinboard", 2500), (lift, "lift", 5500), (liftarm, "liftarm", 500), (graveyard, "graveyard", 17000))
    for f, n, b in JOBS:
        if len(ONLY) and n not in ONLY: continue
        x = finish(fresh(f), b, n, (0, 0, 0)); sel([x]); export(os.path.join(OUTD, n + ".glb"), export_animations=False); print("made", n, sum(len(p.vertices) - 2 for p in x.data.polygons), round(time.time() - T0, 1))
    sys.exit(0)
# skin weights are computed per part before joining, so a hand never drags the beard
bpy.context.view_layer.update()
for i, part in enumerate(P[WHO]):
    for o in part:
        if o.type != "MESH": sel([o]); bpy.ops.object.convert(target="MESH")
        bs = M[i]; G = {b: o.vertex_groups.new(name=b) for b in bs}; mw = o.matrix_world; off = Vector(O)
        for v in o.data.vertices:
            p = mw@v.co - off; w = [1/(1e-4 + seg(p, Vector(B[b][1]), Vector(B[b][2])))**(5 if len(bs) > 1 else 1) for b in bs]; t = sum(w)
            for b, q in zip(bs, w):
                if q/t > .01: G[b].add([v.index], q/t, "REPLACE")
body = finish(P[WHO], BUDGET[WHO], WHO, O)
arm = D.armatures.new(WHO + "_rig"); rig = D.objects.new(WHO + "_rig", arm); S.collection.objects.link(rig); sel([rig]); bpy.ops.object.mode_set(mode="EDIT")
for b, (par, h, t) in B.items():
    e = arm.edit_bones.new(b); e.head = h; e.tail = t
    if par: e.parent = arm.edit_bones[par]
bpy.ops.object.mode_set(mode="OBJECT"); body.parent = rig; m = body.modifiers.new("rig", "ARMATURE"); m.object = rig
sel([body]); bpy.ops.object.vertex_group_limit_total(group_select_mode="ALL", limit=4); bpy.ops.object.vertex_group_normalize_all(group_select_mode="ALL", lock_active=False)
# ---- animation: poses are written in character axes (x right, -y forward, z up), degrees
sin = lambda t, p=0: math.sin(2*math.pi*(t + p)); cos = lambda t, p=0: math.cos(2*math.pi*(t + p)); pos = lambda v: max(0, v)
def bump(t, a, b): return math.sin(math.pi*(t - a)/(b - a))**2 if a < t < b else 0
def ease(t, a, b): t = max(0, min(1, (t - a)/(b - a))); return t*t*(3 - 2*t)
def squash(q): return (1/math.sqrt(q), q)
blink = lambda t, *at: {f"eye{s}": {"s": (1, 1 - .9*max(bump(t, a, a + .07) for a in at))} for s in (".L", ".R")}
STAND = .648
def elf_stand(t, hop=0): return {"hips": {"l": (0, 0, STAND + hop)}, "thigh.L": {"r": (84, 0, 0)}, "thigh.R": {"r": (84, 0, 0)}, "shin.L": {"r": (-84, 0, 0)}, "shin.R": {"r": (-84, 0, 0)}}
def hat(a, b=None, up=0): b = a if b is None else b; return {"hat": {"r": (b*.30, a*.45, 0), "l": (0, 0, up)}}
def scarf(stand=0, sway=0, fly=0): return {"scarf1": {"r": (20*stand - fly*.5, 0, 0)}, "scarf2": {"r": (18*stand - fly*.5, sway*.5, 0)}, "scarf3": {"r": (-36*stand - fly, sway, 0)}}
TIP = Vector((.100, -.474, .316)); PAD = Vector((.05, -.46, .26)); AWAY = Vector((0, -.707, .707)); FACE = Vector((0, .707, .707))
def reach(tip, tilt=(0, 0, 0)):
    """Two-bone IK for the writing arm: put the pencil tip at a point, elbow staying out, hand keeping its grip."""
    sh, el, wr = (Vector(B[b][1]) for b in ("arm.R", "fore.R", "hand.R")); w = Euler([math.radians(v) for v in tilt]).to_quaternion(); W = tip - w@(TIP - wr)
    l1 = (el - sh).length; l2 = (wr - el).length; d = W - sh; D_ = min(d.length, (l1 + l2)*.999); u = d.normalized(); W = sh + u*D_
    c = (l1*l1 - l2*l2 + D_*D_)/(2*D_); h = math.sqrt(max(0, l1*l1 - c*c)); p = el - sh; p = (p - u*p.dot(u)).normalized(); E = sh + u*c + p*h
    qa = (el - sh).rotation_difference(E - sh); q2 = (qa@(wr - el)).rotation_difference(W - E); return {"arm.R": {"q": qa}, "fore.R": {"q": qa.inverted()@q2@qa}, "hand.R": {"q": (q2@qa).inverted()@w}}
def elf_write(t):
    """Two lines of scribble, a hard full stop, then a look up at you."""
    x, a, h = .10, .07, 0
    if t < .30: u = t/.30; x = .105 - .19*u; a = .075 + .020*sin(4*u); h = 0
    elif t < .36: u = ease(t, .30, .36); x = -.085 + .19*u; a = .075 - .085*u; h = .045*math.sin(math.pi*u)
    elif t < .60: u = (t - .36)/.24; x = .105 - .15*u; a = -.010 + .020*sin(3*u); h = 0
    else: x = -.045 + .150*ease(t, .70, 1); a = -.010 + .085*ease(t, .88, 1); h = .06*bump(t, .60, .67) + .05*bump(t, .70, 1)
    up_ = ease(t, .69, .76) - ease(t, .92, 1); down = 1 - up_
    tip = PAD + Vector((x, 0, 0)) + AWAY*a + FACE*(.026 + h); tip = tip.lerp(Vector((.27, -.52, .43)), up_)
    return {**reach(tip, (0, 10*sin(8*t)*(t < .6)*.6, 0)), "spine": {"r": (5*down, 0, 0), "s": squash(1 + .012*sin(t))}, "head": {"r": (17*down - 5*up_ + 1.5*sin(4*t)*(t < .6), 6*up_, 45*x*down - 3*up_)}, "mouth": {"s": (1 + .25*up_, 1 + .1*up_)},
            "shin.L": {"r": (7*sin(2*t), 0, 0)}, "shin.R": {"r": (-7*sin(2*t), 0, 0)}, **hat(5*sin(t, -.15), -4*down), **scarf(0, 4*sin(t)), **{k: {"s": (1 + .12*up_, (1 + .12*up_ - .35*down)*v["s"][1])} for k, v in blink(t, .665, .82).items()}}
def elf_talk(t):
    """Speaking to you: head up, pencil wagging."""
    g = Vector((.33 + .035*sin(2*t), -.56, .47 + .045*sin(4*t))); return {**reach(g, (8*sin(4*t), 14 + 12*sin(2*t), 0)), "spine": {"r": (3 + 1.5*sin(2*t), 0, 2*sin(t)), "s": squash(1 + .015*sin(4*t))}, "head": {"r": (-3 + 4*sin(4*t, .1), 5*sin(t), 6*sin(t, .2))}, "mouth": {"s": (1 + .12*sin(4*t), 1 + .7*abs(sin(4*t)))},
            "shin.L": {"r": (6*sin(t), 0, 0)}, "shin.R": {"r": (-6*sin(t), 0, 0)}, "ear.L": {"r": (0, 5*sin(2*t), 0)}, "ear.R": {"r": (0, -5*sin(2*t), 0)}, **hat(7*sin(2*t, -.12)), **scarf(0, 5*sin(t)), **blink(t, .45)}
def elf_idle(t): return {**elf_stand(t), "spine": {"r": (1.5*sin(t), 0, 0), "s": squash(1 + .02*sin(t))}, "head": {"r": (2*sin(t, .1), 4*sin(t), 10*sin(t, .25))}, "arm.L": {"r": (3*sin(t), 0, 0)}, "arm.R": {"r": (3*sin(t, .1), 0, 0)}, "ear.L": {"r": (0, 8*bump(t, .4, .5), 0)}, **hat(7*sin(t, -.15)), **scarf(1, 5*sin(t, -.1)), **blink(t, .2, .75)}
def elf_walk(t):
    d = {"hips": {"l": (0, 0, STAND - .030*abs(sin(t)) + .012), "r": (-3, 5*cos(t), 7*sin(t))}, "spine": {"r": (0, -4*cos(t), -9*sin(t))}, "head": {"r": (3*cos(2*t), -4*cos(t), 3*sin(t))}, "arm.L": {"r": (9*sin(t), 0, 0)}, "arm.R": {"r": (-14*sin(t), 0, 0)}, **hat(9*cos(t, -.12), 9*sin(2*t, -.1)), **scarf(1, 11*sin(t, -.1), 9 + 5*sin(2*t)), **blink(t, .5)}
    for s, p in ((".L", 0), (".R", .5)): d["thigh" + s] = {"r": (87 - 27*sin(t, p), 0, 0)}; d["shin" + s] = {"r": (-87 + 8 + 48*pos(cos(t, p)), 0, 0)}; d["foot" + s] = {"r": (-12*sin(t, p), 0, 0)}
    return d
def elf_jump(t):
    c = bump(t, 0, .28) + .8*bump(t, .70, .96); a = bump(t, .24, .74); d = elf_stand(t); k = 42*c
    d.update({"hips": {"l": (0, 0, STAND - .115*c + .46*a)}, "spine": {"r": (10*c, 0, 0), "s": squash(1 - .10*c + .07*a)}, "head": {"r": (8*c - 10*a, 0, 0)}, "arm.L": {"r": (-48*a, 0, -38*a)}, "arm.R": {"r": (-62*a, 0, 52*a)}, **hat(0, 24*c - 22*a, .20*bump(t, .34, .80)), **scarf(1, 0, -10*c + 46*bump(t, .42, .86)), **blink(t, .02)})
    for s in (".L", ".R"): d["thigh" + s] = {"r": (84 - k - 24*a, 0, 0)}; d["shin" + s] = {"r": (-84 + 2*k + 48*a, 0, 0)}; d["foot" + s] = {"r": (-k + 14*a, 0, 0)}
    return d
flick = lambda t, g=1: {"flame1": {"r": (4*sin(3*t), 7*sin(2*t), 0), "s": (g*(1 + .06*sin(5*t)), g*(1 + .10*sin(3*t, .2)))}, "flame2": {"r": (6*sin(2*t, .3), 14*sin(3*t, -.1), 0)}}
def past_idle(t): return {"body1": {"s": squash(1 + .018*sin(t)), "r": (0, 1.5*sin(t), 0)}, "body2": {"r": (1.5*sin(t, -.1), 2.5*sin(t, -.08), 0)}, "body3": {"r": (3*sin(t, -.15), 3.5*sin(t, -.16), 0)}, "mouth": {"s": (1 + .12*sin(t), 1 + .3*pos(sin(t)))}, "arm.L": {"r": (0, 5*sin(t, -.1), 0)}, **flick(t)}
def past_hop(t):
    c = bump(t, 0, .30) + bump(t, .72, 1); a = bump(t, .22, .80); return {"root": {"l": (0, 0, .24*a)}, "body1": {"s": squash(1 - .15*c + .09*a), "r": (-5*c + 6*a, 0, 0)}, "body2": {"r": (5*c - 6*a, 0, 0)}, "body3": {"r": (9*c - 9*a, 0, 0)}, "arm.L": {"r": (0, 16*a - 8*c, 0)}, "flame1": {"r": (-14*c + 20*a, 0, 0), "s": (1, 1 - .18*c + .22*a)}, "flame2": {"r": (-20*c + 26*a, 6*sin(3*t), 0)}}
def past_cap(u, bob=0):
    """The snuffer flies out from under his arm (u 0) and lands on the flame (u 1)."""
    p = CAP0.lerp(Vector((0, 0, 1.345)), u) + Vector((.10*math.sin(math.pi*u), -.12*math.sin(math.pi*u), .62*math.sin(math.pi*u) + bob)); return {"cap": {"l": tuple(p - CAP0), "q": Quaternion().slerp(CAPQ.inverted(), u)}}
LEAK = lambda t: {"flame1": {"s": (2.0 + .08*sin(2*t), .30 + .05*sin(3*t)), "l": (-.075, 0, 0)}, "flame2": {"s": (.62, 1)}} # squashed flat, so it glows out from under the rim, as in the book
def past_snuff(t):
    c = bump(t, 0, .24); u = ease(t, .16, .62); h = bump(t, .60, .80); d = {"body1": {"s": squash(1 - .08*c - .16*h)}, "body3": {"r": (5*c + 4*h, 0, 0)}, "mouth": {"s": (1 - .3*u, 1 + .9*bump(t, .1, .7) + .3*u)}, "arm.R": {"r": (0, -34*bump(t, .10, .60) + 16*u, 0)}, "arm.L": {"r": (0, 20*bump(t, .15, .75), 0)}}
    for s in (".L", ".R"): d["eye" + s] = {"s": (1 + .25*h, 1 + .6*h)}
    d.update(past_cap(u, .05*bump(t, .72, .86))); k = ease(t, .55, .64); f = flick(t); L = LEAK(0)["flame1"]["s"]; a = f["flame1"]["s"]; f["flame1"]["s"] = tuple(a[i] + (L[i] - a[i])*k for i in (0, 1)); d.update({n: ({**v, "r": tuple(q*(1 - k) for q in v["r"])}) for n, v in f.items()}); d["flame1"]["l"] = (-.075*k, 0, 0); d["flame2"]["s"] = (1 - .38*k, 1); return d
def past_capped(t):
    d = past_idle(t); d.update(past_cap(1, .012*sin(2*t))); d.update(LEAK(t)); d["arm.R"] = {"r": (0, 16 + 3*sin(t), 0)}; d["mouth"] = {"s": (.7, 1.3 + .1*sin(t))}; return d
def pres_idle(t): return {"body1": {"s": squash(1 + .02*sin(t))}, "body2": {"r": (1.2*sin(t), 1.5*sin(t, .2), 2*sin(t))}, "beard1": {"r": (3*sin(t, -.1), 0, 0)}, "beard2": {"r": (4*sin(t, -.2), 0, 0)}, "arm.L": {"r": (0, 5*sin(t, -.05), 0)}, "arm.R": {"r": (0, -3*sin(t, -.05), 0)}, "sheath": {"r": (0, 3*sin(t, -.2), 0)}, "crown": {"r": (0, 2*sin(t, -.1), 0)}, "brow.R": {"l": (0, 0, .03*bump(t, .5, .8))}, **blink(t, .25, .8), **flick(t)}
def pres_walk(t): return {"root": {"l": (.05*sin(t), 0, .088*abs(sin(t))), "r": (-1, 7*sin(t), 9*cos(t))}, "body2": {"r": (0, -4*sin(t, -.06), -4*cos(t))}, "beard1": {"r": (0, -9*sin(t, -.12), 0)}, "beard2": {"r": (0, -9*sin(t, -.18), 0)}, "arm.L": {"r": (16*cos(t), 7, 0)}, "arm.R": {"r": (-5*cos(t), -5*abs(sin(t)), 0)}, "sheath": {"r": (0, 11*sin(t, -.15), 0)}, "crown": {"r": (0, -5*sin(t, -.12), 0)}, **blink(t, .4), **flick(t)}
def pres_laugh(t):
    e = bump(t, -.12, 1.12); h = abs(sin(3*t)); return {"body1": {"s": squash(1 + .055*sin(6*t)*e), "r": (1.5*e, 0, 0)}, "body2": {"r": (11*e + 2*sin(6*t)*e, 2*sin(3*t)*e, 0)}, "beard1": {"r": (-13*h*e, 0, 0)}, "beard2": {"r": (-11*h*e, 4*sin(3*t), 0)}, "tash.L": {"r": (0, 12*h*e, 0)}, "tash.R": {"r": (0, -12*h*e, 0)}, "arm.L": {"r": (0, 14*e + 5*h*e, 0)}, "arm.R": {"r": (0, -9*e - 5*h*e, 0)}, "sheath": {"r": (0, 6*sin(3*t)*e, 0)}, "eye.L": {"s": (1.1, 1 - .7*e)}, "eye.R": {"s": (1.1, 1 - .7*e)}, "brow.L": {"l": (0, 0, .035*e)}, "brow.R": {"l": (0, 0, .035*e)}, "nose": {"l": (0, 0, .012*h*e)}, "crown": {"r": (-5*h*e, 0, 0)}, **flick(t)}
def fut_sway(t, k=1): return {"hem": {"r": (2*k*sin(t), 2.5*k*sin(t, .2), 0)}, "body1": {"r": (-2*k*sin(t, -.08), -2.5*k*sin(t, .1), 0)}, "body2": {"r": (0, 1.5*k*sin(t, -.1), 0)}, "head": {"r": (2*k*sin(t, -.15), 2*k*sin(t, -.2), 0)}, "hood1": {"r": (0, 5*k*sin(t, -.25), 0)}, "hood2": {"r": (0, 11*k*sin(t, -.32), 0)}}
def fut_idle(t): d = fut_sway(t); d["root"] = {"l": (0, 0, .05 + .05*sin(t))}; d["arm.L"] = {"r": (3*sin(t), 3*sin(t, .2), 0)}; d["point1"] = {"r": (0, 5*sin(t), 0)}; d.update(blink(t, .55)); return d
def fut_glide(t): d = fut_sway(t, 1.2); d["root"] = {"l": (0, 0, .09 + .035*sin(t))}; d["hem"]["r"] = (-7 + 4*sin(t), 4*sin(t, .25), 0); d["body1"]["r"] = (13, 0, 0); d["head"]["r"] = (-4 + 2*sin(t), 0, 0); d["hood1"]["r"] = (-9 + 4*sin(t, -.2), 0, 0); d["hood2"]["r"] = (-16 + 8*sin(t, -.3), 0, 0); d["arm.L"] = {"r": (0, 22, -14 + 4*sin(t))}; return d
def fut_point(t):
    g = ease(t, .10, .34) - ease(t, .78, .97); d = fut_sway(t, .5); d["root"] = {"l": (0, 0, .05 + .02*sin(t))}; d["body2"]["r"] = (3*g, 0, -7*g); d["head"]["r"] = (7*g, 0, -14*g); d["arm.L"] = {"r": (-13*g, 6*g, 16*g)}; d["fore.L"] = {"r": (-3*g + 1.5*sin(5*t)*g, 0, 0)}; d["hand.L"] = {"r": (-6*g, 0, 0)}; d["point2"] = {"r": (-52*g, 34*g, 0)}
    for s in (".L", ".R"): d["eye" + s] = {"s": (1 + .35*g, 1 - .25*g)}
    return d
CLIPS = {"elf": [("sit_write", 96, elf_write), ("sit_talk", 48, elf_talk), ("idle", 48, elf_idle), ("walk", 24, elf_walk), ("jump", 36, elf_jump)], "past": [("idle", 48, past_idle), ("hop", 24, past_hop), ("snuff", 48, past_snuff), ("capped", 48, past_capped)], "present": [("idle", 48, pres_idle), ("walk", 32, pres_walk), ("laugh", 60, pres_laugh)], "future": [("idle", 72, fut_idle), ("glide", 48, fut_glide), ("point", 72, fut_point)]}[WHO]
rig.animation_data_create()
for pb in rig.pose.bones: pb.rotation_mode = "QUATERNION"
for name, n, fn in CLIPS:
    act = D.actions.new(f"{WHO}_{name}"); act.use_fake_user = True; rig.animation_data.action = act; last = {}
    for f in range(0, n + 1, 2):
        pose = fn(f/n if name == "snuff" else (f/n) % 1.0) # snuff plays once and stays on its last frame; assert set(pose) <= set(B), set(pose) - set(B)
        for pb in rig.pose.bones:
            k = pose.get(pb.name, {}); R = pb.bone.matrix_local.to_quaternion(); q = R.inverted()@(k["q"] if "q" in k else Euler([math.radians(v) for v in k.get("r", (0, 0, 0))]).to_quaternion())@R
            if pb.name in last and last[pb.name].dot(q) < 0: q.negate()
            last[pb.name] = q.copy(); pb.rotation_quaternion = q; pb.location = R.inverted()@Vector(k.get("l", (0, 0, 0))); xy, z = k.get("s", (1, 1)); pb.scale = (xy, z, xy)
            for ch in ("rotation_quaternion", "location", "scale"): pb.keyframe_insert(ch, frame=f)
    tr = rig.animation_data.nla_tracks.new(); tr.name = name; st = tr.strips.new(name, 0, act); tr.mute = True
rig.animation_data.action = None
for pb in rig.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
for tr in rig.animation_data.nla_tracks: tr.mute = False
S.frame_start = 0; S.frame_end = max(n for _, n, _ in CLIPS); S.frame_set(0)
sel([rig, body]); export(os.path.join(OUTD, WHO + ".glb"), export_animations=True, export_animation_mode="NLA_TRACKS", export_force_sampling=True, export_frame_step=2, export_skins=True, export_optimize_animation_size=True)
print("done", WHO, "bones", len(B), "tris", sum(len(p.vertices) - 2 for p in body.data.polygons), round(time.time() - T0, 1))
