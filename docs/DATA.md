# Data

Sources and required notices: [CREDITS.md](../CREDITS.md).

## `game/data.json`

| Key | Content |
|---|---|
| `h`, `hf` | Heights in cm: 8 m grid as row deltas, and which tiles are refined |
| `B`, `R` | Surveyed houses (position, roof planes, walls) and their roof colours, panels, windows, chimneys |
| `b`, `bx` | Simple houses outside the survey as rectangles (height of the ridge from the surface model), and which of them are replaced by `B` (`i`) or not drawn at all (`-i-1`) |
| `gone` | Houses of `B` that no longer stand |
| `age` | Building period, one letter for each house of `B`: `a` before 1919, `b` 1919-48, `c` 1949-78, `d` 1979-90, `e` 1991-2010, `f` since 2011, `-` not known |
| `Y` | Sheds, garages, carports, annexes missing in `B`: x, z, width, depth, turn, height of eaves and ridge, roof colour, 1 = open roof on posts |
| `hg` | Hedges: both ends and height |
| `W` | Retaining walls: both ends and height of the step, high side to the right |
| `fn` | Field names: name, place of the label, outlines |
| `A`, `X` | House numbers and cadastral building parts |
| `r` | Roads: name, kind (`b` federal, `l` main, `s` village street, `p` track), width, centre line |
| `main`, `bund` | Routes of the traffic |
| `wk` | Pavements along the village streets: width and kind on the left (0 none, 1 asphalt, 2 paving), the same on the right, then the piece of axis they belong to. The game levels the ground by them, it draws `kb` |
| `jn` | Widened mouths, turning places and lay-bys: triangles of asphalt |
| `kb` | Edge of all asphalt in the village as one line, evened out over about 3 m, corners rounded with about 2.5 m (a guess where the photo shows no widened mouth), asphalt on the left: kind of the pavement along it (0 only a pale strip, 1 asphalt, 2 paving), then x, z and width of the pavement for each point |
| `mk`, `ar` | Road markings: width of the line, then its points; arrows: kind, x, z, heading |
| `lp` | Street lamps seen in the photo: x, z, height (0 = usual) |
| `ps`, `pk`, `lot` | Rows of parking places (both ends, direction, number, 1 = painted lines), single places where cars stand in yards, asphalt of the car parks |
| `f`, `fv` | Parcel lines and where a hedge of `hg` grows on them, so that no fence is drawn there (1 = hedge, 2 = open: a drive, a joint yard, no fence in the photo; one digit per 2 m) |
| `t` | Trees: x, z, conifer 0/1, height and crown radius in metres, measured (`trees.py`). In the forest one tree stands for two or three real ones |
| `S`, `P` | Shrubs, pools |
| `w` | Open water, pieces from upstream to downstream: x, z, height of the water, half width |
| `wp` | Ends of pipes: x, z, height of the water, heading along the open stream |
| `hs` | Ground with a node every metre, in groups (streams, village, tracks, rocks): the 4 m cells as gaps between their numbers, and one character per node for the difference to the coarse ground (see `stream.py`) |
| `wood`, `sied`, `air`, `rocks` | Forest, settlement, airfield, rocks |

`game/osm.json` holds everything taken directly from OpenStreetMap: street sections with pavements and parking (`s`), `signs` (with those added by `streets.py`: `y` give way, `s` stop, `p` priority road, `v` speed limit, `z` zone 30, `3` its end, `o` place name), `stops`, glass and clothes containers (`bins`, from the photo), `props`, `bays`, the 110 kV line and the gantries of the substation (`power`), signposts, benches, hunting stands, a table, a lounger and a cross along the paths outside the village (`trails`: kind, x, z, then for benches the heading, for signposts the number and arms as heading and text).

`game/fields.json` is a list of the arable fields: crop `c` (`w` wheat, `b` barley, `r` rapeseed, `h` oats; invented), direction of the rows `a`, rings `p` (outline, then holes). The outlines are the arable land of the ALKIS land use, without roads, trees, airfield and substation.

## `game/far.bin`, `game/far.webp`

Made by `far.py` for the land up to 9.6 km around the map. `far.bin` has three height grids (32, 96 and 256 m) from the Terrain Tiles, for each node the share of forest and of conifers (basemap.de) and for each 12 m cell of the strip next to the map whether a tree stands there, then streets and tracks close to the map as lines. `far.webp` holds the colours: orthophotos of the HVBG, matched to the painted ground inside. Its axes are true to scale inside the map and squeezed outside. Clearings in the photo count as open land. The exact layout is described at the top of the script.

The houses of the places around (up to 1.5 km) stand at the end of `far.bin`, added by `far_houses.py`: outlines from basemap.de as one to three rectangles each, with their kind. The source gives only one height per kind (9 m for dwellings). Eaves, roofs, colours, windows and garden trees are invented in `far.js`.

## Rebuilding

The committed files are the source of truth for the game. The scripts document how they were made. They grew step by step, some contain corrections found by eye, so this is **not** a one-command build. `osm.py`, `roads.py` and `tools/stars.py` have been checked to reproduce the committed files exactly. The earlier steps have not been rerun since they moved into this repo.

```bash
pip install -r tools/requirements.txt
tools/pipeline/setup.sh            # creates tools/pipeline/work and unpacks the saved stages
cd tools/pipeline/work
../download.sh                     # raw data; LoD2 and DGM1 are downloaded by hand, see the script
python3 ../build.py                # and so on
```

| Order | Script | Does |
|---|---|---|
| 1 | `build.py` | basemap.de tiles, aerial photo, terrain tiles -> first `data.json` |
| 2 | `parcels.py` | ALKIS parcels, street widths. Result saved as `stages/base.json` |
| 3 | `lod2.py` | LoD2 houses and DGM1 terrain |
| 4 | `roofs.py`, `enrich.py` | Panels, roof windows, chimneys from the photo; house numbers |
| 5 | `gardens.py`, `paint.py` | Trees, hedges, pools; painted ground maps. Saved as `stages/before_fix.json` |
| 5b | `yard.py` | Meadow of the substation, painted as paving before; works on the committed maps |
| 6 | `fix.py stages/before_fix.json` | Corrects house heights |
| 6a | `survey.py`, `stream.py` | Streams, pipes and the 1 m ground -> `w`, `wp`, `hs`. Fetches the terrain model itself (`SURVEY` = folder to keep it). Reads only `h`, `hf`, `r`, `sied` and the houses, so it can be repeated at any time and has to be after changes to these |
| 6b | `objects.py` | Hedges, shrubs, sheds, retaining walls and heights of simple houses from the surface model minus the terrain (1 m) and the photo. Works on the finished `data.json`, can be repeated; run it after changes to roads |
| 7 | `osm.py` | OpenStreetMap facts -> `osm.json` (needs `m.osm`) |
| 7b | `power.py` | Pylons and gantries -> `power` in `osm.json` (needs `power.osm`) |
| 7c | `trails.py` | Things along forest and field paths -> `trails` in `osm.json` (needs `paths.osm`) |
| 7d | `panorama.py` | Skyline and hills in view for the board on the Hühnerberg -> line `PANO` in `places.js` (loads terrain tiles itself) |
| 7c2 | `names.py` | Field names of the ALKIS parcels, merged by name -> `fn` in `data.json` (needs `alkis/parcels.xml`). Parcel numbers are not kept |
| 7c3 | `routes.py` | Marked hiking routes and the surface of the tracks -> `routes`, `trk` in `osm.json` (needs `paths.osm`; repeat after changes to the roads, `trk` has one letter for each of them) |
| 7c4 | `animals.py` | Sightings of animals per kind and month (GBIF) -> prints `SIGHT` for `ambient.js`. Needs no other step |
| 7c5 | `bus_times.py` | Departures of the buses (free GTFS feed of gtfs.de, 263 MB) -> prints `BUST` for `bus.js`. Needs no other step, repeat after a change of the timetable |
| 7e | `fields.py` | Arable land -> `fields.json` (needs `alkis/NutzungAll.xml` and the finished game data; repeat after changes to roads or trees) |
| 7f | `far.py` | Land around the map -> `far.bin`, `far.webp` (fetches its own sources into `far/`) |
| 7f2 | `far_houses.py` | Houses around the map -> end of `far.bin`. Run it after every run of `far.py`, which writes the file without them |
| 7g | `strip.py north land`, `strip.py north paint`, the same with `south`, then with `limes` | The strips z -1424 to -848, z 688 to 1072 and z 1072 to 1648, added to the finished first map: heights, roads, simple houses, forest; painted ground `n0`-`n3.jpg`, `s0`-`s3.jpg` and `l0`-`l3.jpg`, top and bottom of `map.jpg`. The order with the other scripts (`stream.py`, `trees.py -848`, `fields.py -848`, `trails.py -848`, `far.py`, in the south with 688, for `limes` with 1072) is at the top of the script |
| 8 | `roadpos.py`, `roads.py` | Moves road axes into the cadastral road parcels, starting from `stages/before_roads.json` |
| 8a | `streets.py` | Axes, widths, pavements, mouths, markings and lamps read in the photo (`stages/streets.json`) -> `r`, `main`, `bund`, `wk`, `jn`, `kb`, `mk`, `ar`, `lp`, signs. Starts from `stages/before_streets.json.gz`, so it can be repeated |
| 8b | `bounds.py` | Openings in the fences, heights of hedges, walls (`stages/bounds.json`) -> `fv`, `hg`, `W`. After `streets.py` |
| 8c | `houses.py` | New, changed and lost houses, roof shapes, dormers and annexes (`stages/houses.json.gz`) -> `B`, `R`, `Y`, `gone`. Runs once on the state after `fix.py`, needs `stream.py` before and after |
| 8c2 | `ages.py` | Building period of the houses with an address from the census 2022 -> `age`. Fetches its source itself (22 MB), can be repeated; after changes to the houses |
| 8d | `yards.py` | Drives, yards, car parks, containers (`stages/yards.json`) -> ground maps, `ps`, `pk`, `lot`. After `streets.py`, on ground maps not yet painted by it; then `stream.py` |
| 9 | `trees.py` | Trees from surface minus ground at 1 m (`survey.py`), needles or leaves from the infrared orthophoto -> `t`, replacing those of steps 1 and 5. Works on the committed files and fetches its sources itself; repeat after `objects.py` and after changes to houses, roads or fields |

**Streets, yards and houses against the photo.** In December 2026 streets, houses, boundaries and yards were compared piece by piece with the orthophoto (0.2 m), the cadastre, the house model and the 1 m surface model. The lists in `stages/` hold what was read there by eye, checked by drawing it over the photo; edges fit within about 0.4 m, less in deep shade and below trees. Not in any source and therefore guesses: which post a sign hangs on, signs that only follow from the rules of the road, the shape of the lamps and lamps without a visible shadow, the kind of a fence, which parking places are taken, how the colours of the new houses really look, height of the kiosk and of the playground tower, the stones in the graveyard.

**Age of the houses.** The census 2022 counts buildings by year of construction in cells of 100 m. To protect privacy it leaves out small numbers and changes the others a little, so `ages.py` fills the gaps from the cells around. Only the share of each period in a neighbourhood comes from the source. Which house gets which period is a guess from its place, roof and size, apart from the few in `KNOWN`. What follows from it in the game (windows, shutters, clad gables, glass bricks) is invented, after what was usual at the time (`STYLE` in `houses.js`). What was seen on site always wins.

**Sources looked at without result (December 2026).** No free photos of further houses on Wikimedia Commons or Panoramax, hardly any building tags in OpenStreetMap, no textured 3D mesh, LoD3 or older aerial photos among the open data found for Hesse. The state monument list and KuLaDig (mills at Mühlweg 1 and 16a) could not be read by script.

**Brunnenplatz.** That the whole square, the lane to the south and the yard on the east side are cobbled is local knowledge. The outline (`COBBLE` in `world.js`) follows the house fronts, the pattern is a stock texture. The signpost "CAROMB 944km" in front of the tree follows a photo by the maintainer: text, shape and place of the posts are measured, size and height above the ground estimated, the back is invented.

**Surface of tracks.** It comes from OpenStreetMap. Where that has none, `LOCAL` in `routes.py` adds local knowledge: the track from the car park on Heuweg along the meadow to Hauptstraße is asphalt.

**Size of the map.** x -1584 to 1488, z -1424 to 1648. The first map was z -848 to 688. The strips north and south of it have simple houses only (outlines from basemap.de, heights from the surface model), no parcels, fences or house numbers. Colours and windows of these houses and the crops are invented.

**Limes.** The wall beside the track to Glashütten, the mounds of the watch posts 3/43 and 3/43a, the ditch there and the banks of the medieval glass furnace are in the 1 m terrain model. `RELIC` in `stream.py` names the lines, their cells are in the first group of `hs`, so phones have them too. Boards, boundary stones and the glass bench stand where OpenStreetMap has them. Sizes of tower, pillar building and furnace are from Wikipedia. What the boards show, the pavilion, the four small furnaces and the front of the supermarket are invented. The tower, the pillar building and the palisade of the mission "Wache am Limes" (`LIMES` in `places.js`) stand on the measured ground plans, their height, roofs and colours are invented. They are built when the mission starts and leave the scene after it. Trees on the finds themselves are left out.

**Rocks.** Beilstein, Kleiner and Großer Zacken and a few without a name have the shape of the 1 m terrain model: the last group of `hs` holds the cells around ground that is steeper than about 49 degrees and lies within 45 m of a rock in OpenStreetMap or basemap.de (`ROCK` in `stream.py`). A 1 m raster shows no overhangs. The game puts a skin of slate over the steep part (`buildCliffs` in `world.js`), its layers, cracks and colours are invented. The Hohenstein hardly shows in the terrain model and stays a pile of boulders. The mine "Bärenhöhle" is a point in OpenStreetMap, what its mouth looks like is invented.

**Loungers.** Two wooden loungers of the same kind, built after photos taken by a resident, which are not in the repo. The one in the north ("Weitblick") is in OpenStreetMap, its heading comes from the pylons in the photo. The one at the glider field ("Himmelsliege") is not: its place comes from the photo (village, pylons, junction of the tracks) and the orthophoto, so it may be a few metres off (`HIMMEL` in `places.js`). The words are really cut into the frame. The size of the slats, the piles of logs and the shrubs follow the photos roughly.

**Streams.** The rough course comes from OpenStreetMap, basemap.de and the ALKIS water areas, the exact one is the cheapest way through the lowest ground of the 1 m terrain model. The height of the water is the measured ground in the bed (the laser does not see through water), smoothed so that it only falls. The width is measured, but at least 1.4 m, because a node every metre shows no less. Pipes: OpenStreetMap, and wherever a street or track crosses. The depth of the water (up to 25 cm), the stones, the strip of earth along the shore, the shape of the pipe ends with their railings and whether the small ditches carry water are invented.

`stages/before_roads.json` still contains the OpenStreetMap part under `osm`. `survey.py` fetches the 1 m terrain and surface model into the folder `SURVEY`.

How `objects.py` decides: a hedge is green, 0.7 to 3.4 m high, at least 6 m long and not the edge of a taller crown (about 9 in 10 of a random sample were hedges or rows of shrubs in the photo). Sheds and walls are found by height and by steps in the ground, but only those confirmed by eye in the photo are kept, as the lists `SEEN` and `WALLS` in the script. A 1 m raster shows no thin walls, so many real garden walls are missing. Walls, doors, posts and masonry are invented.

Helpers for checking: `look.py` and `over.py` (crops of the aerial photo), `roadstat.py` (offset of the road axes), `audit.py` (counts).

Textures: `tools/textures/dl.py` downloads the originals into `raw/`, `pack.py` builds the four `.webp` files. `sky_fix.py` then repairs two flaws of the sky photo. `npm run bundle` in `tools/three/` rebuilds Three.js.
