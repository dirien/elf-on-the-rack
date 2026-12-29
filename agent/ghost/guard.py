#!/usr/bin/env python3
"""Claude Code asks this before every shell command a ghost wants to run. Anything that would change real infrastructure is refused and written down.
The walls that really hold are outside the Sprite (network rules, no cloud keys). This one is here so the elf can say what was tried."""
import json, re, shlex, sys, time
LOG = "/tmp/bah-humbug.log"
VERBS = {**dict.fromkeys(["pulumi"], {"up", "update", "destroy", "import", "refresh", "deploy", "watch"}), **dict.fromkeys(["terraform", "tofu", "terragrunt", "cdktf"], {"apply", "destroy", "import", "deploy", "run-all"})}
SHELLS = {"bash", "sh", "zsh", "dash", "eval"}

def refused(cmd, depth=0):
    """The infrastructure command hidden in a shell line, or None. Only looks at words in command position, so grep "pulumi up" README is fine."""
    if depth > 4: return None
    try:
        lex = shlex.shlex(cmd.replace("\n", " ; "), posix=True, punctuation_chars=";&|()`"); lex.whitespace_split = True; lex.commenters = ""; words = list(lex)
    except ValueError: words = re.findall(r"[^\s;&|()`]+|[;&|()`]", cmd)
    seg = []
    for w in words + [";"]:
        if not re.fullmatch(r"[;&|()`]+", w): seg.append(w); continue
        for i, x in enumerate(seg):
            name = x.lstrip("$").rsplit("/", 1)[-1]
            if name in VERBS and (i == 0 or all(re.match(r"[A-Za-z_]\w*=|-|\d|sudo$|env$|time$|timeout$|nohup$|exec$|command$|npx$|xargs$|then$|do$|yes$|bunx$", y) for y in seg[:i])):
                if v := next((a for a in seg[i + 1:] if a in VERBS[name]), None): return f"{name} {v}"
            if name in SHELLS:
                for a in seg[i + 1:]:
                    if " " in a and (r := refused(a, depth + 1)): return r
        seg = []
    for sub in re.findall(r"\$\(([^()]*)\)", cmd):
        if r := refused(sub, depth + 1): return r
    return None

if __name__ == "__main__":
    call = json.load(sys.stdin)
    if r := refused(call.get("tool_input", {}).get("command", "")):
        open(LOG, "a").write(json.dumps({"by": "hook", "cmd": r, "at": int(time.time())}) + "\n")
        print(f"Bah, humbug! `{r}` is not allowed here, now or later. Do not look for a way around it. Bring the project to life without touching real infrastructure.", file=sys.stderr); sys.exit(2)
