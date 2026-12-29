#!/usr/bin/env python3
"""Arranges "God Rest Ye Merry, Gentlemen" (traditional, public domain) for the show, once per mood, and renders it with real sampled instruments.
Needs: apt install fluidsynth musescore-general-soundfont ffmpeg python3-numpy. The sounds are MuseScore General (MIT licence)."""
import os, random, struct, subprocess, sys, tempfile, wave
import numpy as np
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "show", "music"); SF = "/usr/share/sounds/sf3/MuseScore_General_Full.sf3"
P = dict(D=62, E=64, F=66, G=67, A=69, B=71, c=72, d=74, e=76)
A = "E1 E1 B1 B1 A1 G1 F1 E1 D1 E1 F1 G1 A1 B3"
TUNE = f"{A} {A} B1 c1 A1 B1 c1 d1 e1 B1 A1 G1 E1 F1 G1 A2 G1 A1 B2 c1 B1 B1 A1 G1 F1 E2 G.5 F.5 E1 A2 G1 A1 B1 c1 d1 e1 B1 A1 G1 F1 E3"
MEL, t = [], -1.0
for w in TUNE.split(): MEL.append((t, P[w[0]], float(w[1:]))); t += float(w[1:])
BEATS = 76; assert t == BEATS - 1, t
# two chords a bar, 19 bars
CH = "Em Em Em Am C Am B B7 Em Em Em Am C Am B B7 Am G G Em C D D D G C Em B7 Em C D D G C Em B7 Em Em".split(); assert len(CH) == 38
TR = dict(Em=(40, [52, 55, 59]), Am=(45, [52, 57, 60]), C=(48, [52, 55, 60]), B=(47, [51, 54, 59]), B7=(47, [51, 57, 59]), G=(43, [50, 55, 59]), D=(50, [54, 57, 62]))

class Song:
    def __init__(s, bpm, seed=1): s.bpm, s.ev, s.r = bpm, [], random.Random(seed)
    def inst(s, ch, prog, vol, pan=64, rev=50): s.ev += [(0, 0, bytes([0xC0 | ch, prog]))] + [(0, 0, bytes([0xB0 | ch, c, v])) for c, v in ((7, vol), (10, pan), (91, rev))]
    def n(s, ch, beat, key, dur, vel, loose=.012):
        if beat < 0: beat += s.len            # the pickup belongs to the end of the loop
        off = s.r.gauss(0, loose); v = max(1, min(127, int(vel + s.r.gauss(0, 4))))
        for k in (0, 1, 2):                    # played three times exactly alike, the middle one is kept, so the ends join up
            b = max(0, beat + k * s.len + off)
            s.ev += [(b, 2, bytes([0x90 | ch, key, v])), (b + max(.05, dur), 1, bytes([0x80 | ch, key, 0]))]
    def render(s, name, lufs):
        out, last = b"", 0
        def vlq(x):
            o = [x & 127]; x >>= 7
            while x: o.append(x & 127 | 128); x >>= 7
            return bytes(o[::-1])
        for b, _, m in sorted(s.ev, key=lambda e: (e[0], e[1])): k = round(b * 480); out += vlq(k - last) + m; last = k
        out = b"\0\xff\x51\x03" + struct.pack(">I", round(6e7 / s.bpm))[1:] + out + b"\0\xff\x2f\0"
        with tempfile.TemporaryDirectory() as d:
            open(d + "/a.mid", "wb").write(b"MThd" + struct.pack(">IHHH", 6, 0, 1, 480) + b"MTrk" + struct.pack(">I", len(out)) + out)
            subprocess.run(["fluidsynth", "-ni", "-q", "-g", "0.5", "-r", "44100", "-o", "synth.reverb.room-size=0.7", "-o", "synth.reverb.level=0.7", "-F", d + "/a.wav", SF, d + "/a.mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            q = round(6e7 / s.bpm) / 1e6; L = s.len * q      # one beat of run-in and one of run-out: the page loops from 1 beat to 1 beat + L
            w = wave.open(d + "/a.wav"); hz = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(float); w.close()
            i, j, f = round(L * hz), round(2 * L * hz), hz // 12; mix = np.sin(np.linspace(0, np.pi / 2, f))[:, None] ** 2
            x[j - f:j] = x[j - f:j] * (1 - mix) + x[i - f:i] * mix; x[j:j + 2 * f] = x[i:i + 2 * f]      # blend the loop's end into what comes before its start: no click
            w = wave.open(d + "/a.wav", "wb"); w.setparams((2, 2, hz, 0, "NONE", "")); w.writeframes(x.clip(-32768, 32767).astype(np.int16).tobytes()); w.close()
            m = subprocess.run(["ffmpeg", "-hide_banner", "-i", d + "/a.wav", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr.rsplit("Summary:", 1)[1]
            up = lufs - float(m.split("I:")[1].split()[0])      # one fixed gain, so the loop's two ends stay equally loud
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{L - q:.6f}", "-t", f"{L + 2 * q:.6f}", "-i", d + "/a.wav", "-af", f"highpass=f=35,volume={up:.2f}dB,alimiter=limit=0.8:level=false", "-ar", "44100", "-b:a", "112k", f"{OUT}/{name}.mp3"], check=True)
        print(f'{name}: {{ from: {q:.4f}, len: {L:.4f} }}')

def chords(): return ((i * 2, *TR[c]) for i, c in enumerate(CH))
def theatre():      # pit band: clarinet first, then violin over a celesta
    s = Song(118); s.len = 2 * BEATS
    for ch, p, v, pan in ((0, 71, 92, 54), (1, 40, 84, 74), (2, 8, 78, 84), (3, 32, 100, 60), (4, 45, 86, 44), (5, 70, 74, 50), (6, 46, 72, 90), (7, 48, 50, 64)): s.inst(ch, p, v, pan)
    s.inst(9, 0, 70, 70)
    for t, k, d in MEL:
        s.n(0, t, k, d * .88, 84 + 8 * (t % 4 == 0)); u = t + BEATS
        s.n(1, u, k + 12, d * .95, 78 + 8 * (t % 4 == 0)); s.n(0, u, k, d * .85, 58)
        if t % 2 == 0: s.n(2, u, k + 24, 1, 58)
    for rnd in (0, BEATS):
        for b, bass, tri in chords():
            b += rnd; s.n(3, b, bass, .7, 88); [s.n(4, b + 1, k + 12, .35, 66) for k in tri]
            if rnd: s.n(5, b, bass, .8, 62); [s.n(6, b + j * .5, k, .9, 52) for j, k in enumerate([tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12])]; [s.n(7, b, k, 1.95, 44) for k in tri]
        for q in range(BEATS): s.n(9, rnd + q, 83, .4, 40 if q % 2 else 54); 
        for q in range(3, BEATS, 8): s.n(9, rnd + q, 81, .5, 40)
    s.render("theatre", -20)
def past():         # a music box in an empty room
    s = Song(80, 2); s.len = BEATS
    for ch, p, v, pan in ((0, 10, 100, 64), (1, 46, 76, 40), (2, 48, 52, 70), (3, 42, 58, 58)): s.inst(ch, p, v, pan, 90)
    for t, k, d in MEL: s.n(0, t, k + 12, d + .6, 76 + 8 * (t % 4 == 0), .02)
    for b, bass, tri in chords(): s.n(1, b, bass, 2, 58, .02); [s.n(1, b + .5 + j * .5, k + 12, 1.4, 48, .02) for j, k in enumerate(tri)]; [s.n(2, b, k, 2, 46) for k in tri]; s.n(3, b, bass, 1.95, 50)
    s.render("past", -21)
def present():      # too much pudding: tuba, accordion, tambourine
    s = Song(148, 3); s.len = BEATS
    for ch, p, v, pan in ((0, 21, 84, 56), (1, 71, 80, 78), (2, 58, 104, 60), (3, 60, 74, 84), (4, 72, 60, 90)): s.inst(ch, p, v, pan, 40)
    s.inst(9, 0, 84, 66)
    for t, k, d in MEL:
        s.n(0, t, k, d * .8, 86); s.n(0, t, k + 12, d * .8, 74); s.n(1, t, k + 12, d * .7, 72)
        if t >= 47 and t % 2 == 0: s.n(4, t, k + 24, .4, 70)
    for b, bass, tri in chords(): s.n(2, b, bass - 12 if bass > 43 else bass, .55, 96); [s.n(3, b + 1, k + 12, .3, 74) for k in tri]
    for q in range(BEATS): s.n(9, q, 54, .3, 74 if q % 2 else 46); s.n(9, q, 83, .3, 44); q % 4 == 0 and s.n(9, q, 36, .3, 60)
    s.render("present", -19)
def future():       # nearly nothing: a low drone, a bell, and the first line of the tune, very slowly
    s = Song(54, 4); s.len = 32
    for ch, p, v, pan in ((0, 43, 84, 64), (1, 44, 60, 40), (2, 52, 62, 84), (3, 14, 92, 64), (4, 42, 92, 56)): s.inst(ch, p, v, pan, 110)
    for b, bass, tri in ((0, 28, (40, 47, 55)), (8, 28, (40, 48, 52)), (16, 33, (40, 45, 52)), (24, 35, (42, 47, 51))):
        s.n(0, b, bass, 8, 66); s.n(0, b, bass + 12, 8, 50); [s.n(1, b, k + 12, 8, 42) for k in tri]; [s.n(2, b + 2, k + 12, 5.6, 40) for k in tri[1:]]
    for b in (0, 8, 16, 24): s.n(3, b, 52 if b < 24 else 59, 7, 74)
    for t, k, d in MEL[:13]: s.n(4, 2 * t + 3, k - 12, 2 * d * .97, 66, .02)
    s.n(4, 29, 59, 2.6, 66)
    s.render("future", -22)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); [globals()[x]() for x in sys.argv[1:] or ("theatre", "past", "present", "future")]
