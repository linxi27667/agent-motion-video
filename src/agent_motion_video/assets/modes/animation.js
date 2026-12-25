// Night ferry. The fox follows a real trajectory. Each paw lands in world space.
(()=>{
const {sin,cos,PI,pow,sqrt,abs,min,max,exp}=Math,TAU=2*PI;
const clamp=x=>max(0,min(1,x)),S=(a,b,x)=>{const u=clamp((x-a)/(b-a));return u*u*(3-2*u)};
function seed(n){return ()=>((n=Math.imul(n,1664525)+1013904223>>>0)/4294967296)}
let lake;
window.prepareStudio=()=>{lake=document.createElement('canvas')};
window.shots={cross:({ctx:g,width:W,height:H,t,scene})=>{
 const s=t*12,port=W<H,K=H/(port?1640:900),w=W/K,h=H/K,ground=h*.704;
 if(lake.width!==W||lake.height!==H){lake.width=W;lake.height=H}
 const settings=scene.style||{},fur=settings.fur||'#ef6228',gold=settings.light||'#ffcf65';
 const leaps=[[1.36,2.4,0,325,151],[3.08,4.27,325,724,186],[5.13,6.46,724,1178,224],[6.88,8.17,1178,1568,175]];
 let x=0,alt=0,jump=0,bend=0,tilt=0,stretch=0,impact=0;
 for(const [a,b,x0,x1,y] of leaps){
  const u=clamp((s-a)/(b-a)),air=4*u*(1-u);
  x+=(x1-x0)*u;alt+=air*y;jump+=air;
  tilt+=-.38*sin(TAU*u);stretch+=sin(PI*u);
  bend+=exp(-(((s-a+.12)/.118)**2))+.77*exp(-(((s-b-.07)/.114)**2));
  impact+=exp(-(((s-b)/.185)**2));
 }
 const cam=leaps.reduce((a,[l,r,i,j])=>a+(j-i)*S(l-.31,r+.37,s),0);
 const px=w*(port?.43:.398)+x-cam+S(8.21,10,s)*w*.047;
 const origin=px-x;
 const poly=(p,c)=>{g.beginPath();for(let i=0;i<p.length;i+=2)g.lineTo(p[i],p[i+1]);g.closePath();g.fillStyle=c;g.fill()};
 const path=(d,c)=>{g.fillStyle=c;g.fill(new Path2D(d))};
 const disk=(x,y,r,c,ry=r,theta=0)=>{g.beginPath();g.ellipse(x,y,r,ry,theta,0,TAU);g.fillStyle=c;g.fill()};
 const gradient=(y,Y,colors)=>{let a=g.createLinearGradient(0,y,0,Y);colors.forEach((c,i)=>a.addColorStop(i/(colors.length-1),c));return a};
 function glow(x,y,r,c){const a=g.createRadialGradient(x,y,0,x,y,r);a.addColorStop(0,c);a.addColorStop(1,c.slice(0,7)+'00');disk(x,y,r,a)}
 const stroke=(p,col,width)=>{g.beginPath();for(let i=0;i<p.length;i+=2)g.lineTo(p[i],p[i+1]);g.strokeStyle=col;g.lineWidth=width;g.stroke()};
 g.scale(K,K);g.lineCap='round';g.lineJoin='round';
 g.fillStyle=gradient(0,ground,['#0b102a','#173155','#28607a','#5a999e','#ffa772']);g.fillRect(0,0,w,h);
 let r=seed(1990);
 const moonX=w*.786-cam*.081,moonY=h*.247;
 for(let i=0;i<270;i++){let cx=r()*(w+140)-cam*.054,cy=r()*ground*.7,rad=.38+pow(r(),5)*1.7;
 g.globalAlpha=(.41+.4*sin(s*1.5+i))*(1-cy/ground);disk(cx,cy,rad,'#fff6da')}
 g.globalAlpha=1;glow(moonX,moonY,312,'#ffdf9366');glow(moonX,moonY,143,'#fff5b569');
 disk(moonX,moonY,85,gradient(moonY-85,moonY+85,['#fffde8','#ffe99e']));
 for(let i=0;i<24;i++){let a=r()*TAU,v=70*r();disk(moonX+v*cos(a),moonY+v*sin(a),r()*10,'#dd95431a')}
 for(let i=0;i<30;i++){
  let y=h*(.165+.34*r()),cx=(r()*(w+720)+s*(3+r()*5)-cam*.09)-290;
  disk(cx,y,80+170*r(),'#e9d5c119',1+7*r());
 }
 function pine(x,y,H,col,id){
  const R=seed(id+490);g.save();g.translate(x,y);g.scale(H/100,H/100);
  poly([-1.35,0,0,-100,1.35,0],col);
  for(let j=0;j<11;j++){
   let v=3+j*7.36,y=-100+v,a=2+v*.207;
   for(let d of [-1,1]){
    let b=(.64+R()*.53)*a*d;
    poly([0,y-5,b*.52,y+4,b,y+7+R()*5,b*.68,y+9,b*.86,y+13,b*.31,y+10,b*.45,y+14,0,y+9],col)
   }
  }g.restore()
 }
 for(let j=0;j<4;j++){
  let col=['#51778a','#345a72','#1c4359','#103044'][j],dx=cam*[.118,.204,.35,.52][j];
  let step=[32,24,14,19][j],R=seed(900+j),pts=[-200,ground+4];
  for(let k=-3;k<Math.ceil((w+1100)/step)+5;k++){
   let a=k*step,xx=a-dx,y=ground-(.286-j*.061)*h+sin(k*.16+1.9*j)*h*(.087-j*.014)+cos(a*.013+j)*23+(R()-.5)*(j<2?43:18);
   const variety=R();if(j>1&&xx>-80&&xx<w+90)pine(xx,y+9,(j===2?35:62)*(1.1+sin(k*.18)*.45+variety),col,k+j*156);
   pts.push(xx,y)
  }
  pts.push(w+180,ground+4);poly(pts,col);
  g.fillStyle=gradient(ground-h*.19,ground,['#67c2c500','#64bcca42']);g.fillRect(0,ground-h*.19,w,h*.19)
 }
 for(let j=0;j<3;j++){
  let bx=w*.22-cam*.062+j*43,by=h*.308+sin(s*1.6+j)*16-10*j;
  let off=sin(s*5+j)*6;stroke([bx-10,by+off,bx-5,by-1,bx,by+2,bx+6,by-1,bx+11,by+off],'#1b364a',1.8)
 }
 // Reflect the procedurally drawn skyline, then replace bands by moving water ripples.
 const l=lake.getContext('2d');l.drawImage(g.canvas,0,0);
 g.save();g.beginPath();g.rect(0,ground,w,h-ground);g.clip();g.translate(0,2*ground);g.scale(1,-1);g.drawImage(lake,0,0,w,h);g.restore();
 g.fillStyle=gradient(ground,h,['#193d5c55','#0c3855aa','#081931']);g.fillRect(0,ground,w,h-ground);
 r=seed(401);
 for(let i=0;i<400;i++){
  let a=r(),y=ground+(h-ground)*a,xx=r()*w+sin(i+3*s)*6;
  let shine=Math.abs(xx-moonX)<18+a*86*r();disk(xx,y,3+r()*(10+a*31),shine?'#ffe19385':'#9edbd32e',.34+r()*1.19)
 }
 function island(cx,y,a,k){
  let R=seed(k+929);disk(cx,y+13,a*1.25,'#071725aa',16);
  poly([cx-a,y+5,cx-a*.82,y-24,cx-a*.51,y-31,cx+a*.51,y-31,cx+a*.87,y-21,cx+a,y+3,cx+a*.63,y+11,cx-a*.7,y+8],'#112739');
  poly([cx-a*.85,y-22,cx-a*.48,y-33,cx+a*.44,y-33,cx+a*.85,y-20,cx+a*.25,y-16,cx-a*.5,y-17],'#477579');
  poly([cx-a*.85,y-22,cx-a*.48,y-33,cx+a*.44,y-33,cx+a*.85,y-20,cx+a*.49,y-25,cx-a*.54,y-26],'#95baa0');
  for(let i=0;i<36;i++){
   let xx=cx+a*(R()>.5?1:-1)*(.54+R()*.29),v=4+R()**2*34;
   poly([xx-2,y-22,xx+sin(i*12)*v*.45+sin(s*2+i)*3,y-22-v,xx+2,y-22],R()>.45?'#38675a':'#86a575')
  }
  for(let i=0;i<6;i++)disk(cx+(R()-.5)*a*2,y+6+i*3,7+R()*a*.47,'#4c8f9c98',1);
 }
 for(const [k,pos] of [0,325,724,1178,1568].entries())island(origin+pos,ground+33,[196,100,106,107,203][k],k);
 for(const [,end,,site] of leaps){
  let u=s-end;if(u<0||u>1.45)continue;
  g.save();g.globalAlpha=1-u/1.45;g.strokeStyle='#83cfdb';g.lineWidth=1.65;
  g.beginPath();g.ellipse(origin+site,ground+42,81+u*116,8+u*17,0,0,TAU);g.stroke();
  for(let j=0;j<17;j++){let k=u/(.39+.021*j);if(k>1)continue;disk(origin+site+(j%2?1:-1)*(83+56*k+11*cos(j)),ground+36-4*k*(1-k)*(16+j*2.2),1.6,'#9cf7ed',3)}
  g.restore()
 }
 const fy=ground-alt+4*impact,tail=sin(s*3.4)*.124,look=S(8.19,9.15,s),blink=[.8,2.65,4.7,8.5,10.62].reduce((a,b)=>a+exp(-(((s-b)/.07)**2)),0);
 function fox(){
  g.save();g.translate(px,fy);g.scale(1+.066*bend,.99-.145*bend);g.translate(0,-61);g.rotate(tilt);
  g.save();g.translate(-45,-3);g.rotate(tail+.19*jump-.31*look);
  path('M6 12 C-25 51 -101 43 -129 -36 Q-102 -21 -85 -24 C-44 -27 -27 4 3 -13Z','#ac361e');
  path('M8 0 Q-21 23 -60 15 Q-110 8 -129 -36 C-76 -15 -67 -46 -12 -13Z',fur);
  path('M-129 -36 Q-102 -23 -81 -25 L-88 -14 L-75 -13 L-84 -2 L-71 7 Q-75 15 -73 21 Q-112 7 -129 -36','#ffebbc');
  g.restore();
  for(const pair of [0,1])for(let side of [-1,1]){
   const base=side===-1?-35:36,dk=side===-1?-1:1,x=base+dk*jump*(31+pair*15)+(pair?6:-6),y=61-jump*(11+pair*12)-4*impact;
   const bend=side===-1?-13:6;
   stroke([base,2,base+bend+dk*jump*23,31-jump*12,x,y-5,x+7,y-5],pair?'#411f24':'#2d1e2a',pair?11:9);
   stroke([base,1,base+bend*.58+dk*jump*15,19-jump*7],pair?fur:'#b14324',21)
  }
  g.scale(1+.096*stretch,1);disk(-1,-3,58,fur,32);
  path('M-51 -17 Q-25 -48 27 -42 L51 -67 L55 -8 Q51 33 16 25 Q-40 31 -51 -17',fur);
  path('M-25 20 Q28 18 27 -28 L71 -38 Q60 7 36 22 L38 16 L22 25 L25 20 Q3 30 -25 20','#ffdc9c');
  g.translate(45,-54+sin(3*s)*2);g.rotate(-.24*look-.086*jump+.047*sin(3*s));
  path('M8 -16 L24 -56 Q39 -29 29 -10Z','#af3924');
  path('M-22 -10 L-34 -61 Q-7 -52 3 -26 Q30 -27 36 -1 L62 10 Q42 37 4 31 L-24 21 L-15 16 L-36 11Z',fur);
  path('M-20 -26 L-27 -51 Q-10 -43 -6 -31Z','#642338');
  path('M-31 10 Q-2 13 9 0 Q22 14 60 10 Q44 39 2 31 L-20 23 L-9 19Z','#fff0c9');
  disk(57,10,6,'#301b22',4.8,-.23);disk(18,-6,4.4,'#241724',max(.73,5.45*(1-blink)));if(blink<.5)disk(19,-8,1.4,'#fff4c9');
  g.restore()
 }
 fox();
 // A single firefly comes to rest on the nose, then divides into a small constellation.
 const catchTime=S(8.12,9.6,s),burst=S(9.65,11.96,s);
 let ax=px+104+(1-catchTime)*(108+cos(4*s)*51),ay=ground-119+(1-catchTime)*(-61-alt*.71+sin(4*s)*45);
 for(let i=0;i<44;i++){
  const u=i===0?1:burst;if(!u)continue;
  const b=i*2.4,rad=burst*(44+sqrt(i)*43);
  let xx=ax+rad*cos(b+.51*burst)+sin(i+s*4)*3,yy=ay+rad*sin(b)*.56-burst*(94+71*sin(i*8))+3*cos(i+s*3);
  const k=(i===0?1:.35+.21*sin(i+4*s))*u;
  glow(xx,yy,59*k,gold+'73');glow(xx,yy,21*k,gold+'bb');disk(xx,yy,5.1*k,'#fff3bd');
 }
 r=seed(743);
 for(let i=0;i<61;i++){let a=r()*w,b=h*(.3+r()*.64)+10*sin(i+s*1.9);let k=1+sin(s*2.8+i*3.4)*.61;glow(a,b,9*k,'#f4c96548');disk(a,b,1.2*k,'#ffde8f')}
 // Passing dark pines, reeds and near-bank silhouettes.
 for(let i=-1;i<7;i++){let xx=i*710-1.18*cam-52;if(xx>-165&&xx<w+165){g.globalAlpha=S(220,419,abs(xx-px));pine(xx,ground+110,462+sin(i)*107,'#091d30',i+206);g.globalAlpha=1}}
 r=seed(84);
 for(let j=0;j<100;j++){let a=(r()*(w+3700)-cam*1.59),b=h-(60+83*(.5+.5*sin(j*4.73)));if(a<0||a>w)continue;stroke([a,h,a-3,b+23,a+sin(j+s)*5,b],'#071625',3);stroke([a+sin(j+s)*5,b,a+sin(j+s)*6,b-21],'#091829',9)}
 g.fillStyle=gradient(h*.875,h,['#07142800','#071325de']);g.fillRect(0,h*.875,w,h*.125);
}};
})();
