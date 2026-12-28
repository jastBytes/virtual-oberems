# Vehicles, people, animals and street lamps

Makes `game/cars.bin`, `game/car_*.bin`, `game/people.bin`, `game/people0.webp` to `people10.webp`, `game/animals.bin` and `game/street.bin`. The results are committed, the game does not need these scripts. `game/models.js` and `game/cars.js` read the files.

```bash
# people: Microsoft Rocketbox (MIT), about 5200 triangles each, one picture and one shared skeleton without face bones
git clone --depth 1 https://github.com/microsoft/Microsoft-Rocketbox rocketbox
npm i three@0.170 meshoptimizer          # in this folder, do not commit
node people.mjs rocketbox ../../game/people.bin
python3 people_tex.py rocketbox ../../game

# animals: Khronos sample "Fox" and five models from Sketchfab, taken from the public Objaverse copy (all CC BY 4.0, authors in CREDITS.md)
curl -sL --create-dirs -o ani/fox.glb https://github.com/KhronosGroup/glTF-Sample-Assets/raw/main/Models/Fox/glTF-Binary/Fox.glb
for m in "crow 000-111/45a169ef98804f06a9b7a4af1a04d6f9" "sparrow 000-159/b410847e9cc84531b3ac8df338486c10" "stork 000-116/224ec84e92424611a1ba9178b663be0b" "eagle 000-011/9f25e7c83840435396225970ba47b75e" "chipmunk 000-085/1320a3d484234c19a7d825bda3071c2c"; do set -- $m; curl -sLo ani/$1.glb https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/$2.glb; done
pip install pillow numpy scipy meshoptimizer
python3 animals.py ani ../../game/animals.bin

# street lamps, crossing lights, bus stop signs, wells and street furniture: built from nothing in Blender, no foreign models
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

The last two people are the turnout gear for „Feueralarm“: two Rocketbox firemen, repainted by `people_tex.py` after photos on the website of the fire brigade of Glashütten (stripes, label on the back, plain helmet). The woman wears a breathing apparatus. No part of the photos is used.

## Vehicles

`blender/` makes all of them in a few seconds with [Blender as a Python module](https://pypi.org/project/bpy/), without any model from elsewhere and not after a certain make:

```bash
make cars   # writes game/cars.bin and game/car_*.bin, installs Blender when it is missing
python3 tools/models/blender/vehicles.py --look pictures --only hatch --view front,seat   # pictures for judging the shapes
```

`cars.py` holds the vehicles as numbers: outline from above, heights, windows, joints, lamps, places in the cabin. `body.py` turns them into skins with everything cut in, `parts.py` makes wheels, seats, steering wheel and dashboard, `shape.py` the tools for that, `vehicles.py` the three levels of detail, the shade in the corners and the files. The outside of the tractor and of the fire engine is made in the game (`realTractor` in `game/cars.js`, `realFireEngine` in `fire.js`), only their cabins come from here.

## Street lamps, crossing lights, bus stops, wells and street furniture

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

The three wells (`trough`, `well6`, `wellBox`) keep the size, colours and layout they had when they were built by hand after the public-domain photos of Karsten Ratzke. The photos could not be reached again for the models: mouldings, bands and tips of the pillars, the shape of spouts and tap, the fields on the six-sided basin, the coping of the wall and all backs are invented. The furniture (`books`, `post`, `bank`, `hydrant`, `bin`, `bike`, `board`, `ring`) has usual shapes and sizes, not measured in Oberems, without names and emblems. Its colours name a material of the game (`MATNR`).

Not everything marked CC BY on Sketchfab is the uploader's own. The fox and the crow of "alexanders823" and a sparrow of "faiyaz5yaz" look like a commercial pack (same names of bones), so they are not used. Neither is a scanned figurine of a squirrel. The squirrel is a museum specimen of an eastern chipmunk with a red coat and a tail of our own, the woodpecker is the crow painted anew.
