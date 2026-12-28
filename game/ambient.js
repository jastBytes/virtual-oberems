// Sounds of the surroundings: birds, crickets, leaves, water, sheep and the church bell. The voices are recordings of the same kinds from elsewhere, see CREDITS.md.
// How often a kind is heard follows what people saw in and around Oberems; which bird sings on which tree, and when the bell strikes, is invented.
'use strict';
// Sightings from January to December: NABU|naturgucker by way of GBIF, from tools/pipeline/animals.py. Most of them are from the two bird counts of the NABU in January and May
const SIGHT = { blackbird: [8,1,0,0,10,0,0,0,0,0,0,4], tit: [40,2,0,0,29,0,0,0,0,0,0,17], sparrow: [10,0,0,0,10,0,0,0,0,0,0,0], finch: [9,0,0,0,7,0,0,0,0,0,0,4], robin: [9,0,0,0,12,0,0,0,0,0,0,3], nuthatch: [10,0,0,0,3,0,0,0,0,0,0,1], jay: [7,0,0,0,5,0,0,0,0,0,0,3], crow: [3,0,0,0,2,0,0,0,0,0,0,0], drum: [13,0,0,0,10,0,0,0,0,0,0,3], cuckoo: [0,0,0,0,1,2,0,0,0,0,0,0], crane: [2,6,1,1,0,0,0,0,2,14,7,1], kite: [0,0,1,0,4,0,0,0,0,0,0,0], buzzard: [3,0,0,0,3,0,0,0,0,0,0,0], squirrel: [6,1,0,0,1,0,0,0,0,0,0,2], fox: [3,0,0,0,0,0,0,0,0,0,0,0] };
// How often in the season: the months with short days (October to February) or the rest, because hardly anybody reports between the counts
const sighted = (k, sea) => SIGHT[k] ? SIGHT[k].reduce((n, v, m) => n + ((m < 2 || m > 8) === (sea === 0 || sea === 3) ? v : 0), 0) : 1; // the owl is invented, nobody reported one
function makeAmbient(C, to) {
  const rnd = (a, b) => a + Math.random() * (b - a), out = C.createGain(); out.connect(to);
  const loop = (name, rate) => { const p = SOUND.place(out); return { g: SOUND.loop(name, p.n, rate).g.gain, p }; };
  const L = { fountain: loop('fountain'), stream: loop('stream'), leaves: { g: SOUND.loop('leaves', out, 1, true).g.gain }, c1: loop('cricket'), c2: loop('cricket', .93) };
  // how high above the ground a voice is, in metres. Birds that are not named sit in a tree
  const HIGH = { bell: 18, buzzard: 80, kite: 80, crane: 120, sheep: 1, bark: .6, meow: .3, purr: .3, wings: 2 };
  // one place in the world: volume, direction and dullness by distance
  const spot = (o, s, vol, far, high = 7) => { const dx = o[0] - s.x, dz = o[1] - s.z, d = Math.hypot(dx, dz, s.up || 0); if (d >= far) return null; const g = C.createGain(), f = C.createBiquadFilter(), p = SOUND.place(out).at(o[0], H(o[0], o[1]) + high, o[1]); g.gain.value = vol * (1 - d / far) / (1 + d / (far * .3)); f.type = 'lowpass'; f.frequency.value = 9000 / (1 + d / far * 2.5); g.connect(f).connect(p.n); return g; };
  const play = (kind, o, s, vol, far, t) => { const n = spot(o, s, vol, far, HIGH[kind]); if (n) { SOUND.play(kind, n, { t, vol: kind === 'drum' ? .8 : kind === 'wings' || kind === 'purr' ? 1.4 : 2.5, rate: kind === 'bell' ? 1 : rnd(.96, 1.04) }); A.log[kind] = (A.log[kind] || 0) + 1; } return !!n; };
  let bird = 1, bleat = 3, hour = -1, last = 0;
  // Call now and then (twice a second is enough). s: x, z, yaw, up = height above ground, shut = 0..1 how much a car keeps out, sun = sine of its height, sea, rain, snow, trees = [[x, z], ...] close by, wood = 0..1, hour = clock in hours, fountain, church, sheep = places, stream = distance, brook = [x, z] of the nearest water
  let S = null; const A = { out, log: {}, L, call(kind, o, vol, far) { if (S) play(kind, o, S, vol, far, C.currentTime + .03); }, update(now, s) {
    S = s;
    const dt = Math.min(1, now - last); last = now; const set = (g, v) => g.setTargetAtTime(v, now, .5), near = (o, far) => Math.max(0, 1 - Math.hypot(o[0] - s.x, o[1] - s.z, s.up) / far) ** 2, low = Math.max(0, 1 - s.up / 60);
    out.gain.setTargetAtTime(1 - s.shut * .75, now, .3); const dry = 1 - .85 * s.rain, light = Math.max(0, Math.min(1, (s.sun + .1) * 6));
    { const y = H(s.x, s.z) + .5, b = s.brook || [s.x, s.z]; L.fountain.p.at(s.fountain[0], H(...s.fountain) + 1, s.fountain[1]); L.stream.p.at(b[0], H(...b), b[1]); L.c1.p.at(s.x - 14, y, s.z - 7); L.c2.p.at(s.x + 11, y, s.z + 10); }
    // water never pauses, so it stays below the voices of the birds
    set(L.fountain.g, near(s.fountain, 32) * .06); set(L.stream.g, Math.max(0, 1 - Math.hypot(s.stream, s.up) / 24) ** 2 * .048);
    set(L.leaves.g, s.wood * low * (s.sea ? .05 : .018) * (.65 + .35 * Math.sin(now * .37) * Math.sin(now * .23 + 1)));
    const c = s.sea === 2 && !s.snow ? low * dry * (1 - s.wood * .7) * Math.max(0, Math.min(1, (.22 - s.sun) * 5)) : 0; set(L.c1.g, c * .022); set(L.c2.g, c * .017);
    if (s.trees.length && s.up < 60) { bird -= dt * [.3, 1, .75, .45][s.sea] * (s.sun > .02 && s.sun < .25 ? 1.7 : 1) * dry * (s.snow ? .4 : 1) * Math.max(light, s.wood * .1);
      if (bird <= 0) { bird = rnd(1.2, 4.5) / (.6 + s.wood); const w = s.wood > .45, dark = s.sun < -.08, o = s.trees[Math.floor(Math.random() * s.trees.length)], K = dark ? (w ? ['owl'] : []) : ['crow', 'tit', 'jay', 'nuthatch', 'robin', ...(w ? [] : ['sparrow']), ...(s.sea ? ['finch'] : []), ...(s.sea === 1 || s.sea === 2 ? ['blackbird'] : []), ...(s.sea === 1 && w ? ['cuckoo'] : [])]; let q = K.reduce((n, k) => n + sighted(k, s.sea), 0) * Math.random(); const k = K.find(k => (q -= sighted(k, s.sea)) < 0) || K[0]; if (k) play(k, o, s, k === 'cuckoo' || k === 'owl' ? .07 : k === 'crow' ? .055 : .05, 75, now + .05); } }
    if ((bleat -= dt) <= 0) { bleat = rnd(4, 14); const o = s.sheep[Math.floor(Math.random() * s.sheep.length)]; if (o && s.sun > -.05) play('sheep', o, s, .07, 70, now + .05); }
    // the bell strikes the full hours by day; not when the clock was moved by hand
    const h = Math.floor(s.hour); if (hour >= 0 && h !== hour && (h - hour + 24) % 24 === 1 && s.hour - h < .02 && h > 6 && h < 22) for (let i = 0; i < (h % 12 || 12); i++) play('bell', s.church, s, .08, 750, now + .1 + i * 2.1); hour = h;
  } };
  return A;
}
