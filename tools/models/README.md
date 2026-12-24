# Realistic cars and people

Makes `game/cars.bin`, `game/cars.webp`, `game/bus.webp`, `game/people.bin` and `game/people0.webp` to `people8.webp`. The results are committed, the game does not need these scripts. `game/models.js` reads the files, only in the realistic look.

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
```

The estate is the hatchback made longer. The panel van, the line bus and the tractor (`realTractor` in `game/models.js`) are our own. Makers' badges are painted over.
