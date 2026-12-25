// All coordinates use the shorter side as a reference. The observer view and
// the orbital view describe the same occultation. Sizes are illustrative.
(()=>{
const {cos,sin,PI,pow}=Math,tau=PI*2;
const ease=u=>u*u*(3-2*u);
const seed=n=>()=>((n=Math.imul(n,1664525)+1013904223>>>0)/4294967296);
function draw({ctx:g,width:W,height:H,t,cueIndex:ci,cueProgress:cp,scene}){
 const k=Math.min(W,H)/1000,w=W/k,h=H/k,v=w<h;
 g.scale(k,k);
 const round=(x,y,r,c)=>{g.fillStyle=c;g.beginPath();g.arc(x,y,r,0,tau);g.fill()};
 const text=(x,y,s,size,c,weight=500,align='left')=>{g.font=weight+' '+size+'px "Microsoft YaHei",sans-serif';g.fillStyle=c;g.textAlign=align;g.fillText(s,x,y)};
 const line=(x,y,x1,y1,c,l=1.5)=>{g.beginPath();g.moveTo(x,y);g.lineTo(x1,y1);g.strokeStyle=c;g.lineWidth=l;g.stroke()};
 const shade=(x,y,r,stops)=>{let a=g.createRadialGradient(x,y,0,x,y,r);stops.forEach(([pos,c])=>a.addColorStop(pos,c));return a};
 const r=seed(44);
 g.fillStyle='#060c17';g.fillRect(0,0,w,h);
 const cx=w*.5,cy=h*(v?.464:.477),rad=v?252:236;
 round(cx,cy,w,shade(cx,cy,w,[[0,'#15243b'],[.62,'#080e1b'],[1,'#040913']]));
 for(let i=0;i<610;i++){
   const x=r()*w,y=r()*h;g.globalAlpha=.19+.58*r();round(x,y,r()**3*1.63+.28,'#d4e4ff')
 }
 g.globalAlpha=1;
 function sun(x,y,R){
  round(x,y,R*3.4,shade(x,y,R*3.4,[[0,'#fff7b2'],[.28,'#ffac41ef'],[.37,'#fe7b2839'],[.75,'#df4d1514'],[1,'#e54a0000']]));
  g.save();g.translate(x,y);g.rotate(.024*t);
  for(let i=0;i<1150;i++){
    let a=r()*tau,L=R*(1.015+(.55+.35*cos(6*a)+.17*sin(17*a))*r()**3);
    line(R*.97*cos(a),R*.97*sin(a),L*cos(a+.026),L*sin(a+.026),'#ffcb7011',1+r()*3);
  }
  round(0,0,R,shade(0,0,R,[[0,'#fffddb'],[.68,'#ffda82'],[.95,'#f78932'],[1,'#ffe8ab']]));
  for(let i=0;i<4200;i++){let a=r()*tau,f=R*Math.sqrt(r())*.985;round(f*cos(a),f*sin(a),.46+r()*R*.013,i%2?'#d347171f':'#fff6a931')}
  g.restore()
 }
 const heading=scene.heading||'日食是怎样发生的？';
 text(79,h*.089,scene.chapter||'01   /   地面视角',v?25:21,'#efba6f',600);
 text(76,h*.089+68,heading,v?49:46,'#f5f7f8',650);
 if(scene.key==='eclipse'){
  let progress=ci===0?.48*ease(cp):.48+.52*ease(cp);
  let dx=-rad*2.21*(1-progress),x=cx+dx;
  sun(cx,cy,rad);
  round(x,cy,rad*1.012,'#080d18');
  const glow=shade(x,cy,rad*1.014,[[0,'#070e19'],[.93,'#09111d'],[.991,'#161922'],[1,'#734628']]);round(x,cy,rad*1.014,glow);
  const sparkle=.08+Math.exp(-(((progress-.957)/.044)**2));
  let X=cx+rad,Y=cy+2;
  round(X,Y,124,shade(X,Y,124,[[0,'#fffdec'],[.12,'#ffdb8fa1'],[1,'#ffa05a00']]));
  g.globalAlpha=Math.min(1,sparkle);line(X-122,Y,X+122,Y,'#fff0c9',2);round(X,Y,15,'#fffbe2');g.globalAlpha=1;
  let a=Math.max(162,x-rad*.62);
  line(a,cy-rad*.22,a-47,cy-rad*.22-62,'#e1ebfc99');line(a-47,cy-rad*.22-62,a-109,cy-rad*.22-62,'#e1ebfc99');
  text(Math.max(42,a-109),cy-rad*.22-79,'月球',28,'#e8edf6',600);
  text(cx,cy+rad+81,progress>.994?'日全食':progress>.11?'日偏食':'遮挡开始前',32,'#ffd089',600,'center');
 }else{
  const L=w*.154,R=w*.836,mid=w*(.511+.087*ease(t)),a=v?116:143,b=a*.254,earth=a*.765;
  const dy=(1-ease(Math.min(1,ci===0?cp:1)))*-a*.9;
  const y=cy+dy;
  for(let i=-2;i<=2;i++){
   const dx=((t*5+i+5)%1)*(R-L);
   line(L,cy+i*a*.54,R,cy+i*a*.54,'#ffc56f40');round(L+dx,cy+i*a*.54,3.2,'#ffe9ac');
  }
  sun(L,cy,a);
  round(R,cy,earth+6,'#6fbeeb6e');
  g.save();g.beginPath();g.arc(R,cy,earth,0,tau);g.clip();
  round(R,cy,earth,shade(R-earth*.56,cy-earth*.47,earth*1.41,[[0,'#99e6e6'],[.37,'#247eba'],[.73,'#102a5a'],[1,'#081127']]));
  for(let i=0;i<1200;i++){
   let p=r()*tau,q=Math.sqrt(r())*earth;
   const u=cos(p)*q,v=sin(p)*q;
   if(sin(u*.066)+cos(v*.093)+sin((u+v)*.08)>.65&&u<earth*.5)round(R+u-9*t,cy+v,4+2*sin(i*42),'#7fb299ac')
  }
  g.restore();
  g.fillStyle='#020513c9';g.beginPath();g.moveTo(mid,y-b);g.lineTo(R-earth*.78,cy+dy*1.8-9);g.lineTo(R-earth*.78,cy+dy*1.8+9);g.lineTo(mid,y+b);g.fill();
  round(mid,y,b,shade(mid-b*.66,y,b*1.43,[[0,'#e5dbbe'],[.54,'#766e6b'],[1,'#181e2c']]));
  for(const [px,py,label] of [[L,cy,'太阳'],[mid,y,'月球'],[R,cy,'地球']])text(px,py+a+68,label,31,'#ecf4fb',550,'center');
  if(ci>0){
    let px=R-earth;
    round(px,cy,8,'#ffb65b');line(px,cy,px-55,cy-183,'#ffcb83');text(px-60,cy-204,'本影',29,'#ffcb83',600,'center');
  }
  text(cx,cy+a+153,'示意图 · 大小和距离未按比例绘制',23,'#98aec8',400,'center')
 }
}
window.shots={eclipse:draw,shadow:draw};
})();
