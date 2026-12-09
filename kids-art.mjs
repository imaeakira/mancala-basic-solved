// Original seed sprites: no animal ears, tails, borrowed names, images or remote assets.
export const KID_CAST=Object.freeze([
 {name:'まめ',desc:'やさしい' ,level:0,body:'#a9e2ca',edge:'#508a79',kind:'sprout'},
 {name:'ぽこ',desc:'もういっかいが すき',level:1,body:'#ffceac',edge:'#b77a60',kind:'bud'},
 {name:'こはく',desc:'さきを かんがえる',level:2,body:'#ffe3a1',edge:'#a78a49',kind:'star'},
 {name:'もりの せんせい',desc:'とても つよい',level:4,body:'#d5c7f3',edge:'#8a76a9',kind:'book'}
]);
export const KID_GUIDE={name:'しずく',body:'#b9dff2',edge:'#678ea9',kind:'drop'};
// Player-only designs. Their silhouette and palette are disjoint from the cast.
export const KID_ME=Object.freeze({name:'じぶん',label:'はなびら',body:'#ed7199',edge:'#9a365f',kind:'petal'});
export const KID_AVATARS=Object.freeze({
 petal:KID_ME,
 shell:Object.freeze({name:'じぶん',label:'うずまき',body:'#279e91',edge:'#17655f',kind:'shell'}),
 gem:Object.freeze({name:'じぶん',label:'あおい ほうせき',body:'#5479d8',edge:'#354e9e',kind:'gem'}),
 berry:Object.freeze({name:'じぶん',label:'ベリー',body:'#ac4280',edge:'#742550',kind:'berry'}),
 amber:Object.freeze({name:'じぶん',label:'きんの こみち',body:'#b77b23',edge:'#80511a',kind:'amber'}),
 indigo:Object.freeze({name:'じぶん',label:'よぞらの つぼみ',body:'#6652a0',edge:'#493675',kind:'indigo'}),
 lagoon:Object.freeze({name:'じぶん',label:'みずの リボン',body:'#267ab0',edge:'#185475',kind:'lagoon'}),
 coral:Object.freeze({name:'じぶん',label:'あかい サンゴ',body:'#c64b45',edge:'#8d302f',kind:'coral'}),
 fern:Object.freeze({name:'じぶん',label:'もりの シダ',body:'#628a36',edge:'#405b24',kind:'fern'}),
 acorn:Object.freeze({name:'じぶん',label:'どんぐり',body:'#8d5439',edge:'#633924',kind:'acorn'}),
 dusk:Object.freeze({name:'じぶん',label:'ゆうぐれ',body:'#605c91',edge:'#403d6a',kind:'dusk'}),
 cocoa:Object.freeze({name:'じぶん',label:'ココア',body:'#824f43',edge:'#59372f',kind:'cocoa'})
});
// Every ornament is a closed filled shape behind the head. Each has a substantial
// overlap with the body, not just a stroke touching its outline. Mood never moves it.
const seedBody='M75 36C103 36 128 64 128 91C128 117 105 125 75 125C45 125 22 117 22 91C22 64 47 36 75 36Z';
const playerBodies=Object.freeze({
 petal:'M75 36Q90 30 102 46Q122 43 124 65Q140 77 128 94Q133 116 110 121Q95 135 75 125Q55 135 40 121Q17 116 22 94Q10 77 26 65Q28 43 48 46Q60 30 75 36Z',
 shell:'M75 35Q97 29 112 49Q134 60 132 87Q131 111 108 122Q91 129 64 125Q29 124 20 99Q13 78 30 58Q48 37 75 35Z',
 gem:'M75 35Q83 35 92 43L124 70Q135 80 128 94L103 119Q96 126 75 127Q54 126 47 119L22 94Q15 80 26 70L58 43Q67 35 75 35Z',
 berry:'M75 38Q103 32 118 48Q130 60 130 86L127 103Q123 125 99 125L51 125Q27 125 23 103L20 86Q20 60 32 48Q47 32 75 38Z',
 amber:'M75 35Q105 30 122 57Q135 75 128 100Q120 125 75 127Q30 125 22 100Q15 75 28 57Q45 30 75 35Z',
 indigo:'M75 32Q103 33 118 53Q137 75 128 103Q120 125 75 127Q30 125 22 103Q13 75 32 53Q47 33 75 32Z',
 lagoon:'M75 38Q92 25 110 45Q132 49 132 85L127 103Q120 125 75 127Q30 125 23 103L18 85Q18 49 40 45Q58 25 75 38Z',
 coral:'M75 35Q95 40 108 39Q130 48 131 80Q136 105 111 119Q93 127 75 127Q57 127 39 119Q14 105 19 80Q20 48 42 39Q55 40 75 35Z',
 fern:'M75 34Q99 30 111 49Q132 54 131 86L127 104Q120 125 75 127Q30 125 23 104L19 86Q18 54 39 49Q51 30 75 34Z',
 acorn:'M75 34Q107 34 124 58Q139 85 125 107Q108 129 75 127Q42 129 25 107Q11 85 26 58Q43 34 75 34Z',
 dusk:'M75 37Q97 23 117 51Q137 78 128 104Q119 125 75 127Q31 125 22 104Q13 78 33 51Q53 23 75 37Z',
 cocoa:'M75 36Q96 36 116 47Q132 62 130 93Q128 119 102 125L48 125Q22 119 20 93Q18 62 34 47Q54 36 75 36Z'
});
export function seedSVG(c,mood='happy'){
 const ornament=(d,fill)=>`<path data-head-ornament="" d="${d}" fill="${fill}" stroke="${c.edge}" stroke-width="3" stroke-linejoin="round"/>`;
 const shapes={
  sprout:ornament('M75 48Q47 48 39 31Q47 15 75 37L81 49Z','#8ed5a5')+ornament('M69 48Q89 11 111 18Q108 41 81 49Z','#8ed5a5'),
  bud:ornament('M52 53Q46 15 65 15Q76 18 77 33L83 53Z','#f6b58f')+ornament('M70 53Q89 12 103 23Q111 35 96 54Z','#f6b58f'),
  star:ornament('M75 11L82 26L100 28L87 40L90 57L75 49L60 57L63 40L50 28L68 26Z','#f6c66d'),
  book:ornament('M39 29Q55 19 75 32Q95 19 111 29L109 55Q91 47 75 55Q59 47 41 55Z','#fef3cf')+`<path d="M75 32V55" stroke="${c.edge}" stroke-width="2"/>`,
  drop:ornament('M75 9Q91 27 91 39Q90 54 75 54Q60 54 59 39Q59 27 75 9Z','#a0cfe9'),
  petal:ornament('M75 51Q47 26 57 14Q69 4 75 25Q81 4 93 14Q103 26 75 51Z','#ffb3ce'),
  shell:ornament('M59 49Q43 24 63 13Q84 2 99 23Q110 41 87 51L74 48Q94 35 83 24Q69 17 65 30L76 49Z','#8bddd1'),
  gem:ornament('M53 35L75 12L97 35L82 53H68Z','#a6c4ff'),
  berry:ornament('M51 49Q37 29 51 20Q62 14 75 31Q88 14 99 20Q113 29 99 49L85 53H65Z','#ef9dba'),
  amber:ornament('M59 51L52 22L75 31L98 22L91 51Z','#ffe9ac'),
  indigo:ornament('M59 52Q49 17 79 13Q102 13 97 34Q85 29 80 39L84 52Z','#d4c6ff'),
  lagoon:ornament('M75 52Q44 43 46 20Q64 13 75 35Q86 13 104 20Q106 43 75 52Z','#a0e5f4'),
  coral:ornament('M63 54L57 35L45 28Q40 18 49 17L62 27L64 12Q70 5 75 16L80 32L95 19Q106 17 104 27L87 43L88 54Z','#ffb6a7'),
  fern:ornament('M72 55Q42 35 48 16Q60 13 69 31Q74 8 90 11Q96 25 82 37Q106 25 109 37Q102 49 84 55Z','#cae6a1'),
  acorn:ornament('M48 50Q47 17 75 16Q103 17 102 50Z','#e9bc83'),
  dusk:ornament('M54 51Q40 25 63 17Q75 11 86 21Q72 21 72 34Q76 46 95 43L92 54Z','#ffe6ad'),
  cocoa:ornament('M51 53Q45 29 56 17Q65 11 75 25Q85 11 94 17Q105 29 99 53Z','#f3d6bf')
 };
 const bodyPath=playerBodies[c.kind]||seedBody;
 // Accessories sit inside the common face/chest area of all four player bodies.
 const accessory=({ribbon:'<g data-accessory="ribbon" stroke="#725397" stroke-width="2.5" stroke-linejoin="round"><path d="M75 112L55 103Q50 102 52 117L75 115L98 117Q100 102 95 103Z" fill="#d5b0ff"/><circle cx="75" cy="112" r="6" fill="#f5d2ff"/></g>',glasses:'<g data-accessory="glasses" fill="none" stroke="#3f3759" stroke-width="3.2"><circle cx="54" cy="80" r="12"/><circle cx="96" cy="80" r="12"/><path d="M66 80Q75 74 84 80"/></g>',flower:'<g data-accessory="flower" stroke="#a15c75" stroke-width="1.7"><path d="M93 61Q83 52 91 48Q99 44 101 53Q110 47 112 56Q114 64 105 65Q104 74 96 70Q91 68 93 61Z" fill="#ffebae"/><circle cx="101" cy="60" r="4" fill="#e79965"/></g>' ,brooch:'<g data-accessory="brooch" stroke="#74578b" stroke-width="2"><path d="M53 104Q40 104 42 114Q47 122 57 114Q49 115 48 110Q48 106 53 104Z" fill="#ffe39e"/><circle cx="57" cy="108" r="3" fill="#fff1cc"/></g>',tiara:'<g data-accessory="tiara" stroke="#956427" stroke-width="2.4" stroke-linejoin="round"><path d="M56 60L57 48L66 54L75 40L84 54L93 48L94 60Q75 65 56 60Z" fill="#f9d681"/><path d="M75 49L80 55L75 60L70 55Z" fill="#a974dc"/></g>',bowBlue:'<g data-accessory="bowBlue" stroke="#3c7196" stroke-width="2.3"><path d="M75 110Q53 96 52 108Q48 119 75 114Q102 119 98 108Q97 96 75 110Z" fill="#99d7f2"/><circle cx="75" cy="112" r="5" fill="#fff0bc"/></g>',moonPin:'<g data-accessory="moonPin" stroke="#826532" stroke-width="2"><path d="M96 55Q84 57 87 68Q91 80 105 71Q95 72 93 65Q91 60 96 55Z" fill="#fff0a7"/><circle cx="103" cy="61" r="3" fill="#ffce68"/></g>',sunCrown:'<g data-accessory="sunCrown" stroke="#9e6430" stroke-width="2"><path d="M54 60L57 48L65 55L69 46L75 39L81 46L85 55L93 48L96 60Q75 67 54 60Z" fill="#ffcb74"/><circle cx="75" cy="55" r="5" fill="#fff1af"/></g>'})[c.accessory]||'';
 const clothes=({
  scarf:'<g data-clothes="scarf" stroke="#406b91" stroke-width="2.5" stroke-linejoin="round"><path d="M39 100Q75 111 111 100L106 112Q75 122 44 112Z" fill="#8fc4ea"/><path d="M57 107L55 115M71 109L70 118M88 108L88 117M101 106L101 114" stroke="#fff4d8" stroke-width="4"/><path d="M84 113L92 122L105 120L98 110Z" fill="#8fc4ea"/></g>',
  apron:'<g data-clothes="apron" stroke="#ad6894" stroke-width="2.4" stroke-linejoin="round"><path d="M48 100Q75 112 102 100L101 118Q75 126 49 118Z" fill="#ffd1e5"/><path d="M65 114Q75 121 85 114V120Q75 124 65 120Z" fill="#fff3d6"/><path d="M56 104L62 109M94 104L88 109" stroke="#ad6894"/></g>',
  cape:'<g data-clothes="cape" stroke="#615397" stroke-width="2.6" stroke-linejoin="round"><path d="M36 99Q75 111 114 99L100 118Q75 126 50 118Z" fill="#a28ae5"/><path d="M44 106Q75 118 106 106" fill="none" stroke="#e9d9ff" stroke-width="4"/><path d="M75 108L78 113L84 114L79 118L80 123L75 120L70 123L71 118L66 114L72 113Z" fill="#ffe49a" stroke="#a77b48" stroke-width="1.5"/></g>',
  royal:'<g data-clothes="royal" stroke="#8d5b4d" stroke-width="2.7" stroke-linejoin="round"><path d="M37 99Q75 111 113 99L99 119Q75 126 51 119Z" fill="#e98a7f"/><path d="M44 104Q75 118 106 104M51 116Q75 123 99 116" stroke="#ffe39e" stroke-width="4" fill="none"/><path d="M75 106L83 114L75 121L67 114Z" fill="#70c8c1" stroke="#fff1bd"/></g>'
,
  sailor:'<g data-clothes="sailor" stroke="#486f9b" stroke-width="2.4" stroke-linejoin="round"><path d="M39 100L75 111L111 100L104 117Q75 126 46 117Z" fill="#a8dbf5"/><path d="M44 104L75 116L106 104" fill="none" stroke="#fff" stroke-width="4"/><path d="M69 116L75 111L81 116L75 121Z" fill="#ef99a9"/></g>',
  blossom:'<g data-clothes="blossom" stroke="#a2547d" stroke-width="2.4"><path d="M45 100Q75 112 105 100L101 117Q93 126 85 119Q75 129 65 119Q57 126 49 117Z" fill="#f2b8d5"/><circle cx="75" cy="114" r="6" fill="#fff0b3"/></g>',
  galaxy:'<g data-clothes="galaxy" stroke="#584780" stroke-width="2.4"><path d="M37 99Q75 111 113 99L100 118Q75 126 50 118Z" fill="#7566ae"/><path d="M44 106Q75 119 106 106" fill="none" stroke="#b3dff2" stroke-width="3"/><path d="M75 106L79 112L86 113L81 118L82 122L75 120L68 122L69 118L64 113L71 112Z" fill="#ffe5a1"/></g>'
 })[c.clothes]||'';
 const stage=playerBodies[c.kind]?Math.max(0,Math.min(5,Number(c.stage)||0)):0;
 // Growth keeps the same body and attachment coordinates. The rim follows that exact path.
 const rim=stage>=3?`<path data-growth-rim="${stage}" d="${bodyPath}" fill="none" stroke="${['#f6db88','#b2e1ed','#efb6e7'][stage-3]}" stroke-width="9" stroke-linejoin="round"/>`:'';
 const grown=stage?`<g data-growth-art="${stage}" stroke-linecap="round" stroke-linejoin="round"><path d="M60 54Q75 43 90 54" fill="none" stroke="#fff5ca" stroke-width="4"/><path d="M75 48L80 54L75 61L70 54Z" fill="${stage>=2?'#ffcf68':'#fff3b5'}" stroke="${c.edge}" stroke-width="1.5"/>${stage>=2?'<path d="M41 72Q48 61 56 66M94 66Q102 61 109 72" fill="none" stroke="#fff5cc" stroke-width="4"/><path d="M33 90L38 85L43 90L38 95ZM107 90L112 85L117 90L112 95Z" fill="#ffe29a"/><path d="M57 118Q75 122 93 118" stroke="#fff5ca" fill="none" stroke-width="3"/>':''}${stage>=3?'<path d="M32 79Q34 60 46 51M104 51Q116 60 118 79" stroke="#fff2d0" stroke-width="5" fill="none"/><circle cx="47" cy="99" r="4" fill="#ffefb8"/><circle cx="103" cy="99" r="4" fill="#ffefb8"/>':''}${stage>=4?'<path d="M41 64Q75 30 109 64" stroke="#f9dcff" stroke-width="5" fill="none"/><path d="M36 102L42 108L36 114L30 108ZM114 102L120 108L114 114L108 108Z" fill="#fff"/>':''}${stage>=5?'<path d="M48 59Q75 36 102 59" stroke="#f5a7cc" stroke-width="3" fill="none"/><path d="M57 56Q75 42 93 56" stroke="#9ce6e2" stroke-width="3" fill="none"/><path d="M75 41L79 48L87 50L80 55L82 63L75 59L68 63L70 55L63 50L71 48Z" fill="#fff3a6" stroke="#b88945" stroke-width="1.4"/>':''}</g>`:'';


 const eye=mood==='joy'?`<path d="M46 80Q53 70 60 80M90 80Q97 70 104 80" fill="none" stroke="#445063" stroke-width="4" stroke-linecap="round"/>`:mood==='think'?`<ellipse cx="54" cy="80" rx="4" ry="6"/><ellipse cx="96" cy="77" rx="4" ry="6"/><path d="M87 67L104 65" stroke="#445063" stroke-width="3" stroke-linecap="round"/>`:`<ellipse cx="54" cy="80" rx="4.5" ry="6.5"/><ellipse cx="96" cy="80" rx="4.5" ry="6.5"/>`;
 const mouth=mood==='joy'?`<path d="M64 87Q75 90 86 87Q84 104 75 104Q66 104 64 87Z" fill="#8b5065"/><path d="M70 100Q75 94 80 100" stroke="#f6bccd" stroke-width="3"/>`:mood==='think'?`<ellipse cx="77" cy="93" rx="4" ry="3" fill="#445063"/>`:mood==='oops'?`<path d="M68 96Q75 88 82 96" fill="none" stroke="#445063" stroke-width="3" stroke-linecap="round"/>`:`<path d="M66 89Q75 99 84 89" fill="none" stroke="#445063" stroke-width="3" stroke-linecap="round"/>`;
 const arm=mood==='joy'||mood==='cheer'?`<path d="M30 91Q9 80 18 70Q27 64 38 80M120 91Q141 80 132 70Q123 64 112 80" fill="${c.body}" stroke="${c.edge}" stroke-width="3"/>`:`<ellipse cx="28" cy="100" rx="11" ry="16" fill="${c.body}" stroke="${c.edge}" stroke-width="3"/><ellipse cx="122" cy="100" rx="11" ry="16" fill="${c.body}" stroke="${c.edge}" stroke-width="3"/>`;
 return `<svg viewBox="0 0 150 145" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" data-character="${c.kind}"${playerBodies[c.kind]?` data-growth="${stage}"`: ''}><ellipse cx="75" cy="132" rx="47" ry="7" fill="#697a9b25"/>${shapes[c.kind]||''}${arm}<ellipse cx="50" cy="123" rx="15" ry="9" fill="${c.body}" stroke="${c.edge}" stroke-width="3"/><ellipse cx="100" cy="123" rx="15" ry="9" fill="${c.body}" stroke="${c.edge}" stroke-width="3"/>${rim}<path data-character-body="" d="${bodyPath}" fill="${c.body}" stroke="${c.edge}" stroke-width="3"/><ellipse cx="75" cy="106" rx="31" ry="12" fill="#fff" opacity=".43"/><path d="M39 68Q45 53 57 51" stroke="#fff" stroke-width="5" opacity=".7" stroke-linecap="round" fill="none"/><g fill="#445063">${eye}</g>${c.kind==='book'?`<g fill="none" stroke="#78678f" stroke-width="2"><circle cx="54" cy="80" r="13"/><circle cx="96" cy="80" r="13"/><path d="M67 80Q75 75 83 80"/></g>`:''}<circle cx="42" cy="91" r="3" fill="#fff" opacity=".7"/><circle cx="108" cy="91" r="3" fill="#fff" opacity=".7"/>${mouth}${playerBodies[c.kind]?grown+clothes+accessory:''}${mood==='think'?'<text x="125" y="35" fill="#78678f" font-size="22" font-weight="bold">?</text>':mood==='joy'||mood==='cheer'?'<path d="M15 35L19 45L29 49L19 53L15 63L11 53L1 49L11 45ZM133 24L137 32L145 36L137 40L133 48L129 40L121 36L129 32Z" fill="#f6c66d"/>':''}</svg>`;
}

// Distinct cut-out illustrations, white die-cut border and gloss. No remote assets.
export function stickerSVG(id){
 const designs={
  start4:['#ee9ebf','M50 8L61 30L86 34L68 52L72 78L50 65L28 78L32 52L14 34L39 30Z','<path d="M36 43Q51 31 63 42Q65 51 50 53Q65 52 63 63Q51 75 36 63" fill="none" stroke="#7b3c68" stroke-width="7" stroke-linecap="round"/>'],
  reply4:['#9dcde9','M50 8L83 27L83 65L50 85L17 65L17 27Z','<path d="M65 29L33 29L33 58L62 58M52 18L66 29L52 40M50 46L63 58L50 70" fill="none" stroke="#356a9a" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>'],
  trap:['#e3b7ed','M50 10Q85 10 87 44Q90 77 50 84Q12 77 13 44Q15 10 50 10Z','<path d="M29 45A21 21 0 1 1 50 66M22 34L29 48L43 40" fill="none" stroke="#785091" stroke-width="6" stroke-linecap="round"/><path d="M31 68L69 26" stroke="#d45570" stroke-width="6" stroke-linecap="round"/>'],
  guard:['#9ed9b7','M50 10L83 24V47Q79 72 50 87Q21 72 17 47V24Z','<path d="M31 46L44 59L70 34" fill="none" stroke="#347e62" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'],
  goals:['#f5d47b','M50 10Q81 10 89 39L78 71L50 85L22 71L11 39Q19 10 50 10Z','<path d="M50 25V63M30 70H70M28 35H72M29 35L17 55H41ZM71 35L59 55H83Z" stroke="#98682f" stroke-width="5" fill="#fff3c7" stroke-linejoin="round"/>'],
  first:['#e9a3b7','M50 8L82 22L89 52L70 80L30 80L11 52L18 22Z','<path d="M31 59L50 29L69 59Z" fill="#9c496e"/><circle cx="50" cy="62" r="6" fill="#fff"/>'],
  second:['#a4c8f0','M50 9Q86 9 88 48Q83 82 50 88Q17 82 12 48Q14 9 50 9Z','<path d="M28 57L49 32L70 57M49 32V72" fill="none" stroke="#466eab" stroke-width="7" stroke-linecap="round"/><circle cx="30" cy="26" r="8" fill="#fff"/>'],
  challenge0:['#f7cf88','M50 10L63 26L85 28L79 48L90 67L68 72L50 88L32 72L10 67L21 48L15 28L37 26Z','<path d="M33 30H67V48Q67 61 50 63Q33 61 33 48ZM50 63V74M37 74H63" fill="#fff6cc" stroke="#ab7132" stroke-width="5"/>'],
  challenge1:['#c4b5ed','M50 8L88 35L75 79H25L12 35Z','<path d="M50 23L57 41L76 42L61 54L67 73L50 62L33 73L39 54L24 42L43 41Z" fill="#fff2ae" stroke="#8068aa" stroke-width="3"/>'],
  opening1:['#c7e3b1','M50 9Q74 9 84 30L87 65Q70 89 50 85Q21 88 12 65L16 30Q26 9 50 9Z','<path d="M50 72V37M50 48Q24 45 24 25Q46 23 50 48M50 48Q76 45 76 25Q54 23 50 48" fill="#e8f5d9" stroke="#709b58" stroke-width="5" stroke-linejoin="round"/>'],
  opening2:['#b4c8e8','M50 7L88 36L78 73L50 88L22 73L12 36Z','<path d="M29 65Q23 47 39 35Q52 24 67 36M57 21L69 36L50 43M48 70L67 53" fill="none" stroke="#5b73a1" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'],
  lesson:['#afded4','M15 17Q36 10 50 24Q64 10 85 17V75Q65 65 50 80Q35 65 15 75Z','<path d="M50 26V74M25 35L40 40M60 40L75 35M25 49L40 54M60 54L75 49" stroke="#427c76" stroke-width="4" fill="none"/>'],
  daily:['#ffdc9e','M50 9L76 18L90 42L79 72L50 86L21 72L10 42L24 18Z','<rect x="27" y="26" width="46" height="43" rx="7" fill="#fff" stroke="#a36e42" stroke-width="4"/><path d="M37 22V33M63 22V33M28 42H72M39 54L47 62L61 48" fill="none" stroke="#a36e42" stroke-width="4" stroke-linecap="round"/>'],
  puzzle:['#c6d9a3','M50 9Q84 12 85 45Q90 80 50 87Q10 80 15 45Q16 12 50 9Z','<path d="M31 31H69V42Q81 42 77 53Q75 59 69 57V70H55Q55 58 45 60Q39 62 41 70H31Z" fill="#fff" stroke="#608446" stroke-width="4"/>']
 };
 const friend=/^friend([0-3])$/.exec(id),legacy=/^legacy([0-5])$/.exec(id);
 const oldArt=[
  ['#c4dbee','M50 9L87 27L87 67L50 88L13 67L13 27Z','<path d="M32 25V70M50 25V70M68 25V70" stroke="#6287a5" stroke-width="7" stroke-linecap="round"/>'],
  ['#c5df9d','M50 10Q91 8 89 46Q86 84 50 87Q14 84 11 46Q9 8 50 10Z','<path d="M28 65Q29 29 70 28Q72 68 28 65ZM28 65L65 33" stroke="#659554" stroke-width="4" fill="#ebf5cc"/>'],
  ['#f3b6a1','M50 8L63 27L86 34L70 53L76 78L50 67L24 78L30 53L14 34L37 27Z','<circle cx="50" cy="47" r="15" fill="#fff4cc" stroke="#b67663" stroke-width="4"/>'],
  ['#bfc0ed','M18 21Q34 7 50 24Q66 7 82 21L88 64L50 85L12 64Z','<path d="M30 34L70 34L70 64L30 64Z" fill="#fff" stroke="#797ab1" stroke-width="5"/><path d="M41 48H59" stroke="#797ab1" stroke-width="5"/>'],
  ['#f2ce86','M50 8L86 29L77 81H23L14 29Z','<path d="M28 48L42 32L57 48L72 32V68H28Z" fill="#fff3c5" stroke="#b1874b" stroke-width="4"/>'],
  ['#b7e1d7','M50 8Q82 12 89 39L78 72L50 87L22 72L11 39Q18 12 50 8Z','<path d="M50 27C26 14 20 52 50 72C80 52 74 14 50 27Z" fill="#fff4ef" stroke="#6faaa4" stroke-width="4"/>']
 ];
 const d=designs[id]||(id==='opening1'?designs.first:id==='opening2'?designs.second:legacy?oldArt[+legacy[1]]:designs.puzzle);
 const [color,path,art]=friend?[[ '#bce4ce','#f7c8ad','#ffe0a1','#d7c9f1'][+friend[1]],['M50 9Q91 13 89 48Q86 80 50 88Q14 80 11 48Q9 13 50 9Z','M50 10Q70 3 80 25Q100 42 82 66Q65 91 50 82Q26 89 13 65Q0 40 20 25Q30 3 50 10Z','M50 7L65 24L90 30L82 56L67 80L33 80L18 56L10 30L35 24Z','M17 15Q33 7 50 20Q67 7 83 15L90 75Q68 80 50 87Q32 80 10 75Z'][+friend[1]],seedSVG(KID_CAST[+friend[1]]).replace('<svg ','<svg x="17" y="15" width="66" height="66" ')]:d;
 return `<svg viewBox="0 0 100 100" aria-hidden="true" data-sticker="${id}"><path d="${path}" fill="${color}" stroke="#fff" stroke-width="9" stroke-linejoin="round"/><path d="${path}" fill="none" stroke="#ffffff99" stroke-width="2"/><path d="M25 29Q36 16 49 20" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity=".8"/>${art}</svg>`;
}

// Original food illustrations, independent from character and costume art.
export function foodSVG(id){const shapes={berryFood:'<path d="M49 30Q33 4 19 16Q24 34 49 35Q67 8 84 16Q78 36 49 35" fill="#82bc75" stroke="#4f8d62" stroke-width="4"/><path d="M50 27Q20 15 16 45Q13 78 50 88Q87 78 84 45Q80 15 50 27Z" fill="#e66d9e" stroke="#a94b77" stroke-width="4"/><path d="M29 41Q40 30 48 34" stroke="#ffdae9" stroke-width="7" fill="none" stroke-linecap="round"/>',cookieFood:'<path d="M50 7L63 32L91 37L72 57L76 86L50 74L24 86L28 57L9 37L37 32Z" fill="#dfae70" stroke="#a26e46" stroke-width="5" stroke-linejoin="round"/><g fill="#985b49"><circle cx="50" cy="30" r="4"/><circle cx="38" cy="50" r="4"/><circle cx="62" cy="50" r="4"/><circle cx="50" cy="65" r="4"/></g>',cakeFood:'<path d="M12 49L50 15L88 49L88 82H12Z" fill="#ffc7dc" stroke="#a66c89" stroke-width="4"/><path d="M12 50L50 17L88 50Q50 60 12 50" fill="#fff4d6" stroke="#c38a9d" stroke-width="3"/><path d="M14 61Q50 70 86 61V72Q50 81 14 72Z" fill="#a9dfd0"/><path d="M48 20L48 6H54V20" stroke="#9a77ba" stroke-width="4"/><circle cx="51" cy="7" r="5" fill="#ffdb78"/>',jellyFood:'<path d="M17 73Q14 25 50 22Q86 25 83 73Q50 92 17 73Z" fill="#a5dff6" stroke="#5189ac" stroke-width="4"/><path d="M28 46Q35 30 49 31" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round"/><ellipse cx="50" cy="78" rx="39" ry="8" fill="#e4effb"/>',appleFood:'<path d="M50 30Q48 16 58 10" fill="none" stroke="#8c6445" stroke-width="5"/><path d="M50 27Q76 9 81 22Q69 36 50 27" fill="#86c98b"/><path d="M50 34Q17 14 13 49Q12 86 50 86Q88 86 87 49Q83 14 50 34Z" fill="#ed8c9c" stroke="#b14e65" stroke-width="4"/>',melonFood:'<circle cx="50" cy="53" r="36" fill="#bce4a1" stroke="#61935b" stroke-width="4"/><path d="M22 35Q50 70 78 35M18 52Q50 86 82 52M33 20Q25 55 54 87M63 19Q75 55 46 87" fill="none" stroke="#fff4c7" stroke-width="3"/><path d="M49 17V8L64 11" fill="none" stroke="#61935b" stroke-width="5"/>',peachFood:'<path d="M50 28Q27 9 17 36Q5 65 50 90Q95 65 83 36Q73 9 50 28Z" fill="#ffd0b9" stroke="#bd7978" stroke-width="4"/><path d="M50 28Q65 49 50 73" fill="none" stroke="#e89da4" stroke-width="4"/><path d="M50 25Q67 5 82 13Q76 27 50 25" fill="#9bd1a2"/>',puddingFood:'<path d="M32 24H68L82 75Q50 94 18 75Z" fill="#ffe0a0" stroke="#b6884f" stroke-width="4"/><ellipse cx="50" cy="25" rx="22" ry="8" fill="#b77c4c"/><path d="M38 40L32 63" stroke="#fff5dc" stroke-width="7" stroke-linecap="round"/>',starFood:'<path d="M26 45H74L65 90H35Z" fill="#afdbed" stroke="#578ba8" stroke-width="4"/><circle cx="50" cy="42" r="26" fill="#eab4d9"/><path d="M50 5L59 23L79 26L65 40L68 60L50 50L32 60L35 40L21 26L41 23Z" fill="#ffe8a0" stroke="#bb9052" stroke-width="3"/>',crownFood:'<path d="M12 55H88L78 85H22Z" fill="#d5a073" stroke="#91623d" stroke-width="4"/><path d="M15 55L22 27L36 42L50 12L64 42L78 27L85 55Z" fill="#ffe19b" stroke="#b98a4c" stroke-width="4"/><circle cx="50" cy="48" r="8" fill="#e18fc0"/>'};return `<svg viewBox="0 0 100 100" data-food="${id}" aria-hidden="true" xmlns="http://www.w3.org/2000/svg">${shapes[id]||''}</svg>`}
