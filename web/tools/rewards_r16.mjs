// R16: retain prior per-win rewards as lower bounds; enforce strict growth
// of per-win reward by length, and of expected stars/min by length and strength.
import {readFileSync} from 'node:fs';
const load=p=>JSON.parse(readFileSync(p,'utf8'));
const {rows}=load(process.argv[2]||new URL('../tests/fixtures/r15/measure.json',import.meta.url));
const old=load(process.argv[3]||new URL('../tests/fixtures/r15/rewards.json',import.meta.url));
const rewards=[],rates=[],challengeRewards=[],challengeRates=[],detail=[];
for(let n=1;n<=4;n++){
 const prizes=[],rate=[],challengePrizes=[],challengeRate=[];
 for(const [i,level] of [0,1,2,4].entries()){
  const sample=rows.filter(x=>x.n===n&&x.level===level),games=sample.reduce((s,x)=>s+x.games,0);
  if(sample.length!==3||!games)throw Error('incomplete measurement');
  const winRate=sample.reduce((s,x)=>s+x.wins,0)/games,seconds=sample.reduce((s,x)=>s+x.games*x.meanSeconds,0)/games,unit=60*winRate/seconds;
  if(!(unit>0&&Number.isFinite(unit)))throw Error('no measurable winning rate');
  const target=Math.max(.9+.2*(n-1)+.18*i,i?rate[i-1]+.12:0,n>1?rates[n-2][i]+.12:0);
  const prize=Math.max(old.rewards[n-1][i],n>1?rewards[n-2][i]+1:1,Math.ceil(target/unit));
  prizes.push(prize);rate.push(prize*unit);
  const challengeTarget=Math.max(prize*1.25*unit,i?challengeRate[i-1]+.12:0,n>1?challengeRates[n-2][i]+.12:0);
  const challengePrize=Math.max(old.challengeRewards[n-1][i],n>1?challengeRewards[n-2][i]+1:1,Math.ceil(prize*1.25),Math.ceil(challengeTarget/unit));
  challengePrizes.push(challengePrize);challengeRate.push(challengePrize*unit);
  detail.push({n,level,winRate,seconds,prize,actualStarsPerMinute:prize*unit,challengePrize,challengeActualStarsPerMinute:challengePrize*unit});
 }
 rewards.push(prizes);rates.push(rate);challengeRewards.push(challengePrizes);challengeRates.push(challengeRate);
}
console.log(JSON.stringify({rewards,challengeRewards,detail},null,2));
