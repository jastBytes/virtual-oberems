// Realistic villagers, first step: skeleton, movements and full meshes of the Microsoft Rocketbox avatars (MIT) in one file for blender/people.py, which makes the shapes and pictures of the game from it
// node people.mjs <Rocketbox checkout> <out.bin>      needs: npm i three@0.170 (make people does all of it)
// File: uint32 length of the JSON head, the head, padding to 4 bytes, then the arrays it points to as [byte offset, length].
import fs from 'fs';
globalThis.window = globalThis; globalThis.document = { createElementNS: () => ({ addEventListener() {}, removeEventListener() {}, set src(v) {} }) }; console.warn = () => {};
const THREE = await import('three'), { FBXLoader } = await import('three/addons/loaders/FBXLoader.js');
const [SRC, OUT] = process.argv.slice(2), A = SRC + '/Assets/';
export const WHO = ['Adults/Male_Adult_07', 'Adults/Female_Adult_07', 'Adults/Male_Adult_05', 'Adults/Female_Adult_14', 'Adults/Male_Adult_03', 'Adults/Female_Adult_04', 'Professions/Delivery_Male_01', 'Adults/Female_Adult_09', 'Adults/Male_Adult_12',
  'Professions/Fire_Male_05', 'Professions/Fire_Female_03', // turnout gear of the player at the fire alarm, no villagers
  'Professions/Police_Male_03', 'Professions/Security_Female_01']; // police at the road blocks (game/block.js)
const CLIPS = { Idle: ['static', 'idle_neutral_01', 3], Walk: ['xy', 'walk_neutral', 1], Run: ['xy', 'run_neutral', 1] };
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
  const id = w.split('/')[1], suit = id.startsWith('Fire') ? 1 : /^(Police|Security)/.test(id) ? 2 : 0, o = load(`${A}Avatars/${w}/Export/${id}.fbx`); let m; o.traverse(x => { if (x.isSkinnedMesh && (!m || x.geometry.attributes.position.count > m.geometry.attributes.position.count)) m = x; });
  const bone = Object.fromEntries(m.skeleton.bones.map(b => [b.name, b])); o.traverse(b => { if (b.isBone) bone[b.name] = b; });
  const up = b => { while (!BONES.includes(b.name)) b = b.parent; return BONES.indexOf(b.name); }, map = m.skeleton.bones.map(up); head.parent = BONES.map(n => n === 'Bip01' ? -1 : up(bone[n].parent));
  // bind pose = the pose of the file. Bones that are left out (face, finger tips) hand their weight to the next one kept
  const W = BONES.map(n => bone[n].matrixWorld), rest = BONES.map((n, i) => { const l = head.parent[i] < 0 ? W[i].clone() : W[head.parent[i]].clone().invert().multiply(W[i]), p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(); l.decompose(p, q, s); return [...p.toArray().map(x => r5(x / 100)), ...q.toArray().map(r5)]; });
  const g = m.geometry, Ps = g.attributes.position, Ns = g.attributes.normal, Us = g.attributes.uv, Si = g.attributes.skinIndex, Sw = g.attributes.skinWeight, mats = [].concat(m.material), seen = new Map(), V = [], I = [], v = new THREE.Vector3(), nv = new THREE.Vector3(), M = new THREE.Matrix4(), T = new THREE.Matrix4();
  const groups = g.groups.length ? g.groups : [{ start: 0, count: Ps.count, materialIndex: 0 }]; let out = 0; const names = [];
  for (const { start, count, materialIndex } of groups) { const part = mats[materialIndex].name.split('_').pop().replace('equpiment', 'equipment'); if (part === 'pistol') continue; if (!names.includes(part)) names.push(part); // body, head, opacity (hair), helmet ...
    for (let i = start; i < start + count; i++) {
      v.fromBufferAttribute(Ps, i); m.applyBoneTransform(i, v); v.applyMatrix4(m.matrixWorld);
      M.set(...Array(16).fill(0)); for (let k = 0; k < 4; k++) { const wt = Sw.getComponent(i, k); if (!wt) continue; const b = Si.getComponent(i, k); T.multiplyMatrices(m.skeleton.bones[b].matrixWorld, m.skeleton.boneInverses[b]); for (let e = 0; e < 16; e++) M.elements[e] += T.elements[e] * wt; } M.multiply(m.bindMatrix);
      nv.fromBufferAttribute(Ns, i).transformDirection(M);
      const acc = {}; for (let k = 0; k < 4; k++) { const wt = Sw.getComponent(i, k); if (wt) { const b = map[Si.getComponent(i, k)]; acc[b] = (acc[b] || 0) + wt; } } const L = Object.entries(acc).sort((a, b) => b[1] - a[1]).slice(0, 4), sum = L.reduce((a, l) => a + l[1], 0); while (L.length < 4) L.push([0, 0]);
      let u = Us.getX(i), t = 1 - Us.getY(i); if (u < -.001 || u > 1.001 || t < -.001 || t > 1.001) out++; u = Math.min(.998, Math.max(.002, u)); t = Math.min(.998, Math.max(.002, t));
      const key = [v.x.toFixed(2), v.y.toFixed(2), v.z.toFixed(2), nv.x.toFixed(1), nv.y.toFixed(1), nv.z.toFixed(1), u.toFixed(4), t.toFixed(4), materialIndex].join(); if (!seen.has(key)) { seen.set(key, V.length); V.push([v.x / 100, v.y / 100, v.z / 100, nv.x, nv.y, nv.z, u, t, L.map(l => +l[0]), L.map(l => l[1] / sum), names.indexOf(part)]); } I.push(seen.get(key)); } }
  const f = (T, g) => put(T.from(V.flatMap(g)));
  head.who.push({ id, sex: id.includes('Female') ? 'f' : 'm', ...(suit && { suit }), dir: w, parts: names, rest, i: put(Uint32Array.from(I)), pos: f(Float32Array, a => a.slice(0, 3)), nrm: f(Float32Array, a => a.slice(3, 6)), uv: f(Float32Array, a => a.slice(6, 8)), si: f(Uint32Array, a => a[8]), sw: f(Float32Array, a => a[9]), part: f(Uint32Array, a => a[10]) });
  console.log(id, I.length / 3, 'triangles', V.length, 'vertices', names.join(' '), 'uv outside', out);
}
let h = Buffer.from(JSON.stringify(head)); h = Buffer.concat([h, Buffer.alloc(-h.length & 3, 32)]); const len = Buffer.alloc(4); len.writeUInt32LE(h.length); fs.writeFileSync(OUT, Buffer.concat([len, h, ...parts])); console.log('bytes', 4 + h.length + size);
