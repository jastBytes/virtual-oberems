// What sliding tyres leave behind: dark marks on the ground and a cloud of smoke, dust, spray or snow. Colours, sizes and times are invented
'use strict';
function makeSkid(scene, late) {
  const touch = LOWEND, N = touch ? 300 : 900, K = touch ? 28 : 70, LIFE = 45; // pieces of marks and puffs at the same time, the oldest make room; seconds until a mark is gone
  // marks: one flat piece for each half metre a wheel slides, only darkens what is below
  const g = new THREE.BufferGeometry(), pos = new THREE.BufferAttribute(new Float32Array(N * 12), 3), ink = new THREE.BufferAttribute(new Float32Array(N * 8).fill(-1e3), 2), ix = []; for (let i = 0; i < N * 4; i += 4) ix.push(i, i + 1, i + 2, i + 1, i + 3, i + 2); // ink: when, how dark
  g.setAttribute('position', pos); g.setAttribute('aI', ink); g.setIndex(ix); const marks = new THREE.Mesh(g, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8, uniforms: { uTime: GU.uTime },
    vertexShader: `attribute vec2 aI;uniform float uTime;varying float vA;void main(){vec4 V=viewMatrix*vec4(position,1.);vA=aI.y*(1.-smoothstep(.5,1.,(uTime-aI.x)/${LIFE}.))*smoothstep(160.,60.,-V.z);gl_Position=projectionMatrix*V;}`, fragmentShader: 'varying float vA;void main(){if(vA<.004)discard;gl_FragColor=vec4(.012,.011,.01,vA);}' }));
  marks.frustumCulled = false; marks.visible = false; scene.add(marks);
  // puffs: each stays where the wheel was and grows. aC = place, when; aK = colour, how thick
  const q = new THREE.InstancedBufferGeometry(); q.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0], 3)); q.setIndex([0, 1, 2, 0, 2, 3]); const aC = new THREE.InstancedBufferAttribute(new Float32Array(K * 4).fill(-1e3), 4), aK = new THREE.InstancedBufferAttribute(new Float32Array(K * 4), 4); q.setAttribute('aC', aC); q.setAttribute('aK', aK); q.instanceCount = K;
  const puffs = new THREE.Mesh(q, new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, uniforms: { uTime: GU.uTime, uDay: GU.uDay, uAb: GU.uAb, uLd: GU.uLd, uLp2: GU.uLp2, uN: GU.uN },
    vertexShader: 'attribute vec4 aC,aK;uniform float uTime;varying vec2 vQ;varying float vA,vS;varying vec3 vK;void main(){float a=(uTime-aC.w)/1.7,r=aC.x*3.1+aC.w*17.;if(a<0.||a>1.){gl_Position=vec4(2.,2.,2.,1.);return;}float s=.3+1.6*sqrt(a),c=cos(r+a),n=sin(r+a);vec4 V=viewMatrix*vec4(aC.xyz+vec3(a*.7,s*.55+a*.5,sin(r)*a*.4),1.);V.xy+=mat2(c,n,-n,c)*position.xy*s;gl_Position=projectionMatrix*V;vQ=position.xy;vS=fract(r);vK=aK.rgb;vA=aK.a*smoothstep(0.,.07,a)*pow(1.-a,1.4)*smoothstep(.8,3.,-V.z);}',
    fragmentShader: LATE + 'uniform sampler2D uN;uniform vec3 uAb;uniform float uDay;varying vec2 vQ;varying float vA,vS;varying vec3 vK;void main(){' + LATED + 'float n=texture2D(uN,vQ*.05+vS).r,r=length(vQ)+(n-.5)*.8;gl_FragColor=vec4(vK*mix(uAb*.8+.02,vec3(1.),.85*uDay),vA*smoothstep(1.,.1,r)*smoothstep(1.,.6,length(vQ)));}' }));
  puffs.frustumCulled = false; puffs.visible = false; late.add(puffs);
  let i = 0, j = 0, wait = 0, side = 0, tm = -1e3, tp = -1e3, was = null; const last = [null, null], S = { marks, puffs, wet: 0, made: 0, blown: 0 };
  // v = vehicle of the player or nothing
  S.step = (dt, v) => {
    const T = GU.uTime.value; marks.visible = T - tm < LIFE; puffs.visible = T - tp < 1.7; if (v !== was) { was = v; last.fill(null); } if (!v || v.skid === undefined) return;
    const sp = Math.hypot(v.v, v.s), r = roadAt(v.x, v.z), rough = r.d > .3 || r.r.k === 'p', track = r.d <= .3 && rough, wet = GU.uWet.value > .3, s = Math.sin(v.a), c = Math.cos(v.a), W = v.g.W.slice(-2).map(w => [v.x + s * w.position.z + c * w.position.x, v.z + c * w.position.z - s * w.position.x]); // the wheels at the back
    const dark = v.skid < .15 ? 0 : v.skid * (snow ? .3 : rough ? .35 : wet ? .2 : .6), w = (v.R || .36) * .3;
    W.forEach(([x, z], k) => {
      const o = last[k]; if (!dark) { last[k] = null; return; } if (!o) { last[k] = { x, z, d: 0 }; return; } /* begins softly */ const dx = x - o.x, dz = z - o.z, l = Math.hypot(dx, dz); if (l < .5) return; if (l > 4) { last[k] = null; return; }
      const nx = dz / l * w, nz = -dx / l * w, e = o.e || [o.x + nx, o.z + nz, o.x - nx, o.z - nz], f = [x + nx, z + nz, x - nx, z - nz]; // joins the edge of the piece before
      [[e[0], e[1], o.d], [e[2], e[3], o.d], [f[0], f[1], dark], [f[2], f[3], dark]].forEach(([a, b, d], n) => { pos.setXYZ(i * 4 + n, a, surf(a, b) + .012, b); ink.setXY(i * 4 + n, T, d); });
      pos.needsUpdate = ink.needsUpdate = true; i = (i + 1) % N; S.made++; tm = T; last[k] = { x, z, d: dark, e: f }; });
    // dry tracks and snow are whirled up by fast driving alone
    const roll = clamp((sp - 6) / 30, 0, .5), [col, thick] = snow ? [[.95, .96, .98], Math.max(v.skid * .8, roll * .7)] : wet ? [[.74, .78, .82], Math.max(v.skid, roll) * .28] : track ? [[.66, .57, .44], Math.max(v.skid * .75, roll * .8)] : rough ? [[.52, .48, .35], v.skid * .5] : [[.86, .86, .87], v.skid * .62];
    wait -= dt; if (thick < .04 || wait > 0) return; wait = touch ? .07 : .035; side ^= 1; const [x, z] = W[side]; aC.setXYZW(j, x, surf(x, z), z, T); aK.setXYZW(j, ...col, thick); aC.needsUpdate = aK.needsUpdate = true; j = (j + 1) % K; S.blown++; tp = T; };
  return S;
}
