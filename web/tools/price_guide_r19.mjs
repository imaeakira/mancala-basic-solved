// Reproducible price guide, using the existing R15 measurement (not live child play).
import {readFileSync} from 'node:fs';
import {SHOP_ITEMS,winReward,conditionLabel} from '../site/kids-core.mjs';
const data=JSON.parse(readFileSync(process.argv[2]||new URL('../tests/fixtures/r15/measure.json',import.meta.url),'utf8'));
const profiles=[['short',1,0,false],['long',4,2,false],['expert',4,3,true]].map(([id,n,level,challenge])=>{
 const rows=data.rows.filter(x=>x.n===n&&x.level===[0,1,2,4][level]),games=rows.reduce((a,x)=>a+x.games,0),wins=rows.reduce((a,x)=>a+x.wins,0),seconds=rows.reduce((a,x)=>a+x.meanSeconds*x.games,0),reward=winReward(level,n,challenge);
 if(!games||!wins||seconds<=0)throw Error('missing measurement');return {id,n,level,challenge,games,wins,winRate:wins/games,meanSeconds:seconds/games,reward,starsPerMinute:wins*reward*60/seconds};
});
const round=v=>Math.round(v*100)/100;
const items=SHOP_ITEMS.map(item=>({id:item.id,label:item.label,kind:item.kind,price:item.price,condition:conditionLabel(item),days:Object.fromEntries(profiles.map(p=>[p.id,round(item.price/(p.starsPerMinute*10))])),wins:Object.fromEntries(profiles.map(p=>[p.id,Math.ceil(item.price/p.reward)]))}));
console.log(JSON.stringify({source:'R15, 4800 policy games, pooled equally sized samples; model seconds, not observed child play',minutesPerDay:10,profiles,items},null,2));
