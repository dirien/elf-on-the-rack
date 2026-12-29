"""Re-import a GLB cold and test it.  blender -b -P check.py -- file.glb sheetdir [poses]"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; F, OUT = a[:2]; NP = int(a[2]) if len(a) > 2 else 7; N = os.path.basename(F)[:-4]
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; D = bpy.data; S.render.fps = 24; bpy.ops.import_scene.gltf(filepath=F)
rig = next(o for o in D.objects if o.type == "ARMATURE"); me = next(o for o in D.objects if o.type == "MESH" and o.find_armature()); bad = []
for o in list(D.objects):
    if o not in (rig, me): D.objects.remove(o) # importer's bone-display helper
w = [sum(g.weight for g in v.groups) for v in me.data.vertices]; mx = max(len(v.groups) for v in me.data.vertices)
if min(w) < .98 or max(w) > 1.02: bad.append(f"weights {min(w):.2f}..{max(w):.2f}")
if mx > 4: bad.append(f"{mx} influences")
print(f"CHECK {N}: tris {sum(len(p.vertices)-2 for p in me.data.polygons)} joints {len(rig.data.bones)} max-influences {mx} materials {len(me.data.materials)} images {[(i.name, tuple(i.size)) for i in D.images if i.size[0]]}")
def verts():
    e = me.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); p = np.empty(len(m.vertices)*3, np.float32); m.vertices.foreach_get("co", p); M = np.array(e.matrix_world); p = p.reshape(-1, 3)@M[:3, :3].T + M[:3, 3]; e.to_mesh_clear(); return p
acts = sorted(D.actions, key=lambda x: x.name); rig.animation_data_create(); box = [np.full(3, 9.), np.full(3, -9.)]; plan = []
for tr in list(rig.animation_data.nla_tracks): rig.animation_data.nla_tracks.remove(tr)
for ac in acts:
    for pb in rig.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
    rig.animation_data.action = ac
    if hasattr(rig.animation_data, "action_slot") and rig.animation_data.action_slot is None and ac.slots: rig.animation_data.action_slot = ac.slots[0]
    f0, f1 = ac.frame_range; lo = []; prev = None; jump = 0
    for f in np.arange(f0, f1 + .5, 2):
        S.frame_set(int(f)); p = verts(); lo.append(p[:, 2].min()); box[0] = np.minimum(box[0], p.min(0)); box[1] = np.maximum(box[1], p.max(0))
        if f == f0: first = p
        elif f != f0: jump = max(jump, float(np.abs(p - prev).max()))
        prev = p
    gap = float(np.abs(prev - first).max()); print(f"  {ac.name:22s} {(f1-f0)/24:4.2f}s loop-gap {gap:.4f} lowest {min(lo):+.3f} foot-range {max(lo)-min(lo):.3f} max-step {jump:.3f}")
    if gap > .02 and ac.name.split("_")[0] != "snuff" and "past_snuff" not in ac.name: bad.append(f"{ac.name} does not loop ({gap:.3f})")
    if min(lo) < -.05 and "sit" not in ac.name: bad.append(f"{ac.name} sinks {min(lo):.3f}")
    plan.append((ac, f0, f1))
print("RESULT", N, "OK" if not bad else bad)
# pose sheet, lit simply
fl = D.materials.new("f"); fl.use_nodes = True; fl.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.235, .42, .50, 1)
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, -.62 if N == "elf" else 0)); g = bpy.context.object; g.data.materials.append(fl); g.is_shadow_catcher = False
c = (box[0] + box[1])/2; h = float(box[1][2] - min(box[0][2], 0))*1.08; ww = max(float(box[1][0] - box[0][0])*1.1, h*.72); W, H = int(230*ww/h/.72), 320
for q, e, s in (((-4, -5, 5.6), 560, 2.2), ((5.5, -3.5, 2.6), 110, 3.5), ((2.8, 3, 5.4), 300, 2.6)):
    l = D.lights.new("l", "AREA"); l.energy = e; l.size = s; o = D.objects.new("l", l); S.collection.objects.link(o); o.location = q; o.rotation_euler = (Vector((0, 0, .8)) - Vector(q)).to_track_quat("-Z", "Y").to_euler()
wd = D.worlds.new("w"); S.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[0].default_value = (.235, .42, .50, 1); wd.node_tree.nodes["Background"].inputs[1].default_value = .5
cd = D.cameras.new("c"); cd.type = "ORTHO"; cam = D.objects.new("c", cd); S.collection.objects.link(cam); mid = Vector((c[0], 0, box[0][2] + h*.47)); cam.location = mid + Vector((3.2, -12, 1.6)); cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler(); cd.ortho_scale = h if H >= W else h*W/H; S.camera = cam
S.render.engine = "CYCLES"; S.cycles.samples = 14; S.cycles.use_denoising = False; S.cycles.max_bounces = 3; S.render.resolution_x, S.render.resolution_y = W, H; S.view_settings.view_transform = "Khronos PBR Neutral"; S.render.use_persistent_data = True; os.makedirs(OUT, exist_ok=True)
for r, (ac, f0, f1) in enumerate(plan):
    rig.animation_data.action = ac
    for k in range(NP): S.frame_set(int(f0 + (f1 - f0)*k/NP)); S.render.filepath = f"{OUT}/{N}_{r}_{k}.png"; bpy.ops.render.render(write_still=True)
