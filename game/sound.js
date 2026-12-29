// The recordings: every sound of the game comes from sounds.bin, which tools/sounds/pack.py makes. Who recorded what stands in CREDITS.md.
// They load in the background after the start and are decoded when they are first needed. Until then, or if they do not come, the game is silent there and goes on.
'use strict';
let SOUND = null; // set when the sound starts, see audio() in game.js
function makeSound(C) {
  // 32 kHz are enough for what is in there and take less memory than the rate of the device. Old Safari cannot do less than 44.1 kHz
  let D = C; try { D = new OfflineAudioContext(1, 1, 32000); } catch (e) {}
  const load = async again => { try { const r = await fetch(ver('sounds.bin')); if (!r.ok) throw new Error('sounds.bin ' + r.status); const b = await r.arrayBuffer(), n = new DataView(b).getUint32(0, true); return { b, at: 4 + n, T: JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))) }; } catch (e) { if (again) { await new Promise(q => setTimeout(q, 3000)); return load(0); } throw e; } };
  const file = load(1), B = {}, log = {}, E = { x: 0, y: 0, z: 0 }, ear = C.listener;
  // one recording, decoded only once: { b: its samples, len: length of the loop }. i = which one, if there are several of a kind
  const get = async (name, i) => { const { b, at, T } = await file, V = T[name], j = i === undefined ? Math.floor(Math.random() * V.length) : i, k = name + j, [a, n, len] = V[j]; return B[k] = B[k] || new Promise((ok, no) => D.decodeAudioData(b.slice(at + a, at + a + n), b => ok({ b, len }), no)); };
  file.catch(e => console.warn('sound', e));
  return { log, file, get,
    // where the head is and which way it looks (0 = +z). Every frame, all places turn with it
    ear(x, y, z, a) { E.x = x; E.y = y; E.z = z; const s = Math.sin(a), c = Math.cos(a); if (ear.positionX) { ear.positionX.value = x; ear.positionY.value = y; ear.positionZ.value = z; ear.forwardX.value = s; ear.forwardY.value = 0; ear.forwardZ.value = c; } else { ear.setPosition(x, y, z); ear.setOrientation(s, 0, c, 0, 1, 0); } }, // Firefox has only the old way
    // a place in the world: connect to n, at() moves it. It gives the direction only, by the way a head hears (HRTF: also behind and above, best with headphones), loudness and dullness are up to the caller
    place(to) {
      const n = C.createPanner(); n.panningModel = LITE ? 'equalpower' : 'HRTF'; n.rolloffFactor = 0; n.connect(to);
      return { n, at(x, y, z) { const d = Math.hypot(x - E.x, y - E.y, z - E.z); if (d < 4) y += Math.sqrt(16 - d * d); /* close by it passes overhead instead of jumping from ear to ear */ if (n.positionX) { n.positionX.value = x; n.positionY.value = y; n.positionZ.value = z; } else n.setPosition(x, y, z); return this; } }; },
    // t = when, vol = 1 for the full loudness of the file, rate = pitch and speed, i = which one
    play(name, to, { t = C.currentTime, vol = 1, rate = 1, i } = {}) {
      log[name] = (log[name] || 0) + 1; get(name, i).then(({ b }) => { if (C.currentTime > t + 1.5) return; const s = C.createBufferSource(), g = C.createGain(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = vol; s.connect(g).connect(to); s.start(Math.max(t, C.currentTime)); }).catch(() => {}); },
    // goes on for ever, silent at first: n = source (playbackRate), f = filter that makes it dull, g = gain. wide = from all around: each ear gets another part of the recording
    loop(name, to, rate = 1, wide = false) {
      const n = C.createBufferSource(), f = C.createBiquadFilter(), g = C.createGain(); n.loop = true; n.playbackRate.value = rate; f.type = 'lowpass'; f.frequency.value = 15000; g.gain.value = 0; f.connect(g).connect(to); const m = wide && C.createBufferSource(); if (m) { const w = C.createChannelMerger(2); m.loop = true; m.playbackRate.value = rate; n.connect(w, 0, 0); m.connect(w, 0, 1); w.connect(f); } else n.connect(f);
      get(name).then(({ b, len }) => { const at = Math.random(); for (const [q, k] of m ? [[n, at], [m, (at + .5) % 1]] : [[n, at]]) { q.buffer = b; q.loopStart = .1; q.loopEnd = .1 + len; q.start(0, .1 + k * len); } }).catch(() => {}); return { n, f, g }; } };
}
