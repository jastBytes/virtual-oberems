# High-voltage line and substation gantries from OpenStreetMap (ODbL) -> "power" in game/osm.json. Run after osm.py, needs power.osm.
import json,sys; sys.argv[1:]=['power.osm']; from osm_load import PT,W
P='../../../game/osm.json'; D=json.load(open(P)); X=-1900 # one tower beyond the map edge, so that the line runs out of the picture
L=max((p for p,t in W if t.get('power')=='line' and t.get('cables')=='6'),key=len)
D['power']={'line':[list(p) for p in L if p[0]>X],'portals':[list(p) for p,t in PT if t.get('power')=='portal']}
json.dump(D,open(P,'w'),separators=(',',':'),ensure_ascii=False); print(D['power'])
