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

# street lamps and crossing light: "Street Lamp 01" of Poly Haven (CC0), three models from Sketchfab, again from Objaverse (CC BY 4.0)
mkdir -p str/lantern/textures; for f in 1k/street_lamp_01/street_lamp_01_1k.gltf 8k/street_lamp_01/street_lamp_01.bin; do curl -sLo str/lantern/$(basename ${f/_1k/}) https://dl.polyhaven.org/file/ph-assets/Models/gltf/$f; done
for t in diff arm nor_gl; do curl -sLo str/lantern/textures/street_lamp_01_${t}_1k.jpg https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/street_lamp_01/street_lamp_01_${t}_1k.jpg; done
for m in "signal 000-073/9fc58f987ce7439eafcecc22fe44f4bd" "led 000-027/dcc7238701624cfc8b2190b7fa09dbf7" "button 000-062/ef73d66a962d4eed804d6e9b0f052ddd"; do set -- $m; curl -sLo str/$1.glb https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/$2.glb; done
python3 street.py str ../../game/street.bin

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

The last two people are the turnout gear for „Feueralarm“: two Rocketbox firemen, repainted by `people_tex.py` after photos on the website of the fire brigade of Glashütten (stripes, label on the back, plain helmet). The woman wears a breathing apparatus. No part of the photos is used.

## Vehicles

`blender/` makes all of them in a few seconds with [Blender as a Python module](https://pypi.org/project/bpy/), without any model from elsewhere and not after a certain make:

```bash
python3 -m venv work && work/bin/pip install bpy scipy pillow   # bpy needs exactly the Python version it was made for, see its page
make cars BPY=work/bin/python                                    # in the main folder: writes game/cars.bin and game/car_*.bin
work/bin/python blender/vehicles.py --look pictures --only hatch --view front,seat   # pictures for judging the shapes
```

`cars.py` holds the vehicles as numbers: outline from above, heights, windows, joints, lamps, places in the cabin. `body.py` turns them into skins with everything cut in, `parts.py` makes wheels, seats, steering wheel and dashboard, `shape.py` the tools for that, `vehicles.py` the three levels of detail, the shade in the corners and the files. The outside of the tractor and of the fire engine is made in the game (`realTractor` in `cars.js`, `realFireEngine` in `fire.js`), only their cabins come from here.

No free models of German lamps or crossing lights were found (2026), those for sale may not be passed on here. So the crossing light is a general one, brought to German measures, with men of our own drawing.

Not everything marked CC BY on Sketchfab is the uploader's own. The fox and the crow of "alexanders823" and a sparrow of "faiyaz5yaz" look like a commercial pack (same names of bones), so they are not used. Neither is a scanned figurine of a squirrel. The squirrel is a museum specimen of an eastern chipmunk with a red coat and a tail of our own, the woodpecker is the crow painted anew.
