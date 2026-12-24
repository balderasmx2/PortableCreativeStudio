// Original vector illustrations. These are tool icons, never review evidence.
function artwork(k,i){
 const palette={
  day:['#514181','#ff9e69'],
  relight:['#26899a','#ffeab3'],
  performance:['#2a5771','#e39365'],
  matte:['#708ba8','#ffcc9f'],
  stage:['#1b326e','#da8198'],
  world:['#34225c','#ffac60'],
  lens:['#215585','#8cede0'],
  film:['#84465c','#ffcf87'],
  smooth:['#122952','#5fd3e6'],
  steady:['#134d55','#d3d57e'],
  transfer:['#56317a','#ffa988'],
  handheld:['#213a59','#7bd8de'],
  stop:['#90384b','#ffa75c'],
  hero:['#15164f','#f89679']
 }
 let [top,bottom]=palette[k],id='a'+i
 const repeat=(n,f)=>Array.from({length:n},(_,j)=>f(j)).join('')
 const mountain='<path d="M0 96L55 70 84 83 149 46 186 75 205 71 251 96 313 52 342 68 367 57 440 94V175H0Z" fill="#323458" opacity=".65"/><path d="M0 100L76 67 151 107 185 93 238 119 304 88 323 92 376 66 440 86V175H0" fill="#252c46"/><path d="M0 123Q80 88 198 125T440 101V175H0" fill="#131d30"/>'
 const tree=(x,y,h)=>'<path transform="translate('+x+' '+y+') scale('+h+')" fill="#0c1727" d="M0 0L-8 20H-5L-12 33H-7L-14 46H14L7 33H12L5 20H8Z"/>'
 const balloon='<path d="M-9 17C-18 5 -31 -7 -25 -24C-16 -50 16 -50 25 -24C31 -7 18 5 9 17Z" fill="#ff653e"/><path d="M-4 17Q-26 -34 0 -41Q22 -35 4 17Z" fill="#ffd178"/><path d="M-7 17L-4 24H4L7 17M-5 24V31H5V24" fill="#49283b"/>'
 const ball=(x,y,s=1)=>'<g transform="translate('+x+' '+y+') scale('+s+')">'+balloon+'</g>'
 const line=(d,c='#bcfff0',w=2)=>'<path d="'+d+'" stroke="'+c+'" fill="none" stroke-width="'+w+'"/>'
 const frame=line('M164 62V40H186M254 40H276V62M164 95V117H186M254 117H276V95','#fff')
 const stars=repeat(67,j=>'<circle cx="'+(j*137%440)+'" cy="'+(j*j*47%85)+'" r="'+(j%3*.28+.25)+'" fill="white"/>')
 const film=repeat(22,j=>'<rect x="'+(j*20+3)+'" y="4" width="11" height="7" rx="1" fill="#ede0c4"/><rect x="'+(j*20+3)+'" y="159" width="11" height="7" rx="1" fill="#ede0c4"/>')
 let art=mountain+ball(220,81)
 switch(k){
 case 'hero':
 art=stars+'<circle cx="315" cy="75" r="53" fill="#ffb471" opacity=".2"/><circle cx="315" cy="75" r="41" fill="#ffda99"/>'+mountain+repeat(38,j=>tree(j*13,125+Math.sin(j*.44)*13,1.8))+ball(263,65,.97)+ball(365,48,.4)+tree(431,38,3.6)+tree(408,80,2.6)
 break
 case 'stage':
 art=repeat(15,j=>line('M220 67L'+(j*60-200)+' 170','#87eee7',.7))+repeat(8,j=>line('M0 '+(70+j*j*2)+'H440','#a8eee9',.7))+line('M166 61L241 38 285 55 219 80Z M166 61V111L219 135V80 M219 135L285 106V55 M166 111L241 89V38M241 89L285 106','#fff')+line('M84 88L166 61V111Z M84 88L94 124M84 88L74 124','#ffe89b',3)
 break
 case 'world':case 'day':
 art='<rect x="220" width="220" height="170" fill="#1c2258"/><g clip-path="url(#'+id+'half)">'+stars+'<circle cx="318" cy="59" r="20" fill="#deecff"/></g><circle cx="133" cy="68" r="30" fill="#ffe897"/>'+art+line('M220 0V170','#fff')+'<circle cx="220" cy="109" r="10" fill="#fff"/>'+line('M216 106V112M224 106V112','#23254b')
 if(k==='world')art+=ball(361,41,.42)+ball(79,67,.57)
 break
 case 'performance':art=mountain+stars+ball(220,81)+frame+line('M220 0V170','#91f1d2',2);break
 case 'matte':art='<rect width="440" height="170" fill="url(#'+id+'check)"/><g transform="translate(-24 12)">'+mountain+'</g>'+ball(226,75,1.35)+line('M174 16H278V127H174Z','#9fffe4');break
 case 'relight':art=stars+mountain+'<circle cx="221" cy="85" r="72" fill="url(#'+id+'glow)"/>'+ball(220,81,1.5)+repeat(38,j=>line('M'+(j*4+282)+' 137v-'+(6+Math.abs(Math.sin(j*.29)*29)+j%5*3),'#ffd497',2));break
 case 'lens':art='<g filter="url(#'+id+'blur)">'+mountain+repeat(12,j=>ball(j*41,48+j*17%64,.6))+'</g>'+ball(220,81)+frame;break
 case 'film':art+='<g opacity=".38" filter="url(#'+id+'noise)"><rect width="440" height="170"/></g>'+line('M0 8H440M0 162H440','#161317',16)+film;break
 case 'smooth':case 'stop':art=mountain+repeat(5,j=>ball(66+j*77,k==='stop'?110-j*15:75+18*Math.cos(j),.79))+repeat(4,j=>line('M'+(104+77*j)+' 0V170','#101521',5))+(k==='smooth'?line('M183 3H257V167H183Z','#ff685a',5):repeat(5,j=>line('M'+(44+j*77)+' 152h44','#ffc775',5)));break
 case 'steady':art+=line('M0 123l32 -36 18 27 33 -25 26 16 31 -21 40 7 46 -3H440','#97ffe3')+frame;break
 case 'transfer':art=mountain+line('M0 120C85 147 158 -11 240 74S358 119 440 33','#fff')+ball(103,85,.65)+ball(337,99,1.1)+'<circle cx="240" cy="74" r="6" fill="#fff"/>';break
 case 'handheld':art='<g transform="rotate(-7 220 85) scale(1.1) translate(-20 -5)">'+art+'</g>'+frame+line('M90 50l-6 41M103 56l-4 29M333 54l-5 36M345 50l-7 45','#ffeca8',3)
 }
 return '<svg aria-hidden="true" viewBox="0 0 440 170" preserveAspectRatio="xMidYMid slice"><defs><linearGradient id="'+id+'" x2="0" y2="1"><stop stop-color="'+top+'"/><stop offset=".62" stop-color="'+bottom+'"/></linearGradient><clipPath id="'+id+'half"><rect x="220" width="220" height="170"/></clipPath><radialGradient id="'+id+'glow"><stop stop-color="#ffe6bd"/><stop offset="1" stop-color="#ffc18e" stop-opacity="0"/></radialGradient><pattern id="'+id+'check" width="28" height="28" patternUnits="userSpaceOnUse"><path fill="#222638" opacity=".4" d="M0 0H14V14H0ZM14 14H28V28H14Z"/></pattern><filter id="'+id+'blur"><feGaussianBlur stdDeviation="6"/></filter><filter id="'+id+'noise"><feTurbulence baseFrequency=".75" numOctaves="3"/></filter></defs><rect width="440" height="170" fill="url(#'+id+')"/>'+art+'</svg>'
}
