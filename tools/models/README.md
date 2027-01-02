# Vehicles, people, animals and street lamps

Makes `game/cars.bin`, `game/car_*.bin`, `game/people.bin`, `game/people_s.bin` (phones), `game/people0.webp` to `people12_n.webp`, `game/animals.bin` and `game/street.bin`. The results are committed, the game does not need these scripts. `game/models.js` and `game/cars.js` read the files.

```bash
# people: Microsoft Rocketbox (MIT) as raw material, reworked in Blender. Loads 1 GB the first time
make -C ../.. people
make -C ../.. people-look                # pictures of everybody in the game: tests/out/people_*.jpg

# animals: Khronos sample "Fox" and five models from Sketchfab, taken from the public Objaverse copy (all CC BY 4.0, authors in CREDITS.md)
curl -sL --create-dirs -o ani/fox.glb https://github.com/KhronosGroup/glTF-Sample-Assets/raw/main/Models/Fox/glTF-Binary/Fox.glb
for m in "crow 000-111/45a169ef98804f06a9b7a4af1a04d6f9" "sparrow 000-159/b410847e9cc84531b3ac8df338486c10" "stork 000-116/224ec84e92424611a1ba9178b663be0b" "eagle 000-011/9f25e7c83840435396225970ba47b75e" "chipmunk 000-085/1320a3d484234c19a7d825bda3071c2c"; do set -- $m; curl -sLo ani/$1.glb https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/$2.glb; done
pip install pillow numpy scipy meshoptimizer
python3 animals.py ani ../../game/animals.bin

# street lamps, crossing lights, bus stop signs, traffic signs, wells, street furniture and playgrounds: built from nothing in Blender, no foreign models
make -C ../.. street                     # BLEND=/tmp/street.blend also saves the scene to look at

# benches, picnic table, rocks, things for the gardens: Poly Haven (CC0)
python3 - <<'EOF'
import json, os, urllib.request as u
get = lambda a: u.urlopen(u.Request(a, headers={"User-Agent": "Mozilla/5.0"})).read()
for k in "modular_street_seating wooden_picnic_table rock_moss_set_01 rock_moss_set_02 outdoor_table_chair_set_01 plastic_monobloc_chair_01 Barrel_02 planter_box_03 planter_pot_clay garden_gnome watering_can_metal_01".split():
    f = json.loads(get("https://api.polyhaven.com/files/" + k))["gltf"]["1k"]["gltf"]; os.makedirs(f"prop/{k}/textures", exist_ok=True); open(f"prop/{k}/{k}.gltf", "wb").write(get(f["url"]))
    for n, v in f["include"].items(): open(f"prop/{k}/{n}", "wb").write(get(v["url"]))
EOF
python3 props.py prop ../../game/props.bin
```

The dog and the cat are the fox with another head, tail and legs (`pet` in `animals.py`). They share its skeleton and movements, their colours are mixed in the game (`COATS` in `game/models.js`).

The people take three steps (`people.sh`): `people.mjs` reads skeleton, movements and full meshes; `people_tex.py` reads and repaints the pictures; `blender/people.py` rounds the shapes, sets strands of hair on heads and beards (`HAIR`), bakes the shade below collars and hems with Cycles, takes soot off a face and writes two pictures for each person. 11000 triangles and the strands for desktops, 5200 without strands for phones. The skeleton has no face bones.

The two people with `suit: 1` are the turnout gear for „Feueralarm“: two Rocketbox firemen, repainted by `people_tex.py` after photos on the website of the fire brigade of Glashütten (stripes, label on the back, plain helmet). The woman wears a breathing apparatus. No part of the photos is used. The two with `suit: 2` are the police at the road blocks: `police()` in `people_tex.py` paints an American policeman and a security woman dark blue, with a yellow vest that says POLIZEI, and takes away the American labels. The pistol of the man is left out. The cut of the clothes is that of the originals, so the uniform is a likeness, not a copy of the one in Hesse.

## Vehicles

`blender/` makes all of them in a few seconds with [Blender as a Python module](https://pypi.org/project/bpy/), without any model from elsewhere and not after a certain make:

```bash
make cars   # writes game/cars.bin and game/car_*.bin, installs Blender when it is missing
make cars ONLY=pol,polvan   # only these, the bytes of the others stay as they are (another processor rounds a little differently)
python3 tools/models/blender/vehicles.py --look pictures --only hatch --view front,seat   # pictures for judging the shapes
```

`cars.py` holds the vehicles as numbers: outline from above, heights, windows, joints, lamps, places in the cabin. `body.py` turns them into skins with everything cut in, `parts.py` makes wheels, seats, steering wheel and dashboard, `shape.py` the tools for that, `fire.py` and `truck.py` what stands behind the cab of the fire engine and the tipper, `police.py` livery and light bar of the police, `vehicles.py` the three levels of detail, the shade in the corners and the files. The outside of the tractor is made in the game (`realTractor` in `game/cars.js`), only its cabin comes from here.

`glider.py` makes the glider: hull, wings and tail as skins over smooth sections, everything that moves as a part of its own, and the cockpit. Not after a certain type: the sizes are usual for a single-seater of 15 m, shape, colours, the mark OE and the lettering are invented. `EYE`, `DIALS`, `MAP` and the other places at the top of the cockpit are read by the game or repeated in `PANEL` (`game/cars.js`). Views for `--look --only glider`: front, rear, nose, tail, top, seat, down, look, door.

`fire.py` adds everything behind the cab of the fire engine: crew cabin, shutters, roof, rear, arches and the lettering as faces. Its measures were solved from four photos of the LF 10 KatS on the website of the fire brigade of Oberems (positions of the cameras and of the points together). The scale rests on a distance of the axles of 3.86 m, which is assumed; two photos agree on the lengths within about 5 cm. Guessed: the inside of the cabin, the underside and what stands on the roof where no photo shows it. Left out: coat of arms, makers' names and number plate. No part of the photos is used. Lamps that flash are added in `game/fire.js`.

`police.py` makes police cars of Hesse out of the estate and the van (`POL`, `POLVAN` in `cars.py`, the same bodies in other proportions). Two photos from Wikimedia Commons were used for measuring, one per vehicle (see `CREDITS.md`), each with its camera solved: the remaining error was 0.2 % of the picture width for the van and about 1 % of the width of the car for the estate. Measured: stripes, lettering, doors and light bar on the side and the rear, outline. The scale rests on usual sizes; POLIZEI came out 69 cm long and 14 cm high on both. Guessed or simplified: the front (seen only small), the bonnet, the cabin, the lamps and the roof. Left out: coat of arms and police star, makers' names and number plates. No part of the photos is used. What flashes and the display are added in `game/block.js`.

## Street lamps, crossing lights, bus stops, traffic signs, wells, street furniture and playgrounds

`street.py` builds them in Blender (`bpy`, the Python package) after the measures used in Germany:

| Part | Measure | Source |
|---|---|---|
| Fields of the lights | 200 mm | RiLSA, DIN EN 12368 |
| Lower edge of the heads | 2.25 m, at least 2.10 m above a pavement | RiLSA, quoted in [CDC-LSA](https://download.data.public.lu/resources/cahiers-des-charges/20250307-163852/cdc-lsa.pdf), 2.4.5.1 |
| Contrast screen | 986 x 450 mm, white rim of 15 mm, corner radius 90 mm | the same, chapter on contrast screens |
| Push button | 196 x 84 x 62 mm, yellow (RAL 1023), lower edge at 0.85 m, away from the road | DIN 32981, manual of the [Langmatz EK 524](https://anleitungen.langmatz.de/en/get-file/125240960$000_000001_3.pdf) |
| Distance to the kerb | 0.5 m, mast 0.8 m (`places.js`) | common rule, the text of the RiLSA was not at hand |
| Mast of the lamps | conical, galvanised, 76 mm at the top, about 129 mm at the bottom end | DIN EN 40, data sheet of a [Siteco mast of 4 m](https://www.siteco.de/asset/de_de/de/PDF/1190523/5NY231740KM00.pdf) |
| Door of the mast | 85 x 400 mm, its lower edge at 0.6 m | size from a dealer's data sheet, height estimated |

The standards themselves cost money and were not read, only what makers and tenders say about them. Invented: the shape of the luminaire and of the old lantern, the mast of the crossing light (114 mm), the size of the chambers (240 mm, fits the screen), the men (our own drawing). Which lamps and lights really stand in Oberems is not known.

The sign of the bus stops (`stop`) follows a photo of the stop “Am Pol” towards the north. The proportions of board, mast and cases are measured in it, the scale is guessed: the timetables are taken as A3, the lower edge of the board as 2.2 m above the ground. Invented: back, clamps, hinges and foot, and that all stops look the same. The game paints the faces (`places.js`), without the logos.


What stands at a road block (`barrier`, `rubberFoot`, `lampRed`, `lampYel`, `cone`, `workLight`, `balloon`, `torch`) follows two street pictures from Hamburg on Panoramax ([1](https://api.panoramax.xyz/#focus=pic&pic=4ce6651a-cb64-4b0c-b99f-81135f5f2e5b), [2](https://api.panoramax.xyz/#focus=pic&pic=8d980fc6-25a1-44c9-a353-4a39b22dccef), mbuege, CC BY-SA 4.0): one panel was flattened to 2 x 1 m, the usual size in catalogues. Measured on it: the film of 25 cm with stripes of 20 cm (10 cm at the ends), the lower film of 9 cm, the slots at 45 degrees every 19 cm, the handle, the rails. Foot, shape of the lamp and thickness were seen, not measured; the lens has the usual 18 cm. The cone has the usual 75 cm. Work light and torch are guesses. Makers' names are left out, no part of the pictures is used.
Traffic signs (`signRound`, `signTri`, `signOct`, `signDia`, `signZone`, `signTown`) are posts with bare plates, the game paints the faces (`sign` in `places.js`), drawn by ourselves. The sizes are from the [catalogue of Swarco Dambach](https://swarco.com/sites/default/files/public/documents/2021-06/03%20Dambach-Katalog%202021_StVO-Verkehrzeichen.pdf): speed limit 600 mm, give way 900 mm, stop 900 mm, priority road 600 x 600 mm on its corner, zone 840 x 840 mm, place name 1260 x 840 mm. So is the profile around the edge. The lower edge at 2 m, the distance to the road and the tube of 60 mm are common practice, the rule itself was not read. Invented: the clamps, the height and the two posts of the place name, how the real signs in Oberems are fixed. The back of the place name only shows the name struck out, the next place that belongs above it is left out.

The three wells follow photos of Karsten Ratzke (Karsten11) on Wikimedia Commons, taken in 2010 and later. No part of them is used.

| Model | Photos | Measured, from the solved camera | Taken as given |
|---|---|---|---|
| `trough`, `logBench`, `slatBin` | [front](https://commons.wikimedia.org/wiki/File:Oberems,_Brunnen,_Front.JPG), [side](https://commons.wikimedia.org/wiki/File:Oberems,_Brunnen,_Seite.JPG) (public domain) | length to height 2.7, width to height 1.0, bars, feet, inscription, pillar and arm | rim 1.06 m high |
| `well6` | [Frankfurter Straße](https://commons.wikimedia.org/wiki/File:Oberems,_Frankfurter_Straße,_Brunnen.JPG) (CC0) | width, height of the basin, the pillar stands 0.39 m higher | the pillar is the one at the trough |
| `wellBox` | [Hauptstraße](https://commons.wikimedia.org/wiki/File:Oberems,_Hauptstraße,_Brunnen.JPG) (CC0) | basin 1.18 x 1.1 m at the rim | rim 0.8 m high |

Simplified or invented: the ornament on the two iron basins shows the layout of the real one, not each curl; the lettering is drawn with a broad nib; the far sides of all three; the length of the wall. Heights of pipe and wall are estimated in the picture. The benches and the basket are only measured by eye.

The furniture (`books`, `post`, `bank`, `hydrant`, `bin`, `bike`, `board`, `ring`) has usual shapes and sizes, not measured in Oberems, without names and emblems. Its colours name a material of the game (`MATNR`).

The two playgrounds follow one photo each on the [website of the municipality](https://www.gemeinde-glashuetten.de/leben-freizeit/leben/freizeit-sporteinrichtungen/spielplaetze/), retrieved in December 2026. A resident confirmed that they show the right places and are up to date. No part of them is used. Both cameras were solved with corners of the houses behind (survey) and the posts of the towers; what remains is a few pixels at the towers and up to 1 % of the picture width elsewhere.

| Model | Measured | Guessed |
|---|---|---|
| `towerA` (Frankfurter Straße) | nine posts 0.94 m apart, floor 1.4 m above the sand, eaves 1.55 m and top 2.25 m above the floor, slide, bars, hoops, hoists, pipe for sand | the side towards the old town hall behind the posts, what stands on the floors is simplified |
| `towerB` (Am Trieb) | six posts, floor 1.4 to 1.5 m, roof as above, both slides, boards | the far side; how children get up is hidden and left out |
| `carousel`, `rocker4`, `butterfly` | direction, proportions | distance, so also the size: taken from the orthophoto and usual sizes |
| `wobble` | proportions and angle | distance and size, photo and orthophoto differ by about 2 m |
| `swingA` | the one frame in the photo | length, second frame, seats |
| `swingB`, `stage`, `beam`, `rodFence`, `lattice` | place, size within about 10 % | the hidden end of the beam, the back of the box |

Not everything marked CC BY on Sketchfab is the uploader's own. The fox and the crow of "alexanders823" and a sparrow of "faiyaz5yaz" look like a commercial pack (same names of bones), so they are not used. Neither is a scanned figurine of a squirrel. The squirrel is a museum specimen of an eastern chipmunk with a red coat and a tail of our own, the woodpecker is the crow painted anew.
