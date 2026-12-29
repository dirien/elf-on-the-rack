// The Elf on the Rack. show.json is the whole script: the agent writes one per night, this file performs it.
import * as T from "three";
import { GLTFLoader } from "./vendor/three/loaders/GLTFLoader.js";
import { RoomEnvironment } from "./vendor/three/environments/RoomEnvironment.js";

const $ = id => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const NAMES = { elf: "The elf", past: "Past", present: "Present", future: "Yet to Come" };
const dbg = window.show = { speed: 1, scene: "loading", errors: [] };
const store = { get() { try { return JSON.parse(localStorage.getItem("graveyard")) || []; } catch { return []; } }, add(n) { try { localStorage.setItem("graveyard", JSON.stringify([...new Set([...this.get(), n])].slice(-6))); } catch {} } };

// ---------- time. everything waits on the render clock, so a hidden tab simply pauses
let now = 0; const waits = new Set(), tweens = new Set();
const wait = (s, skippable = true) => new Promise(done => waits.add({ at: now + s, done, skippable }));
function next() { for (const w of [...waits]) if (w.skippable) { waits.delete(w); w.done(); } hush(); }
const ease = t => t * t * (3 - 2 * t);
function tween(s, f) { if (calm) s = .01; return new Promise(done => tweens.add({ t0: now, s, f, done })); }

// ---------- sound: the band, three knocks, and the voices
let ac, bus, band, soundOn = true;
// "God Rest Ye Merry, Gentlemen" (traditional), arranged by music/carol.py, once per mood. from and len are the loop, in seconds.
const TRACKS = { future: { from: 1.1111, len: 35.5556 }, past: { from: 0.7500, len: 57.0000 }, present: { from: 0.4054, len: 30.8108 }, theatre: { from: 0.5085, len: 77.2882 } };
const TAKES = {}, getTrack = n => TAKES[n] ||= fetch(`music/${n}.mp3`).then(r => r.ok ? r.arrayBuffer() : Promise.reject(r.status)).then(b => ac.decodeAudioData(b)).catch(() => null);
let on = null, wanted = null;
const fade = (g, v, s) => { const t = ac.currentTime; g.gain.cancelScheduledValues(t); g.gain.setTargetAtTime(v, t, s / 3); };
function duck(v) { if (ac) fade(band, .5 * v, v < 1 ? .35 : 1.1); }                 // the band plays softly under a voice
async function music(n, s = 1.6) {
  if (!ac || wanted === n) return; wanted = n; const buf = n && await getTrack(n); if (wanted !== n) return;
  if (on) { const o = on; on = null; fade(o.g, 0, s); o.src.stop(ac.currentTime + s * 2.5); }
  if (!buf) return; const src = ac.createBufferSource(), g = ac.createGain(), T = TRACKS[n]; src.buffer = buf; src.loop = true; src.loopStart = T.from; src.loopEnd = T.from + T.len; g.gain.value = 0; src.connect(g).connect(band); src.start(0, T.from); fade(g, 1, s); on = { src, g, n }; dbg.music = n;
}
function ping(f, t, v, len = 1.5) {
  for (const [m, a] of [[2, 1], [4, .28], [8.1, .1]]) { const o = ac.createOscillator(), g = ac.createGain(); o.frequency.value = f * m; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v * a, t + .006); g.gain.exponentialRampToValueAtTime(.0001, t + len / Math.sqrt(m)); o.connect(g).connect(bus); o.start(t); o.stop(t + len); }
}
function thud(t, f = 95, v = .5, len = .22) { const o = ac.createOscillator(), g = ac.createGain(); o.type = "triangle"; o.frequency.setValueAtTime(f * 1.7, t); o.frequency.exponentialRampToValueAtTime(f, t + .05); g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0001, t + len); o.connect(g).connect(bus); o.start(t); o.stop(t + len); }
// The voices take the same road as the music: Safari often refuses separate <audio> players that start by themselves.
const CLIPS = {}, clips = [], getClip = u => CLIPS[u] ||= fetch(u).then(r => r.ok ? r.arrayBuffer() : Promise.reject(r.status)).then(b => ac.decodeAudioData(b)).catch(() => null);
function startAudio() { if (ac) return ac.resume(); try { ac = new AudioContext(); bus = ac.createGain(); bus.gain.value = soundOn ? 1 : 0; bus.connect(ac.destination); band = ac.createGain(); band.gain.value = .5; band.connect(bus); Object.keys(TRACKS).forEach(getTrack); clips.forEach(getClip); } catch { ac = null; } }
let talking = false, voices = [], cur = null;
const synth = window.speechSynthesis;
const getVoices = () => { try { voices = (synth?.getVoices() || []).filter(v => /^en/i.test(v.lang)); } catch {} };
getVoices(); synth?.addEventListener?.("voiceschanged", getVoices);
const TONE = { elf: { pitch: 1.75, rate: 1.12 }, past: { pitch: 1.3, rate: .84 }, present: { pitch: .5, rate: 1.05 } };
const pick = who => { const en = voices.filter(v => v.localService); const L = en.length ? en : voices; const want = { elf: /samantha|zira|aria|google us/i, past: /moira|fiona|serena|hazel|sonia|female/i, present: /daniel|arthur|george|ryan|google uk english male/i }[who]; return L.find(v => want.test(v.name)) || L[0]; };
function hush() { duck(1); try { synth?.cancel(); } catch {} if (cur) { const c = cur; cur = null; c.stop?.(); } }
async function voice(l) {
  const read = 1 + l.text.split(/\s+/).length * .36; let end = false;
  if (!soundOn) return wait(read);
  const spoken = new Promise(done => {
    if (l.audio && ac) { const me = cur = {}; getClip(l.audio).then(b => { if (!b) return done(false); if (cur !== me) return; const s = ac.createBufferSource(); s.buffer = b; s.connect(bus); duck(.32); me.stop = () => s.stop(); s.onended = () => { (dbg.spoken ||= []).push([l.audio.split("/").pop(), cur === me]); duck(1); done(true); }; s.start(); }); return; }   // Deepgram clips land here
    if (!synth || !voices.length) return done(false);
    const u = new SpeechSynthesisUtterance(l.say || l.text), k = TONE[l.who] || {}; u.voice = pick(l.who); u.lang = u.voice.lang; u.pitch = k.pitch; u.rate = k.rate; u.onend = () => done(true); u.onerror = () => done(false); synth.cancel(); synth.speak(u);
  });
  const least = wait(read), most = wait(read * 2.4 + 3);
  await Promise.race([most, spoken.then(ok => ok ? wait(.45) : least)]);
  hush();
}

// ---------- the stage
const WIDE = 1.6; let R, S, cam, key, rim, hemi, spot, foot, beam, snow, crowd = [], capV = 0, A = {}, P = {}, curt = [], view = { x: 0, y: 2.35, w: 7, h: 6, t: 0 }, capH = 0;
const MOOD = {
  front: { key: 1.5, hemi: .22, rim: .8, spot: 60, kc: 0xffe0b8, sc: 0xffd9a0, env: .22 }, warm: { key: 2.5, hemi: .55, rim: 1.4, spot: 22, kc: 0xffe8cc, sc: 0xffd9a0, env: .42 },
  past: { key: 1.7, hemi: .4, rim: 1.2, spot: 46, kc: 0xffd2a0, sc: 0xffb45e, env: .32 }, jolly: { key: 3, hemi: .7, rim: 1.8, spot: 26, kc: 0xfff0d8, sc: 0xffe0b0, env: .5 }, cold: { key: .55, hemi: .28, rim: 2.2, spot: 40, kc: 0x8fb4ff, sc: 0xa8c6ff, env: .2 }
};
const SIZE = { elf: 1301392, past: 1086092, present: 1312048, future: 493244, rack: 259216, stone: 157720, tv: 261220, curtain: 330316, valance: 447428, title: 810136, floor: 512864, footlights: 273596, arch: 919428, town: 993636, pinboard: 170496, lift: 316448, liftarm: 79692, graveyard: 911448, hand: 499288, cane: 304436 };
async function loadAll() {
  const total = Object.values(SIZE).reduce((a, b) => a + b); let got = 0; const L = new GLTFLoader(), out = {};
  await Promise.all(Object.keys(SIZE).map(async n => {
    const r = await fetch(`models/${n}.glb`); if (!r.ok) throw new Error(`${n}.glb: ${r.status}`); const rd = r.body.getReader(), ch = []; let len = 0;
    for (;;) { const { done, value } = await rd.read(); if (done) break; ch.push(value); len += value.length; got += value.length; $("load").textContent = `Setting the stage, ${Math.min(99, Math.round(got / total * 100))}%`; }
    const b = new Uint8Array(len); let o = 0; for (const c of ch) { b.set(c, o); o += c.length; } out[n] = await L.parseAsync(b.buffer, "");
  })); return out;
}
class Actor {
  constructor(name, g) { this.name = name; this.root = new T.Group(); this.body = g.scene; this.root.add(g.scene); S.add(this.root); this.mix = new T.AnimationMixer(g.scene); this.acts = {}; for (const c of g.animations) this.acts[c.name] = this.mix.clipAction(c); this.root.visible = false; this.turn = 0; const s = this.acts.snuff; if (s) { s.setLoop(T.LoopOnce); s.clampWhenFinished = true; } }
  play(n, fade = .25) { const a = this.acts[n]; if (this.cur === a) return this; a.reset().play(); if (this.cur) this.cur.crossFadeTo(a, fade, false); this.cur = a; return this; }
  at(x, z, y = 0) { this.root.position.set(x, y, z); this.root.visible = true; return this; }
  async go(x, z, s, clip, rest = "idle") { const p = this.root.position, x0 = p.x, z0 = p.z, id = this.id = {}; const dir = Math.sign(x - x0) * .55; this.play(clip); await tween(s, t => { if (this.id !== id) return; p.x = x0 + (x - x0) * t; p.z = z0 + (z - z0) * t; this.root.rotation.y = dir * Math.min(1, t * 6, (1 - t) * 6); }); if (this.id === id && rest) this.play(rest); }
  hide() { this.root.visible = false; }
}
function paper(w, h, draw, opt = {}) { const c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d"); draw(g, w, h); const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; const m = new T.Mesh(new T.PlaneGeometry(opt.w, opt.w * h / w), opt.glow ? new T.MeshBasicMaterial({ map: t, toneMapped: false }) : new T.MeshStandardMaterial({ map: t, transparent: !!opt.clear, roughness: .9, polygonOffset: true, polygonOffsetFactor: -4 })); m.redraw = f => { g.clearRect(0, 0, w, h); f(g, w, h); t.needsUpdate = true; }; return m; }
function fit(g, text, max, size, font) { do g.font = `${size}px ${font}`; while (g.measureText(text).width > max && (size -= 2) > 14); return size; }
function split(name, n = 3) { const w = name.split(/(?<=[-_/.])/), out = [""]; const lim = Math.max(9, Math.ceil(name.length / n) + 1); for (const s of w) { if (out.at(-1) && (out.at(-1) + s).length > lim && out.length < n) out.push(""); out[out.length - 1] += s; } return out; }
function epitaph(name, born, last) {
  return paper(512, 512, (g, w) => {
    g.fillStyle = "#2c2648"; g.textAlign = "center"; g.font = `${last ? 60 : 74}px Chango`; g.fillText("RIP", w / 2, last ? 92 : 120);
    const L = split(name), s = Math.min(...L.map(l => fit(g, l, 440, last ? 54 : 62, "Chango"))); let y = last ? 166 : 220; g.font = `${s}px Chango`; for (const l of L) { g.fillText(l, w / 2, y); y += s + (last ? 8 : 12); }
    if (last) { const W = last.split(" "), R = [""]; g.font = "700 38px Grandstander"; for (const x of W) { if (R.at(-1) && g.measureText(`${R.at(-1)} ${x}`).width > 400 && R.length < 2) R.push(""); R[R.length - 1] = `${R.at(-1)} ${x}`.trim(); } y += 2; for (const r of R) { g.fillText(r, w / 2, y, 440); y += 41; } }
    if (born) { g.font = `700 ${last ? 32 : 40}px Grandstander`; g.fillText(`${born} to tonight`, w / 2, last ? Math.min(456, y + 12) : 450); }
  }, { w: 1.02, clear: true });
}

function build(G, D) {
  R = new T.WebGLRenderer({ canvas: $("stage"), antialias: true, powerPreference: "high-performance" }); R.shadowMap.enabled = true; R.shadowMap.type = T.PCFSoftShadowMap; R.toneMapping = T.NeutralToneMapping; R.setClearColor(0x0b131b);
  S = new T.Scene(); cam = new T.PerspectiveCamera(26, 1, .1, 80); const pm = new T.PMREMGenerator(R); S.environment = pm.fromScene(new RoomEnvironment(), .04).texture;
  key = new T.DirectionalLight(0xffe8cc, 2.5); key.position.set(-4.5, 7.5, 8); key.castShadow = true; const q = key.shadow; q.mapSize.set(2048, 2048); q.radius = 6; q.bias = -.0004; q.normalBias = .025; Object.assign(q.camera, { left: -7, right: 7, top: 6.5, bottom: -3, near: 1, far: 24 });
  rim = new T.DirectionalLight(0xbfe0ff, 1.4); rim.position.set(5, 5, -4); hemi = new T.HemisphereLight(0xcfe6ff, 0x5a3a28, .5); spot = new T.SpotLight(0xffd9a0, 20, 20, .34, .75, 1.6); spot.position.set(0, 7.5, 6.5); S.add(key, rim, hemi, spot, spot.target);
  foot = new T.DirectionalLight(0xffb870, .5); foot.position.set(0, -1.2, 6); S.add(foot);
  const cloth = document.createElement("canvas"); cloth.width = 1024; cloth.height = 512; { const g = cloth.getContext("2d"), q = g.createLinearGradient(0, 0, 0, 512); q.addColorStop(0, "#1d3f63"); q.addColorStop(.55, "#3c7690"); q.addColorStop(1, "#8fbcc0"); g.fillStyle = q; g.fillRect(0, 0, 1024, 512); for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(${i % 2 ? "255,255,255" : "10,30,60"},${Math.random() * .035})`; g.beginPath(); g.ellipse(Math.random() * 1024, Math.random() * 512, 30 + Math.random() * 90, 4 + Math.random() * 9, Math.random() * .3 - .15, 0, 7); g.fill(); } }
  const ct = new T.CanvasTexture(cloth); ct.colorSpace = T.SRGBColorSpace; const cg = new T.PlaneGeometry(14, 6.4, 120, 1), cp = cg.attributes.position; for (let i = 0; i < cp.count; i++) cp.setZ(i, .05 * Math.sin(cp.getX(i) * 3.1) + .025 * Math.sin(cp.getX(i) * 8.3)); cg.computeVertexNormals(); const drop = new T.Mesh(cg, new T.MeshStandardMaterial({ map: ct, roughness: .95 })); drop.position.set(0, 3.1, -2.95); drop.receiveShadow = true; S.add(drop);
  const wall = new T.MeshStandardMaterial({ color: 0x4a1216, roughness: .9 }), hall = (m, x, y, z, w, h) => { const o = new T.Mesh(new T.PlaneGeometry(w, h), m); o.position.set(x, y, z); S.add(o); return o; }; hall(wall, 0, 10.2, 2.35, 40, 10); for (const s of [-1, 1]) hall(wall, s * 14.8, 3, 2.35, 20, 24); hall(new T.MeshBasicMaterial({ color: 0x141d27 }), 0, -4.55, 2.8, 40, 8);
  const shade = new T.MeshBasicMaterial({ color: 0x070b10 }); for (let i = 0; i < 11; i++) { const g = new T.Group(), x = -5 + i + (i % 3) * .12, b = new T.Mesh(new T.SphereGeometry(.34, 20, 14), shade), c = new T.Mesh(new T.SphereGeometry(.62, 20, 12), shade); c.scale.set(1, .8, .6); c.position.y = -.78; g.add(b, c); if (i % 3 !== 1) { const h = new T.Mesh(new T.ConeGeometry(.27, .62, 16), shade); h.position.set(.05, .45, 0); h.rotation.z = -.2; const p = new T.Mesh(new T.SphereGeometry(.09, 10, 8), shade); p.position.set(.13, .77, 0); g.add(h, p); } g.position.set(x, -1.72 - (i % 2) * .14, 4.2); g.i = i; S.add(g); crowd.push(g); }
  const ray = document.createElement("canvas"); ray.width = 4; ray.height = 128; { const g = ray.getContext("2d"), q = g.createLinearGradient(0, 0, 0, 128); q.addColorStop(0, "#fff"); q.addColorStop(1, "#000"); g.fillStyle = q; g.fillRect(0, 0, 4, 128); } beam = new T.Mesh(new T.CylinderGeometry(.10, 1.15, 7.4, 40, 1, true), new T.MeshBasicMaterial({ map: new T.CanvasTexture(ray), transparent: true, opacity: .1, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide, toneMapped: false })); beam.rotation.z = -.42; S.add(beam);
  for (const g of Object.values(G)) g.scene.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; if (/bead/.test(o.material.name) && o.material.emissive?.r) o.castShadow = false; o.frustumCulled = false; } });
  for (const n of ["elf", "past", "present", "future"]) A[n] = new Actor(n, G[n]);
  const put = (n, x, y, z) => { const g = new T.Group(); g.add(G[n].scene); g.position.set(x, y, z); S.add(g); return P[n] = g; };
  for (const n of ["floor", "footlights", "arch", "town"]) put(n, 0, 0, 0); put("pinboard", 0, 9, -.35); put("valance", 0, 5.05, 1.35).scale.set(1.2, 1, 1); stringUp(put("title", 0, ALOFT, 2.1)); put("rack", 0, 0, 1.75).grip = { w: .67, y: .40, z: .46 }; put("hand", 9, 0, 0).visible = false; put("cane", 9, 0, 0).visible = false; { const tv = put("tv", 1.75, 0, -.55); tv.scale.setScalar(1.15); tv.grip = { w: 1.0, y: .95, z: .40 }; } put("stone", -.78, .09, -.06).scale.setScalar(1.14);
  for (const s of [-1, 1]) { const g = new T.Group(), c = s < 0 ? G.curtain.scene : G.curtain.scene.clone(true); c.position.x = -s * 2.1; c.scale.x = -s; if (s > 0) c.traverse(o => { if (o.isMesh) { o.material = o.material.clone(); } }); g.add(c); g.scale.x = WIDE; g.position.set(s * 4.2 * WIDE, 0, 1); S.add(g); curt.push(g); }
  A.elf.at(0, 1.75, .825).play("sit_write"); P.tv.visible = false;
  P.screen = paper(512, 400, g => { g.fillStyle = "#0c0f14"; g.fillRect(0, 0, 512, 400); }, { w: 1.02, glow: true }); P.screen.position.set(-.2, .82, .355); P.tv.add(P.screen);
  P.eng = epitaph(D.repo, D.born, D.epitaph); P.eng.position.set(0, .56, .212); P.stone.add(P.eng);
  const TONE_ = { yellow: ["#ffe08a", "#33231a"], cream: ["#fff3dc", "#33231a"], red: ["#c9211e", "#fff3dc"] };
  P.notes = D.board.slice(0, 4).map((q, i) => { const [bg, ink] = TONE_[q.tone] || TONE_.cream, m = paper(560, 460, (g, w, h) => { g.fillStyle = bg; g.fillRect(0, 0, w, h); g.fillStyle = q.tone === "red" ? "#f3b52f" : "#c9211e"; g.beginPath(); g.arc(w / 2, 32, 19, 0, 7); g.fill(); g.fillStyle = ink; g.textAlign = "center"; g.font = "190px Chango"; g.fillText(q.n, w / 2, q.sub ? 236 : 258); fit(g, q.label, 510, 68, "Grandstander"); g.font = "700 " + g.font; g.fillText(q.label, w / 2, q.sub ? 326 : 362); if (q.sub) { g.font = "700 60px Grandstander"; g.fillStyle = "#ffd98a"; g.fillText(q.sub, w / 2, 408); } }, { w: 1.2 }); m.position.set(i % 2 ? .635 : -.635, i < 2 ? .52 : -.50, .10); m.rotation.z = [.035, -.03, -.025, .04][i]; m.castShadow = true; m.visible = false; P.pinboard.add(m); return m; });
  buildLift(G, D);
  const sg = new T.SphereGeometry(.03, 6, 5); snow = new T.InstancedMesh(sg, new T.MeshStandardMaterial({ color: 0xffffff, roughness: .8 }), 220); snow.p = [...Array(220)].map(() => [Math.random() * 10 - 5, Math.random() * 6, Math.random() * 4.5 - 2.4, .35 + Math.random() * .5, Math.random() * 7]); snow.visible = false; snow.frustumCulled = false; S.add(snow);
  const size = () => { const w = innerWidth, h = innerHeight; R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.setSize(w, h, false); cam.aspect = w / h; capH = Math.min($("dock").offsetHeight, h * .5); capV ||= capH; };
  size(); addEventListener("resize", size); new ResizeObserver(size).observe($("dock")); setMood("front", 0); R.compile(S, cam);
}

// ---------- the stage lift: five planks of the floor sink, and come back up with a graveyard on them
const DOWN = -3.3, UP = .62, lift = { y: 0, glow: 0, busy: false, rider: null };
function buildLift(G, D) {
  lift.deck = put_(G.lift.scene); lift.yard = new T.Group(); lift.yard.add(G.graveyard.scene, P.stone); lift.yard.visible = false; lift.deck.add(lift.yard);
  const old = store.get().filter(n => n !== D.repo).slice(-4);      // repos you buried on other nights; free plots stay blank
  [[.36, -.72, .72], [1.36, -.76, .68], [.90, -.98, .50], [-.18, -1.0, .50]].forEach(([x, z, k], i) => { const g = G.stone.scene.clone(true); if (old[i]) { const e = epitaph(old[i]); e.position.set(0, .56, .212); g.add(e); } g.position.set(x, .12, z); g.rotation.set(0, [.12, -.15, .1, .2][i], [.05, -.07, .03, -.04][i]); g.scale.setScalar(k); lift.yard.add(g); });
  let arm; G.liftarm.scene.traverse(o => { if (o.isMesh) arm = o; }); lift.arms = new T.InstancedMesh(arm.geometry, arm.material, 48); lift.arms.frustumCulled = false; lift.arms.castShadow = lift.arms.receiveShadow = true; S.add(lift.arms);
  const pit = new T.Mesh(new T.BoxGeometry(4.34, 4.6, 2.14), new T.MeshStandardMaterial({ color: 0x2a2030, roughness: 1, side: T.BackSide })); pit.position.set(0, -2.42, -.3); S.add(pit);
  lift.light = new T.PointLight(0x86e8d4, 0, 7, 1.5); lift.light.position.set(0, -.8, .1); S.add(lift.light);
  G.lift.scene.traverse(o => { if (o.isMesh && /bead/.test(o.material.name)) lift.lamp = o.material = o.material.clone(); });
  const c = document.createElement("canvas"); c.width = c.height = 128; const g = c.getContext("2d"), q = g.createRadialGradient(64, 64, 0, 64, 64, 64); q.addColorStop(0, "rgba(255,255,255,.75)"); q.addColorStop(.45, "rgba(255,255,255,.3)"); q.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = q; g.fillRect(0, 0, 128, 128); const mt = new T.CanvasTexture(c);
  lift.mist = [...Array(22)].map((_, i) => { const m = new T.Sprite(new T.SpriteMaterial({ map: mt, color: 0xb4dcdc, transparent: true, opacity: 0, depthWrite: false })); m.q = [(i * .618 % 1) * 4.6 - 2.3, i % 3 ? .95 : -1.3, i * .377 % 1, .9 + (i * .29 % 1) * .8]; m.visible = false; S.add(m); return m; });
  setLift(0);
}
const put_ = o => { const g = new T.Group(); g.add(o); S.add(g); return g; };
function setLift(y) {
  lift.y = lift.deck.position.y = y; if (lift.rider) lift.rider.root.position.y = y + .12;
  const BASE = -4.6, h = (y - .3 - BASE) / 6, a = Math.asin(Math.min(.95, h / 1.9)), m = new T.Matrix4(), e = new T.Euler(); let i = 0;
  for (const z of [.52, -1.12]) for (const x of [-1, 1]) for (let k = 0; k < 6; k++) for (const s of [-1, 1]) { m.makeRotationFromEuler(e.set(0, 0, s * a)); m.setPosition(x, BASE + h * (k + .5), z + s * .045); lift.arms.setMatrixAt(i++, m); } lift.arms.instanceMatrix.needsUpdate = true;
}
async function ride(to, s) {
  const from = lift.y; lift.busy = true; if (ac) { const t0 = ac.currentTime; for (let t = 0; t < s; t += .17) thud(t0 + t, t % .34 < .1 ? 150 : 118, .13, .07); for (let t = 0; t < s; t += .5) thud(t0 + t, 38, .22, .6); }
  await tween(s, t => setLift(from + (to - from) * t + (t > 0 && t < 1 ? .008 * Math.sin(t * 90) : 0))); lift.busy = false; if (ac) thud(ac.currentTime, 60, .6, .35);
}
const glow = (k, s = 1.2) => { const a = lift.glow; return tween(s, t => { lift.glow = a + (k - a) * t; }); };
async function takeAway() { glow(1, .6); await ride(DOWN, 1.7); lift.yard.visible = false; }      // the graveyard goes back where it came from
const putBack = () => { glow(0, 1.6); return ride(0, 1.4); };
function liftTick() {
  lift.light.intensity = 26 * lift.glow; lift.lamp.emissiveIntensity = lift.busy ? (now * 3 % 1 < .5 ? 2.2 : .12) : 1;
  for (const m of lift.mist) { const [x, z, p, k] = m.q, u = (now * .16 + p) % 1; m.visible = lift.glow > .01 && !calm; m.position.set(x + .3 * Math.sin(now * .5 + p * 9), -.35 + u * 1.15, z); m.scale.setScalar(k * (.6 + u)); m.material.opacity = .42 * lift.glow * Math.sin(Math.PI * u); }
}
const lit = {}; function setMood(n, s = 1.2) { const to = MOOD[n], from = lit.v ? { ...lit.v } : { ...to }; const c0 = new T.Color(from.kc), c1 = new T.Color(to.kc), d0 = new T.Color(from.sc), d1 = new T.Color(to.sc), id = lit.id = {}; return tween(s, t => { if (lit.id !== id) return; const k = lit.v = { kc: to.kc, sc: to.sc }; for (const x of ["key", "hemi", "rim", "spot", "env"]) k[x] = from[x] + (to[x] - from[x]) * t; key.intensity = k.key; hemi.intensity = k.hemi; rim.intensity = k.rim; spot.intensity = k.spot; foot.intensity = .15 + k.key * .22; beam.material.opacity = .03 + k.spot * .0016; beam.material.color.lerpColors(d0, d1, t); S.environmentIntensity = k.env; key.color.lerpColors(c0, c1, t); spot.color.lerpColors(d0, d1, t); }); }
function shot(x, y, w, h, s = 1.5, t1 = 0) { const a = { ...view }, id = view.id = {}; const sx = spot.target.position.x; return tween(s, t => { if (view.id !== id) return; Object.assign(view, { x: a.x + (x - a.x) * t, y: a.y + (y - a.y) * t, w: a.w + (w - a.w) * t, h: a.h + (h - a.h) * t, t: a.t + (t1 - a.t) * t }); spot.target.position.x = spot.position.x = sx + (x - sx) * t; }); }
// Stagehands: nothing rolls by itself. A mitten shoves props in from the wings, a candy cane hooks them and drags them off. side is the wing they reach in from: -1 left, 1 right.
function grab(kind, side, o, away = 0, lift = 0) { const h = P[kind], g = o.grip, hand = kind === "hand"; h.visible = true; h.scale.x = side; h.position.set(o.position.x + side * (hand ? g.w : .34 - g.w) + side * away, g.y + lift, o.position.z + (hand ? .12 : g.z + .13)); h.rotation.z = -side * lift * .35; }
function letGo(kind, side, o) { const id = P[kind].job = {}, spot_ = { grip: o.grip, position: o.position.clone() }; return tween(1.0, t => { if (P[kind].job !== id) return; grab(kind, side, spot_, 7 * Math.max(0, t - .12) / .88, kind === "cane" ? .75 * Math.sin(Math.PI * Math.min(1, t * 1.6)) : .06 * Math.sin(Math.PI * Math.min(1, t * 6))); if (t >= 1) P[kind].visible = false; }); }
async function stagehand(kind, side, what, to, s) {
  const all = [].concat(what), o = all[0]; if (calm) return Promise.all(all.map(q => slide(q, to, s))); const id = P[kind].job = {}, mine = () => P[kind].job === id;
  if (Math.abs(o.position.x) < 5) await tween(.6, t => mine() && grab(kind, side, o, 6 * (1 - t), kind === "cane" ? .5 * (1 - t) : 0));
  const a = all.map(q => q.position.clone()); if (all.length === 1 && ac) thud(ac.currentTime, 120, .2, .12);
  await tween(s, t => { all.forEach((q, i) => q.position.set(a[i].x + ((to.x ?? a[i].x) - a[i].x) * t, q.position.y, a[i].z + ((to.z ?? a[i].z) - a[i].z) * t)); if (all.length === 1) o.rotation.z = (kind === "hand" ? 1 : -1) * side * .05 * Math.sin(Math.PI * Math.min(1, t * 1.15)); if (mine()) grab(kind, side, o); });
  o.rotation.z = 0; if (mine()) Math.abs(o.position.x) > 5 ? P[kind].visible = false : letGo(kind, side, o);
}
// The title is a puppet too: it hangs on strings, is let down when the page opens and hauled up, tug by tug, when the show starts.
const HANG = 3.3, ALOFT = 7.6;
function stringUp(o) {
  let mesh; o.updateMatrixWorld(true); o.traverse(x => { if (x.isMesh) mesh ||= x; }); const inv = o.matrixWorld.clone().invert(), at = mesh.geometry.attributes.position, v = new T.Vector3(), pts = [];
  for (let i = 0; i < at.count; i++) { v.fromBufferAttribute(at, i).applyMatrix4(mesh.matrixWorld).applyMatrix4(inv); pts.push([v.x, v.y]); }
  const twine = new T.MeshStandardMaterial({ color: 0xe9d3a0, roughness: .95 }), cord = new T.CylinderGeometry(.015, .015, 1, 7), knot = new T.SphereGeometry(.05, 12, 9), top = 9;
  const tie = (x, low) => { const y = pts.reduce((m, q) => Math.abs(q[0] - x) < .05 && (q[1] < .06) === low && q[1] > m ? q[1] : m, -9); if (y < -8) return; const c = new T.Mesh(cord, twine), k = new T.Mesh(knot, twine); c.scale.y = top - y; c.position.set(x, (top + y) / 2 - .02, 0); k.position.set(x, y + .01, 0); k.scale.y = .75; for (const m of [c, k]) { m.castShadow = m.receiveShadow = true; m.frustumCulled = false; o.add(m); } };
  for (const x of [-1.75, -.29, .8, 1.95]) tie(x, false); for (const x of [-2.52, -1.06, 0, 2.38]) tie(x, true);
}
function hoist(y, s, tugs) {      // hand over hand, swinging a little
  const o = P.title, a = o.position.y, id = o.pull = {}; o.visible = true;
  return tween(s, t => { if (o.pull !== id) return; const k = t * tugs, i = Math.min(tugs - 1, Math.floor(k)), u = (i + ease(Math.min(1, (k - i) * 1.45))) / tugs, w = .022 * Math.sin(t * tugs * 4.4) * (1 - t) ** .7; o.position.y = a + (y - a) * u; o.position.x = w * 5; o.rotation.z = w; });
}
function curtains(open, s = 2) { const a = curt[0].k ?? 0, b = open ? 1 : 0; return tween(s, t => { const k = a + (b - a) * t; curt.forEach((g, i) => { g.k = k; g.scale.x = WIDE * (1 - .74 * k); g.position.x = (i ? 1 : -1) * (4.2 * WIDE - 1.55 * k); }); }); }
const slide = (o, to, s) => { const a = o.position.clone(); return tween(s, t => o.position.set(a.x + ((to.x ?? a.x) - a.x) * t, a.y + ((to.y ?? a.y) - a.y) * t, a.z + ((to.z ?? a.z) - a.z) * t)); };

let last = 0, beat = 0;
function frame(ms) {
  requestAnimationFrame(frame); const dt = Math.min(.1, (ms - last) / 1000 || 0) * dbg.speed; last = ms; dbg.t = now += dt; beat += dt;
  for (const w of [...waits]) if (now >= w.at) { waits.delete(w); w.done(); }
  for (const t of [...tweens]) { const k = Math.min(1, (now - t.t0) / t.s); t.f(ease(k)); if (k >= 1) { tweens.delete(t); t.done(); } }
  if (!R) return;
  if (beat >= 1 / 12) {                       // clay moves on twos
    for (const a of Object.values(A)) if (a.root.visible) { a.mix.update(beat); const s = talking === a.name ? 1 + .022 * Math.abs(Math.sin(now * 11)) : 1; a.body.scale.set(2 - s, s, 2 - s); }
    if (snow.visible) { const m = new T.Matrix4(); snow.p.forEach((q, i) => { q[1] -= q[3] * beat; if (q[1] < 0) q[1] = 6; m.setPosition(q[0] + .12 * Math.sin(now + q[4]), q[1], q[2]); snow.setMatrixAt(i, m); }); snow.instanceMatrix.needsUpdate = true; }
    beat = beat > .3 ? 0 : beat - 1 / 12;
  }
  liftTick(); capV += (capH - capV) * Math.min(1, dt * 7); beam.position.set(spot.target.position.x - 1.45, 3.3, -.1); if (!calm) for (const g of crowd) g.rotation.z = .05 * Math.sin(now * (.7 + g.i % 4 * .13) + g.i * 2);
  const W = innerWidth, H = innerHeight, free = Math.max(.4, 1 - capV / H), tan = Math.tan(T.MathUtils.degToRad(cam.fov / 2)), d = Math.max(view.h / 2 / tan / free, view.w / 2 / tan / cam.aspect);
  const sway = calm ? 0 : Math.sin(now * .35) * .12; const cy = view.y + Math.min(1.1, Math.max(0, 2 * d * tan * free - view.h) * .3); cam.position.set(view.x + sway, cy + .35 + view.t, d + .6); cam.lookAt(view.x, cy, 0); cam.setViewOffset(W, H, 0, capV / 2, W, H); R.render(S, cam);
}

// ---------- subtitles, buttons, panels
async function say(lines, each) { for (const l of lines) { $("cap").hidden = false; $("who").className = l.who; $("who").textContent = NAMES[l.who]; $("line").textContent = l.text; talking = l.who; const sat = l.who === "elf" && R && A.elf.cur === A.elf.acts.sit_write; if (sat) A.elf.play("sit_talk", .2); each?.(l); await voice(l); talking = false; if (sat && A.elf.cur === A.elf.acts.sit_talk) A.elf.play("sit_write", .3); await wait(.25); } }
const clearCap = () => { $("line").textContent = ""; $("cap").hidden = true; };
function buttons(list, cls = "") { $("acts").className = cls; $("acts").replaceChildren(...list.map(([t, c, f]) => { const b = document.createElement("button"); b.textContent = t; b.className = c; b.onclick = f; return b; })); }
const choose = (list, cls) => new Promise(done => { buttons(list.map(([t, c, v]) => [t, c, () => { buttons([]); done(v); }]), cls); });
const el = (tag, text, kids = []) => { const e = document.createElement(tag); if (text) e.textContent = text; e.append(...kids); return e; };
function panel(title, ...kids) { $("ptitle").textContent = title; $("pbody").replaceChildren(...kids); $("panel").showModal(); return new Promise(d => $("panel").addEventListener("close", d, { once: true })); }
$("pclose").onclick = () => $("panel").close();

function charges(D) {
  const X = D.security, li = q => el("li", "", [el("b", q.title), `#${q.n} from ${q.by}${q.age ? ", " + q.age : ""}`]);
  const pk = X.packages.map(p => { const d = el("details"), w = p.holes[0].severity, s = el("summary", "", [el("b", p.name), ` ${p.version}, `, `${p.holes.length} ${p.holes.length > 1 ? "holes" : "hole"} `]); const c = el("span", w); c.className = "sev " + w; s.append(c); d.append(s, el("p", p.fixed ? `Fixed in ${p.fixed}` : "No fix yet"), el("ul", "", p.holes.map(h => { const a = el("a", h.id); a.target = "_blank"; a.rel = "noopener"; a.href = (h.ghsa.startsWith("GHSA-") ? "https://github.com/advisories/" : "https://osv.dev/vulnerability/") + encodeURIComponent(h.ghsa); return el("li", "", [a, ` ${h.severity}. ${h.summary}`]); }))); return d; });
  const list = (q, none) => q.length ? el("ul", "", q.map(li)) : el("p", none), some = (n, a, b) => `${n} ${n === 1 ? a : b}`;
  const holes = X.checked === false ? [el("h3", "Security holes"), el("p", X.error ? "The vulnerability database could not be reached tonight, so nobody knows." : "The repo has no lockfile, so nobody can say which versions it runs on. That is its own kind of answer.")]
    : [el("h3", `${some(X.total, "security hole", "security holes")}, ${X.critical} critical`), el("p", `The locked dependencies were checked against the ${X.source} database on ${X.date}. Being listed means the version is affected, not that this project uses the broken part. A hole that hits several versions of a package is listed under each.`), el("div", "", pk)];
  return [...holes, el("h3", "Open issues"), list(D.issues, "None. Nobody noticed it stopped."), el("h3", "Stale pull requests"), list(D.prs, "None."), el("h3", "Tests"), el("p", D.tests ? `${some(D.tests, "test file", "test files")}.` : "None in the repo."), ...(D.example ? [el("p", "The issues and pull requests are example data. The security holes are real.")] : [])];
}
const V = D => D.revival || {}, outLines = D => (V(D).output || "").split("\n").map(l => l.trimEnd()).filter(l => l.trim());
function visit(D) {
  const con = el("div"); con.id = "con"; con.tabIndex = 0; con.textContent = V(D).output;
  const how = el("details", "", [el("summary", "How the ghost did it"), el("p", V(D).how), ...(V(D).script ? [el("pre", V(D).script)] : [])]);
  return panel("It's alive", el("p", V(D).what), con, el("p", D.example ? "Example output." : "This is what it really printed tonight, in a Sprite that no longer exists."), how);
}
function tvShow(n, D) { const L = outLines(D).map(l => l.replace(/[\u2500-\u259f]+/g, " ").replace(/\s+/g, " ").trim()).filter(Boolean).slice(0, 5).map(l => l.length > 27 ? l.slice(0, 26) + "\u2026" : l), px = Math.min(38, 740 / Math.max(1, ...L.map(l => l.length))); P.screen?.redraw((g, w, h) => { g.fillStyle = "#14251c"; g.fillRect(0, 0, w, h); g.fillStyle = "#8df0a8"; g.font = `700 ${px}px ui-monospace,Menlo,monospace`; L.slice(0, n).forEach((l, i) => g.fillText(l, 34, 80 + i * 62)); }); }

// ---------- the elf's book: every night he has played stays on the Sprite and can be played again
const day = n => new Date(n + "T12:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
function book() {
  const some = (n, a, b) => `${n} ${n === 1 ? a : b}`;
  return panel("The elf's book", el("p", "Every night he haunts another abandoned repo. Pick one and the ghosts come back for it."), el("div", "", NIGHTS.map((n, i) => {
    const a = el("a", "", [el("b", n.repo), el("span", `${day(n.night)}. ${n.revived ? "Past got it running again" : "Past couldn't save it"}, ${n.holes == null ? "nobody could count the holes" : some(n.holes, "security hole", "security holes")}.`), ...(n.epitaph ? [el("i", `\u201c${n.epitaph}\u201d`)] : [])]);
    a.className = "night"; a.href = i ? "?night=" + n.id : "./"; if (n.id === D.id) { a.setAttribute("aria-current", "true"); a.append(el("em", "On stage now")); } return a;
  })));
}

// ---------- the show
async function perform(D) {
  const flat = !R, go = (n, ...a) => flat ? Promise.resolve() : A[n].go(...a);
  if (!flat) hoist(HANG, 2.6, 3); await new Promise(done => buttons([["Let them in", "go", () => { buttons([]); document.body.classList.add("talk"); done(); }], ...(NIGHTS.length > 1 ? [["Former nights", "", book]] : [])])); startAudio(); getVoices(); $("next").hidden = false; music("theatre");
  dbg.scene = "knock"; if (ac) for (const t of [0, .28, .56]) thud(ac.currentTime + t);
  if (!flat) { hoist(ALOFT, 1.9, 3).then(() => { P.title.visible = false; }); shot(0, 1.55, 3.4, 3.3); setMood("warm"); } await wait(.9); await say(D.knock); clearCap();
  dbg.scene = "past"; music("past"); if (!flat) { curtains(true, 2.2); stagehand("cane", -1, [P.rack, A.elf.root], { x: -2.75, z: .55 }, 1.5); P.tv.visible = true; P.tv.position.x = 6.5; setMood("past"); shot(.1, 2.0, 4.6, 4.9, 2); await wait(.8, false); A.past.at(5, .2); await A.past.go(-.75, .25, 2.4, "hop"); stagehand("hand", 1, P.tv, { x: 1.45 }, 1.4); }
  // nothing to revive: the elf stamps, the snuffer jumps out from under Past's arm and lands on his flame. The light still leaks out.
  const leak = new T.PointLight(0xff9a3c, 0, 4, 1.6), capIt = async () => { A.elf.root.position.y = .84; A.elf.play("jump", .1); A.past.play("snuff", .15); await wait(1.25, false); if (ac) thud(ac.currentTime, 90, .5, .35); leak.position.set(0, 1.28, .62); leak.intensity = 5; A.past.root.add(leak); await wait(.75, false); if (dbg.scene === "past") A.past.play("capped", .2); A.elf.root.position.y = .825; A.elf.play("sit_write", .25); };
  let open = false; const seeIt = () => { if (open) return; open = true; hush(); paused = visit(D).then(() => { open = false; }); };
  let paused = null;
  await say(D.past, l => { if (!l.tv) return; if (D.revived) { [1, 2, 3, 5].forEach((n, i) => wait(.3 + i * .45, false).then(() => tvShow(n, D))); buttons([["See it run", "go", seeIt]]); } else if (!flat) capIt(); });
  if (D.revived) await wait(4.5); if (paused) await paused; buttons([]);
  dbg.scene = "refusal"; music("theatre"); if (!flat) { shot(-2.1, 1.75, 2.9, 3.5, 1.1); setMood("warm", 1); } await wait(.7);
  if (!flat) { A.elf.root.position.y = .84; A.elf.play("jump", .1); } await say(D.refusal); if (!flat) { A.elf.root.position.y = .825; A.elf.play("sit_write", .2); } clearCap();
  leak.intensity = 0; dbg.scene = "present"; music("present"); const tall = innerWidth / innerHeight < .85;
  if (!flat) { stagehand("cane", 1, P.tv, { x: 7 }, 1.2); go("past", tall ? -6.5 : -1.7, tall ? -.6 : -1, 1.2, "hop"); setMood("jolly"); shot(tall ? 0 : .1, tall ? 2.05 : 2.05, tall ? 3.3 : 4.6, tall ? 4.4 : 4.9, 1.4); A.present.at(5.5, .1); await A.present.go(tall ? 0 : -.74, .25, 2.2, "walk", "laugh"); P.tv.visible = false; P.pinboard.position.x = tall ? 0 : 2.02; await slide(P.pinboard, { y: tall ? 3.05 : 2.35 }, .5); if (ac) thud(ac.currentTime, 80, .5, .3); }
  let read = null; const readIt = () => { if (read) return; hush(); read = panel(`Everything wrong with it`, ...charges(D)).then(() => { read = null; }); };
  await say(D.present, l => { if (l.pin == null) return; if (!flat) { P.notes[l.pin].visible = true; if (ac) thud(ac.currentTime, l.pin === 2 ? 55 : 160, .45, l.pin === 2 ? .5 : .12); } if (l.pin === 2) buttons([["Read the list", "go", readIt]]); if (l.pin === 2 && !flat) A.present.play("idle"); if (l.pin === 3 && !flat) A.present.play("laugh"); });
  await wait(3.5); if (read) await read; buttons([]); clearCap();
  dbg.scene = "future"; music("future", 2.5); const wide = tall ? 4.0 : 4.8;
  if (!flat) {
    slide(P.pinboard, { y: 9 }, .9); setMood("cold", 1.6); go("past", -6.5, -.6, 1.4, "hop"); go("present", -7, .2, 2, "walk"); snow.visible = !calm; shot(0, 1.5, wide, 4.4, 1.8, 2.6); stagehand("cane", -1, [P.rack, A.elf.root], { x: -7 }, 1.2); await wait(1.9, false); A.past.hide(); A.present.hide();
    dbg.scene = "lift"; lift.busy = true; if (ac) for (const t of [0, .33, .66]) ping(660, ac.currentTime + t, .09, .5); await wait(.9, false); glow(1, 1.2); await ride(DOWN, 1.8);
    lift.yard.visible = true; lift.rider = A.future; A.future.at(.98, .12).play("idle"); shot(0, 1.72, wide, 4.0, 4.4, .55); await ride(UP, 4.4); glow(.3, 2);
  }
  $("cap").hidden = false; $("who").className = "future"; $("who").textContent = NAMES.future; $("line").textContent = "(says nothing)"; dbg.scene = "point";
  if (!flat) { A.future.play("point", .5); if (ac) for (let i = 0; i < 9; i++) thud(ac.currentTime + i * .44, 48, .28, .3); shot(0, 1.72, tall ? 3.8 : 4.0, 3.6, 2.6, .3); } await wait(5); clearCap();
  dbg.scene = "choice"; if (!flat) { setMood("warm", 1.6); lift.rider = null; go("future", 7, .4, 2.6, "glide"); shot(0, 1.85, 3.7, 4.2, 1.8, .15); P.hand.job = {}; await tween(1.9, t => { const x = -5.6 + 6.6 * t, z = .3 + 1.32 * ease(Math.min(1, Math.max(0, (x + 4.3) / 1.5))); P.rack.position.set(x, 0, z); A.elf.root.position.set(x, .825, z); if (!calm) grab("hand", -1, P.rack); }); if (!calm) letGo("hand", -1, P.rack); }
  music("theatre", 2.5); await say(D.ask); $("next").hidden = true; const said = [$("note").textContent, $("note").hidden]; $("note").textContent = "It's only theatre. Whatever you pick, nothing changes on GitHub."; $("note").hidden = false;
  const pickd = dbg.choice = await choose([["Finish it", "finish", "finish"], ["Archive it", "", "archive"], ["Bury it", "bury", "bury"]], "three"); $("next").hidden = false; [$("note").textContent, $("note").hidden] = said;
  dbg.scene = "end"; let up = null; if (!flat) A.future.hide();
  if (pickd === "finish") { if (!flat) { await takeAway(); up = putBack().then(() => { A.past.at(-5, -.5); return go("past", -.75, .1, 1.8, "hop", "hop"); }); } await panel("Three steps and it's done", el("ol", "", D.steps.map(s => el("li", "", [el("b", s.do), s.why])))); }
  else if (pickd === "archive") { await panel("Let it rest", el("p", `${D.repo} goes on the shelf, next to the good intentions. Nobody has to feel bad about it any more.`), el("p", "On stage only. The elf can read GitHub, but he can't change anything there.")); if (!flat) up = takeAway().then(putBack); }
  else { store.add(D.repo); if (!flat) { snow.visible = !calm; A.elf.root.position.y = .84; A.elf.play("jump", .1); await slide(P.stone, { y: .85 }, .45); await slide(P.stone, { y: .09 }, .16); if (ac) thud(ac.currentTime, 48, .9, .7); shot(tall ? 0 : -.35, 1.6, tall ? 3.5 : 2.9, 2.7, .5, .2); await wait(1.6); A.elf.root.position.y = .825; shot(0, 1.85, 3.7, 4.2, 1.2, .15); } }
  await say(D.end); await up; if (!flat) { A.elf.play("sit_write"); snow.visible = false; glow(0, .8); stagehand("hand", 1, [P.rack, A.elf.root], { x: 0, z: 1.75 }, 1.2); slide(A.past.root, { z: -.6 }, 1); shot(0, 2.35, 7, 6, 2); setMood("front", 2); await curtains(false, 2); await hoist(HANG, 2.6, 3); } music(null, 3); $("next").hidden = true; dbg.scene = "done"; dbg.done = true; document.body.classList.remove("talk");
  buttons([["Play it again", "go", () => location.reload()], ...(NIGHTS.length > 1 ? [["Former nights", "", book]] : [])]);
}

$("next").onclick = next; addEventListener("keydown", e => { if (e.key === "ArrowRight" && !$("panel").open) next(); });
$("sound").onclick = () => { soundOn = !soundOn; $("sound").textContent = soundOn ? "Sound on" : "Sound off"; $("sound").setAttribute("aria-pressed", soundOn); if (bus) bus.gain.value = soundOn ? 1 : 0; if (!soundOn) hush(); };
addEventListener("pagehide", hush); addEventListener("error", e => dbg.errors.push(e.message)); addEventListener("unhandledrejection", e => dbg.errors.push(String(e.reason?.stack || e.reason)));
const json = u => fetch(u).then(r => r.ok ? r.json() : null).catch(() => null), asked = new URLSearchParams(location.search).get("night");
const NIGHTS = await json("nights/index.json") || [], former = /^[\d-]{17}$/.test(asked) && await json(`nights/${asked}/show.json`), D = former || await json("show.json");
$("note").hidden = !D.example && !former; if (former) $("note").textContent = `A former night: ${day(D.night)}, ${D.repo}.`; for (const k of ["knock", "past", "refusal", "present", "ask", "end"]) for (const l of D[k]) if (l.audio) clips.push(l.audio);
try {
  window.createImageBitmap = undefined;      // makes GLTFLoader decode textures through <img>, which strict page policies allow
  const [G] = await Promise.all([loadAll(), Promise.all(["74px Chango", "700 40px Grandstander", "500 32px Grandstander"].map(f => document.fonts.load(f).catch(() => {})))]); build(G, D);
} catch (e) { R = null; dbg.errors.push("flat: " + (e.stack || e)); document.body.classList.add("flat"); $("load").textContent = "No 3D here, so you get the radio version."; }
requestAnimationFrame(frame); if (R) document.body.classList.add("up"); dbg.scene = "title"; perform(D);
