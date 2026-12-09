// Derive an integer reward grid from the R15 three-proxy match measurements.
import {readFileSync} from 'node:fs';
const {rows}=JSON.parse(readFileSync(process.argv[2]||new URL('../evidence/r15/measure.json',import.meta.url),'utf8'));
const rewards=[],rates=[],challengeRewards=[],challengeRates=[],detail=[];
for(let n=1;n<=4;n++){const prizes=[],rate=[],challengePrizes=[],challengeRate=[];for(const [i,level] of [0,1,2,4].entries()){
 const sample=rows.filter(x=>x.n===n&&x.level===level),games=sample.reduce((s,x)=>s+x.games,0);
 if(sample.length!==3||!games)throw Error('incomplete measurement');
 const winRate=sample.reduce((s,x)=>s+x.wins,0)/games,seconds=sample.reduce((s,x)=>s+x.games*x.meanSeconds,0)/games;
 // A zero win rate cannot be balanced by any finite reward.
 if(winRate<=0)throw Error(`zero measured wins for ${n}/${level}`);
 const estimatedUnit=60*winRate/seconds;
 const target=Math.max(.9+.2*(n-1)+.18*i,i?rate[i-1]+.12:0,n>1?rates[n-2][i]+.12:0);
 const prize=Math.max(1,Math.ceil(target/estimatedUnit));prizes.push(prize);rate.push(prize*estimatedUnit);
 const challengeTarget=Math.max(prize*1.25*estimatedUnit,i?challengeRate[i-1]+.12:0,n>1?challengeRates[n-2][i]+.12:0);
 const challengePrize=Math.max(Math.ceil(prize*1.25),Math.ceil(challengeTarget/estimatedUnit));challengePrizes.push(challengePrize);challengeRate.push(challengePrize*estimatedUnit);
 detail.push({n,level,winRate,seconds,prize,actualStarsPerMinute:prize*60*winRate/seconds,designStarsPerMinute:prize*estimatedUnit,challengePrize,challengeDesignStarsPerMinute:challengePrize*estimatedUnit,challengeActualStarsPerMinute:challengePrize*60*winRate/seconds});
 }rewards.push(prizes);rates.push(rate);challengeRewards.push(challengePrizes);challengeRates.push(challengeRate)}
console.log(JSON.stringify({rewards,challengeRewards,detail},null,2));
