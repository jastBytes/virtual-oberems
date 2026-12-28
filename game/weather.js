// Weather by itself: the real weather in Oberems from the DWD, by way of api.brightsky.dev (the DWD itself does not let web pages read its data). Without an answer, and in a season other than today's,
// morning fog and thunderstorms are invented, neither measured nor forecast.
// The fog itself is the shader function vfog in gfx.js, one ray at a time and without extra passes. Here is when it comes, how thick it is, and the storm: gusts, lightning, thunder.
'use strict';
const WX = (() => {
  const TOP = 433, SOFT = 13, calm = matchMedia('(prefers-reduced-motion: reduce)'), U = GU, K = c => new THREE.Color().setHex(c, THREE.LinearSRGBColorSpace), dayMs = 864e5, sun = { sun: new THREE.Vector3(), moon: new THREE.Vector3() }, col = K(0), WHITE = K(0xe6eaec), DAWN = K(0xe9d2c0), DARK = K(0x1d2636), GLOOM = K(0x565f69), GLOOM2 = K(0x7a848c), SOOT = K(0x10141c);
  // auto = the weather comes by itself, until the player picks it with the button. flash = how bright the lightning is right now, log = starts of all flashes for the tests
  const W = { auto: true, fog: false, storm: false, inside: 0, dull: 0, /* grey sky without rain */ flash: 0, log: [], booms: [], strikes: 0 };
  let hold = false, riseDay = NaN, rise = .3, next = 4, up = 0, last = -9, again = 0, bolt = null, noise = null;
  const hash = (d, k) => { const s = Math.sin(d * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); }, today = () => Math.floor((t0 + (.5 - tod0) * dayMs) / dayMs);
  // 0..1 through the morning: up before sunrise, full until an hour after it, burnt off at eleven at the latest
  W.morning = (t = tod) => {
    const d = today(); if (d !== riseDay) { riseDay = d; rise = .1; while (rise < .45 && astro(t0 + (rise - tod0) * dayMs, sun).sun.y < -.01) rise += .002; }
    const a = rise + .045; return sstep(rise - .09, rise - .03, t) * (1 - sstep(a, Math.min(rise + .17, .46), t)); };
  // which days have it by themselves: fog mostly in autumn and spring, thunderstorms for an hour on some summer afternoons
  W.foggy = (d = today()) => hash(d, 1) < [.3, .4, .12, .65][SEA];
  W.stormy = (d = today()) => hash(d, 2) < [0, .06, .2, 0][SEA] ? .63 + .13 * hash(d, 3) : 0;
  // Which way Frankfurt lands and takes off (planes.js): 25 = to the west, the usual one, up to a tail wind of 5 knots, else 7 = to the east. Without the real wind a throw of the dice per day, about two to one as over the years
  W.runway = (d = today()) => { const r = W.now(); return (r && Number.isFinite(r.dir) ? -r.wind * Math.cos((r.dir - 250) * Math.PI / 180) > 9.26 : hash(d, 5) > .67) ? 7 : 25; };
  W.trails = (d = today()) => hash(d, 6) < .55; // days with contrails, invented
  // The real weather. Rain and temperature are measured in Waldems-Reinborn, 3.5 km away. Sight, clouds and wind come from the forecast for this hour: they are only measured on the Kleiner Feldberg, 400 m higher and often in the clouds.
  // Whether snow lies is reckoned from the rain and frost of the last two days. now = null: nothing to go by
  const num = (...v) => v.find(Number.isFinite), HOUR = 36e5; let asked = -1e9, real = null, used = null;
  W.read = (cur, hours, ms) => { try {
    const c = cur.weather, t = Date.parse(c.timestamp), T = num(c.temperature), low = new Set(hours.sources.filter(s => s.height < 600).map(s => s.id)), at = q => Math.abs(Date.parse(q.timestamp) - ms); if (!(Math.abs(ms - t) < 3 * HOUR) || T === undefined) return null;
    const valley = k => { const q = hours.weather.filter(q => Number.isFinite(q[k]) && at(q) < 3 * HOUR && low.has((q.fallback_source_ids || {})[k] ?? q.source_id)).sort((a, b) => at(a) - at(b))[0]; return q && q[k]; };
    let lie = 0; for (const q of hours.weather) if (Date.parse(q.timestamp) <= ms && Number.isFinite(q.temperature)) lie = Math.max(0, lie + (q.temperature <= 1 ? num(q.precipitation, 0) : 0) - Math.max(0, q.temperature) * .15); // about centimetres
    const wet = num(c.precipitation_10, 0) > 0 || num(c.precipitation_30, c.precipitation_60, 0) >= .2, snows = wet && T <= 1, storm = c.condition === 'thunderstorm';
    return { t, T, storm, rain: wet && !snows, flakes: snows, snow: snows || lie >= 1, fog: num(valley('visibility'), 1e5) < 1000, cloud: num(valley('cloud_cover'), c.cloud_cover, 0) / 100, wind: num(valley('wind_speed'), 10), dir: valley('wind_direction') }; } catch (e) { return null; } };
  W.set = r => { real = r; wxLabel(); };
  W.now = () => W.auto && SEA === SEA_AUTO && real && Math.abs(Date.now() - real.t) < 3 * HOUR ? real : null;
  W.load = async () => { asked = Date.now(); try {
    const get = async q => { const r = await fetch('https://api.brightsky.dev/' + q + 'lat=50.241&lon=8.4', { credentials: 'omit', referrerPolicy: 'no-referrer' }); return r.ok ? r.json() : null; }, iso = h => new Date(Math.floor(asked / HOUR + h) * HOUR).toISOString().slice(0, 16) + 'Z';
    const [c, h] = await Promise.all([get('current_weather?'), get(`weather?date=${iso(-48)}&last_date=${iso(3)}&`)]), r = W.read(c, h, Date.now()); if (r) W.set(r); } catch (e) {} };
  W.text = () => { const r = W.now(); return !W.auto ? '' : !r ? tr('erfunden') : tr('{0}, {1} °C (DWD, {2} Uhr)', tr(r.storm ? 'Gewitter' : r.flakes ? 'Schneefall' : r.rain ? 'Regen' : r.fog ? 'Nebel' : r.cloud > .8 ? 'bedeckt' : r.cloud > .3 ? 'wolkig' : 'klar'), r.T.toFixed(0).replace('-0', '0'), new Date(r.t).toLocaleTimeString('de-DE', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Berlin' })); };
  // hands the real weather to the game. The first time it is simply there, later it changes slowly
  function follow(dt) {
    if (W.auto && SEA === SEA_AUTO && Date.now() - asked > 9e5) W.load();
    const r = TI ? null : W.now(), first = r && !used; W.dull = first ? sstep(.55, .95, r.cloud) : clamp(W.dull + clamp((r ? sstep(.55, .95, r.cloud) : 0) - W.dull, -dt / 10, dt / 10), 0, 1);
    if (r !== used && !TI) { if (W.auto) { rain = !!r && r.rain; snow = !!r && r.snow; flakes.visible = !!r && r.flakes; wxLabel(); } used = r; if (first) { U.uRain.value = rain ? 1 : 0; U.uWet.value = rain && !snow ? 1 : 0; U.uFogA.value = r.fog ? 1 : 0; } }
    if (r) world.uSnow.value = first ? +snow : clamp(world.uSnow.value + (snow ? dt : -dt) / 20, 0, 1); else if (W.auto && !snow) world.uSnow.value = 0; }
  W.pick = (fog, storm) => { W.auto = false; used = null; up = again = W.flash = 0; W.fog = hold = fog; W.storm = storm; };
  // the state of the weather, as a function that puts it back (photo mode)
  W.keep = () => { const a = [W.auto, W.fog, W.storm, W.dull, W.flash, U.uFogA.value, U.uGust.value], b = [hold, used, up, again, next]; return () => { [W.auto, W.fog, W.storm, W.dull, W.flash, U.uFogA.value, U.uGust.value] = a; [hold, used, up, again, next] = b; }; };
  W.fogNow = () => { if (W.fog) { const m = W.morning(); if (m > .98) hold = false; if (!hold && !m) { W.fog = false; wxLabel(); } return hold ? 1 : m; } const r = W.now(); if (r) return +r.fog; return W.auto && !rain && !snow && !W.stormNow() && W.foggy() ? W.morning() * (.75 + .25 * hash(today(), 4)) : 0; };
  W.stormNow = () => { if (W.storm) return true; const r = W.now(); if (r) return r.storm; if (!W.auto || rain || snow) return false; const a = W.stormy(); return !!a && tod > a && tod < a + 1 / 24; };

  // the bolt: a crooked band and three branches, turned to the camera. It is only drawn while it shines
  const N = 54, bg = new THREE.BufferGeometry(), bp = new THREE.BufferAttribute(new Float32Array(N * 18), 3), bx = new Float32Array(N * 12);
  for (let i = 0; i < N; i++) for (const [k, v] of [[0, -1], [1, 1], [2, 1], [3, -1], [4, 1], [5, -1]]) bx[(i * 6 + k) * 2] = v; bg.setAttribute('position', bp); bg.setAttribute('aX', new THREE.BufferAttribute(bx, 2));
  const bm = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uF: { value: 0 }, uLd: U.uLd, uLp2: U.uLp2 }, vertexShader: 'attribute vec2 aX;varying vec2 vX;void main(){vX=aX;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}',
    fragmentShader: LATE + 'uniform float uF;varying vec2 vX;void main(){' + LATED + 'float x=abs(vX.x);gl_FragColor=vec4(vec3(.8,.86,1.),uF*vX.y*(smoothstep(.16,.07,x)+.28*pow(1.-x,3.)));}' });
  function draw(x, z) {
    const c = cam.position, dx = x - c.x, dz = z - c.z, d = Math.hypot(dx, dz), rx = -dz / d, rz = dx / d, y1 = Math.max(H(x, z) - 5, 200), y0 = Math.max(1250, y1 + 600), w = d * .011; let n = 0;
    const seg = (a, b, w0, w1, l) => { const P = [[a, -w0], [a, w0], [b, w1], [a, -w0], [b, w1], [b, -w1]]; for (const [p, s] of P) { bp.setXYZ(n, x + p[0] * rx + s * rx, p[1] + s * .35 * (b[0] > a[0] ? 1 : -1), z + p[0] * rz + s * rz); bx[n * 2 + 1] = l; n++; } };
    let p = [(Math.random() - .5) * 160, y0]; const M = 30; for (let i = 1; i <= M; i++) { const f = i / M, q = i < M ? [p[0] * .93 + (Math.random() - .5) * 52, y0 + (y1 - y0) * f] : [p[0], y1]; seg(p, q, w, w, Math.min(1, i / 7)); if (i % 8 === 5 && n < (N - 8) * 6) { let a = q; const s = Math.random() < .5 ? -1 : 1; for (let k = 0; k < 8; k++) { const b = [a[0] + s * (8 + Math.random() * 30), a[1] - 8 - Math.random() * 26]; seg(a, b, w * .6, w * .6, .55 - k * .06); a = b; } } p = q; }
    bg.setDrawRange(0, n); bp.needsUpdate = bg.attributes.aX.needsUpdate = true; }
  // Flashes are soft and rare: a new one starts half a second after the last one at the earliest, so never more than three within a second. None if the system asks for less motion
  const flash = a => { if (calm.matches || T - last < .5) return false; last = T; up = a; W.log.push(T); if (W.log.length > 200) W.log.shift(); return true; };
  W.strike = (d = 600 + Math.random() * 2400, a = Math.random() < .6 ? Math.atan2(look.x - camP.x, look.z - camP.z) + (Math.random() - .5) * 1.1 : Math.random() * 6.28) => {
    const x = camP.x + Math.sin(a) * d, z = camP.z + Math.cos(a) * d; W.strikes++; W.booms.push({ t: d / 343, d, a }); // sound needs three seconds for a kilometre
    if (flash(1.1 - d / 5000)) { draw(x, z); U.uFl.value.set(x - camP.x, 500, z - camP.z, 0); const L = Math.hypot(d, 500), v = U.uFl.value; v.x /= L; v.y /= L; v.z /= L; again = Math.random() < .5 ? .5 : 0; } };
  // thunder from noise: a bright crack close by, a long low rumble far away
  function thunder({ d, a }) {
    if (!AC) return; try { if (!noise) { noise = AC.createBuffer(1, AC.sampleRate * 2, AC.sampleRate); const q = noise.getChannelData(0); for (let i = 0; i < q.length; i++) q[i] = Math.random() * 2 - 1; }
      const k = clamp(1 - d / 3200, 0, 1), len = 3.5 + 3 * (1 - k), now = AC.currentTime, n = AC.createBufferSource(), f = AC.createBiquadFilter(), g = AC.createGain(), p = AC.createStereoPanner(), c = new Float32Array(80); let v = 0; for (let i = 1; i < 79; i++) { const t = i / 79; if (i % 4 === 1) v = .35 + Math.random() * .65; c[i] = v * Math.min(1, t * (3 + 30 * k)) * (1 - t) ** 1.8 * (.16 + .5 * k * k); }
      n.buffer = noise; n.loop = true; f.type = 'lowpass'; f.frequency.setValueAtTime(140 + 1500 * k * k, now); f.frequency.exponentialRampToValueAtTime(75, now + len * .6); p.pan.value = clamp(-Math.sin(a - yaw), -.7, .7); g.gain.value = 0; g.gain.setValueCurveAtTime(c, now, len); n.connect(f).connect(g).connect(p).connect(MIX); n.start(now, Math.random()); n.stop(now + len); } catch (e) {} }

  // q = time for the weather to change, other than dt only in the photo mode, where picked fog stays at any time of day
  W.step = (dt, q = dt) => { if (q) follow(q); const wind = used ? clamp(used.wind - 10, 0, 50) * .05 : 0;
    const f = U.uFogA, s = U.uGust, st = W.stormNow(), want = free && W.fog ? 1 : W.fogNow(); f.value += clamp(want - f.value, -q / 5, q / 5); s.value = clamp(s.value + (st ? q / 6 : -q / 6), 0, 1); W.blow = (W.blow || 0) + dt * (1.2 + wind + 4.2 * s.value); U.uBlow.value = W.blow;
    // seen from above it is a thick white sea; whoever is in it can see far enough to drive: the first metres are clear
    const y = cam.position.y, k = W.inside = 1 - sstep(TOP - 4, TOP + 24, y); U.uFog.value.set(f.value * lerp(.05, .026, k), TOP + 6 * (1 - f.value), SOFT, 12 * k); U.uFogE.value.set(cam.position.x, y, cam.position.z, T * .03);
    if (s.value > .7) { if ((next -= dt) <= 0) { next = 6 + Math.random() * 12; W.strike(); } if (again && (again -= dt) <= 0) { again = 0; flash(.6); } } else { next = 3; again = 0; }
    if (up) { W.flash = Math.min(up, W.flash + dt * 14); if (W.flash >= up) up = 0; } else W.flash = W.flash < .01 ? 0 : W.flash * Math.exp(-dt / .17); U.uFl.value.w = W.flash; bm.uniforms.uF.value = Math.min(1, W.flash * 1.5); bolt.visible = W.flash > .02;
    for (let i = W.booms.length; i--;) if ((W.booms[i].t -= dt) <= 0) thunder(W.booms.splice(i, 1)[0]); };
  // colours of the sky, before the air takes them over
  W.sky = (S, day, night) => { const s = U.uGust.value; if (s) { S.a.value.lerp(GLOOM, .75 * s * day); S.b.value.lerp(GLOOM2, .7 * s * day); if (night) { S.a.value.lerp(SOOT, .7 * s * night); S.b.value.lerp(SOOT, .5 * s * night); } }
    if (U.uFogA.value) { col.copy(DAWN).lerp(WHITE, day).lerp(S.b.value, .3 * (1 - night)).lerp(DARK, night); U.uFogC.value.set(col.r, col.g, col.b); } };
  // light: grey under the fog, dim in the storm, bright for a moment with the lightning
  W.light = (sun, hemi) => { const s = U.uGust.value, f = U.uFogA.value * W.inside, l = W.flash; sun.intensity *= 1 - .8 * f; hemi.intensity = hemi.intensity * (1 + .15 * f) * (1 - .3 * s) + l * .9; scene.environmentIntensity = scene.environmentIntensity * (1 - .3 * s) + l * .5; world.cloudMat.opacity = .45 * (1 - .85 * f) * (1 - s);
    U.uAir.value.y += .0005 * s; const c = U.uAb.value, q = l * .13; if (q) c.set(Math.min(1, c.x + q), Math.min(1, c.y + q), Math.min(1, c.z + q * 1.2)); };
  // Lamps, wires, glass and other plain materials without air() get the valley fog here. Beams and rings of the missions stay visible, they are signs and not part of the world
  W.setup = (skip, late) => { bolt = new THREE.Mesh(bg, bm); bolt.frustumCulled = false; bolt.visible = false; late.add(bolt); const seen = new Set(skip); scene.traverse(o => { for (const m of [].concat(o.material || [])) if (!seen.has(m)) { seen.add(m); if (!m.isShaderMaterial && !Object.hasOwn(m, 'customProgramCacheKey')) vfogOn(m); } }); };
  return W;
})();
