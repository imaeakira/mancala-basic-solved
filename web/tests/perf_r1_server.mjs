// Three local origins with real 307 -> 302 -> 206 redirects and CORS.
// Invoked by measure_perf_r1_browser.py. Never deploy this test server.
import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {resolve,extname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {makeFixture} from './perf_r1_support.mjs';

const ROOT=fileURLToPath(new URL('../',import.meta.url)),hopMs=Number(process.argv[2]??100),indexBundle=process.argv.includes('--index-bundle'),fixture=await makeFixture({games:2,maxPlies:80});
const pause=ms=>new Promise(r=>setTimeout(r,ms)),servers=[];
let records=[];
const cors={'Access-Control-Allow-Origin':'*','Access-Control-Expose-Headers':'Content-Range,RateLimit,Content-Length','Access-Control-Allow-Headers':'Range','Access-Control-Allow-Methods':'GET, OPTIONS','Cache-Control':'no-store'};
function send(res,status,body=Buffer.alloc(0),headers={}){res.writeHead(status,{...cors,'Content-Length':String(body.length),...headers});res.end(body);}
async function serve(handler){const server=http.createServer((req,res)=>{Promise.resolve(handler(req,res)).catch(e=>send(res,500,Buffer.from(String(e))));});await new Promise(r=>server.listen(0,'127.0.0.1',r));servers.push(server);return `http://127.0.0.1:${server.address().port}`;}
const cdn=await serve(async(req,res)=>{
  if(req.method==='OPTIONS')return send(res,200);
  const pathname=new URL(req.url,'http://local').pathname,real=pathname.startsWith('/real/');
  const path=pathname.replace(/^\/(?:real\/)?(?:v2|data)\//,'');
  await pause(hopMs);
  let f;try{if(real){const bytes=await readFile(resolve(ROOT,'site/early/v2',path));f={length:bytes.length,slice:(lo,hi)=>bytes.subarray(lo,hi)};}else f=await fixture.get(path);}catch{return send(res,404);}
  const match=req.headers.range&&/^bytes=(\d+)-(\d+)$/.exec(req.headers.range),lo=match?+match[1]:0,hi=match?+match[2]+1:f.length;
  if(lo<0||hi>f.length||hi<=lo||hi-lo>8*1024*1024)return send(res,416);
  const body=f.slice(lo,hi);records.push({phase:'cdn',path,range:req.headers.range||null,bytes:body.length});
  send(res,match?206:200,body,match?{'Content-Range':`bytes ${lo}-${hi-1}/${f.length}`}:{'Content-Type':path.endsWith('.json')?'application/json':'application/octet-stream'});
});
const remote=await serve(async(req,res)=>{
  if(req.method==='OPTIONS')return send(res,200);
  const path=new URL(req.url,'http://local').pathname;
  await pause(hopMs);
  if(path.startsWith('/api/resolve-cache/')){
    const tail=path.replace(/^\/api\/resolve-cache\/[^/]+\//,'');records.push({phase:'cache',path,bytes:0});return send(res,302,undefined,{Location:cdn+'/'+tail});
  }
  const tail=path.replace(/^\/datasets\/test\/perf-(?:r1|real)\/resolve\/[^/]+\//,'');
  records.push({phase:'resolve',path,bytes:0});send(res,307,undefined,{Location:remote+'/api/resolve-cache/'+'9'.repeat(40)+'/'+(path.includes('/perf-real/')?'real/':'')+tail});
});
const dataBase=remote+'/datasets/test/perf-r1/resolve/'+'9'.repeat(40);
const actualBase=remote+'/datasets/test/perf-real/resolve/'+'9'.repeat(40);
const mime={'.mjs':'text/javascript','.js':'text/javascript','.html':'text/html','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png'};
const pages=await serve(async(req,res)=>{
  const pathname=new URL(req.url,'http://local').pathname;
  if(pathname==='/__stats')return send(res,200,Buffer.from(JSON.stringify(records)),{'Content-Type':'application/json'});
  if(pathname==='/__reset'){records=[];return send(res,200);}
  if(pathname==='/__boards')return send(res,200,Buffer.from(JSON.stringify(fixture.boards)),{'Content-Type':'application/json'});
  if(pathname==='/blank.html')return send(res,200,Buffer.from('<!doctype html><title>Performance fixture</title>'),{'Content-Type':'text/html'});
  const match=/^\/(before|after)\/(.*)$/.exec(pathname);if(!match)return send(res,404);
  const [,variant,part]=match,rel=part||'index.html',file=resolve(ROOT,'site',rel);
  if(!file.startsWith(resolve(ROOT,'site')+'/'))return send(res,403);
  let body;
  try{
    if(indexBundle&&variant==='after'&&rel.startsWith('indexes/')){
      const target=rel.slice('indexes/'.length);if(!target.endsWith('.idx')&&target!=='manifest.json')return send(res,404);
      const f=await fixture.get(target);body=f.slice(0,f.length);
    }else if(variant==='before'&&(rel==='data.mjs'||rel==='ai.mjs')){
      body=Buffer.from((await readFile(resolve(ROOT,'tests/fixtures/perf_r1',rel.replace('.mjs','_before.mjs')),'utf8')).replaceAll('../../../site/model.mjs','./model.mjs'));
    }else if(rel==='config.mjs'){
      let config=await readFile(resolve(ROOT,'site/config.mjs'),'utf8');
      config=config.replace(/export const DATA_BASE\s*=\s*[^;]+;/,`export const DATA_BASE=${JSON.stringify(dataBase)};`);
      config=config.replace(/export const DATA_FOLDER\s*=\s*[^;]+;/,"export const DATA_FOLDER='v2';");
      // Synthetic high-layer values must never use the actual opening bundle.
      config=config.replace(/export const FALLBACK_SPARSE_MIN\s*=\s*[^;]+;/,"export const FALLBACK_SPARSE_MIN=49;");
      if(indexBundle&&variant==='after'){
        config=config.replace(/export const INDEX_BASE\s*=\s*[^;]+;/,"export const INDEX_BASE='./indexes/';");
        config=config.replace(/export const INDEX_SOURCE\s*=\s*[^;]+;/,`export const INDEX_SOURCE=${JSON.stringify(dataBase+'/v2/')};`);
      }
      body=Buffer.from(config);
    }else body=await readFile(file);
  }catch{return send(res,404);}
  const range=req.headers.range&&/^bytes=(\d+)-(\d+)$/.exec(req.headers.range);
  if(range){const lo=+range[1],hi=+range[2]+1;if(lo<0||hi>body.length||hi<=lo)return send(res,416);return send(res,206,body.subarray(lo,hi),{'Content-Range':`bytes ${lo}-${hi-1}/${body.length}`});}
  send(res,200,body,{'Content-Type':mime[extname(rel)]||'application/octet-stream'});
});
console.log(JSON.stringify({pages,remote,dataBase,actualBase,cdn,hop_ms:hopMs,index_bundle:indexBundle}));
for(const signal of ['SIGTERM','SIGINT'])process.on(signal,()=>{for(const s of servers)s.close();setTimeout(()=>process.exit(0),100).unref();});
