// Picture finishing. For all: several pictures are averaged so that fine branches and fences do not flicker. full = effects of the highest level: ambient occlusion from the depth buffer, soft light bloom, on desktops mirrors in wet streets, blur by movement and distance.
'use strict';
// The eye gets used to the light: dark lanes and the forest come up, snow and bright walls go down. seen(l) = measured brightness at exposure 1, v = factor for the exposure
const EYE = { v: 1, to: 1, l: 0, night: 0, cut: true,
  seen(l) { this.l = l; const n = this.night; this.to = clamp(Math.pow(lerp(.21, .02, n) / Math.max(l, 1e-4), .4), .86, lerp(1.65, 1.3, n)); if (this.cut) { this.v = this.to; this.cut = false; } },
  step(dt, night) { this.night = night; this.v += (this.to - this.v) * (1 - Math.exp(-dt / (this.to > this.v ? 1.6 : .7))); return this.v; } };
// What is blurred, set by lens() in game.js before each picture. on = at all, dt = time since the last picture, 0 = no blur by movement. F = distance that is sharp, k = opening of the lens in the photo mode (radius of the blur far away, in picture heights; 0 = none).
// While playing (k = 0) it is only a hint: from = distance where the land begins to get soft, near = distance below which leaves in front of the camera are soft. The sky stays sharp then
// low = this picture is drawn coarser, because the camera turns so fast that the blur hides it. coarse = whether that is allowed: ?coarse=0 in the address switches it off, for comparing with the benchmark
const BLUR = { on: 0, dt: 0, F: 5, k: 0, from: 250, near: 0, low: false, coarse: !/[?&]coarse=0/.test(location.search) };
// Upscaling over time, on phones: the scene is drawn with k of the width and height of the canvas, and the averaging puts the fine picture together from many coarse ones, each shifted a little. res() in game.js sets k. ?upscale=0 and ?upscale=1 in the address switch it off and on anywhere, for comparing with the benchmark
const FINER = { on: /[?&]upscale=1/.test(location.search) || LOWEND && !/[?&]upscale=0/.test(location.search), k: 1 };
function makeFx(R, scene, cam, full, movers, late) {
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), S = new THREE.Scene(), C = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false; S.add(quad);
  const V = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', mat = (fs, un) => new THREE.ShaderMaterial({ vertexShader: V, fragmentShader: fs, uniforms: un, depthTest: false, depthWrite: false, toneMapped: false });
  // The flag makes Three.js apply tone mapping and sRGB inside the target, so all later steps work on the final picture.
  const rt = new THREE.WebGLRenderTarget(4, 4, { samples: LOWEND ? 0 : 4, type: THREE.HalfFloatType, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) }); rt.texture.colorSpace = THREE.SRGBColorSpace; rt.isXRRenderTarget = true;
  const o = { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }, ao = new THREE.WebGLRenderTarget(4, 4, o), b1 = new THREE.WebGLRenderTarget(4, 4, o), b2 = new THREE.WebGLRenderTarget(4, 4, o), hi = [0, 1].map(() => new THREE.WebGLRenderTarget(4, 4, { ...o, type: THREE.HalfFloatType })), lit = full && new THREE.WebGLRenderTarget(4, 4, { ...o, type: THREE.HalfFloatType });
  const U = { d: { value: rt.depthTexture }, t: { value: hi[0].texture }, a: { value: ao.texture }, b: { value: b2.texture }, px: { value: new THREE.Vector2() }, ap: { value: new THREE.Vector2() }, dp: { value: new THREE.Vector2() }, sc: { value: new THREE.Vector2(1, 1) }, P: { value: new THREE.Vector4() }, nf: { value: new THREE.Vector2() }, day: GU.uDay, uN: GU.uN, iv: { value: new THREE.Matrix4() }, wet: GU.uWet, fg: GU.uFog };
  // sc = the part of the target that is drawn: all, or less while the camera turns fast. px = one pixel of the depth in there, so it is larger then (dp). ap = one pixel of the ambient occlusion
  const Z = 'uniform sampler2D d;uniform vec2 px,nf,sc;uniform vec4 P;varying vec2 u;float dz(vec2 q){return texture2D(d,min(q*sc,sc-.5/vec2(textureSize(d,0)))).r;}float lz(vec2 q){float z=dz(q)*2.-1.;return 2.*nf.x*nf.y/(nf.y+nf.x-z*(nf.y-nf.x));}vec3 vp(vec2 q){q=(floor(q/px)+.5)*px;float z=lz(q);return vec3((q*2.-1.)*P.xy*z,-z);}';
  // Averaging: every picture is shifted by a part of a pixel and mixed into the last one, looked up where the same spot was then. mA[0] = way of the world, the others = moving things, found by their box (mL = into the box, lo and hi = its corners).
  // What does not fit the colours around it (uncovered ground) is pulled back to them, so nothing smears.
  const N = LOWEND ? 4 : 8, M4 = n => ({ value: Array.from({ length: n }, () => new THREE.Matrix4()) }), V3 = () => ({ value: Array.from({ length: N }, () => new THREE.Vector3()) }), T = { d: U.d, px: U.dp, sc: U.sc, fp: U.px, jo: { value: new THREE.Vector2() }, nf: U.nf, P: U.P, c: { value: (lit || rt).texture }, h: { value: null }, mA: M4(N + 1), mL: M4(N), lo: V3(), hi: V3(), n: { value: 0 }, rs: { value: 1 }, up: { value: 1 } };
  const mT = mat(Z + `uniform sampler2D c,h;uniform mat4 mA[${N + 1}],mL[${N}];uniform vec3 lo[${N}],hi[${N}];uniform int n;uniform float rs,up;uniform vec2 fp,jo;vec4 now(vec2 q){return texture2D(c,min((q+jo)*sc,sc-.5/vec2(textureSize(c,0))));}
    vec4 old(vec2 q){vec2 p=q/fp,b=floor(p-.5)+.5,f=p-b,w0=f*(-.5+f*(1.-.5*f)),w1=1.+f*f*(-2.5+1.5*f),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(-.5+.5*f),w=w1+w2,m=(b+w2/w)*fp,l=(b-1.)*fp,r=(b+2.)*fp;
      vec4 s=texture2D(h,m)*w.x*w.y+texture2D(h,vec2(m.x,l.y))*w.x*w0.y+texture2D(h,vec2(m.x,r.y))*w.x*w3.y+texture2D(h,vec2(l.x,m.y))*w0.x*w.y+texture2D(h,vec2(r.x,m.y))*w3.x*w.y;return max(s/(w.x*w.y+w.x*(w0.y+w3.y)+w.y*(w0.x+w3.x)),0.);}
    void main(){vec4 a=now(u);if(rs>.5){gl_FragColor=a;return;}
      vec4 s=vec4(0.),s2=vec4(0.);vec2 e=u,b=u;float zm=2.,wt=1.;
      /* upscaling: the nearest real pixel of the coarse picture counts, the more the closer it lies to this fine one */if(up<1.){vec2 p=(u+jo)/px,f=floor(p)+.5,d=(p-f)/up;wt=exp(-dot(d,d)*.9);b=f*px-jo;a=now(b);}
      for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){vec2 q=b+vec2(float(i),float(j))*px;vec4 k=now(q);s+=k;s2+=k*k;float z=dz(q);if(z<zm){zm=z;e=q;}}
      vec4 p=vec4(vp(e),1.);mat4 A=mA[0];for(int i=0;i<${N};i++){if(i>=n)break;vec3 l=(mL[i]*p).xyz;if(all(greaterThan(l,lo[i]))&&all(lessThan(l,hi[i]))){A=mA[i+1];break;}}
      vec4 k=A*p,k0=vec4((floor(e/px)+.5)*px,0.,0.);vec2 q=u+(k.xy/k.w*.5+.5-k0.xy);if(k.w<=0.||q.x<0.||q.x>1.||q.y<0.||q.y>1.){gl_FragColor=a;return;}
      s/=9.;float v=length((q-u)/px);vec4 g=sqrt(max(s2/9.-s*s,0.))*mix(1.9,1.1,min(v*.25,1.))+.004,o=old(q),D=o-s;vec3 r=abs(D.rgb/g.rgb);float m=max(r.x,max(r.y,r.z));if(m>1.)D.rgb/=m;D.a=clamp(D.a,-g.a,g.a);gl_FragColor=mix(s+D,a,mix(.08,.14,min(v*.1,1.))*wt);}`, T);
  const mPlain = mat('uniform sampler2D t;uniform vec2 px;varying vec2 u;void main(){vec3 c=texture2D(t,u).rgb,n=texture2D(t,u+vec2(px.x,0.)).rgb+texture2D(t,u-vec2(px.x,0.)).rgb+texture2D(t,u+vec2(0.,px.y)).rgb+texture2D(t,u-vec2(0.,px.y)).rgb;gl_FragColor=vec4(clamp(c+(c-n*.25)*.3,0.,1.),1.);}', { t: U.t, px: U.px });
  // How bright is the picture? 24 x 24 spots, the middle counts more, the sky less. The mean of the logarithm goes into one pixel that is fetched without waiting for the graphics card
  const me = new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }), mb = new Uint8Array(4); let busy = false;
  const mM = mat('uniform sampler2D t,d;uniform vec2 sc;void main(){float s=0.,w=0.;for(int i=0;i<24;i++)for(int j=0;j<24;j++){vec2 q=(vec2(float(i),float(j))+.5)/24.,e=(q-.5)*2.;float k=(1.-.35*dot(e,e))*(texture2D(d,q*sc).r>=1.?.25:1.);s+=log2(dot(pow(max(texture2D(t,q).rgb,0.),vec3(2.2)),vec3(.2126,.7152,.0722))+.0005)*k;w+=k;}float x=clamp(s/w/12.+1.,0.,.999)*255.;gl_FragColor=vec4(floor(x)/255.,fract(x),0.,1.);}', { t: U.t, d: U.d, sc: U.sc });
  const meter = () => { if (busy || fr % 10) return; busy = true; pass(mM, me); const e = R.toneMappingExposure; R.readRenderTargetPixelsAsync(me, 0, 0, 1, 1, mb).then(() => { busy = false; EYE.seen(2 ** (((mb[0] + mb[1] / 255) / 255 - 1) * 12) / e); }, () => { busy = false; }); };
  const vpM = new THREE.Matrix4(), vpO = new THREE.Matrix4(), I4 = new THREE.Matrix4(), J4 = new THREE.Matrix4(), at = new THREE.Vector3(), seen = new Map(), boxes = new Map(), hal = (i, b) => { let f = 1, r = 0; while (i) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r - .5; }; let fr = 0, cu = 0, fresh = true;
  const boxOf = g => { let b = boxes.get(g); if (!b) { b = new THREE.Box3(); I4.copy(g.matrixWorld).invert(); g.traverse(m => { if (m.isMesh) { m.geometry.boundingBox || m.geometry.computeBoundingBox(); b.union(m.geometry.boundingBox.clone().applyMatrix4(J4.multiplyMatrices(I4, m.matrixWorld))); } }); const y = b.min.y; b.expandByScalar(.25); b.min.y = y + .05; boxes.set(g, b); } return b; };
  // where the world and the nearest moving things were in the last picture
  const ways = () => {
    vpM.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); T.mA.value[0].multiplyMatrices(vpO, cam.matrixWorld); const L = [];
    for (const { g } of movers) { if (!g.visible || !g.parent) continue; const e = g.matrixWorld.elements, D = Math.hypot(e[12] - cam.position.x, e[13] - cam.position.y, e[14] - cam.position.z); if (D > 90) continue; let q = seen.get(g); if (!q) seen.set(g, q = { m: new THREE.Matrix4(), o: new THREE.Matrix4(), f: -9 }); q.o.copy(q.m); q.m.copy(g.matrixWorld); if (q.f === fr - 1 && !q.o.equals(q.m)) L.push([D, g, q]); q.f = fr; }
    L.sort((a, b) => a[0] - b[0]); T.n.value = Math.min(N, L.length); L.slice(0, N).forEach(([, g, q], i) => { const b = boxOf(g); T.mL.value[i].copy(q.m).invert().multiply(cam.matrixWorld); T.mA.value[i + 1].multiplyMatrices(vpO, q.o).multiply(T.mL.value[i]); T.lo.value[i].copy(b.min); T.hi.value[i].copy(b.max); }); vpO.copy(vpM);
  };
  // This buffer has half the size, so u lies on the edge between two pixels of the depth. c = the middle of one of them: without it, rounding made neighbours the same pixel, their distance 0 and the normal invalid, dark stripes on some phones
  const mAO = mat(Z + `uniform float fr;
    void main(){vec2 c=(floor(u/px)+.5)*px;float z=lz(c);if(z>150.){gl_FragColor=vec4(1.);return;}vec3 p=vp(c);
      vec3 l=p-vp(c-vec2(px.x,0.)),r=vp(c+vec2(px.x,0.))-p,b=p-vp(c-vec2(0.,px.y)),t=vp(c+vec2(0.,px.y))-p;
      vec3 n=normalize(cross(abs(l.z)<abs(r.z)?l:r,abs(b.z)<abs(t.z)?b:t));
      float s=0.,w=0.,an=(fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))+fr)*6.2832;
      for(int k=0;k<2;k++){float R=k==0?.45:1.7,rs=clamp(R/z/P.y*.5,px.y*1.5,.22);
        for(int i=0;i<8;i++){float f=(float(i)+.6)/8.,a=an+float(i)*2.39996+float(k);vec2 q=u+vec2(cos(a)*px.x/px.y,sin(a))*rs*f;vec3 v=vp(q)-p;float L=length(v)+1e-4;s+=max(dot(v/L,n)-.12-z*.0008,0.)*smoothstep(R*1.6,R*.3,L);w+=1.;}}
      gl_FragColor=vec4(mix(clamp(1.-s/w*2.3,0.,1.),1.,smoothstep(70.,150.,z)));}`, { d: U.d, px: U.dp, sc: U.sc, nf: U.nf, P: U.P, fr: GU.uFr });
  // The occlusion goes into the picture before the averaging: it comes from the depth, which is shifted in every picture, so afterwards it would tremble along all edges
  const mLit = full && mat(Z + `uniform sampler2D c,a;uniform vec2 ap;uniform vec4 fg;
    void main(){float z=lz(u),s=0.,w=0.;for(int i=-1;i<=2;i++)for(int j=-1;j<=2;j++){vec2 q=u+(vec2(float(i),float(j))-.5)*ap;float k=1./(.02+abs(lz(q)-z)/z*6.);s+=texture2D(a,q).r*k;w+=k;}
      vec4 k=texture2D(c,min(u*sc,sc-.5/vec2(textureSize(c,0))));gl_FragColor=vec4(k.rgb*mix(vec3(.26,.27,.36),vec3(1.),mix(1.,s/w,exp(-z*fg.x))),k.a);}`, { d: U.d, c: { value: rt.texture }, a: U.a, px: U.dp, ap: U.ap, sc: U.sc, nf: U.nf, P: U.P, fg: U.fg });
  const mB1 = mat('uniform sampler2D t;uniform vec2 px;varying vec2 u;void main(){vec3 c=vec3(0.);for(int i=0;i<4;i++){vec2 o=vec2(i<2?-1.:1.,mod(float(i),2.)*2.-1.)*px*2.;vec3 q=texture2D(t,u+o).rgb;c+=q*smoothstep(.8,1.,max(q.r,max(q.g,q.b)));}gl_FragColor=vec4(c*.25,1.);}', { t: U.t, px: U.px });
  const mB2 = mat('uniform sampler2D t;uniform vec2 px;varying vec2 u;void main(){vec3 c=vec3(0.);float w=0.;for(int i=0;i<20;i++){float f=float(i)+.5,a=f*2.39996,r=sqrt(f/20.);float k=1.-r*.8;c+=texture2D(t,u+vec2(cos(a)*px.x,sin(a)*px.y)*r*46.).rgb*k;w+=k;}gl_FragColor=vec4(c/w,1.);}', { t: { value: b1.texture }, px: U.px });
  const mOut = mat(Z.replace('uniform sampler2D d;', 'uniform sampler2D d,t,b,uN;uniform float day,wet;uniform mat4 iv;') + `
    void main(){vec3 c=texture2D(t,u).rgb;float z=lz(u);vec3 n=texture2D(t,u+vec2(px.x,0.)).rgb+texture2D(t,u-vec2(px.x,0.)).rgb+texture2D(t,u+vec2(0.,px.y)).rgb+texture2D(t,u-vec2(0.,px.y)).rgb;c=clamp(c+(c-n*.25)*.22,0.,1.);
${LOWEND ? '' : `      // wet streets mirror what stands around them: the alpha channel says how strongly, the ray is followed through the depth buffer
      if(wet>.01&&z<140.){float rf=1.-texture2D(t,u).a;if(rf>.015){vec3 p=vp(u),V=normalize(p),wp=(iv*vec4(p,1.)).xyz;vec2 e=(texture2D(uN,wp.xz*.16).rg-.5)*.05;vec3 r=reflect(V,normalize((vec4(normalize(vec3(e.x,1.,e.y)),0.)*iv).xyz));float jt=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),st=.22,l=.12+.2*jt;
        for(int i=0;i<30;i++){vec3 q=p+r*l;if(q.z>-.3)break;vec2 k=vec2(q.x/P.x,q.y/P.y)/-q.z*.5+.5;if(k.x<0.||k.x>1.||k.y<0.||k.y>1.)break;float g=-q.z-lz(k);if(g>.02&&g<st*1.6+.25){vec2 m=min(k,1.-k);c=mix(c,texture2D(t,k).rgb,min(rf*1.05,1.)*smoothstep(0.,.08,m.x)*smoothstep(0.,.1,m.y)*(1.-float(i)/34.));break;}st*=1.15;l+=st;}}}`}
      c+=texture2D(b,u).rgb*mix(.5,.13,day);
      float l=dot(c,vec3(.299,.587,.114));c=mix(vec3(l),c,1.05);c=mix(c,c*c*(3.-2.*c),.16);vec2 v=u-.5;c*=1.-dot(v,v)*.22;gl_FragColor=vec4(c,1.);}`, { d: U.d, t: U.t, b: U.b, px: U.px, sc: U.sc, nf: U.nf, P: U.P, day: U.day, uN: U.uN, iv: U.iv, wet: U.wet });
  // Blur in three steps. mV: how far each spot moved while the shutter was open (rg, the same way back as in the averaging), radius of its blur in picture heights (b), distance (a). mD: blur by distance, both in half the size, because nobody sees that in a blur.
  // mEnd puts them together in full size and draws the movement. Things that are sharp or stand still keep out of the blur behind them. The noise is the same in every picture, otherwise the photo mode would flicker
  const near = { ...o, type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter }, fin = full && new THREE.WebGLRenderTarget(4, 4, o), mv = full && new THREE.WebGLRenderTarget(4, 4, near), bl = full && new THREE.WebGLRenderTarget(4, 4, o), B = full && { t: { value: fin.texture }, m: { value: mv.texture }, g: { value: bl.texture }, px: U.px, sh: { value: 0 }, ln: { value: new THREE.Vector4() } };
  const COC = 'uniform vec4 ln;float coc(float z,float raw){if(ln.y>0.)return min(ln.y*abs(z-ln.x)/z,.03);return raw>=1.?0.:max(.0017*smoothstep(ln.z,ln.z*3.5,z),.006*(1.-smoothstep(ln.w*.3,ln.w+1e-3,z)));}', IGN = 'fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))';
  const mV = full && mat(Z + COC + `uniform mat4 mA[${N + 1}],mL[${N}];uniform vec3 lo[${N}],hi[${N}];uniform int n;uniform float sh;
    void main(){vec2 c=(floor(u/px)+.5)*px,v=vec2(0.);float z=lz(c);if(sh>0.){vec4 p=vec4(vp(c),1.);mat4 A=mA[0];for(int i=0;i<${N};i++){if(i>=n)break;vec3 l=(mL[i]*p).xyz;if(all(greaterThan(l,lo[i]))&&all(lessThan(l,hi[i]))){A=mA[i+1];break;}}
      vec4 k=A*p;if(k.w>0.){v=(k.xy/k.w*.5+.5-c)*sh;v*=min(1.,.03/max(length(v*vec2(1.,px.x/px.y)),1e-6));}}
      gl_FragColor=vec4(v,coc(z,dz(c)),min(z,6e4));}`, { d: U.d, px: U.dp, sc: U.sc, nf: U.nf, P: U.P, mA: T.mA, mL: T.mL, lo: T.lo, hi: T.hi, n: T.n, sh: B.sh, ln: B.ln });
  const mD = full && mat(`uniform sampler2D t,m;uniform vec2 px;uniform vec4 ln;varying vec2 u;
    void main(){vec4 a=texture2D(m,u);vec2 s=vec2(px.x/px.y,1.);float own=a.b,r=own,an=${IGN}*6.2832;
      for(int i=0;i<8;i++){float f=float(i)*.7854+an;vec4 q=texture2D(m,u+vec2(cos(f),sin(f))*s*(mod(float(i),2.)<.5?.004:.018));if(q.a<a.a*.9)r=max(r,q.b);}
      if(r<px.y*.4){gl_FragColor=vec4(texture2D(t,u).rgb,0.);return;}
      vec3 c=texture2D(t,u).rgb;float w=1.,fr=0.,n=ln.y>0.?64.:20.;
      for(int i=0;i<64;i++){float f=float(i)+.5,g=f*2.39996+an,R=sqrt(f/n)*r;if(f>n)break;vec2 q=u+vec2(cos(g),sin(g))*s*R;vec4 b=texture2D(m,q);float cs=b.a>a.a*1.02?min(b.b,own):b.b,k=smoothstep(R-px.y*1.5,R+px.y*.5,cs)*step(px.y*.3,b.b);
        vec3 e=texture2D(t,q).rgb;fr+=b.a<a.a*.9?k:0.;k*=1.+2.*pow(max(e.r,max(e.g,e.b)),6.);c+=e*k;w+=k;}
      gl_FragColor=vec4(c/w,max(smoothstep(px.y*.4,px.y*1.5,own),min(fr/n*2.,1.)));}`, B);
  const mEnd = full && mat(`uniform sampler2D t,m,g;uniform vec2 px;varying vec2 u;vec3 at(vec2 q){vec4 b=texture2D(g,q);return mix(texture2D(t,q).rgb,b.rgb,b.a);}
    void main(){vec4 a=texture2D(m,u),b=(texture2D(g,u+px)+texture2D(g,u-px)+texture2D(g,u+vec2(px.x,-px.y))+texture2D(g,u+vec2(-px.x,px.y)))*.25;/* smooths the noise */vec3 c=mix(texture2D(t,u).rgb,b.rgb,b.a);float l=length(a.rg/px);if(l>1.){float w=1.,j=${IGN};
        for(int i=0;i<12;i++){vec2 q=u+a.rg*((float(i)+j)/12.-.5);if(q.x<0.||q.x>1.||q.y<0.||q.y>1.)continue;vec4 b=texture2D(m,q);float k=b.a<a.a*.95?smoothstep(.3,.8,length(b.rg/px)/l):1.;c+=at(q)*k;w+=k;}c/=w;}
      gl_FragColor=vec4(c,1.);}`, B);
  let w = 0, h = 0, W = 0, X = 0, aa = true; /* w, h = the canvas, W, X = the target of the scene, smaller while upscaling */ const v = new THREE.Vector2(), pass = (m, t) => { quad.material = m; R.setRenderTarget(t); R.render(S, C); };
  // How fast the middle of the picture moves, in half pictures per second. Only the middle counts: when driving straight on the edges are blurred, but where one looks it is sharp
  const mid = new THREE.Vector3(), speed = () => { if (!BLUR.dt) return 0; cam.updateMatrixWorld(); mid.set(0, 0, -15).applyMatrix4(cam.matrixWorld).applyMatrix4(vpO); return Math.hypot(mid.x, mid.y) / BLUR.dt; };
  const draw = () => {
    R.getDrawingBufferSize(v); const W2 = Math.round(v.x * FINER.k), X2 = Math.round(v.y * FINER.k); if (v.x !== w || v.y !== h || W2 !== W || X2 !== X) { w = v.x; h = v.y; W = W2; X = X2; if (!LOWEND) rt.samples = !aa ? 0 : W * X > 3.5e6 ? 2 : 4; /* fine pixels need less, and four samples of each cost a graphics chip without memory of its own a lot */ rt.setSize(W, X); if (lit) lit.setSize(W, X); hi.forEach(q => q.setSize(w, h)); fresh = true; ao.setSize(W >> 1, X >> 1); U.ap.value.set(2 / W, 2 / X); b1.setSize(w >> 2, h >> 2); b2.setSize(w >> 2, h >> 2); U.px.value.set(1 / w, 1 / h); }
    U.nf.value.set(cam.near, cam.far); const t = Math.tan(cam.fov * Math.PI / 360); U.P.value.set(t * cam.aspect, t, 0, 0); U.iv.value.copy(cam.matrixWorld);
    if (at.distanceTo(cam.position) > 15) { fresh = true; EYE.cut = true; } at.copy(cam.position); fr++; BLUR.low = !!full && !!BLUR.on && BLUR.coarse && !fresh && speed() > (BLUR.low ? .7 : 1.2);
    const rw = BLUR.low ? Math.round(W * .7) : W, rh = BLUR.low ? Math.round(X * .7) : X; /* only a part of the target is used, a new size would stop the game for a moment */ rt.viewport.set(0, 0, rw, rh); rt.scissor.set(0, 0, rw, rh); rt.scissorTest = BLUR.low; U.sc.value.set(rw / W, rh / X); const up = T.up.value = FINER.k < 1 ? rw / w : 1, turns = up < 1 ? Math.min(32, Math.ceil(8 / up / up)) : 8; /* finer pictures need more places within a pixel */ GU.uBi.value = Math.log2(up); /* materials as fine as in the picture that comes out */ U.dp.value.set(1 / rw, 1 / rh);
    const k = fresh ? 0 : fr % turns + 1; GU.uFr.value = k * .618 % 1; const E = cam.projectionMatrix.elements, e8 = E[8], e9 = E[9]; if (k) { E[8] += hal(k, 2) * 2 / rw; E[9] += hal(k, 3) * 2 / rh; } if (BLUR.low || up < 1) T.jo.value.set(-hal(k, 2) / rw, -hal(k, 3) / rh); else T.jo.value.set(0, 0);
    R.setRenderTarget(rt); R.render(scene, cam); E[8] = e8; E[9] = e9; const sm = R.shadowMap.needsUpdate; ways(); const cut = fresh; T.rs.value = fresh ? 1 : 0; fresh = false; if (lit) { lit.viewport.set(0, 0, rw, rh); pass(mAO, ao); pass(mLit, lit); } T.h.value = hi[cu].texture; cu ^= 1; pass(mT, hi[cu]); U.t.value = hi[cu].texture; meter();
    if (full) { pass(mB1, b1); pass(mB2, b2); if (BLUR.on) {
      if (fin.width !== w || fin.height !== h) { fin.setSize(w, h); mv.setSize(w >> 1, h >> 1); bl.setSize(w >> 1, h >> 1); }
      B.sh.value = cut || !BLUR.dt ? 0 : Math.min(1, .01 / BLUR.dt); /* the shutter is open for a hundredth of a second at any frame rate */ B.ln.value.set(BLUR.F, BLUR.k, BLUR.from, BLUR.near); pass(mOut, fin); pass(mV, mv); pass(mD, bl); pass(mEnd, null); } else pass(mOut, null); } else pass(mPlain, null);
    // rain and snow come last: they are too fast to be averaged. The canvas has no depth here, so they compare with the depth of the picture
    GU.uLd.value = rt.depthTexture; GU.uLp2.value.set(1 / w * U.sc.value.x, 1 / h * U.sc.value.y, 1); R.autoClear = false; R.render(late, cam); R.autoClear = true; GU.uLp2.value.z = 0; R.shadowMap.needsUpdate = sm;
  };
  draw.reset = () => { fresh = true; }; draw.msaa = on => { if (on !== aa) { aa = on; w = 0; rt.dispose(); /* the same size alone would keep the old memory */ } }; /* for the benchmark: several samples per pixel or not */ return draw;
}
