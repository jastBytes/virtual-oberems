// Desktop picture finishing: ambient occlusion from the depth buffer, soft light bloom, sharpening.
'use strict';
function makeFx(R, scene, cam) {
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), S = new THREE.Scene(), C = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); quad.frustumCulled = false; S.add(quad);
  const V = 'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}', mat = (fs, un) => new THREE.ShaderMaterial({ vertexShader: V, fragmentShader: fs, uniforms: un, depthTest: false, depthWrite: false, toneMapped: false });
  // The flag makes Three.js apply tone mapping and sRGB inside the target, so all later steps work on the final picture.
  const rt = new THREE.WebGLRenderTarget(4, 4, { samples: 4, type: THREE.HalfFloatType, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) }); rt.texture.colorSpace = THREE.SRGBColorSpace; rt.isXRRenderTarget = true;
  const o = { minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false }, ao = new THREE.WebGLRenderTarget(4, 4, o), b1 = new THREE.WebGLRenderTarget(4, 4, o), b2 = new THREE.WebGLRenderTarget(4, 4, o);
  const U = { d: { value: rt.depthTexture }, t: { value: rt.texture }, a: { value: ao.texture }, b: { value: b2.texture }, px: { value: new THREE.Vector2() }, P: { value: new THREE.Vector4() }, nf: { value: new THREE.Vector2() }, day: GU.uDay, uN: GU.uN, iv: { value: new THREE.Matrix4() }, wet: GU.uWet };
  const Z = 'uniform sampler2D d;uniform vec2 px,nf;uniform vec4 P;varying vec2 u;float lz(vec2 q){float z=texture2D(d,q).r*2.-1.;return 2.*nf.x*nf.y/(nf.y+nf.x-z*(nf.y-nf.x));}vec3 vp(vec2 q){q=(floor(q/px)+.5)*px;float z=lz(q);return vec3((q*2.-1.)*P.xy*z,-z);}';
  const mAO = mat(Z + `
    void main(){float z=lz(u);if(z>150.){gl_FragColor=vec4(1.);return;}vec3 p=vp(u);
      vec3 l=p-vp(u-vec2(px.x,0.)),r=vp(u+vec2(px.x,0.))-p,b=p-vp(u-vec2(0.,px.y)),t=vp(u+vec2(0.,px.y))-p;
      vec3 n=normalize(cross(abs(l.z)<abs(r.z)?l:r,abs(b.z)<abs(t.z)?b:t));
      float s=0.,w=0.,an=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*6.2832;
      for(int k=0;k<2;k++){float R=k==0?.45:1.7,rs=clamp(R/z/P.y*.5,px.y*1.5,.22);
        for(int i=0;i<8;i++){float f=(float(i)+.6)/8.,a=an+float(i)*2.39996+float(k);vec2 q=u+vec2(cos(a)*px.x/px.y,sin(a))*rs*f;vec3 v=vp(q)-p;float L=length(v)+1e-4;s+=max(dot(v/L,n)-.12-z*.0008,0.)*smoothstep(R*1.6,R*.3,L);w+=1.;}}
      gl_FragColor=vec4(mix(clamp(1.-s/w*2.3,0.,1.),1.,smoothstep(70.,150.,z)));}`, { d: U.d, px: U.px, nf: U.nf, P: U.P });
  const mB1 = mat('uniform sampler2D t;uniform vec2 px;varying vec2 u;void main(){vec3 c=vec3(0.);for(int i=0;i<4;i++){vec2 o=vec2(i<2?-1.:1.,mod(float(i),2.)*2.-1.)*px*2.;vec3 q=texture2D(t,u+o).rgb;c+=q*smoothstep(.8,1.,max(q.r,max(q.g,q.b)));}gl_FragColor=vec4(c*.25,1.);}', { t: U.t, px: U.px });
  const mB2 = mat('uniform sampler2D t;uniform vec2 px;varying vec2 u;void main(){vec3 c=vec3(0.);float w=0.;for(int i=0;i<20;i++){float f=float(i)+.5,a=f*2.39996,r=sqrt(f/20.);float k=1.-r*.8;c+=texture2D(t,u+vec2(cos(a)*px.x,sin(a)*px.y)*r*46.).rgb*k;w+=k;}gl_FragColor=vec4(c/w,1.);}', { t: { value: b1.texture }, px: U.px });
  const mOut = mat(Z.replace('uniform sampler2D d;', 'uniform sampler2D d,t,a,b,uN;uniform float day,wet;uniform mat4 iv;') + `
    void main(){vec3 c=texture2D(t,u).rgb;float z=lz(u),s=0.,w=0.;for(int i=-1;i<=2;i++)for(int j=-1;j<=2;j++){vec2 q=u+(vec2(float(i),float(j))-.5)*px*2.;float k=1./(.02+abs(lz(q)-z)/z*6.);s+=texture2D(a,q).r*k;w+=k;}
      float o=s/w;vec3 n=texture2D(t,u+vec2(px.x,0.)).rgb+texture2D(t,u-vec2(px.x,0.)).rgb+texture2D(t,u+vec2(0.,px.y)).rgb+texture2D(t,u-vec2(0.,px.y)).rgb;c=clamp(c+(c-n*.25)*.22,0.,1.);
      // wet streets mirror what stands around them: the alpha channel says how strongly, the ray is followed through the depth buffer
      if(wet>.01&&z<140.){float rf=1.-texture2D(t,u).a;if(rf>.015){vec3 p=vp(u),V=normalize(p),wp=(iv*vec4(p,1.)).xyz;vec2 e=(texture2D(uN,wp.xz*.16).rg-.5)*.05;vec3 r=reflect(V,normalize((vec4(normalize(vec3(e.x,1.,e.y)),0.)*iv).xyz));float jt=fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715)))),st=.22,l=.12+.2*jt;
        for(int i=0;i<30;i++){vec3 q=p+r*l;if(q.z>-.3)break;vec2 k=vec2(q.x/P.x,q.y/P.y)/-q.z*.5+.5;if(k.x<0.||k.x>1.||k.y<0.||k.y>1.)break;float g=-q.z-lz(k);if(g>.02&&g<st*1.6+.25){vec2 m=min(k,1.-k);c=mix(c,texture2D(t,k).rgb,min(rf*1.05,1.)*smoothstep(0.,.08,m.x)*smoothstep(0.,.1,m.y)*(1.-float(i)/34.));break;}st*=1.15;l+=st;}}}
      c*=mix(vec3(.26,.27,.36),vec3(1.),o);c+=texture2D(b,u).rgb*mix(.5,.13,day);
      float l=dot(c,vec3(.299,.587,.114));c=mix(vec3(l),c,1.05);c=mix(c,c*c*(3.-2.*c),.16);vec2 v=u-.5;c*=1.-dot(v,v)*.22;gl_FragColor=vec4(c,1.);}`, { d: U.d, t: U.t, a: U.a, b: U.b, px: U.px, nf: U.nf, P: U.P, day: U.day, uN: U.uN, iv: U.iv, wet: U.wet });
  let w = 0, h = 0; const v = new THREE.Vector2(), pass = (m, t) => { quad.material = m; R.setRenderTarget(t); R.render(S, C); };
  return () => {
    R.getDrawingBufferSize(v); if (v.x !== w || v.y !== h) { w = v.x; h = v.y; rt.setSize(w, h); ao.setSize(w >> 1, h >> 1); b1.setSize(w >> 2, h >> 2); b2.setSize(w >> 2, h >> 2); U.px.value.set(1 / w, 1 / h); }
    U.nf.value.set(cam.near, cam.far); const t = Math.tan(cam.fov * Math.PI / 360); U.P.value.set(t * cam.aspect, t, 0, 0); U.iv.value.copy(cam.matrixWorld);
    R.setRenderTarget(rt); R.render(scene, cam); const sm = R.shadowMap.needsUpdate; pass(mAO, ao); pass(mB1, b1); pass(mB2, b2); pass(mOut, null); R.shadowMap.needsUpdate = sm;
  };
}
