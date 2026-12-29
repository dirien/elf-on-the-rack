#!/bin/bash
# Builds or updates the two Sprites. Needs `fly auth login`. Connect GitHub, Deepgram and Claude in the Fly dashboard first and pass their connector ids:
#   ORG=personal GITHUB=... DEEPGRAM=... CLAUDE=... guardrails/setup.sh all|connectors|mold|elf|show|nightly
set -euo pipefail; cd "$(dirname "$0")/.."; export FLY_NO_UPDATE_CHECK=1 FLY_SEND_METRICS=0; ORG=${ORG:-personal}; ELF=elf-on-the-rack; MOLD=elf-ghost-mold
F(){ local c=$1; shift; fly sprites $c -o "$ORG" "$@"; }
has(){ F list | grep -qx -- "$1"; }
X(){ local s=$1; shift; F exec -s "$s" -- "$@"; }

connectors(){  # who may use which key, and for which calls. No Sprite ever holds one.
  limit(){ F api "/v1/oauth/connections/$1" -X PUT -H "Content-Type: application/json" -d "{\"access_policy\":$2}" | python3 -c 'import sys,json; j=json.load(sys.stdin); j=j.get("connection",j); print(j.get("provider"), json.dumps(j.get("access_policy") or j))'; }
  limit "$GITHUB"   '{"name_prefix":"elf-","sprite_labels":["reads-github"],"allowed_endpoints":["/user","/user/repos","/repos/dirien/*"]}'
  limit "$DEEPGRAM" '{"name_prefix":"elf-","sprite_labels":["has-voice"],"allowed_endpoints":["/v2/speak"]}'
  limit "$CLAUDE"   '{"name_prefix":"elf-","sprite_labels":["thinks"],"allowed_endpoints":["/v1/messages","/v1/messages/count_tokens","/v1/models"]}'
}
mold(){        # the locked blank ghost. Forks inherit its network rules and labels.
  has $MOLD || { F create $MOLD --label ghost --label thinks --max-cpus 2 --max-ram-gb 2 --skip-console; F network-policy set $MOLD --yes --file guardrails/ghost-network.json; sleep 5; F checkpoint create -s $MOLD --comment "blank ghost"; }
  F labels add thinks $MOLD || true; F network-policy set $MOLD --yes --file guardrails/ghost-network.json
  X $MOLD true; F checkpoint restore -s $MOLD v1 --yes; sleep 5; for i in 1 2 3 4 5 6; do X $MOLD true && break; sleep 3; done
  F file push -s $MOLD -p agent/ghost/run.py agent/ghost/scan.py agent/ghost/guard.py agent/ghost/bah-humbug agent/ghost/managed-settings.json /tmp/ghost/
  X $MOLD bash -ec 'cd /tmp/ghost; sudo install -d /opt/elf /etc/claude-code; sudo install -m 644 run.py scan.py guard.py /opt/elf/; sudo install -m 644 managed-settings.json /etc/claude-code/
    for t in pulumi terraform tofu terragrunt cdktf; do sudo install -m 755 bah-humbug /usr/local/bin/$t; done; cd /; sudo rm -rf /tmp/ghost
    sudo rm /etc/sudoers.d/sprite; ! sudo -n true 2>/dev/null; echo "mold ready, no root"'      # last: from here on nothing inside can undo the above
  F checkpoint create -s $MOLD --comment "ghost with tools"; F checkpoint list -s $MOLD | grep -oE '\bv[0-9]+\b' | sort -V | tail -1 > agent/mold; echo "forks start from $(cat agent/mold)"
}
elf(){
  has $ELF || { F create $ELF --label elf --label reads-github --label has-voice --label thinks --max-cpus 2 --max-ram-gb 2 --skip-console; for c in fork exec start destroy; do F grants create elf-may-$c --service sprite.$c --source-label elf --target-label ghost --description "The elf may $c ghosts, nothing else"; done; }
  F labels add thinks $ELF || true; F network-policy set $ELF --yes --file guardrails/elf-network.json
  local w; w=$(mktemp -d); python3 -m pip download -q anthropic -d "$w/wheels" --python-version 3.14 --only-binary=:all: --platform manylinux_2_28_x86_64 --platform manylinux2014_x86_64 --platform manylinux_2_17_x86_64
  F file push -s $ELF -r -p "$w/wheels/" /home/sprite/elf/wheels/; rm -rf "$w"
  F file push -s $ELF -p agent/elf.py agent/serve.py agent/mold /home/sprite/elf/agent/; F file push -s $ELF -p guardrails/breakout.sh /home/sprite/elf/guardrails/
  show; X $ELF bash -ec 'sudo chown -R sprite:sprite ~/elf; cd ~/elf; [ -d venv ] || python3 -m venv venv; venv/bin/pip install -q --no-index --find-links wheels anthropic; venv/bin/python -c "import anthropic; print(\"anthropic\", anthropic.__version__)"
    sprite-env services get show >/dev/null 2>&1 && sprite-env services restart show || sprite-env services create show --cmd /home/sprite/elf/venv/bin/python --args /home/sprite/elf/agent/serve.py --http-port 8080' | tail -5
}
show(){        # the stage, without show.json: that one belongs to the elf
  F file push -s $ELF -p show/index.html show/show.js show/show.css show/poster.jpg /home/sprite/elf/show/; F file push -s $ELF -r -p show/models show/vendor show/music /home/sprite/elf/show/
}
nightly(){     # every evening at seven
  F automations create $ELF nightly --cron '0 19 * * *' --timezone "${TZ_NAME:-UTC}" --timeout 45m --exec -- /bin/bash -c 'cd /home/sprite/elf && venv/bin/python agent/elf.py > night.log 2>&1'
}
case ${1:-} in all) connectors; mold; elf;; connectors|mold|elf|show|nightly) "$1";; *) sed -n 2,4p "$0"; exit 1;; esac
