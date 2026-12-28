// Sounds of the surroundings: birds, crickets, leaves, water, sheep and the church bell. All made from oscillators and noise, no recordings.
// How often a kind is heard follows what people saw in and around Oberems; which bird sings on which tree, and when the bell strikes, is invented.
'use strict';
// Sightings from January to December: NABU|naturgucker by way of GBIF, from tools/pipeline/animals.py. Most of them are from the two bird counts of the NABU in January and May
const SIGHT = { blackbird: [8,1,0,0,10,0,0,0,0,0,0,4], tit: [40,2,0,0,29,0,0,0,0,0,0,17], sparrow: [10,0,0,0,10,0,0,0,0,0,0,0], finch: [9,0,0,0,7,0,0,0,0,0,0,4], robin: [9,0,0,0,12,0,0,0,0,0,0,3], nuthatch: [10,0,0,0,3,0,0,0,0,0,0,1], jay: [7,0,0,0,5,0,0,0,0,0,0,3], crow: [3,0,0,0,2,0,0,0,0,0,0,0], drum: [13,0,0,0,10,0,0,0,0,0,0,3], cuckoo: [0,0,0,0,1,2,0,0,0,0,0,0], crane: [2,6,1,1,0,0,0,0,2,14,7,1], kite: [0,0,1,0,4,0,0,0,0,0,0,0], buzzard: [3,0,0,0,3,0,0,0,0,0,0,0], squirrel: [6,1,0,0,1,0,0,0,0,0,0,2], fox: [3,0,0,0,0,0,0,0,0,0,0,0] };
// How often in the season: the months with short days (October to February) or the rest, because hardly anybody reports between the counts
const sighted = (k, sea) => SIGHT[k] ? SIGHT[k].reduce((n, v, m) => n + ((m < 2 || m > 8) === (sea === 0 || sea === 3) ? v : 0), 0) : 1; // the owl is invented, nobody reported one
function makeAmbient(C, to) {
  const rnd = (a, b) => a + Math.random() * (b - a), out = C.createGain(); out.connect(to);
  const buf = (s, f) => { const n = Math.floor(C.sampleRate * s), b = C.createBuffer(1, n, C.sampleRate); f(b.getChannelData(0), n, C.sampleRate); return b; };
  const loop = (b, rate, type, hz, q) => { const s = C.createBufferSource(), f = C.createBiquadFilter(), p = C.createStereoPanner(), g = C.createGain(); s.buffer = b; s.loop = true; s.playbackRate.value = rate; f.type = type; f.frequency.value = hz; f.Q.value = q; g.gain.value = 0; s.connect(f).connect(g).connect(p).connect(out); s.start(0, Math.random() * b.duration); return { g: g.gain, p: p.pan }; };
  const noise = buf(3, (d, n) => { for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1; });
  // water: soft noise and many small bubbles whose tone rises; everything wraps around the end, so the loop has no click
  const water = buf(4, (d, n, r) => { let l = 0; for (let i = 0; i < n; i++) { l += (Math.random() * 2 - 1 - l) * .35; d[i] = l * .16; } for (let k = 0; k < 420; k++) { const a = Math.floor(Math.random() * n), f = rnd(450, 1900), m = Math.floor(r * rnd(.012, .05)), v = rnd(.04, .22); for (let i = 0; i < m; i++) { const t = i / r; d[(a + i) % n] += Math.sin(6.283 * f * t * (1 + t * 9)) * v * Math.min(1, i / 40) * (1 - i / m) ** 2; } } });
  // cricket: three short pulses, a rest, again
  const cricket = buf(4.2, (d, n, r) => { for (let k = 0; k < 10; k++) for (let j = 0; j < 3; j++) { const a = Math.floor((k * .42 + j * .038 + rnd(0, .012)) * r), m = Math.floor(.022 * r); for (let i = 0; i < m; i++) d[(a + i) % n] += Math.sin(6.283 * 4350 * i / r) * Math.sin(3.1416 * i / m) ** 2 * .5; } });
  const L = { fountain: loop(water, 1.15, 'highpass', 250, .3), stream: loop(water, .8, 'lowpass', 1500, .3), leaves: loop(noise, 1, 'bandpass', 2400, .35), c1: loop(cricket, 1, 'bandpass', 4300, 1), c2: loop(cricket, .93, 'bandpass', 4000, 1) }; L.c1.p.value = -.6; L.c2.p.value = .55;
  // one place in the world: volume, side and dullness by distance
  const spot = (o, s, vol, far) => { const dx = o[0] - s.x, dz = o[1] - s.z, d = Math.hypot(dx, dz, s.up || 0); if (d >= far) return null; const g = C.createGain(), f = C.createBiquadFilter(), p = C.createStereoPanner(); g.gain.value = vol * (1 - d / far) / (1 + d / (far * .3)); f.type = 'lowpass'; f.frequency.value = 9000 / (1 + d / far * 2.5); p.pan.value = Math.max(-.85, Math.min(.85, (dx * -Math.cos(s.yaw) + dz * Math.sin(s.yaw)) / Math.max(d, 5))); g.connect(f).connect(p).connect(out); return g; };
  const note = (n, t, f0, f1, dur, vol = 1, wave = 'sine') => { const o = C.createOscillator(), g = C.createGain(); o.type = wave; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur); g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(vol, t + Math.min(.02, dur * .25)); g.gain.setValueAtTime(vol, t + dur * .6); g.gain.linearRampToValueAtTime(0, t + dur); o.connect(g).connect(n); o.start(t); o.stop(t + dur + .02); return o; };
  const wobble = (o, hz, by, t, dur) => { const l = C.createOscillator(), g = C.createGain(); l.frequency.value = hz; g.gain.value = by; l.connect(g).connect(o.frequency); l.start(t); l.stop(t + dur); };
  const band = (n, hz, q) => { const f = C.createBiquadFilter(); f.type = 'bandpass'; f.frequency.value = hz; f.Q.value = q; f.connect(n); return f; };
  const SING = {
    blackbird(n, t) { let f = rnd(1800, 2300); for (let i = 0, k = 4 + Math.random() * 3; i < k; i++) { const e = rnd(1700, 2900), d = rnd(.11, .28); wobble(note(n, t, f, e, d, .9), rnd(18, 30), 40, t, d); t += d + rnd(.02, .09); f = e * rnd(.85, 1.15); } for (let i = 0; i < 4; i++, t += .06) note(n, t, rnd(4200, 5600), rnd(3600, 6200), .045, .25); },
    tit(n, t) { for (let i = 0, k = 3 + Math.random() * 4, f = rnd(.94, 1.06); i < k; i++, t += .29) { note(n, t, 4500 * f, 4350 * f, .09, .7); note(n, t + .12, 3350 * f, 3250 * f, .12, .8); } },
    sparrow(n, t) { for (let i = 0, k = 2 + Math.random() * 5; i < k; i++, t += rnd(.16, .34)) { note(n, t, 2900, rnd(4300, 5000), .035, .6); note(n, t + .034, 4600, 3000, .05, .6); } },
    finch(n, t) { for (let i = 0; i < 11; i++) { const f = 5000 * Math.pow(.945, i), d = .1 - i * .003; note(n, t, f * 1.12, f * .85, d * .75, .4 + i * .04); t += d; } note(n, t, 2600, 4300, .09, .8); note(n, t + .1, 4300, 2900, .13, .8); },
    cuckoo(n, t) { for (let i = 0, k = 3 + Math.random() * 4; i < k; i++, t += 1.35) { note(n, t, 690, 670, .17, .9); note(n, t + .36, 560, 545, .3, 1); } },
    crow(n, t) { for (let i = 0, k = 2 + Math.random() * 3; i < k; i++, t += .48) { const f = band(n, 1500, 1.6), d = rnd(.22, .3); wobble(note(f, t, 620, 480, d, 1.4, 'sawtooth'), 70, 90, t, d); } },
    owl(n, t) { note(n, t, 780, 830, .7, .8); note(n, t + 2.6, 760, 780, .12, .5); wobble(note(n, t + 3.1, 840, 740, 1.3, .9), 11, 22, t + 3.1, 1.3); },
    sheep(n, t) { const d = rnd(.55, .95), f = rnd(190, 270), a = band(n, 750, 2), b = band(n, 1750, 3); for (const q of [a, b]) wobble(note(q, t, f, f * .86, d, 1.5, 'sawtooth'), 8.5, 16, t, d); },
    buzzard(n, t) { const o = note(n, t, 2350, 1500, .95, .9); wobble(o, 26, 45, t, .95); note(n, t, 4700, 3000, .8, .12); },
    robin(n, t) { for (let i = 0, k = 7 + Math.random() * 8; i < k; i++) { const f = rnd(3200, 6800), d = rnd(.05, .16); wobble(note(n, t, f, f * rnd(.7, 1.25), d, .42), rnd(30, 60), 160, t, d); t += d + rnd(.01, .06); } },
    nuthatch(n, t) { for (let i = 0, k = 4 + Math.random() * 6; i < k; i++, t += .2) note(n, t, 2100, 3100, .13, .8); },
    jay(n, t) { for (let i = 0, k = 1 + Math.random() * 2; i < k; i++, t += .5) { const f = band(n, 2300, 1.2), d = rnd(.26, .36); wobble(note(f, t, 1150, 850, d, 1.5, 'sawtooth'), 115, 420, t, d); } },
    kite(n, t) { note(n, t, 1700, 2500, .5, .7); for (let i = 0; i < 4; i++) note(n, t + .55 + i * .24, 2500 - i * 90, 1900, .2, .6); },
    crane(n, t) { for (let i = 0, k = 2 + Math.random() * 3; i < k; i++) { const f = band(n, 1150, 1.4), a = t + rnd(0, 1.3), h = rnd(470, 620), d = rnd(.22, .4); wobble(note(f, a, h * .85, h, d, 1.4, 'sawtooth'), 24, 45, a, d); } },
    drum(n, t) { const f = band(n, 1050, 3); for (let i = 0; i < 13; i++) { const s = C.createBufferSource(), g = C.createGain(), a = t + i * (.054 - i * .0009); s.buffer = noise; g.gain.setValueAtTime(3.2 * (1 - i * .045), a); g.gain.exponentialRampToValueAtTime(.01, a + .035); s.connect(g).connect(f); s.start(a, Math.random() * 2); s.stop(a + .04); } },
    wings(n, t) { for (let i = 0; i < 16; i++, t += rnd(.035, .075)) { const s = C.createBufferSource(), f = band(n, rnd(500, 1300), .8), g = C.createGain(), v = 1.6 * (1 - i / 17); s.buffer = noise; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .012); g.gain.linearRampToValueAtTime(0, t + .05); s.connect(g).connect(f); s.start(t, Math.random() * 2, .06); } },
    bell(n, t) { for (const [r, v, d] of [[.5, .5, 5], [1, .9, 3.6], [1.19, .55, 2.6], [1.5, .3, 2], [2, .55, 1.7], [2.67, .2, 1], [4.1, .14, .5]]) { const o = C.createOscillator(), g = C.createGain(); o.frequency.value = 466 * r; g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(v, t + .006); g.gain.exponentialRampToValueAtTime(.0008, t + d); o.connect(g).connect(n); o.start(t); o.stop(t + d); } } };
  const play = (kind, o, s, vol, far, t) => { const n = spot(o, s, vol, far); if (n) { SING[kind](n, t); A.log[kind] = (A.log[kind] || 0) + 1; } return !!n; };
  let bird = 1, bleat = 3, hour = -1, last = 0;
  // Call now and then (twice a second is enough). s: x, z, yaw, up = height above ground, shut = 0..1 how much a car keeps out, sun = sine of its height, sea, rain, snow, trees = [[x, z], ...] close by, wood = 0..1, hour = clock in hours, fountain, church, sheep = places, stream = distance
  let S = null; const A = { out, log: {}, L, call(kind, o, vol, far) { if (S) play(kind, o, S, vol, far, C.currentTime + .03); }, update(now, s) {
    S = s;
    const dt = Math.min(1, now - last); last = now; const set = (g, v) => g.setTargetAtTime(v, now, .5), near = (o, far) => Math.max(0, 1 - Math.hypot(o[0] - s.x, o[1] - s.z, s.up) / far) ** 2, low = Math.max(0, 1 - s.up / 60);
    out.gain.setTargetAtTime(1 - s.shut * .75, now, .3); const dry = 1 - .85 * s.rain, light = Math.max(0, Math.min(1, (s.sun + .1) * 6));
    // water never pauses, so it stays below the voices of the birds
    set(L.fountain.g, near(s.fountain, 32) * .06); set(L.stream.g, Math.max(0, 1 - Math.hypot(s.stream, s.up) / 24) ** 2 * .048);
    set(L.leaves.g, s.wood * low * (s.sea ? .016 : .006) * (.65 + .35 * Math.sin(now * .37) * Math.sin(now * .23 + 1)));
    const c = s.sea === 2 && !s.snow ? low * dry * (1 - s.wood * .7) * Math.max(0, Math.min(1, (.22 - s.sun) * 5)) : 0; set(L.c1.g, c * .022); set(L.c2.g, c * .017);
    if (s.trees.length && s.up < 60) { bird -= dt * [.3, 1, .75, .45][s.sea] * (s.sun > .02 && s.sun < .25 ? 1.7 : 1) * dry * (s.snow ? .4 : 1) * Math.max(light, s.wood * .1);
      if (bird <= 0) { bird = rnd(1.2, 4.5) / (.6 + s.wood); const w = s.wood > .45, dark = s.sun < -.08, o = s.trees[Math.floor(Math.random() * s.trees.length)], K = dark ? (w ? ['owl'] : []) : ['crow', 'tit', 'jay', 'nuthatch', 'robin', ...(w ? [] : ['sparrow']), ...(s.sea ? ['finch'] : []), ...(s.sea === 1 || s.sea === 2 ? ['blackbird'] : []), ...(s.sea === 1 && w ? ['cuckoo'] : [])]; let q = K.reduce((n, k) => n + sighted(k, s.sea), 0) * Math.random(); const k = K.find(k => (q -= sighted(k, s.sea)) < 0) || K[0]; if (k) play(k, o, s, k === 'cuckoo' || k === 'owl' ? .07 : k === 'crow' ? .055 : .05, 75, now + .05); } }
    if ((bleat -= dt) <= 0) { bleat = rnd(4, 14); const o = s.sheep[Math.floor(Math.random() * s.sheep.length)]; if (o && s.sun > -.05) play('sheep', o, s, .07, 70, now + .05); }
    // the bell strikes the full hours by day; not when the clock was moved by hand
    const h = Math.floor(s.hour); if (hour >= 0 && h !== hour && (h - hour + 24) % 24 === 1 && s.hour - h < .02 && h > 6 && h < 22) for (let i = 0; i < (h % 12 || 12); i++) play('bell', s.church, s, .08, 750, now + .1 + i * 2.1); hour = h;
  } };
  return A;
}
