// rules.md / format.md: all positions are normalized to the side to move.
export const INITIAL=Object.freeze(Array(12).fill(4));
export const sum=x=>x.reduce((a,b)=>a+b,0);
export const flip=p=>p.slice(6).concat(p.slice(0,6));
export function validate(p){if(!Array.isArray(p)||p.length!==12||p.some(x=>!Number.isInteger(x)||x<0||x>48)||sum(p)>48)throw Error('12個の非負整数、合計48以下にしてください');return p.slice()}
export function choose(n,k){if(k<0||n<k)return 0;let r=1;for(let i=1;i<=k;i++)r=Math.round(r*(n-i+1)/i);return r}
export const N6=Array.from({length:49},(_,m)=>choose(m+5,5));
export function rank(x){let m=sum(x),r=0;for(let j=0;j<5;j++){const k=5-j;r+=choose(m+k,k)-choose(m-x[j]+k,k);m-=x[j]}return r}
export function locate(p){const a=p.slice(0,6),b=p.slice(6),A=sum(a),B=sum(b);return {A,B,i:rank(a)*N6[B]+rank(b)}}
export function terminal(p){return !p.slice(0,6).some(Boolean)?1:!p.slice(6).some(Boolean)?0:null}
export function sow(p,h){if(!Number.isInteger(h)||h<0||h>5||!p[h])throw Error('空の穴・不正な着手');const ring=[...p.slice(0,6),0,...p.slice(6),0],k=ring[h];ring[h]=0;const path=[];for(let j=1;j<=k;j++){const slot=(h+j)%14;ring[slot]++;path.push(slot)}const last=path.at(-1),same=last===6||last===13;const physical=ring.slice(0,6).concat(ring.slice(7,13));return {hole:h,board:same?physical:flip(physical),physical,same,last,path,goals:[ring[6],ring[13]]}}
export function moves(p){return terminal(p)!==null?[]:Array.from({length:6},(_,h)=>h).filter(h=>p[h]).map(h=>sow(p,h))}
export const actionValue=(v,same)=>v===null?null:same?v:1-v;
// 着手の種類。終局を連続着手より先に判定する（自陣が空になった手は、最後の石がゴールでも終局）。表示はすべてこれを通す。
export const moveKind=m=>terminal(m.board)!==null?'end':m.same?'again':'pass';
export function replay(start,turn,holes){let board=validate(start),t=turn;if(t!==0&&t!==1)throw Error('手番が不正');const history=[];for(const h of holes){if(terminal(board)!==null)throw Error('終局後の着手');const m=sow(board,h);history.push({board,turn:t,move:m});board=m.board;if(!m.same)t=1-t}return {board,turn:t,history}}
