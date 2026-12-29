#!/usr/bin/env python3
"""Known security holes in a repo's locked dependencies, from the public OSV database (api.osv.dev). usage: scan.py DIR
Reads npm, yarn, pnpm, Go, Python, Rust, Ruby, PHP and Maven files. Nothing is installed or run."""
import json, os, re, sys, time, tomllib, urllib.request, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
SKIP = {"node_modules", ".git", "vendor", "dist", ".venv", "venv", "target"}; API = "https://api.osv.dev/v1/"
ORDER = ["critical", "high", "moderate", "low", "unknown"]

def npm(p):
    d = json.load(open(p))
    if "packages" in d:
        for k, v in d["packages"].items():
            if k and v.get("version") and not v.get("link"): yield v.get("name") or k.split("node_modules/")[-1], v["version"]
    else:
        stack = [d.get("dependencies", {})]
        while stack:
            for k, v in stack.pop().items(): yield k, v.get("version", ""); stack.append(v.get("dependencies", {}))
def yarn(p):
    name = None
    for l in open(p, errors="replace"):
        if m := re.match(r'"?(@?[^@"\s,]+)@', l): name = m[1]
        elif name and (m := re.match(r'\s+version:?\s+"?([^"\s]+)', l)): yield name, m[1]; name = None
def pnpm(p):
    for m in re.finditer(r"^  ['\"]?/?(@?[^@\s'\"/]+(?:/[^@\s'\"/]+)?)[@/](\d[^:('\"\s_]*)", open(p, errors="replace").read(), re.M): yield m[1], m[2]
def gomod(p):
    t = re.sub(r"//.*", "", open(p, errors="replace").read()); t = re.sub(r"^\s*(replace|exclude|retract)\s*(\([^)]*\)|.*)", "", t, flags=re.M)
    for m in re.finditer(r"^\s*(?:require\s+)?([\w.-]+\.[\w-]+(?:/\S+)?)\s+v(\S+)", t, re.M): yield m[1], m[2].removesuffix("+incompatible")
def reqs(p):
    for m in re.finditer(r"^\s*([A-Za-z0-9._-]+)(?:\[[^\]]*\])?\s*===?\s*([^\s;#,]+)", open(p, errors="replace").read(), re.M): yield m[1], m[2]
def toml(p):
    for x in tomllib.load(open(p, "rb")).get("package", []):
        if x.get("version") and "source" in x or p.endswith("poetry.lock"): yield x["name"], x["version"]
def pipfile(p):
    d = json.load(open(p))
    for s in ("default", "develop"):
        for k, v in d.get(s, {}).items(): yield k, v.get("version", "").lstrip("=")
def gems(p):
    for m in re.finditer(r"^    ([\w.-]+) \(([^)]+)\)", open(p, errors="replace").read(), re.M): yield m[1], m[2]
def composer(p):
    d = json.load(open(p))
    for x in d.get("packages", []) + (d.get("packages-dev") or []): yield x["name"], x["version"].lstrip("v")
def maven(p):
    r = ET.parse(p).getroot(); ns = {"m": r.tag[1:].split("}")[0]} if r.tag[0] == "{" else {"m": ""}
    props = {c.tag.split("}")[-1]: c.text or "" for q in r.findall("m:properties", ns) for c in q}
    for d in [*r.iter(f"{{{ns['m']}}}dependency"), *r.findall("m:parent", ns)]:
        g, a, v = (d.findtext(f"m:{t}", "", ns) for t in ("groupId", "artifactId", "version")); v = re.sub(r"\$\{([^}]+)\}", lambda m: props.get(m[1], ""), v)
        if g and a and re.match(r"\d", v): yield f"{g}:{a}", v
FILES = {"package-lock.json": ("npm", npm), "npm-shrinkwrap.json": ("npm", npm), "yarn.lock": ("npm", yarn), "pnpm-lock.yaml": ("npm", pnpm), "go.mod": ("Go", gomod), "requirements.txt": ("PyPI", reqs), "poetry.lock": ("PyPI", toml), "uv.lock": ("PyPI", toml), "Pipfile.lock": ("PyPI", pipfile), "Cargo.lock": ("crates.io", toml), "Gemfile.lock": ("RubyGems", gems), "composer.lock": ("Packagist", composer), "pom.xml": ("Maven", maven)}

def call(path, body=None):
    for i in range(4):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None, headers={"Content-Type": "application/json"}), timeout=30))
        except OSError:
            if i == 3: raise
            time.sleep(1 + 2 * i)
num = lambda v: tuple(int(x) for x in re.findall(r"\d+", re.split(r"[-+]", v)[0])[:4])

def scan(root):
    found, files, bad = {}, [], []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x not in SKIP]
        for f in fs:
            if f not in FILES or os.path.islink(os.path.join(d, f)): continue
            eco, fn = FILES[f]; p = os.path.join(d, f)
            try: got = {(eco, n, v) for n, v in fn(p) if n and v and re.match(r"\d", v)}
            except Exception as e: bad.append(f"{os.path.relpath(p, root)}: {type(e).__name__}"); continue
            files.append(os.path.relpath(p, root))
            for k in got: found[k] = set()
    keys = sorted(found)
    for i in range(0, len(keys), 500):
        todo = [(k, None) for k in keys[i:i + 500]]
        while todo:
            r = call("querybatch", {"queries": [{"package": {"ecosystem": k[0], "name": k[1]}, "version": k[2], **({"page_token": t} if t else {})} for k, t in todo]}); more = []
            for (k, _), x in zip(todo, r["results"]):
                found[k] |= {v["id"] for v in x.get("vulns", []) if not v["id"].startswith("MAL-")}
                if x.get("next_page_token"): more.append((k, x["next_page_token"]))
            todo = more
    ids = sorted(set().union(*found.values())) if found else []
    with ThreadPoolExecutor(12) as ex: info = dict(zip(ids, ex.map(lambda i: call("vulns/" + i), ids)))
    info = {i: v for i, v in info.items() if not v.get("withdrawn")}
    names = lambda i: {i, *info[i].get("aliases", [])}
    packages, unique = [], {}
    for (eco, n, v), hs in found.items():
        groups = []                                    # GO-, PYSEC- and GHSA- ids are often the same hole
        for i in sorted((h for h in hs if h in info), key=lambda i: not i.startswith("GHSA")):
            for g in groups:
                if g["names"] & names(i): g["names"] |= names(i); g["ids"].append(i); break
            else: groups.append({"names": names(i), "ids": [i]})
        holes, fixes = [], []
        for g in groups:
            d = info[g["ids"][0]]; sev = next((s.lower() for i in g["ids"] if (s := info[i].get("database_specific", {}).get("severity")) and isinstance(s, str)), "unknown"); sev = {"medium": "moderate"}.get(sev, sev)
            cve = next((a for a in sorted(g["names"]) if a.startswith("CVE")), d["id"])
            fx = sorted((e["fixed"] for i in g["ids"] for a in info[i].get("affected", []) if a["package"]["name"].lower() == n.lower() for r in a.get("ranges", []) if r["type"] != "GIT" for e in r["events"] if "fixed" in e and num(e["fixed"]) > num(v)), key=num)
            fixes.append(fx[0] if fx else None); unique[cve] = sev
            holes.append({"id": cve, "ghsa": d["id"], "severity": sev if sev in ORDER else "unknown", "summary": (d.get("summary") or (d.get("details") or "No summary").split("\n")[0])[:160]})
        if holes: packages.append({"name": n, "version": v, "fixed": max((f for f in fixes if f), key=num, default=None), "holes": sorted(holes, key=lambda h: ORDER.index(h["severity"]))})
    packages.sort(key=lambda p: (ORDER.index(p["holes"][0]["severity"]), -len(p["holes"]), p["name"]))
    return {"source": "OSV", "files": sorted(files), "unread": bad, "dependencies": len(found), "total": len(unique), "critical": sum(s == "critical" for s in unique.values()), "packages": packages}

if __name__ == "__main__": print(json.dumps(scan(sys.argv[1]), indent=1))
