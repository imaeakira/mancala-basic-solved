(()=>{/* claude.ai の写しだけの読み替え：表の .dat・.idx は、玉10こ以下は tables.json、11こ以上は玉の数ごとの tables_nXX.json（1行に1ファイル・base64）から、要る時だけ読んで返す。Range には 206 と Content-Range で答える。まとめ方は ops/make_artifact_copy.py の bundle_name と同じ。 */
const orig=window.fetch.bind(window),bins=new Map(),bundles=new Map();
const bundleName=p=>+p.slice(1,3)<=10?'tables.json':'tables_n'+p.slice(1,3)+'.json';
const load=name=>{if(!bundles.has(name))bundles.set(name,orig(new URL('data/v2/'+name,document.baseURI)).then(r=>{if(!r.ok)throw Error(name+' HTTP '+r.status);return r.json()}).then(rows=>{const m=new Map();for(const x of rows)m.set(x.p,x.b);return m}).catch(e=>{bundles.delete(name);throw e}));return bundles.get(name)};
const bytes=(m,p)=>{if(!bins.has(p)){const s=m.get(p);if(s==null)return null;bins.set(p,Uint8Array.from(atob(s),c=>c.charCodeAt(0)))}return bins.get(p)};
window.fetch=async(input,init={})=>{
  const raw=typeof input==='string'?input:input instanceof URL?input.href:input.url;
  const url=new URL(raw,document.baseURI),hit=url.pathname.match(/\/data\/v2\/(n\d\d\/A\d\d_B\d\d\.(?:dat|idx))$/);
  if(!hit)return orig(input,init);
  const bin=bytes(await load(bundleName(hit[1])),hit[1]);if(!bin)return new Response('',{status:404});
  const range=new Headers(init.headers||{}).get('Range'),m=range&&/^bytes=(\d+)-(\d+)$/.exec(range);
  if(range&&!m)return new Response('',{status:416,headers:{'Content-Range':'bytes */'+bin.length}});
  if(m){const lo=+m[1],hi=+m[2];if(lo>hi||hi>=bin.length)return new Response('',{status:416,headers:{'Content-Range':'bytes */'+bin.length}});
    return new Response(bin.slice(lo,hi+1),{status:206,headers:{'Content-Range':`bytes ${lo}-${hi}/${bin.length}`,'Content-Type':'application/octet-stream'}})}
  return new Response(bin.slice(),{status:200,headers:{'Content-Type':'application/octet-stream'}});
};})();
