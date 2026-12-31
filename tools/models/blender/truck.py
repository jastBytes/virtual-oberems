"""Tipper behind the cab: frame, open skip with ribs, tanks, mudguards, rear axle with twin tyres, lamps. The cab is a Body like the other vehicles (TRUCK in cars.py).
Invented, with the usual sizes of a truck with two axles: 6.7 m long, 2.5 m wide, 3.86 m between the axles. No make, no lettering"""
import math
from fire import arch
from parts import plate
from shape import *

STEEL, FRAME, DARK, RED, AMBER, ZINC = (.23, .245, .26), (.035, .037, .04), (.012, .012, .013), (.42, .008, .01), (.8, .3, .03), (.42, .44, .46)
INNER = (.30, .285, .26)  # floor and inside of the skip, scratched and dusty
FX, AX, WR = 1.93, -1.93, .53  # axles, radius of the wheels
X, Z0, Z1, Y0, Y1 = 1.25, 1.52, -3.34, 1.22, 2.12  # skip: half width, front, rear end, floor, upper edge


def guard(z, r, a, b, n): return [(z + r * math.cos(t), WR + r * math.sin(t)) for t in (math.radians(a + (b - a) * i / n) for i in range(n + 1))]


def more(b, o, g, q):
    """Everything that is not the cab, left and right"""
    fine = q == 0; bev = lambda r: r if fine else 0; n = (12, 6, 4)[q]; h = Mesh(); mid, L = (Z0 + Z1) / 2, Z0 - Z1
    # frame, bumper bar, front wing with its dark inside
    box(h, (.40, .86, -.1), (.09, .26, 6.2), FRAME, MATTE, bev(.01), 1); box(h, (.40, 1.09, mid), (.12, .20, L - .1), STEEL, MATTE, bev(.01), 1)
    k = (12, 7, 4)[q]; out, inn = guard(FX, .70, 12, 175, k), guard(FX, .64, 12, 175, k); prism(h, out + inn[::-1], .86, 1.235, DARK, MATTE); arch(h, guard(FX, .64, 12, 125, k), .80, 1.15)  # ends before the skip
    # skip: floor, side with rail and ribs, all seen from inside too
    box(h, (X / 2, Y0 - .03, mid), (X, .06, L), INNER, MATTE, 0)
    box(h, (X - .035, (Y0 + Y1) / 2 - .03, mid), (.05, Y1 - Y0 + .06, L), STEEL, MATTE, bev(.006), 1); box(h, (X - .066, (Y0 + Y1) / 2, mid), (.012, Y1 - Y0 - .03, L - .1), INNER, MATTE, 0)
    box(h, (X - .03, Y1 + .02, mid), (.10, .09, L), STEEL, MATTE, bev(.015), 2); box(h, (X - .02, Y0 - .02, mid), (.09, .11, L), STEEL, MATTE, bev(.012), 1)
    for i in range(7 if q < 2 else 3): box(h, (X - .012, (Y0 + Y1) / 2, Z0 - .05 - i * (L - .1) / (6 if q < 2 else 2)), (.075, Y1 - Y0, .09), STEEL, MATTE, bev(.012), 1)
    # rear mudguard over both tyres
    k = (12, 7, 4)[q]; out, inn = guard(AX, .635, 28, 152, k), guard(AX, .60, 28, 152, k); prism(h, out + inn[::-1], .56, 1.235, DARK, MATTE)
    lathe(h, [(-.15, .30, DARK, MATTE), (-.15, .50, (.02, .02, .022), MATTE), (-.10, WR, (.02, .02, .022), MATTE), (.11, WR, (.02, .02, .022), MATTE), (.14, .50, (.02, .02, .022), MATTE), (.14, .30, DARK, MATTE)], (40, 18, 8)[q], (.70, WR, AX))  # inner tyre of the pair
    # rear end: bar against driving under, lamps
    box(h, (.60, .56, Z1 + .16), (1.20, .13, .10), FRAME, MATTE, bev(.015), 1); box(h, (.72, .74, Z1 + .16), (.10, .34, .07), FRAME, MATTE, 0)
    box(h, (1.0, .72, Z1 + .02), (.40, .15, .10), DARK, MATTE, bev(.02), 1); box(h, (1.10, .72, Z1 - .035), (.17, .12, .02), RED, TAIL, bev(.005), 1)
    if q < 2:
        box(h, (.96, .72, Z1 - .035), (.09, .12, .02), AMBER, TAIL, bev(.005), 1); box(h, (.86, .72, Z1 - .035), (.08, .12, .02), (.7, .7, .7), GLOSS, bev(.005), 1)
        for z in (.75, -.55, -3.0): box(h, (X + .028, Y0 - .02, z), (.012, .05, .10), AMBER, TAIL, bev(.004), 1)
        box(h, (.62, .42, AX - .66), (1.16, .02, .02), FRAME, MATTE, 0); box(h, (.90, .56, AX - .68), (.60, .46, .018), RUBBER, MATTE, 0)  # flap behind the wheels
        # bars along the side between the axles
        for y in (.52, .80): box(h, (1.17, y, -.62), (.03, .10, 1.10), ZINC, METAL, bev(.008), 1)
        for z in (-.25, -1.0): box(h, (1.12, .78, z), (.05, .66, .06), FRAME, MATTE, 0)
        # mirrors on an arm, steps to the cab
        for y, k in ((2.42, .40), (2.10, .18)): box(h, (1.45, y, 3.08), (.21, k, .12), DARK, GLOSS, bev(.045), 3); box(h, (1.45, y, 3.018), (.17, k - .06, .012), (.6, .63, .66), METAL, bev(.004), 1)
        tube(h, [(1.11, 1.97, 3.05), (1.27, 1.93, 3.08), (1.32, 2.0, 3.09), (1.32, 2.60, 3.09), (1.25, 2.70, 3.04), (1.02, 2.72, 2.94)], .017, DARK, GLOSS, n)
        for y, x in ((.90, 1.12), (.62, 1.14)): box(h, (x, y, 2.83), (.18, .03, .28), ZINC, METAL, bev(.006), 1)
    o.join(h.mirrored())
    # front wall of the skip with the roof over the cab, tailgate with ribs, both hinged at the top
    box(o, (0, (Y0 + 3.02) / 2, Z0 - .025), (2 * X - .02, 3.02 - Y0, .05), STEEL, MATTE, bev(.006), 1); box(o, (0, 1.68, Z0 - .056), (2 * X - .16, .88, .012), INNER, MATTE, 0)
    box(o, (0, 3.03, Z0 + .34), (2 * X - .10, .045, .78), STEEL, MATTE, bev(.012), 1); box(o, (0, 3.045, Z0 + .73), (2 * X - .06, .10, .06), STEEL, MATTE, bev(.012), 1)
    for x in (-.95, -.32, .32, .95) if q < 2 else (): box(o, (x, 2.1, Z0 + .012), (.09, 1.76, .07), STEEL, MATTE, bev(.01), 1); box(o, (x, 3.065, Z0 + .34), (.07, .05, .74), STEEL, MATTE, bev(.01), 1)
    box(o, (0, (Y0 + Y1) / 2, Z1 + .02), (2 * X - .06, Y1 - Y0 + .04, .05), STEEL, MATTE, bev(.006), 1); box(o, (0, (Y0 + Y1) / 2, Z1 + .05), (2 * X - .16, Y1 - Y0 - .02, .012), INNER, MATTE, 0)
    for y in (Y0 + .04, Y1 - .02): box(o, (0, y, Z1 - .02), (2 * X - .08, .09, .06), STEEL, MATTE, bev(.012), 1)
    for x in (-.62, 0, .62) if q < 2 else (): box(o, (x, (Y0 + Y1) / 2, Z1 - .02), (.09, .84, .05), STEEL, MATTE, bev(.01), 1)
    if q < 2:
        for x in (-1.15, 1.15): tube(o, [(x - .06, Y1 + .06, Z1 - .02), (x + .06, Y1 + .06, Z1 - .02)], .04, ZINC, METAL, n); box(o, (x, Y0 + .03, Z1 - .06), (.05, .16, .04), ZINC, METAL, bev(.008), 1)
    # axles, gear, shaft, ram under the skip; tank on the right, air bottles and battery on the left
    for z in (FX, AX): tube(o, [(-.95, WR, z), (.95, WR, z)], .07, DARK, MATTE, n)
    box(o, (0, .82, 2.35), (.70, .62, 1.0), DARK, MATTE, bev(.05), 1)
    if q < 2:
        lathe(o, [(-.2, .001, DARK, MATTE), (-.16, .17, DARK, MATTE), (.16, .17, DARK, MATTE), (.2, .001, DARK, MATTE)], 14, (0, WR, AX)); tube(o, [(0, .72, 1.8), (0, WR + .02, AX + .1)], .05, DARK, MATTE, n)
        tube(o, [(0, .80, .35), (0, 1.16, .35)], .13, ZINC, METAL, n * 2)
        for x in (-.55, .55): box(o, (x, .72, .35), (.32, .08, .08), FRAME, MATTE, 0)
    box(o, (-.88, .70, .50), (.56, .52, .86), ZINC, METAL, bev(.07), 3)
    if q < 2:
        for z in (.25, .75): box(o, (-.88, .70, z), (.575, .535, .035), DARK, MATTE, bev(.07), 3)
        tube(o, [(-1.02, .94, .50), (-1.02, 1.0, .50)], .05, DARK, GLOSS, n); box(o, (.92, .80, .74), (.46, .32, .42), DARK, MATTE, bev(.03), 1)
        for y in (.58, .84): tube(o, [(.90, y, .44), (.90, y, -.06)], .115, FRAME, GLOSS, n * 2)
        # wipers, exhaust behind the cab
        for x in (-.75, .05): tube(o, [(x + .70, 1.955, 3.29), (x + .42, 1.975, 3.29), (x + .15, 2.035, 3.28)], .010, DARK, MATTE, 6); tube(o, [(x - .10, 2.07, 3.27), (x + .55, 1.99, 3.285)], .008, DARK, MATTE, 6)
    for k in (-1, 1): box(o, (k * .55, 2.95, 2.52), (.16, .07, .12), AMBER, GLOSS, bev(.03), 2)  # orange lights on the roof
    plate(o, (0, .74, Z1 + .10), -1, q)
