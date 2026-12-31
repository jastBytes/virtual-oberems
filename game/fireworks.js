// Fireworks on New Year's Eve, by the date of the game: single rockets from six in the evening, most at midnight, the last ones about half past one. Who lights them, where and when is invented.
// A rocket is one instance of a set of streaks that the vertex shader moves by itself, all in one draw call without an extra light. The bang comes as late as it does in the open
'use strict';
function makeFireworks(late) {
  const N = LITE ? 40 : touch ? 64 : 120, K = LITE ? 10 : touch ? 16 : 28, FAR = 900, calm = matchMedia('(prefers-reduced-motion: reduce)'), rnd = (a, b) => a + Math.random() * (b - a), pick = a => a[Math.floor(Math.random() * a.length)];
  const COL = [[1, .22, .16], [.3, 1, .35], [.35, .5, 1], [1, .78, .3], [1, .35, .85], [.75, .85, 1], [.7, .4, 1]].map(c => new THREE.Color(...c)), GOLD = new THREE.Color(1, .66, .26);
  // position: side of the streak, tail or head, number of the spark 0..1; the last one is the flash
  const g = new THREE.InstancedBufferGeometry(), p = [], ix = []; for (let i = 0; i < N; i++) { p.push(-1, 0, i / N, 1, 0, i / N, 1, 1, i / N, -1, 1, i / N); const k = i * 4; ix.push(k, k + 1, k + 2, k, k + 2, k + 3); } g.setAttribute('position', new THREE.Float32BufferAttribute(p, 3)); g.setIndex(ix); g.instanceCount = K;
  // aB = where it bursts and when it was lit, aL = where it was lit, seen from there, and how long it climbs, aC = colour and kind + a number of its own: 0 ball, 1 golden willow, 2 ring, 3 glitter
  const [aB, aL, aC] = ['aB', 'aL', 'aC'].map(k => { const a = new THREE.InstancedBufferAttribute(new Float32Array(K * 4), 4); g.setAttribute(k, a); return a; }); for (let i = 0; i < K; i++) aB.setW(i, -1e3);
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, uniforms: { uTime: GU.uTime, uCam: GU.uCam, uLd: GU.uLd, uLp2: GU.uLp2, uFog: GU.uFog, uFogE: GU.uFogE, uFogC: GU.uFogC, uV: { value: new THREE.Vector2(1, 1) }, uCalm: { value: 0 } }, vertexShader: `attribute vec4 aB,aL,aC;uniform float uTime,uCalm;uniform vec2 uV;uniform vec3 uCam;varying vec3 vC;varying vec2 vQ;varying float vA,vG;${VFOG}
    float h(float n){return fract(sin(n*91.7+fract(aC.w)*431.)*4375.5);}
    vec3 way(float u){return aB.xyz+aL.xyz*pow(1.-clamp(u,0.,1.),1.7);}
    vec3 dir(float i){float k=floor(aC.w),a=6.2832*h(i+.37),z=2.*h(i)-1.;if(k==2.){float t=fract(aC.w)*6.2832;vec3 x=vec3(cos(t),0.,sin(t)),y=normalize(vec3(-x.z*.5,1.,x.x*.5));return (x*cos(a)+y*sin(a))*(.95+.05*z);}
      return vec3(sqrt(1.-z*z)*vec2(cos(a),sin(a)),z).xzy*(k==0.?.88+.12*h(i+.71):.45+.55*h(i+.71));}
    vec3 at(float i,float t,float k){float d=k==1.?1.3:1.9,e=(1.-exp(-d*t))/d;return aB.xyz+dir(i)*e*d*(k==1.?23.:21.+13.*fract(aC.w*7.))-vec3(0.,(k==1.?4.5:3.2)*(t-e),0.);}
    void main(){float i=position.z,k=floor(aC.w),b=uTime-aB.w,t=b-aL.w,W=.2,life=k==1.?3.4:k==3.?2.6:1.9;vec3 A,B;vC=aC.rgb;vA=0.;vG=0.;vQ=vec2(position.x,position.y);A=B=aB.xyz;
      if(i>${((N - 1.5) / N).toFixed(4)}){vG=1.;vQ.y=position.y*2.-1.;vA=t>0.?.85*exp(-t*4.)*smoothstep(0.,.04+.2*uCalm,t)*(1.-.6*uCalm):0.;vC=mix(vC,vec3(1.),.4);}
      else if(t<0.){float e=i*aL.w,a=b-e,s=h(i);vC=vec3(1.,.7,.35);if(i<.02){B=way(b/aL.w);A=way((b-.05)/aL.w);vA=1.;}else if(a>0.&&a<.45){B=way(e/aL.w)+vec3(s-.5,-1.5*a,h(i+.5)-.5)*a*2.;A=B+vec3(0.,.35,0.);vA=.7*(1.-a/.45);W=.05;}}
      else{float l=life*(.75+.25*h(i+.2)),u=t/l;if(u<1.){B=at(i,t,k);A=at(i,max(t-(k==1.?.5:.2)*(1.-.5*u),0.),k);vA=pow(1.-u,k==1.?.6:.4)*smoothstep(0.,.03,t);vC=mix(vec3(1.,.97,.9),vC,smoothstep(0.,.22,t));if(k==3.&&u>.3){vC=vec3(1.,.95,.85);vA*=mix(step(.62,h(i+floor(t*14.+h(i)*9.)*.013)),.4,uCalm);}}}
      vec4 a=viewMatrix*vec4(A,1.),c=viewMatrix*vec4(B,1.);if(vA<=0.||a.z>-1.||c.z>-1.){vA=0.;gl_Position=vec4(2.,2.,2.,1.);return;}
      vA*=1.-.65*vfog(B-uCam,vec3(0.,1.,0.),vec3(0.)).a;/* they shine through the fog, more than they would */
      if(vG>.5){c.xy+=vQ*38.;gl_Position=projectionMatrix*c;return;}
      a=projectionMatrix*a;c=projectionMatrix*c;vec2 s=(c.xy/c.w-a.xy/a.w)*uV,f=length(s)>.01?normalize(s):vec2(0.,1.),n=vec2(-f.y,f.x);vec4 q=mix(a,c,position.y);
      float w=W*2.6*uV.y*projectionMatrix[1][1]/q.w,o=max(w,2.2*uV.y/540.+.9);vA*=max(.6,min(1.,w/o*1.6));q.xy+=(n*position.x+f*(position.y*2.-1.))*o/uV*q.w;gl_Position=q;}`,
    fragmentShader: LATE + `varying vec3 vC;varying vec2 vQ;varying float vA,vG;void main(){${LATED}if(vG>.5){float r=max(0.,1.-length(vQ));gl_FragColor=vec4(vC,vA*r*r);return;}float x=abs(vQ.x),c=smoothstep(.45,.1,x);gl_FragColor=vec4(mix(vC,vec3(1.),.4*c*vQ.y),vA*(c+.55*(1.-x)*(1.-x))*(.2+.8*vQ.y*vQ.y));}` });
  const M = new THREE.Mesh(g, m); M.frustumCulled = false; M.visible = false; late.add(M);
  const homes = world.houses.filter(h => inVill(h.x, h.z) && Math.hypot(h.dx - h.x, h.dz - h.z) < 30), queue = [], glow = new THREE.Color(); let n = 0, end = -1, rate = 0, ask = 0, up = 0, lit = -9, light = 0, told = false;
  // sounds with a place: loudness and dullness by distance, half as loud in a car
  const bang = ({ name, x, y, z, i, vol }, shut) => { if (!AC || !SOUND) return; const d = Math.hypot(x - camP.x, y - camP.y, z - camP.z), f = AC.createBiquadFilter(), q = SOUND.place(MIX).at(x, y, z); f.type = 'lowpass'; f.frequency.value = (shut ? .3 : 1) * 14000 / (1 + d / 110); f.connect(q.n); SOUND.play(name, f, { i, vol: vol * (1 - d / FAR) / (1 + d / 90) * (shut ? .5 : 1), rate: rnd(.88, 1.1) }); };
  // would a burst at this place be in the picture, and not behind a house? The houses are upright cylinders here, that is close enough
  const v = new THREE.Vector3(), seen = (X, Y, Z) => { v.set(X, Y, Z).project(cam); if (v.z > 1 || Math.abs(v.x) > .85 || v.y > .85 || v.y < -.5) return false; const dx = X - camP.x, dz = Z - camP.z, L = dx * dx + dz * dz; for (const h of world.houses) { const t = ((h.x - camP.x) * dx + (h.z - camP.z) * dz) / L; if (t > 0 && t < 1 && Math.hypot(camP.x + dx * t - h.x, camP.z + dz * t - h.z) < Math.max(h.w, h.d) * .6 && camP.y + (Y - camP.y) * t < H(h.x, h.z) + 9) return false; } return true; };
  const F = { on: true, seen, log: [], get light() { return light; }, get flying() { return T < end; },
    // rockets per second at a moment of the game
    rate(ms, h) { const D = BUSD(ms), k = (D.getUTCMonth() + 1) * 100 + D.getUTCDate(), t = h * 60; return k === 1231 ? t < 1080 ? 0 : t > 1430 ? .1 : .15 + .3 * ((t - 1080) / 350) ** 2 : k === 101 && t < 90 ? 4.5 * Math.exp(-Math.max(0, t - 12) / 17) : 0; },
    // one rocket from the street in front of a house, never right beside the player. Two of three are looked for where the player can see them burst, otherwise nearly all would be behind roofs or above the picture
    launch(at, kind = pick([0, 0, 0, 1, 2, 3])) {
      if (!at) { const look = Math.random() < .67; let near = FAR, k = 0; for (let i = 0; i < (look ? 80 : 8) && k < 4; i++) { const h = pick(homes), d = Math.hypot(h.dx - camP.x, h.dz - camP.z); if (d < 40 || d > FAR) continue; if (look ? seen(h.dx, H(h.dx, h.dz) + 64, h.dz) : d < 420) { k += look ? 1 : 4; if (d < near) { near = d; at = [h.dx, h.dz]; } } else if (!k) at = [h.dx, h.dz]; } } // the nearest of four if (!at) return;
      const [x, z] = at, y = surf(x, z) + .5, rise = rnd(1.1, 1.7), H1 = 34 * rise + rnd(8, 24), a = rnd(0, 6.28), s = rnd(2, 9), X = x + Math.sin(a) * s, Z = z + Math.cos(a) * s, Y = y + H1, c = kind === 1 ? GOLD : pick(COL), i = n++ % K;
      aB.setXYZW(i, X, Y, Z, T); aL.setXYZW(i, x - X, -H1, z - Z, rise); aC.setXYZW(i, c.r, c.g, c.b, kind + rnd(.01, .99)); aB.needsUpdate = aL.needsUpdate = aC.needsUpdate = true; end = Math.max(end, T + rise + 3.5);
      const d = Math.hypot(X - camP.x, Y - camP.y, Z - camP.z), late = d / 343; F.log.push({ t: T, x, z, X, Y, Z, rise, kind }); if (F.log.length > 200) F.log.shift();
      if (d < 260) queue.push({ t: T + Math.hypot(x - camP.x, z - camP.z) / 343, name: 'rocket', x, y: y + 15, z, vol: .35 }); if (d < FAR) queue.push({ t: T + rise + late, name: 'burst', x: X, y: Y, z: Z, vol: 1.1 }); if (kind === 3 && d < 500) queue.push({ t: T + rise + .7 + late, name: 'crackle', x: X, y: Y, z: Z, vol: .6 });
      queue.push({ t: T + rise, c, k: clamp(1.2 - d / 420, 0, 1) }); },
    update(dt, shut) {
      if (shot || !playing) { if (end > 0) { end = -1; queue.length = light = up = 0; for (let i = 0; i < K; i++) aB.setW(i, -1e3); aB.needsUpdate = true; } M.visible = false; return; } // camera flights look the same every time
      if ((ask -= dt) <= 0) { ask = 1; rate = F.on ? F.rate(simMs(), tod * 24) * (1 - .7 * GU.uRain.value) * (touch ? .7 : 1) : 0; } if (Math.random() < rate * dt) { F.launch(); if (!told && n) { told = true; say(tr('Silvester in Oberems! Schau nach oben: Über dem Dorf steigt Feuerwerk.'), 6, true); } } // the usual view shows little sky
      let heard = 0; for (let i = queue.length; i--;) if (queue[i].t <= T) { const q = queue.splice(i, 1)[0]; if (q.name) { if (heard++ < 2) bang(q, shut); } else if (q.k && !calm.matches && T - lit >= .5) { lit = T; up = q.k; glow.copy(q.c); } } // the light on the ground: soft, at most two in a second, none if the system asks for less motion
      if (up) { light = Math.min(up, light + dt * 7); if (light >= up) up = 0; } else light = light < .01 ? 0 : light * Math.exp(-dt / .4);
      if (M.visible = T < end) { R.getDrawingBufferSize(m.uniforms.uV.value); m.uniforms.uCalm.value = +calm.matches; } },
    shine(hemi) { const k = light * NIGHT_; if (k) { hemi.color.lerp(glow, .7 * k); hemi.intensity += .9 * k; } } };
  return F;
}
