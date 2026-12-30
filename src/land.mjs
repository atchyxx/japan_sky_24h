// 海岸線(world-atlas 10m)を表示範囲に切り出す: node land.mjs <node_modulesのあるフォルダー>
import {createRequire} from 'module';import fs from 'fs';import path from 'path';import {fileURLToPath} from 'url';
const dep=path.resolve(process.argv[2]),rq=createRequire(dep+'/'),tj=rq('topojson-client'),w=rq('world-atlas/countries-10m.json');
const B=[116,18,157,52],here=path.dirname(fileURLToPath(import.meta.url));
// Sutherland-Hodgman で矩形に切り取る
function clip(r){for(const [ax,v,s] of [[0,B[0],1],[1,B[1],1],[0,B[2],-1],[1,B[3],-1]]){const o=[];for(let i=0;i<r.length;i++){const a=r[i],b=r[(i+1)%r.length],ia=(a[ax]-v)*s>=0,ib=(b[ax]-v)*s>=0;if(ia)o.push(a);if(ia!==ib){const t=(v-a[ax])/(b[ax]-a[ax]);o.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t])}}r=o;if(!r.length)break}return r}
const area=r=>Math.abs(r.reduce((s,a,i)=>{const b=r[(i+1)%r.length];return s+a[0]*b[1]-b[0]*a[1]},0)/2);
const out=[];for(const g of w.objects.countries.geometries){const f=tj.feature(w,g),jp=g.properties.name==='Japan'?1:0,ps=f.geometry?.type==='Polygon'?[f.geometry.coordinates]:f.geometry?.coordinates||[];
 for(const p of ps){let r=clip(p[0].slice(0,-1));if(r.length<3||area(r)<(jp?.0002:.01))continue;const q=[];for(const a of r){const b=[+a[0].toFixed(3),+a[1].toFixed(3)],l=q.at(-1);if(!l||Math.hypot(b[0]-l[0],b[1]-l[1])>(jp?.012:.05))q.push(b)}if(q.length>2)out.push({jp,p:q.flat()})}}
fs.writeFileSync(here+'/../data/land.json',JSON.stringify(out));console.log(out.length,out.filter(o=>o.jp).length,fs.statSync(here+'/../data/land.json').size);
