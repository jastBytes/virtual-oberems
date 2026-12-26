# Realistic cars, people and animals

Makes `game/cars.bin`, `game/cars.webp`, `game/bus.webp`, `game/people.bin`, `game/people0.webp` to `people8.webp` and `game/animals.bin`. The results are committed, the game does not need these scripts. `game/models.js` reads the files, only in the realistic look.

```bash
# people: Microsoft Rocketbox (MIT), about 5200 triangles each, one picture and one shared skeleton without face bones
git clone --depth 1 https://github.com/microsoft/Microsoft-Rocketbox rocketbox
npm i three@0.170 meshoptimizer          # in this folder, do not commit
node people.mjs rocketbox ../../game/people.bin
python3 people_tex.py rocketbox ../../game

# cars: Open Robotics on Gazebo Fuel (CC0). Hatchback, "Hatchback red" (only to find the painted areas) and Prius Hybrid
for m in "hatch OpenRobotics/models/Hatchback" "red OpenRobotics/models/Hatchback%20red" "prius kvitlich/models/Prius%20Hybrid"; do set -- $m; curl -sLo $1.zip https://fuel.gazebosim.org/1.0/$2.zip; unzip -qo $1.zip -d cars/$1; done
pip install pillow numpy scipy
python3 cars.py cars ../../game

# animals: Khronos sample "Fox" and five models from Sketchfab, taken from the public Objaverse copy (all CC BY 4.0, authors in CREDITS.md)
curl -sL --create-dirs -o ani/fox.glb https://github.com/KhronosGroup/glTF-Sample-Assets/raw/main/Models/Fox/glTF-Binary/Fox.glb
for m in "crow 000-111/45a169ef98804f06a9b7a4af1a04d6f9" "sparrow 000-159/b410847e9cc84531b3ac8df338486c10" "stork 000-116/224ec84e92424611a1ba9178b663be0b" "eagle 000-011/9f25e7c83840435396225970ba47b75e" "chipmunk 000-085/1320a3d484234c19a7d825bda3071c2c"; do set -- $m; curl -sLo ani/$1.glb https://huggingface.co/datasets/allenai/objaverse/resolve/main/glbs/$2.glb; done
pip install pillow numpy scipy meshoptimizer
python3 animals.py ani ../../game/animals.bin
```

The estate is the hatchback made longer. The panel van, the line bus and the tractor (`realTractor` in `game/models.js`) are our own. Makers' badges are painted over.

Not everything marked CC BY on Sketchfab is the uploader's own. The fox and the crow of "alexanders823" and a sparrow of "faiyaz5yaz" look like a commercial pack (same names of bones), so they are not used. Neither is a scanned figurine of a squirrel. The squirrel is a museum specimen of an eastern chipmunk with a red coat and a tail of our own, the woodpecker is the crow painted anew.
