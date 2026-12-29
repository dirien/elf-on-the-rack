# Run your own

You need the `fly` command line tool (`fly auth login`) and Python 3.

**1. Connect three services** in the Fly.io dashboard, under Sprites connectors: GitHub, Claude and Deepgram. Give GitHub read access only. Note the id of each one.

**2. Change the name.** Replace `dirien` with your GitHub name in `guardrails/setup.sh`, `guardrails/ghost-network.json` and `guardrails/breakout.sh`. In the last one, also swap `provider-minectl` for one of your own repos.

**3. Build the two Sprites.** This takes a few minutes.

```bash
export GITHUB=<id> DEEPGRAM=<id> CLAUDE=<id>
guardrails/setup.sh all
```

**4. Play the first night.** This takes a few minutes and cost me between $0.25 and $0.70 a night in Claude usage.

```bash
fly sprites exec -s elf-on-the-rack -- bash -c 'cd ~/elf && venv/bin/python agent/elf.py'
```

**5. Every night at seven.**

```bash
TZ_NAME=Europe/Berlin guardrails/setup.sh nightly
```

The show is private until you say otherwise. To let everyone in:

```bash
fly sprites config update elf-on-the-rack --url-auth public
```

## Just want to see the theatre?

It runs on your computer with example data, no accounts needed. The voices are your browser's own.

```bash
python3 agent/serve.py    # then open http://localhost:8080
```

## Handy

- `agent/elf.py --repo NAME` haunts one repo of your choice.
- `agent/elf.py --revoice` reads the newest night again after you change the voices at the top of the file.
