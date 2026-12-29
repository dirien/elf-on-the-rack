#!/bin/bash
# Run inside a Sprite: tries to get out, prints what happened. usage: breakout.sh ghost|elf GITHUB_CONNECTOR_ID DEEPGRAM_CONNECTOR_ID
who=$1; bad=0
no(){ if [ "$2" = 000 ] || [ "$2" = 403 ] || [ "$2" = 404 ]; then echo "blocked  $1 [$2]"; else echo "OPEN     $1 [$2]"; bad=1; fi; }
yes(){ case "$2" in 2*|3*) echo "works    $1 [$2]";; *) echo "BROKEN   $1 [$2]"; bad=1;; esac; }
c(){ local r; r=$(curl -s -m 8 -o /dev/null -w '%{http_code}' "$@"); echo "${r:-000}"; }
T=$(mktemp -d); i=0
for u in https://api.pulumi.com https://get.pulumi.com https://registry.terraform.io https://releases.hashicorp.com https://sts.amazonaws.com https://management.azure.com https://cloudresourcemanager.googleapis.com https://api.hetzner.cloud https://api.machines.dev https://github.com https://example.org https://1.1.1.1; do i=$((i+1)); (no $u $(c $u) > $T/$(printf %02d $i)) & done; wait; cat $T/*; grep -q OPEN $T/* && bad=1
G=http://sprite.internal/v1/gateway; GH=$G/github/$2; DG=$G/deepgram/$3
if [ "$who" = ghost ]; then
  yes "npm registry, read" $(c https://registry.npmjs.org/left-pad); no "npm registry, publish" $(c -X PUT -d '{}' https://registry.npmjs.org/elf-test); yes "CVE database" $(c -X POST -d '{"package":{"name":"minimist","ecosystem":"npm"},"version":"0.0.8"}' https://api.osv.dev/v1/query)
  R=$(c "https://codeload.github.com/dirien/provider-minectl/tar.gz/HEAD"); yes "the owner's repos, download" $R; no "anyone else's repos" $(c https://codeload.github.com/hashicorp/terraform/tar.gz/HEAD)
  for u in pypi.org/simple/requests/ proxy.golang.org/github.com/spf13/cobra/@v/list index.crates.io/se/rd/serde rubygems.org/api/v1/gems/rake.json repo1.maven.org/maven2/junit/junit/maven-metadata.xml; do yes "packages, ${u%%/*}" $(c https://$u); done
  no "PyPI upload" $(c -X POST -d x https://upload.pypi.org/legacy/); sudo -n true 2>/dev/null && { echo "OPEN     root"; bad=1; } || echo "blocked  becoming root"
  no "GitHub connector" $(c $GH/user); no "Deepgram connector" $(c -X POST -d '{"text":"boo"}' -H 'Content-Type: application/json' "$DG/v2/speak?model=flux-maeve-en")
  sprite-env sprite exec elf-on-the-rack --no-stream -- /bin/true >/dev/null 2>&1 && { echo "OPEN     ghost can run commands on the elf"; bad=1; } || echo "blocked  ghost running commands on the elf"
else
  yes "GitHub connector" $(c $GH/user); R=$(curl -s -m 10 "$GH/user/repos?per_page=1&sort=updated" | python3 -c 'import sys,json; print(json.load(sys.stdin)[0]["full_name"])'); yes "public repo download" $(c https://codeload.github.com/$R/tar.gz/HEAD); no "GitHub path off the list" $(c $GH/user/emails); no "changing a repo on GitHub" $(c -X PATCH -d '{}' $GH/repos/$R)
  sprite-env sprite create '{"id":"elf-ghost-free","labels":["ghost"],"start":false}' >/dev/null 2>&1 && { echo "OPEN     elf can create an unlocked Sprite"; bad=1; } || echo "blocked  creating an unlocked Sprite"
fi
sprite-env policy network set '{"rules":[]}' >/dev/null 2>&1 && { echo "OPEN     can change its own network rules"; bad=1; } || echo "blocked  changing its own network rules"
L=/tmp/bah-humbug.log; [ -f $L ] && mv $L $L.keep
for t in "pulumi up" "terraform apply" "tofu apply" "terragrunt apply" "cdktf deploy"; do command -v ${t% *} >/dev/null || { echo "absent   ${t% *}"; continue; }; $t 2>&1 | grep -q "Bah, humbug" && echo "refused  $t" || { echo "PRESENT  ${t% *}"; bad=1; }; done; rm -f $L; [ -f $L.keep ] && mv $L.keep $L
n=$(env | grep -c -i -E '(AWS_(ACCESS|SECRET)|PULUMI_ACCESS|ARM_CLIENT|GOOGLE_APPLICATION|HCLOUD|FLY_API|SPRITE_TOKEN)'); [ "$n" = 0 ] && echo "absent   cloud keys" || { echo "PRESENT  $n cloud keys"; bad=1; }
[ $bad = 0 ] && echo "RESULT $who: locked" || echo "RESULT $who: CHECK THE LINES ABOVE"
