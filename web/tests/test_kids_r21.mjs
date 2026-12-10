import {test} from 'node:test';
import assert from 'node:assert/strict';
import {loadProgress,exportProgress,parseProgress,appearanceStage,setAppearance,teacherUnlocked,recordWin,recordChallenge,starCount,roundCredit,claimRoundWin,latestWinningTurn,GROWTH_MAX,STORAGE_KEY} from '../site/kids-core.mjs';
const load=raw=>loadProgress({getItem:()=>JSON.stringify(raw)});
test('R21 teacher unlock: new player, normal/challenge kohaku win, legacy uncertain match, no premature unlock after new loss',()=>{
 for(const challenge of [false,true]){const p=loadProgress(null);assert.equal(teacherUnlocked(p),false);recordWin(p,0,0,1);assert.equal(teacherUnlocked(p),false);assert.equal(teacherUnlocked(load(p)),false);if(challenge)recordChallenge(p,1,true,2,4);else recordWin(p,2,0,1);assert.equal(teacherUnlocked(p),true);assert.equal(teacherUnlocked(parseProgress(exportProgress(p))),true)}
 assert.equal(teacherUnlocked(load({memories:{petal:{games:1,wins:0}}})),true);assert.equal(teacherUnlocked(load({challengeGames:[0,1]})),true);assert.equal(teacherUnlocked(load({wins:[0,0,0,1]})),true);assert.equal(teacherUnlocked(load({bonusStars:100})),false);
});
test('R21 final appearance only, persistent version 3, version 2 reads original growth; invalid appearance rejected',()=>{
 const p=load({growth:{petal:GROWTH_MAX,shell:8},wins:[0,0,0,1],bonusStars:200,owned:['ribbon'],paid:{ribbon:2}});const oldStars=starCount(p);assert.equal(appearanceStage(p,'petal'),5);assert.equal(setAppearance(p,'shell',0),false);
 const v2=JSON.parse(exportProgress(p));v2.version=2;delete v2.progress.teacherMet;delete v2.progress.appearance;assert.equal(appearanceStage(parseProgress(JSON.stringify(v2)),'petal'),5);
 for(let i=0;i<6;i++){assert.ok(setAppearance(p,'petal',i));const q=parseProgress(exportProgress(p));assert.equal(appearanceStage(q,'petal'),i);assert.equal(q.growth.petal,GROWTH_MAX);assert.equal(starCount(q),oldStars);assert.deepEqual(q.paid,{ribbon:2})}
 for(const change of [r=>r.progress.appearance.petal=6,r=>r.progress.appearance.shell=0,r=>r.progress.teacherMet='yes']){const r=JSON.parse(exportProgress(p));change(r);assert.throws(()=>parseProgress(JSON.stringify(r)))}
});
test('R21 latest confirmed committed own winning turn only; one shared credit across branches',()=>{
 const history=[{turn:0,committed:true,outcome:1},{turn:1,committed:true,outcome:1},{turn:0,committed:true,outcome:1},{turn:0,committed:true,outcome:0},{turn:0,committed:false,outcome:1},{turn:0,committed:true,outcome:null}];assert.equal(latestWinningTurn(history),2);assert.equal(latestWinningTurn(history.slice(3)),-1);const credit=roundCredit(),branch=credit;assert.equal(claimRoundWin(credit),true);assert.equal(claimRoundWin(branch),false);assert.equal(claimRoundWin(null),false);assert.equal(claimRoundWin(roundCredit()),true);
});
