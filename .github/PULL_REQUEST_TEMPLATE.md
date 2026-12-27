<!-- English, please. German is fine if you are more at home in it. The rules are in AGENTS.md. Delete what does not apply. -->

## What changes, and why

<!-- What does the player notice? What was wrong before? For a reported issue: "Fixes #12" -->

## Pictures

<!-- For everything visible: before and after, same place, time and weather. Desktop and phone if both are affected. -->

## Tested

<!-- Which test cases did you run (python3 tests/run.py ...)? On which real devices? Say what you did not test. -->

## Checklist

- [ ] `node --check` passes for the changed files in `game/`, and `python3 tests/names.py` too
- [ ] The matching test cases pass (world, roads or vehicles: `roads traffic missions`)
- [ ] I looked at a rendered picture of the change
- [ ] Old saves still work, and the page asks no new host
- [ ] Generated files (`game/data.json`, `osm.json`, `fields.json`, `.bin`) were changed through the scripts in `tools/`, not by hand
- [ ] New sources are in `CREDITS.md`, `#credits` in `game/index.html` and `REUSE.toml`; nothing from Google Maps, Google Earth or Street View
- [ ] No photos of real houses, no names of residents; what is invented is called invented
- [ ] Docs are up to date, and the pictures in `README.md` if the look changed
