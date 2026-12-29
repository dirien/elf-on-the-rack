"""Play the exported GLBs together, on twos (12 fps).  blender -b -P preview.py -- outdir first step"""
import bpy, sys, os, math, subprocess, tempfile, numpy as np
from mathutils import Vector
OUT, K0, KS = sys.argv[sys.argv.index("--") + 1:][:3]; K0, KS = int(K0), int(KS); HERE = os.path.dirname(os.path.abspath(__file__)); os.makedirs(OUT, exist_ok=True); W, H = 960, 540
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; D = bpy.data; S.render.fps = 24; C = {}
def load(n):
    a0, o0 = set(D.actions), set(D.objects); bpy.ops.import_scene.gltf(filepath=f"{HERE}/glb/{n}.glb"); o = [x for x in D.objects if x not in o0]; rig = next((x for x in o if x.type == "ARMATURE"), None); me = next(x for x in o if x.type == "MESH" and x.name.startswith(n))
    for x in o:
        if x not in (rig, me): D.objects.remove(x)
    if rig:
        for t in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(t)
    C[n] = (rig or me, {x.name.split("_" + n)[0]: x for x in D.actions if x not in a0})
for n in ("elf", "past", "present", "future", "rack", "grave"): load(n)
AT = {"past": (-.62, 0, 0), "present": (.72, .12, 0), "future": (2.12, .02, 0), "rack": (-1.95, -.25, 0), "grave": (1.30, -.98, 0)}
for n, p in AT.items(): C[n][0].location = p
C["grave"][0].rotation_mode = "XYZ"
SHOW = [{"elf": "sit_write", "past": "snuff", "present": "laugh", "future": "point"}, {"elf": "walk", "past": "hop", "present": "walk", "future": "glide"}, {"elf": "jump", "past": "idle", "present": "idle", "future": "idle"}]; LEN = (36, 24, 18)
for n in ("elf", "past", "present", "future"):
    for a in C[n][1].values(): pass
fl = D.materials.new("f"); fl.use_nodes = True; b = fl.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (.235, .42, .50, 1); b.inputs["Roughness"].default_value = .8
V = []; prof = [(-6, 0), (3.2, 0)] + [(3.2 + 2.6*math.sin(t), 2.6 - 2.6*math.cos(t)) for t in np.linspace(.08, math.pi/2, 22)] + [(5.8, 9)]
for y, z in prof: V += [(-12, y, z), (12, y, z)]
me = D.meshes.new("bg"); me.from_pydata(V, [], [(2*i, 2*i + 1, 2*i + 3, 2*i + 2) for i in range(len(prof) - 1)]); me.materials.append(fl); [setattr(p, "use_smooth", True) for p in me.polygons]; S.collection.objects.link(D.objects.new("bg", me))
def soft(p, t, e, c, s): l = D.lights.new("l", "AREA"); l.energy = e; l.color = c; l.size = s; o = D.objects.new("l", l); S.collection.objects.link(o); o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
soft((-4.2, -5, 5.6), (0, 0, .9), 620, (1, .90, .77), 2.2); soft((5.5, -3.5, 2.6), (.4, 0, 1), 85, (.60, .78, 1), 3.5); soft((2.8, 3, 5.4), (.3, 0, 1.2), 330, (1, .84, .66), 2.6)
w = D.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.50, .62, .75, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .16
c = D.cameras.new("c"); cam = D.objects.new("c", c); S.collection.objects.link(cam); cam.location = (0, -14, 2.55); c.lens = 78; cam.rotation_euler = (Vector((.06, 0, 1.20)) - cam.location).to_track_quat("-Z", "Y").to_euler(); S.camera = cam
S.render.engine = "CYCLES"; S.cycles.samples = 16; S.cycles.use_denoising = False; S.cycles.max_bounces = 4; S.render.resolution_x, S.render.resolution_y = W, H; S.render.use_persistent_data = True; S.view_settings.view_transform = "Khronos PBR Neutral"
v = S.view_layers[0]; v.use_pass_diffuse_color = True; v.use_pass_normal = True; tmp = tempfile.mkdtemp(); S.use_nodes = True; nt = S.node_tree; nt.nodes.clear(); rl = nt.nodes.new("CompositorNodeRLayers"); fo = nt.nodes.new("CompositorNodeOutputFile"); fo.base_path = tmp; fo.format.file_format = "OPEN_EXR"; fo.format.color_depth = "32"; fo.file_slots.clear()
for k, s in (("col", "Image"), ("alb", "DiffCol"), ("nrm", "Normal")): fo.file_slots.new(k); nt.links.new(rl.outputs[s], fo.inputs[k])
nt.links.new(rl.outputs["Image"], nt.nodes.new("CompositorNodeComposite").inputs[0]); S.render.filepath = tmp + "/x.png"
im = D.images.new("clean", W, H, float_buffer=True); im.colorspace_settings.name = "Linear Rec.709"
for K in range(K0, sum(LEN), KS):
    s = 0; k = K
    while k >= LEN[s]: k -= LEN[s]; s += 1
    for n, clip in SHOW[s].items():
        rig, A = C[n]; a = A[clip]
        for pb in rig.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
        if rig.animation_data.action != a:
            rig.animation_data.action = a
        L = a.frame_range[1] - a.frame_range[0]
        # each clip loops on its own length, so evaluate it at its own frame
        for fc in a.fcurves:
            if not any(m.type == "CYCLES" for m in fc.modifiers): fc.modifiers.new("CYCLES")
    sit = s == 0; C["elf"][0].location = (-1.95, -.25, .825) if sit else (-1.95, -.25, 0); C["rack"][0].hide_render = not sit
    S.frame_set(2*k); bpy.ops.render.render()
    for q in ("col", "alb", "nrm"):
        i = D.images.load(f"{tmp}/{q}{2*k:04d}.exr"); i.colorspace_settings.name = "Non-Color"; p = np.empty(W*H*4, np.float32); i.pixels.foreach_get(p); D.images.remove(i)
        with open(f"{tmp}/{q}.pfm", "wb") as f: f.write(f"PF\n{W} {H}\n-1.0\n".encode() + np.nan_to_num(p.reshape(H, W, 4)[..., :3]).astype("<f4").tobytes())
    r = subprocess.run([os.path.expanduser("~/.local/oidn/bin/oidnDenoise"), "--threads", "6", "--hdr", tmp + "/col.pfm", "--alb", tmp + "/alb.pfm", "--nrm", tmp + "/nrm.pfm", "-o", tmp + "/out.pfm"], capture_output=True, text=True); assert r.returncode == 0, r.stdout + r.stderr
    with open(tmp + "/out.pfm", "rb") as f: px = np.frombuffer(f.read()[-W*H*12:], "<f4").reshape(H, W, 3)
    a4 = np.ones((H, W, 4), np.float32); a4[..., :3] = px; im.pixels.foreach_set(a4.ravel()); im.update(); im.save_render(f"{OUT}/f{K:03d}.png", scene=S)
print("PREVIEW DONE", K0)
