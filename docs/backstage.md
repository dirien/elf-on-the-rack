# Backstage

## What happens in a night

1. **19:00.** A Sprite automation wakes the elf. He lists my public repos through the GitHub connector and Claude picks tonight's victim.
2. **Past** gets a Sprite, downloads the repo and has to make it run again. His proof is a script. That script runs a second time without the AI, and only what it really prints reaches the TV.
3. **Present** gets a Sprite, counts issues, pull requests, known security holes ([OSV](https://osv.dev)) and tests, then reads the code for three steps that would finish it.
4. **Yet to Come** gets a Sprite, looks at everything the others found, and carves the gravestone.
5. Claude writes ten lines, Deepgram Flux reads them, and the show goes on stage and into the book of former nights.

Each ghost is a fork of a locked, blank Sprite. It arrives in about three seconds and is destroyed after its job.

## Why it can't run `pulumi up`

| Layer | What it does |
| --- | --- |
| Network rules | Ghosts reach package registries (read only), the OSV database and downloads of my own repos. No Pulumi, no Terraform registry, no cloud. The rules can't be changed from inside. |
| No keys | GitHub, Deepgram and Claude go through connectors, each limited by label and by path. GitHub is read only, and only the elf may use it. |
| No root | The ghosts' Sprite gives up `sudo` before it is saved as the mold. |
| A hook | Claude Code asks `guard.py` before every shell command. `pulumi up`, `terraform apply` and friends are refused. The repo's own settings can't switch it off. |
| Stand-ins | `pulumi`, `terraform`, `tofu`, `terragrunt` and `cdktf` are a script that says "Bah, humbug!" and writes down who asked. |

`guardrails/breakout.sh` tries to get out of both Sprites and prints what happened.

## What a visitor can do

Watch. The web server only hands out files. It has no login, no form and no way to start the agent. Bury a project and the grave is remembered in your own browser, nowhere else.

## Where things are

| Folder | What's in it |
| --- | --- |
| `agent/` | `elf.py` runs the night, `serve.py` serves the show, `ghost/` is what gets baked into the ghosts |
| `guardrails/` | network rules, the break-out test, and `setup.sh`, which builds both Sprites |
| `show/` | the theatre: three.js and one `show.json` per night |
| `cast/` | models, rigs and animations, all made in Blender from Python |
| `music/` | the arrangement, once for each mood, rendered with the MuseScore General sounds (MIT licence) |
