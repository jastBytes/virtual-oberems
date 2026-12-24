// Bake palette textures into vertex colours, drop weapons and unused animations, pack everything as base64 JSON.
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS} from '@gltf-transform/extensions';import {prune,dedup,resample,quantize} from '@gltf-transform/functions';import sharp from 'sharp';import fs from 'fs';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS),out={};
const KEEP=/^(Idle|Walking_A|Running_A|Jump_Idle)$/,DROP=/Axe|Sword|Shield|Mug|Hat|Cape|Helmet|Spellbook|Wand|Staff|Knife|Crossbow|Throwable/;
for(const [n,k] of [['Rogue','rogue'],['Mage','mage'],['Barbarian','barb'],['car_hatchback','hatch'],['car_sedan','sedan'],['car_stationwagon','wagon'],['tree_pine_orange_large','pineL'],['tree_pine_yellow_medium','pineM']]){
 const d=await io.read(`glb/${n}.glb`),R=d.getRoot();
 for(const a of R.listAnimations()) if(!KEEP.test(a.getName())){ a.listChannels().forEach(c=>c.dispose()); a.listSamplers().forEach(c=>c.dispose()); a.dispose(); }
 for(const o of R.listNodes()) if(o.getMesh()&&DROP.test(o.getName())) o.dispose();
 for(const m of R.listMeshes()) for(const p of m.listPrimitives()){ const mat=p.getMaterial(),t=mat&&mat.getBaseColorTexture(),uv=p.getAttribute('TEXCOORD_0'),N=p.getAttribute('POSITION').getCount(),C=new Uint16Array(N*3).fill(65535);
  if(t&&uv){ t._px??=await sharp(Buffer.from(t.getImage())).removeAlpha().raw().toBuffer({resolveWithObject:true}); const {data,info}=t._px; for(let i=0;i<N;i++){ const e=uv.getElement(i,[]),x=Math.min(info.width-1,Math.max(0,Math.floor((e[0]%1+1)%1*info.width))),y=Math.min(info.height-1,Math.max(0,Math.floor((e[1]%1+1)%1*info.height))),q=(y*info.width+x)*info.channels; for(let c=0;c<3;c++){ const s=data[q+c]/255; C[i*3+c]=Math.round((s<=.04045?s/12.92:((s+.055)/1.055)**2.4)*65535); } } }
  p.setAttribute('COLOR_0',d.createAccessor().setType('VEC3').setArray(C).setNormalized(true)); p.setAttribute('TEXCOORD_0',null);  }
 for(const mat of R.listMaterials()) mat.setBaseColorTexture(null).setBaseColorFactor([1,1,1,1]);
 await d.transform(resample(),prune(),dedup(),quantize({quantizePosition:14,quantizeNormal:8,quantizeColor:16}));
 const b=await io.writeBinary(d); out[k]=Buffer.from(b).toString('base64'); console.log(k,b.length,R.listAnimations().map(a=>a.getName()).join(),R.listNodes().filter(o=>o.getMesh()).length);
}
fs.writeFileSync('models.json',JSON.stringify(out)); console.log('total',fs.statSync('models.json').size);
