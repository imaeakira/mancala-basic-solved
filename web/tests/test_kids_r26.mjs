import assert from 'node:assert/strict';
import {test} from 'node:test';
import {moves,moveKind} from '../site/model.mjs';
import {ruleHint,exactRuleCue} from '../site/kids-coach.mjs';

test('R26 offline hint: ordinary bonus-only is not advice; finish then unsafe retain original words',()=>{
 const general='ゴールまで いくつ？ たまの かずと くらべて、あいての たまも みよう。';
 const finish='あおく ひかる てから、この ばんで ぜんぶ なくせるよ。';
 const unsafe='あおく ひかる ては さけよう。 あいてが つぎの ばんで ぜんぶ なくせるよ。';
 // A fixed starting board has an extra turn but neither an immediate finish nor unsafe move.
 const bonus=Array(12).fill(4);assert.ok(moves(bonus).some(m=>moveKind(m)==='again'));assert.ok(moves(bonus).every(m=>!exactRuleCue(bonus,m.hole)));assert.deepEqual(ruleHint(bonus),{kind:'rule',holes:[],text:general});
 const p=[0,0,0,0,0,1,1,0,0,0,0,0];assert.deepEqual(ruleHint(p),{kind:'rule',holes:[5],text:finish});
 // Locate one board where both bonus and unsafe are possible but finish isn't.
 let example=null;
 for(let i=1;i<4095&&!example;i++){const b=Array.from({length:12},(_,j)=>(i>>j)&1);const a=moves(b);if(a.some(m=>moveKind(m)==='again'&&!exactRuleCue(b,m.hole))&&!a.some(m=>exactRuleCue(b,m.hole).startsWith('この'))&&a.some(m=>exactRuleCue(b,m.hole).startsWith('あいて')))example=b}
 assert.ok(example);const holes=moves(example).filter(m=>exactRuleCue(example,m.hole).startsWith('あいて')).map(m=>m.hole);assert.deepEqual(ruleHint(example),{kind:'rule',holes,text:unsafe});console.log('R26 unsafe + bonus example',example.join(','));
});
