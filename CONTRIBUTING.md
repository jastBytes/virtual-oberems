# Contributing

Thank you for helping! German is welcome in issues and pull requests. Code, comments and commit messages are in English, everything the player reads is in German, with an English version in `game/en.js` (`make lang` names what is missing).

*Nur etwas melden oder vorschlagen? Dafür gibt es [Formulare auf Deutsch](https://github.com/jastBytes/virtual-oberems/issues/new/choose), programmieren muss man dafür nicht können. Fotos aus Oberems bitte [per Mail](README.md#fotos-schicken).*

## Start

You need Python 3, Node.js and `make`. There is nothing to build.

```bash
make play                      # play at http://localhost:8000
make check                     # syntax, names, licences: before every commit
make test CASES="start sky"    # browser tests, only some of them
make view X=-203 Z=-1          # pictures of one place, in tests/out
```

The first test run installs what it needs into `.venv`. All tests together take over 20 minutes without a graphics card, so run the ones that match your change. GitHub runs the test suite for every pull request.

## A change, step by step

1. For anything bigger than a fix, open an issue first, so that nobody works for nothing.
2. Fork the repository and make a branch. Keep the change small and match the style of the file, do not reformat it.
3. Look at a rendered picture of what you changed, on desktop and phone if both are affected.
4. Run `make check` and the matching tests.
5. Open a pull request and fill in the template, with pictures from before and after. If it comes from a branch of this repo and changes `game/`, a comment links to a preview to play. Forks get none.

Once it is merged and the tests on `main` are green, it can be played in the [preview](https://jastbytes.github.io/virtual-oberems/preview/), which has a save of its own. The game itself is updated with the next release.

## Please keep in mind

- Nothing from Google Maps, Google Earth or Street View, neither pictures nor facts read from them.
- No photos of real houses in the repo, in issues or in pull requests, they are public. [Send them by mail](README.md#fotos-schicken) instead. No names of residents. Say what is invented.
- New data, models or pictures need a free licence and an entry in `CREDITS.md`, in the credits in `game/index.html` and in `REUSE.toml`.
- `game/data.json`, `osm.json`, `fields.json` and the `.bin` files are generated. Change the scripts in `tools/`, not the files.
- No frameworks, modules or bundlers, and no requests to other hosts.

Your contribution is published under the licence of the part you change. For code that is [MIT](LICENSE).

## More

- [AGENTS.md](AGENTS.md): all rules in detail, coordinates, things that broke before. Written for coding agents, but just as valid for people
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how the engine works
- [docs/DATA.md](docs/DATA.md): where the data comes from and how to rebuild it
- [SECURITY.md](SECURITY.md): how to report a vulnerability
