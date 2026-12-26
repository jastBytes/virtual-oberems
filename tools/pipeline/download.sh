#!/usr/bin/env bash
# Downloads the open geodata that can be fetched automatically. Start in tools/pipeline/work.
# By hand, from https://gds.hessen.de (HVBG, open data): "3D-Gebaeudemodell LoD2" and "DGM1" for Glashuetten
#   -> lod2/Glashuetten-LoD2.gml and dgm1/*.tif
set -euo pipefail
WMS="https://www.gds-srv.hessen.de/cgi-bin/lika-services/ogc-free-images.ows?SERVICE=WMS&VERSION=1.1.1&REQUEST=GetMap&STYLES=&SRS=EPSG:25832&FORMAT=image/jpeg"
box() { python3 -c "x=455963.5+$3*$1;y=5565996.87-$3*$2;print(f'{x},{y-$3},{x+$3},{y}')"; }
get() { curl -fsS --compressed -m 120 -o "$1" "$2" && echo "$1"; }

# aerial photo, 0.5 m per pixel, whole map
for i in 0 1 2 3; do for j in 0 1; do get "dop/${i}_$j.jpg" "$WMS&LAYERS=he_dop20_rgb&WIDTH=1536&HEIGHT=1536&BBOX=$(box $i $j 768)"; done; done
# the strips north and south of it, down to the Limes (strip.py), same scale
for i in 0 1 2 3; do x=$((455963 + 768 * i)); get "north/$i.jpg" "$WMS&LAYERS=he_dop20_rgb&WIDTH=1536&HEIGHT=1152&BBOX=$x.5,5565996.87,$((x + 768)).5,5566572.87"; done
for i in 0 1 2 3; do x=$((455963 + 768 * i)); get "south/$i.jpg" "$WMS&LAYERS=he_dop20_rgb&WIDTH=1536&HEIGHT=768&BBOX=$x.5,5564076.87,$((x + 768)).5,5564460.87"; done
for i in 0 1 2 3; do x=$((455963 + 768 * i)); get "limes/$i.jpg" "$WMS&LAYERS=he_dop20_rgb&WIDTH=1536&HEIGHT=1152&BBOX=$x.5,5563500.87,$((x + 768)).5,5564076.87"; done
# village at 0.2 m per pixel, colour and infrared
for i in 0 2 3 4 5 6; do for j in 0 1 2 3 4; do
  get "d20/${i}_$j.jpg" "$WMS&LAYERS=he_dop20_rgb&WIDTH=1600&HEIGHT=1600&BBOX=$(box $i $j 320)"
  get "c20/${i}_$j.jpg" "$WMS&LAYERS=he_dop20_cir&WIDTH=1600&HEIGHT=1600&BBOX=$(box $i $j 320)"
done; done
# terrain tiles (map edge) and basemap.de vector tiles
python3 - <<'P' > tiles.txt
import math
from pyproj import Transformer as T
t = T.from_crs(25832, 4326, always_xy=True)
def tile(e, n, z):
    lo, la = t.transform(e, n); r = math.radians(la); k = 2 ** z
    return int((lo + 180) / 360 * k), int((1 - math.asinh(math.tan(r)) / math.pi) / 2 * k)
for z, d in ((14, 'dem'), (15, 'vt')):
    c = [tile(e, n, z) for e in (455900, 459100) for n in (5563480, 5566640)]
    for x in range(min(a for a, _ in c), max(a for a, _ in c) + 1):
        for y in range(min(b for _, b in c), max(b for _, b in c) + 1): print(d, z, x, y)
P
while read -r d z x y; do
  if [ "$d" = dem ]; then get "dem/${x}_$y.png" "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/$z/$x/$y.png"
  else get "vt/${x}_$y.pbf" "https://sgx.geodatenzentrum.de/gdz_basemapde_vektor/tiles/v2/bm_web_de_3857/$z/$x/$y.pbf"; fi
done < tiles.txt
# cadastre (ALKIS simplified). Owners are not part of this service
for t in Flurstueck GebaeudeBauwerk Nutzung; do
  get "alkis/$t.xml" "https://www.gds.hessen.de/wfs2/aaa-suite/cgi-bin/alkis/vereinf/wfs?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ave:$t&BBOX=456900,5564460,458200,5565900,urn:ogc:def:crs:EPSG::25832"
done
# land use of the whole map, for the fields
get alkis/NutzungAll.xml "https://www.gds.hessen.de/wfs2/aaa-suite/cgi-bin/alkis/vereinf/wfs?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ave:Nutzung&BBOX=455963,5564460,459036,5565997,urn:ogc:def:crs:EPSG::25832"
get alkis/north.xml "https://www.gds.hessen.de/wfs2/aaa-suite/cgi-bin/alkis/vereinf/wfs?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ave:Nutzung&BBOX=455963,5565990,459036,5566573,urn:ogc:def:crs:EPSG::25832"
get alkis/south.xml "https://www.gds.hessen.de/wfs2/aaa-suite/cgi-bin/alkis/vereinf/wfs?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ave:Nutzung&BBOX=455963,5564070,459036,5564470,urn:ogc:def:crs:EPSG::25832"
get alkis/limes.xml "https://www.gds.hessen.de/wfs2/aaa-suite/cgi-bin/alkis/vereinf/wfs?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ave:Nutzung&BBOX=455963,5563494,459036,5564086,urn:ogc:def:crs:EPSG::25832"
# parcels of the whole map for the field names (names.py)
get alkis/parcels.xml "https://www.gds.hessen.de/wfs2/aaa-suite/cgi-bin/alkis/vereinf/wfs?SERVICE=WFS&VERSION=2.0.0&REQUEST=GetFeature&TYPENAMES=ave:Flurstueck&BBOX=455963,5563500,459036,5566573,urn:ogc:def:crs:EPSG::25832"
# OpenStreetMap extract of the village (ODbL). Contains user names of the mappers: never commit it
get m.osm "https://api.openstreetmap.org/api/0.6/map?bbox=8.396,50.2315,8.413,50.243"
# the same for the 110 kV line and the substation west of the village
get power.osm "https://api.openstreetmap.org/api/0.6/map?bbox=8.378,50.234,8.398,50.239"
# the same for the whole map: things along the forest and field paths
get paths.osm "https://api.openstreetmap.org/api/0.6/map?bbox=8.3823,50.2215,8.4257,50.2500"
