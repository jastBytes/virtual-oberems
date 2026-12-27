// Realistic villagers: Microsoft Rocketbox avatars and animations (MIT) -> game/people.bin
// node people.mjs <Rocketbox checkout> <out.bin>      needs: npm i three@0.170 meshoptimizer (see README.md)
// File: uint32 length of the JSON head, the head, padding to 4 bytes, then the arrays it points to as [byte offset, length].
import fs from 'fs';
globalThis.window = globalThis; globalThis.document = { createElementNS: () => ({ addEventListener() {}, removeEventListener() {}, set src(v) {} }) }; console.warn = () => {};
const THREE = await import('three'), { FBXLoader } = await import('three/addons/loaders/FBXLoader.js'), { MeshoptSimplifier } = await import('meshoptimizer'); await MeshoptSimplifier.ready;
const [SRC, OUT] = process.argv.slice(2), A = SRC + '/Assets/';
export const WHO = ['Adults/Male_Adult_07', 'Adults/Female_Adult_07', 'Adults/Male_Adult_05', 'Adults/Female_Adult_14', 'Adults/Male_Adult_03', 'Adults/Female_Adult_04', 'Professions/Delivery_Male_01', 'Adults/Female_Adult_09', 'Adults/Male_Adult_12',
  'Professions/Fire_Male_05', 'Professions/Fire_Female_03']; // the last two are the uniforms of the player at the fire alarm, no villagers
const TRIS = 5200, CLIPS = { Idle: ['static', 'idle_neutral_01', 3], Walk: ['xy', 'walk_neutral', 1], Run: ['xy', 'run_neutral', 1] };
const CELL = Object.fromEntries(Object.entries({ body: [0, 0, 1024, 1024], helmet: [1024, 0, 512, 512], head: [1024, 512, 256, 256], opacity: [1280, 512, 192, 256], flashlight: [1472, 512, 64, 64], mask: [1024, 768, 512, 256] }).map(([k, [x, y, w, h]]) => [k, [x / 1536, y / 1024, w / 1536, h / 1024]])); // picture of a uniform
const side = ['Clavicle', 'UpperArm', 'Forearm', 'Hand', ...[0, 1, 2, 3, 4].flatMap(i => ['Finger' + i, 'Finger' + i + '1']), 'Thigh', 'Calf', 'Foot', 'Toe0'];
const BONES = ['Bip01', ...['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'].map(n => 'Bip01_' + n), ...['L', 'R'].flatMap(s => side.map(n => `Bip01_${s}_${n}`))];
const load = f => { const b = fs.readFileSync(f), o = new FBXLoader().parse(b.buffer.slice(b.byteOffset, b.byteOffset + b.length), ''); o.updateMatrixWorld(true); return o; };
const parts = []; let size = 0; const put = a => { const b = Buffer.from(a.buffer, a.byteOffset, a.byteLength), at = size; parts.push(b, Buffer.alloc(-b.length & 3)); size += b.length + (-b.length & 3); return [at, a.length]; };
const r5 = x => +x.toFixed(5), i16 = x => Math.round(x * 32767), head = { bones: BONES, parent: null, clips: {}, who: [] };

for (const s of ['m', 'f']) for (const [name, [dir, file, step]] of Object.entries(CLIPS)) {
  const c = load(`${A}Animations/all_animations_max_motextr_${dir}/${s}_${file}.max.fbx`).animations[0], tr = n => c.tracks.find(t => t.name === n), n = tr('Bip01.position').times.length, F = []; for (let i = 0; i < n - 1; i += step) F.push(i); F.push(n - 1);
  const q = new Int16Array(F.length * BONES.length * 4), p = new Float32Array(F.length * 3), P = tr('Bip01.position').values, d = k => (P[(n - 1) * 3 + k] - P[k]) / (n - 1);
  BONES.forEach((b, j) => { const v = tr(b + '.quaternion').values; F.forEach((f, i) => { for (let k = 0; k < 4; k++) q[(i * BONES.length + j) * 4 + k] = i16(v[f * 4 + k]); }); });
  let mx = 0, mz = 0; F.forEach(f => { mx += (P[f * 3] - d(0) * f) / F.length; mz += (P[f * 3 + 2] - d(2) * f) / F.length; }); // the way walked is taken out, the swaying stays
  F.forEach((f, i) => p.set([(P[f * 3] - d(0) * f - mx) / 100, P[f * 3 + 1] / 100, (P[f * 3 + 2] - d(2) * f - mz) / 100], i * 3));
  const t = c.duration; head.clips[s + name] = { t: Float32Array.from(F, f => f / (n - 1) * t), v: r5(Math.hypot(d(0), d(2)) * (n - 1) / 100 / t), q: put(q), p: put(p) }; head.clips[s + name].t = put(head.clips[s + name].t);
  console.log(s + name, F.length, 'frames', t.toFixed(2), 's', head.clips[s + name].v, 'm/s');
}
for (const w of WHO) {
  const id = w.split('/')[1], suit = id.startsWith('Fire'), o = load(`${A}Avatars/${w}/Export/${id}.fbx`); let m; o.traverse(x => { if (x.isSkinnedMesh && (!m || x.geometry.attributes.position.count > m.geometry.attributes.position.count)) m = x; });
  const bone = Object.fromEntries(m.skeleton.bones.map(b => [b.name, b])); o.traverse(b => { if (b.isBone) bone[b.name] = b; });
  const up = b => { while (!BONES.includes(b.name)) b = b.parent; return BONES.indexOf(b.name); }, map = m.skeleton.bones.map(up); head.parent = BONES.map(n => n === 'Bip01' ? -1 : up(bone[n].parent));
  // bind pose = the pose of the file. Bones that are left out (face, finger tips) hand their weight to the next one kept
  const W = BONES.map(n => bone[n].matrixWorld), rest = BONES.map((n, i) => { const l = head.parent[i] < 0 ? W[i].clone() : W[head.parent[i]].clone().invert().multiply(W[i]), p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(); l.decompose(p, q, s); return [...p.toArray().map(x => r5(x / 100)), ...q.toArray().map(r5)]; });
  const g = m.geometry, Ps = g.attributes.position, Ns = g.attributes.normal, Us = g.attributes.uv, Si = g.attributes.skinIndex, Sw = g.attributes.skinWeight, mats = [].concat(m.material), seen = new Map(), V = [], I = [], v = new THREE.Vector3(), nv = new THREE.Vector3(), M = new THREE.Matrix4(), T = new THREE.Matrix4();
  const groups = g.groups.length ? g.groups : [{ start: 0, count: Ps.count, materialIndex: 0 }]; let out = 0;
  for (const { start, count, materialIndex } of groups) { const mn = mats[materialIndex].name, cell = suit ? CELL[/_(\w+)$/.exec(mn)[1].split('_').pop()] : /body/.test(mn) ? [0, 0, 2 / 3, 1] : /head/.test(mn) ? [2 / 3, 0, 1 / 3, .5] : [2 / 3, .5, 1 / 3, .5]; // same places as in people_tex.py
    for (let i = start; i < start + count; i++) {
      v.fromBufferAttribute(Ps, i); m.applyBoneTransform(i, v); v.applyMatrix4(m.matrixWorld);
      M.set(...Array(16).fill(0)); for (let k = 0; k < 4; k++) { const wt = Sw.getComponent(i, k); if (!wt) continue; const b = Si.getComponent(i, k); T.multiplyMatrices(m.skeleton.bones[b].matrixWorld, m.skeleton.boneInverses[b]); for (let e = 0; e < 16; e++) M.elements[e] += T.elements[e] * wt; } M.multiply(m.bindMatrix);
      nv.fromBufferAttribute(Ns, i).transformDirection(M);
      const acc = {}; for (let k = 0; k < 4; k++) { const wt = Sw.getComponent(i, k); if (wt) { const b = map[Si.getComponent(i, k)]; acc[b] = (acc[b] || 0) + wt; } } const L = Object.entries(acc).sort((a, b) => b[1] - a[1]).slice(0, 4), sum = L.reduce((a, l) => a + l[1], 0); while (L.length < 4) L.push([0, 0]);
      let u = Us.getX(i), t = 1 - Us.getY(i); if (u < -.001 || u > 1.001 || t < -.001 || t > 1.001) out++; u = Math.min(.998, Math.max(.002, u)); t = Math.min(.998, Math.max(.002, t));
      const key = [v.x.toFixed(2), v.y.toFixed(2), v.z.toFixed(2), nv.x.toFixed(1), nv.y.toFixed(1), nv.z.toFixed(1), u.toFixed(4), t.toFixed(4), materialIndex].join(); if (!seen.has(key)) { seen.set(key, V.length); V.push([v.x / 100, v.y / 100, v.z / 100, nv.x, nv.y, nv.z, cell[0] + u * cell[2], cell[1] + t * cell[3], L.map(l => +l[0]), L.map(l => l[1] / sum)]); } I.push(seen.get(key)); } }
  const pos = new Float32Array(V.flatMap(a => a.slice(0, 3))), at = new Float32Array(V.flatMap(a => a.slice(3, 8))), [idx, err] = MeshoptSimplifier.simplifyWithAttributes(new Uint32Array(I), pos, 3, at, 5, [.3, .3, .3, 1, 1], null, TRIS * 3, .02, []);
  const used = new Map(), ix = Uint16Array.from(idx, i => { if (!used.has(i)) used.set(i, used.size); return used.get(i); }), K = [...used.keys()].map(i => V[i]), n = K.length;
  const by = f => K.flatMap(f), wq = a => { const q = a[9].map(x => Math.round(x * 255)); q[0] += 255 - q.reduce((x, y) => x + y); return q; };
  head.who.push({ id, sex: id.includes('Female') ? 'f' : 'm', ...(suit && { suit: 1 }), rest, n, i: put(ix), pos: put(Int16Array.from(by(a => a.slice(0, 3)), x => Math.round(x * 1e4))), nrm: put(Int8Array.from(by(a => [a[3], a[4], a[5], 0]), x => Math.round(x * 127))), uv: put(Uint16Array.from(by(a => [a[6], a[7]]), x => Math.round(x * 65535))), si: put(Uint8Array.from(by(a => a[8]))), sw: put(Uint8Array.from(by(wq))) });
  console.log(id, I.length / 3, '->', ix.length / 3, 'triangles', n, 'vertices, error', err.toFixed(4), 'uv outside', out);
}
let h = Buffer.from(JSON.stringify(head)); h = Buffer.concat([h, Buffer.alloc(-h.length & 3, 32)]); const len = Buffer.alloc(4); len.writeUInt32LE(h.length); fs.writeFileSync(OUT, Buffer.concat([len, h, ...parts])); console.log('bytes', 4 + h.length + size);
