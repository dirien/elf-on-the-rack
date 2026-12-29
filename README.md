<p align="center"><a href="https://elf-on-the-rack-3k6.sprites.app"><img src="docs/show.gif" width="820" alt="A clay puppet theatre. The curtain opens, a candle ghost hops in, an elf in a top hat jumps on a server rack, a bearded ghost with a torch laughs at a board full of security holes, and a gravestone rises out of the floor."></a></p>

# The Elf on the Rack

**Every night, a clay elf reads my GitHub, picks one project I abandoned, and sends three ghosts to haunt me about it.**

A Christmas Carol for dead side projects. It plays as a two minute puppet show, with a new script and new voices every night.

### [Watch tonight's show](https://elf-on-the-rack-3k6.sprites.app)

Turn the sound on. Missed a night? Press **Former nights**.

## The cast

| | |
| :-: | --- |
| <img src="docs/elf.jpg" width="150" alt="The elf"> | **The elf**<br>Scrooge's clerk. Lives on top of the server rack, picks tonight's victim and writes everything down. |
| <img src="docs/past.jpg" width="150" alt="The Ghost of Projects Past"> | **Projects Past**<br>Gets the old code running again, for real. What it prints ends up on the clay TV. If it can't be saved, the elf puts out his candle. |
| <img src="docs/present.jpg" width="150" alt="The Ghost of Projects Present"> | **Projects Present**<br>Laughs about the open issues, the forgotten pull requests, the security holes and the missing tests. |
| <img src="docs/future.jpg" width="150" alt="The Ghost of Projects Yet to Come"> | **Projects Yet to Come**<br>Says nothing. Brings a gravestone. |

Then I have to choose: **finish it, archive it, or bury it.**

It's only theatre, so press what you like. The elf can read GitHub, but he can't change anything there.

## Every ghost gets its own computer

The elf lives on a [Fly.io Sprite](https://fly.io/sprites) that sleeps until the clock strikes or somebody opens the show. Each ghost gets a fresh Sprite, does one job, and is gone a few minutes later. That's a good idea when your job is running five year old code from the internet.

The elf borrows three Sprites connectors, so there isn't a single key on any of these machines:

- **GitHub** to find the bodies
- **Claude** to do the haunting and write the script
- **Deepgram** to give everybody a voice

## Bah, humbug!

Some of my dead projects are infrastructure code. An AI that wakes them up at night must never get to run `pulumi up` or `terraform apply`. So the ghosts can't reach any cloud, have no keys, and if one tries anyway, this is all that happens:

```console
$ pulumi up
Bah, humbug! No pulumi here.
```

The elf reads out who tried it. On stage, in front of everyone.

## Haunt yourself

You need a Fly.io account, those three connectors, and a guilty conscience. **[Here's how](docs/run-your-own.md)**, and here's [what goes on backstage](docs/backstage.md).

---

Made by Engin Diri ([X](https://x.com/_ediri), [LinkedIn](https://www.linkedin.com/in/engin-diri/)) for [Hack-mas 2026](https://fly.io/hackmas/). Puppets, stage and props are modelled in Blender, by code. The music is "God Rest Ye Merry, Gentlemen", arranged by code too. The story is Dickens' fault.
