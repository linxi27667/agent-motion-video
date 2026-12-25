// SECTOR 07 | procedural cinema study. XYZ: right, up, forward. Units: metres.
(()=>{
"use strict";
const {sin,cos,sqrt,abs,pow,min,max,PI,exp}=Math,T=PI*2;
const add=(a,b)=>a.map((x,i)=>x+b[i]), sub=(a,b)=>a.map((x,i)=>x-b[i]), mul=(a,k)=>a.map(x=>x*k),
cross=([x,y,z],[a,b,c])=>[y*c-z*b,z*a-x*c,x*b-y*a],unit=v=>mul(v,1/(Math.hypot(...v)||1));
const sat=x=>min(1,max(0,x)),ease=(l,h,t)=>{let f=sat((t-l)/(h-l));return f*f*(3-2*f)};
const rand=seed=>()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
const axis=[[1,0,0],[0,1,0],[0,0,1]],up=axis[1];
const colors=new Map();
function rgb(n){if(Array.isArray(n))return n;if(!colors.has(n)) colors.set(n,[n>>16,n>>8&255,n&255].map(x=>x/255));return colors.get(n)}
class Mesh{
 constructor(){this.v=[];this.i=[]}
 vertex(p,n,c,m,u=0,v=0){this.v.push(...p,...n,...rgb(c),m,u,v)}
 quad(p,a,b,c,m=0,flip=false){
  const k=this.v.length/12,n=mul(unit(cross(a,b)),flip?-1:1);
  for(let j=0;j<4;j++)this.vertex(add(p,add(mul(a,(j%2)-.5),mul(b,(j>>1)-.5))),n,c,m,j%2,1-(j>>1));
  this.i.push(k,k+1,k+2,k+2,k+1,k+3)
 }
 box(x,y,z,w,h,d,c,m=0){
  const r=[w,h,d],p=[x,y,z];
  for(let i=0;i<3;i++)for(let f of [-1,1]){
   let a=(i+1)%3,b=(i+2)%3;
   this.quad(add(p,mul(axis[i],r[i]*.5*f)),mul(axis[a],r[a]),mul(axis[b],r[b]),c,m,f<0)
  }
 }
 tube(path,r,c,m=0,N=9,cap=true){
  // Cubic subdivision for organic silhouettes. Preserve rigid pipe endpoints.
  if(Array.isArray(r)&&path.length>=3 && (m===11 || m===10 || m===1)){
    const points=path.map((p,i)=>[...p,r[i]]),last=points.length-1;
    const samples=[],steps=m===1?5:m===11?4:path.length<40?3:1;
    for(let j=0;j<last;j++){
     const a=points[max(0,j-1)],b=points[j],c=points[j+1],d=points[min(last,j+2)];
     for(let k=0;k<steps;k++){
      const t=k/steps;
      samples.push(b.map((v,h)=>v+.5*t*((c[h]-a[h])+t*(2*a[h]-5*v+4*c[h]-d[h]+t*(3*(v-c[h])+d[h]-a[h])))));
     }
    }
    samples.push(points[last]);path=samples.map(q=>q.slice(0,3));r=samples.map(q=>max(.0002,q[3]));
    N=max(N,m===1?18:m===11?10:11);
  }
  const k=this.v.length/12;let right=null;
  for(let j=0;j<path.length;j++){
   const p=path[j],dir=unit(sub(path[min(path.length-1,j+1)],path[max(0,j-1)]));
   if(!right)right=abs(dir[1])>.92?axis[0]:up;
   const side=unit(cross(dir,right));right=unit(cross(side,dir));
   const radius=typeof r==="number"?r:r[j];
   const lo=max(0,j-1),hi=min(path.length-1,j+1);
   const slope=Array.isArray(r)?(r[hi]-r[lo])/max(.00001,Math.hypot(...sub(path[hi],path[lo]))):0;
   for(let i=0;i<N;i++){
    let a=i*T/N,n=add(mul(right,cos(a)),mul(side,sin(a))),q=k+j*N+i,b=k+j*N+(i+1)%N;
    this.vertex(add(p,mul(n,radius)),slope?unit(sub(n,mul(dir,slope))):n,c,m,i/N,j/(path.length-1));
    if(j)this.i.push(q-N,q,b,b,b-N,q-N);
   }
   if(cap&&(j===0||j===path.length-1)){
    let b=k+j*N;for(let i=1;i<N-1;i++)this.i.push(b,b+i,b+i+1)
   }
  }
 }
 pipe(a,b,r,c,m=0,n=10){this.tube([a,b],r,c,m,n)}
 upload(g,stream=false){
  if(!this.vao){
   this.vao=g.createVertexArray();this.buf=g.createBuffer();this.idx=g.createBuffer();
   g.bindVertexArray(this.vao);g.bindBuffer(g.ARRAY_BUFFER,this.buf);g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,this.idx);
   [3,3,3,1,2].forEach((n,j)=>{g.enableVertexAttribArray(j);g.vertexAttribPointer(j,n,g.FLOAT,false,48,[0,12,24,36,40][j])});
  }
  g.bindVertexArray(this.vao);g.bindBuffer(g.ARRAY_BUFFER,this.buf);
  g.bufferData(g.ARRAY_BUFFER,new Float32Array(this.v),stream?g.DYNAMIC_DRAW:g.STATIC_DRAW);
  g.bufferData(g.ELEMENT_ARRAY_BUFFER,new Uint32Array(this.i),stream?g.DYNAMIC_DRAW:g.STATIC_DRAW);
  this.count=this.i.length;
  this.lines=g.createBuffer();g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,this.lines);
  const indices=new Uint32Array(this.count*2);
  for(let i=0;i<this.count;i+=3){
    let j=i*2;const a=this.i[i],b=this.i[i+1],c=this.i[i+2];
    indices[j]=a;indices[j+1]=b;indices[j+2]=b;indices[j+3]=c;indices[j+4]=c;indices[j+5]=a;
  }
  g.bufferData(g.ELEMENT_ARRAY_BUFFER,indices,g.STATIC_DRAW);
  this.v=[];this.i=[];
 }
 draw(g,wire=false){
  g.bindVertexArray(this.vao);g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,wire?this.lines:this.idx);
  g.drawElements(wire?g.LINES:g.TRIANGLES,wire?this.count*2:this.count,g.UNSIGNED_INT,0)
 }
}
const iron=0x41484b,edge=0x888b83,black=0x161c21,rust=0x6f2c21,cream=0xc1b89c,amber=0xe9a933;
function corridor(){
 let a=new Mesh(),r=rand(3997);
 const box=(...x)=>a.box(...x),pipe=(...x)=>a.pipe(...x);
 // Structural concrete, painted steel wainscoting, drainage channels.
 // Cable trays, bright drainage lips and recessed fasteners catch grazing light.
 for(let f of [-1,1]){
  for(let x of [1.633,1.948])box(f*x,.017,15,.017,.034,38,0x66635a,2);
  for(let z=-1;z<32;z+=.31)box(f*1.79,.018,z,.284,.019,.017,0x434345,2);
  for(let j=0;j<3;j++)pipe([f*(.56+j*.041),3.28,-3],[f*(.56+j*.041),3.28,32],.014,j===0?0x875a2c:black,2,9);
 }
 box(0,3.45,15,4.25,.12,38,0x616269,1);
 for(const f of [-1,1]){
  box(f*2.15,1.68,15,.12,3.48,38,0x899398,1);
  box(f*2.083,.65,15,.017,1.3,38,0x37585c,1);
  box(f*2.07,1.33,15,.02,.06,38,0x974838,1);
  box(f*2.03,.125,15,.13,.25,38,0x2e3536);
  box(f*1.79,.009,15,.31,.018,38,0x252824,5);
  for(let j=0;j<5;j++){
   let y=[.56,.78,2.74,3.04,3.18][j],rad=[.093,.046,.123,.068,.025][j],x=f*(1.84-.08*(j==3));
   pipe([x,y,-4],[x,y,34],rad,[rust,edge,rust,iron,black][j],2,16);
   for(let z=-2;z<34;z+=2.25){
    pipe([x,y,z],[x,y,z+.094],rad+.016,iron,2);
    box(f*1.97,y,z+.04,.22,.042,.069,edge);
    if(j===2)pipe([x,y,z+.13],[x,y,z+.15],rad+.006,edge);
   }
  }
  for(let k=0;k<5;k++){
   let x=f*(.89+.135*k);pipe([x,3.17,-4],[x,3.17,34],k==1?.079:.041,[iron,0x673027,black,iron,black][k],2)
  }
  for(let k=-1;k<7;k++){
   let z=k*5+2;
   // Expansion joints and lugs on the risers.
   for(let s of [-1,1]){
    const x=1.84*f,q=z+s*.41;
    pipe([x,.56,q-.033],[x,.56,q+.033],.129,0x433e3b,2,22);
    for(let i=0;i<8;i++){
     const y=.56+.108*cos(i*T/8),X=x+.108*sin(i*T/8);
     pipe([X,y,q-.046],[X,y,q+.046],.011,edge,2,6);
    }
   }
   for(let i=0;i<4;i++){
    let x=f*(1.62+i*.049),y=2.91+i*.041;
    pipe([x,y,z-2.5],[x,y,z+2.5],.016,i%2?0x343738:0x663126,2,8);
   }
   // Heavy ribs, splice plates, wall seams and fasteners.
   box(f*1.997,1.67,z,.19,3.34,.16,iron);
   for(let s of [-1,1])box(f*1.985,1.67,z+s*.086,.27,3.34,.026,0x575655);
   box(f*1.882,1.64,z,.03,.67,.325,0x474443);
   for(let j=0;j<4;j++)box(f*1.858,1.64+(j<2?-.25:.25),z+(j%2?-.107:.107),.032,.036,.036,edge);
   for(let j=1;j<5;j++)box(f*2.067,1.69,z+j,.02,3.38,.014,0x383f3d);
   let D=z+2.45;
   if(k>=0){
    // Embossed numbered enamel plates, junctions and a run of insulated wiring.
    let q=z+.783,X=2.012*f;
    box(X,1.894,q,.116,.51,.407,0x2b3231,2);
    a.quad([f*1.95,1.897,q],[0,0,-f*.38],[0,.48,0],cream,30+k,f>0);
    for(const s of [-1,1])for(const side of [-1,1])
      pipe([f*1.953,1.89+s*.209,q+side*.155],[f*1.94,1.89+s*.209,q+side*.155],.009,edge,2,7);
    for(let j=0;j<2;j++)pipe([f*2.01,2.134,q+.088*j],[f*2.01,2.999,q+.088*j],.019,iron,2,12);
    for(let j=0;j<3;j++){
     const x=f*(1.836-j*.031),d=z+3.42;
     a.tube([[x,3.14,d-.69],[x,2.68,d-.69],[x,2.59,d-.662],[x,2.538,d-.57],[x,2.537,d-.13],
      [x,2.5,d-.02],[x,2.39,d],[x,1.205,d],[x,1.094,d-.04],[x,1.02,d-.12],[x,.994,d-.29]],.011,j===0?0x974620:0x151618,2,8);
    }
    for(let j=0;j<4;j++)box(f*1.805,1.32+j*.357,z+3.42,.126,.012,.038,edge,2);
    if((k+(f>0?1:0))%2===0){
      a.quad([f*2.054,1.88,z+4.185],[0,0,-f*.75],[0,.68,0],0xe1cf9b,37,f>0);
      const xx=f*1.925,q=z+4.13;
      box(xx,1.15,q,.206,.261,.331,0x674c32,2);
      box(f*1.808,1.15,q,.04,.242,.31,0x2b3030);
      for(let i=0;i<4;i++)box(f*1.784,1.174,q-.094+i*.059,.015,.053,.037,i===2?0xff581a:0x737468,i===2?3:2)
    }
    for(let y of [.56,2.74]){
     const radius=y>1?.126:.096;
     for(let j=0;j<3;j++){
      const b=z+1.15+.072*j;
      pipe([f*1.84,y,b],[f*1.84,y,b+.046],radius,j===1?0x1c2020:0xb78837,2,20)
     }
    }
   }
   if((k+8+(f>0?1:0))%3){
    box(f*2.028,1.22,D,.124,2.44,1.54,0x242b2e);
    box(f*1.955,1.19,D,.045,2.38,1.36,0x435456,2);
    for(let l of [-1,1])box(f*1.924,1.2,D+l*.748,.122,2.4,.067,iron);
    box(f*1.922,2.42,D,.122,.09,1.56,edge);
    box(f*1.919,1.76,D,.03,.53,.85,0x16191b);
    for(let l=0;l<8;l++)box(f*1.895,1.56+l*.06,D,.052,.019,.807,0x606663);
    box(f*1.883,1.04,D+.46,.096,.038,.27,edge);
    for(let h of [.32,1.29,2.03]){
     pipe([f*1.872,h,D-.678],[f*1.872,h+.155,D-.678],.029,edge,2,10);
     box(f*1.889,h+.081,D-.611,.042,.119,.13,iron);
    }
    for(let s of [-1,1])for(let h of [1.53,1.987])
     pipe([f*1.875,h,D+s*.38],[f*1.85,h,D+s*.38],.016,edge,2,7);
    box(f*1.901,2.202,D,.051,.086,.84,black);
    box(f*1.869,2.205,D-.243,.017,.022,.226,0xe8822e,3);
    a.quad([f*1.922,1.198,D-.17],[0,0,-f*.58],[0,.28,0],cream,(k%2?8:38),f>0);
   }else{
    box(f*1.976,1.74,D,.23,1.15,.94,0x656860);
    for(let l of [-1,1])box(f*1.845,1.74,D+l*.23,.036,1.06,.434,iron);
    for(let j=0;j<7;j++)box(f*1.804,1.65+j*.065,D+.22,.066,.025,.29,black);
    for(let j=0;j<3;j++)pipe([f*1.94,2.28,D-.31+j*.124],[f*1.94,3.3,D-.31+j*.124],.027,black);
   }
   // Enamel emergency bulkhead lights with wire protection.
   let x=f*1.766;
   box(f*1.839,2.057,z,.182,.536,.273,black);
   box(x,2.06,z,.16,.396,.207,0xff601c,3);
   for(let j=0;j<=5;j++)box(x,1.86+j*.08,z,.19,.017,.24,iron);
   for(let side of [-1,1])box(f*1.666,2.06,z+side*.073,.016,.427,.013,black);
   for(let side of [-1,1])box(x,2.06+side*.232,z,.215,.058,.283,iron);
   // Loops of slack power line and pipes bent around the valve wheel.
   if((k+10+(f>0?1:0))%2===0){
    let cx=f*1.655,cz=z+1.031,cy=1.174;
    pipe([cx,.56,cz],[cx,cy,cz],.047,iron);
    pipe([cx,cy,cz],[f*1.85,cy,cz],.041,iron);
    let loop=[];
    for(let l=0;l<=30;l++)loop.push([cx,cy+.204*cos(l*T/30),cz+.204*sin(l*T/30)]);
    a.tube(loop,.018,0x9f2a1a,2,7,false);
    for(let l=0;l<6;l++)pipe([cx,cy,cz],loop[l*5],.009,0x8e3522,2,6);
    pipe([cx-f*.025,cy,cz],[cx+f*.04,cy,cz],.041,edge,2,8);
   }
   // Loose cables with different slack along the length of the set.
   for(let j=0;j<4;j++){
    let path=[],sag=.19+.82*r(),x0=1.26+r()*.41;
    for(let l=0;l<=18;l++){let u=l/18;path.push([f*(x0-.28*sin(PI*u)+.035*sin(5*u+j)),3.116-sag*4*u*(1-u),z+5*u])}
    a.tube(path,.008+r()*.012,0x17191a,0,5,false)
   }
   if(f<0)continue;
   box(0,3.279,z,4.05,.16,.231,iron);
   box(0,3.175,z,3.98,.042,.29,edge);
   box(0,3.073,z,1.58,.124,.46,0x313232);
   for(let l=-1;l<=1;l++){
    pipe([-.68,2.985,z+l*.119],[.68,2.985,z+l*.119],.031,0xb6edff,4,18);
    for(let s of [-1,1])box(s*.694,2.986,z+l*.119,.064,.084,.095,iron);
   }
   for(let i=0;i<6;i++)box((i-2.5)*.249,2.94,z,.009,.011,.421,0x454949);
   for(let j=0;j<3;j++){
    let path=[],sag=.28+.61*r();
    for(let l=0;l<=20;l++){let u=l/20;path.push([-1.82+3.64*u,3.05-sag*4*u*(1-u),z+1.01+1.23*u+.06*j+.11*sin(6*u)])}
    a.tube(path,.011+.006*j,black,25,8,false)
   }
  }
 }
 // Pressure door, airlock markings.
 box(0,1.7,32.5,4.35,3.5,.26,0x525e62,1);
 box(0,1.43,32.22,2.81,2.94,.23,0x181f21);
 for(const f of [-1,1]){
  box(.609*f,1.36,32.069,1.19,2.72,.139,0x4e6969,2);
  for(let y of [.15,.6,2.48])box(.613*f,y,31.972,1.17,.055,.07,iron);
  box(1.28*f,1.38,31.97,.128,2.76,.25,iron)
 }
 a.quad([0,1.605,31.985],[1.969,0,0],[0,1.21,0],cream,7,true);
 a.quad([0,.37,31.976],[2.38,0,0],[0,.21,0],amber,6,true);
 box(0,2.87,31.94,1.14,.084,.14,0xa3eaff,4);
 for(let i=0;i<405;i++){
  const x=(r()>.5?1:-1)*(.32+1.45*sqrt(r())),z=31.7*r(),l=.028+r()**3*.19,w=l*(.5+r()*.42),v=r()*T;
  a.quad([x,.006+r()*.012,z],[l*cos(v),.007*r(),l*sin(v)],[w*sin(v),.012*r(),-w*cos(v)],r()>.5?0xb3ad9b:0x413d39,1)
 }
 for(let j=0;j<10;j++){
  const path=[],z=2+r()*29;
  for(let i=0;i<44;i++){let u=i/43;path.push([1.95*cos(PI*u),.02+.014*sin(u*PI),z+sin(u*T+j)*.42+.39*sin(u*12)])}
  a.tube(path,.012+r()*.011,black,0,6,false);
 }
 return a;
}
const vs=`#version 300 es
precision highp float;
layout(location=0) in vec3 pos;
layout(location=1) in vec3 normal;
layout(location=2) in vec3 base;
layout(location=3) in float mat;
layout(location=4) in vec2 st;
uniform vec3 eye,right,top,front,hand,beam,handR,handU,body;
uniform float jaw,charge;
uniform float mirror,lens,tm,monsterZ,aspect;
uniform highp int mode;
out vec3 P,N,C,localP;
out vec2 uv;
flat out int M;
void main(){
 localP=pos;P=pos;N=normal;C=base;M=int(mat+.5);uv=st;
 if(mode==0&&M==25){
  float weight=sin(uv.y*3.141593);
  P.x+=weight*.042*sin(tm*2.73+pos.z*.94);
  P.z+=weight*.059*cos(tm*2.72+pos.x*1.4);
 }
 if(mode==1){
  float a=atan(pos.y,pos.x),r=length(pos.xy);
  float flex=smoothstep(.55,1.85,r),core=1.-smoothstep(.55,.99,r);
  float breath=sin(5.6*tm-r*2.1)+.35*sin(11.2*tm-r*2.);
  float twist=.086*sin(4.9*tm-.7*r)+.036*sin(9.*tm-3.7*r)+.23*charge;
  twist+=flex*(.109*sin(a*5.+6.*tm-4.*r)+.074*cos(a*9.-3.3*tm+5.*r));
  mat2 m=mat2(cos(twist),sin(twist),-sin(twist),cos(twist));
  // The upper palate lifts slightly. The lower jaw does most of the travel.
  float lower=1.-smoothstep(-.4,.27,P.y);
  float open=1.+core*(-.38+.64*jaw+.048*breath);
  P.y=P.y*open+core*(.046-.105*jaw)*lower;
  N.y/=open;
  P.x*=1.+.16*core*(1.-jaw);
  P.z+=.055*breath*(1.-flex)+.16*flex*sin(a*3.+6.6*tm+r*3.)-.15*jaw*lower*core;
  if(M==26){
   float drag=sin(uv.y*3.141593);
   P.y-=drag*(.044+.027*sin(tm*5.+a));
   P.z+=drag*(.014*cos(tm*7.+a)-.06*charge);
  }
  if(M==11){P.z-=.062*jaw*uv.y;P.xy*=1.+.034*jaw*uv.y;}
  P.xy=m*P.xy;N.xy=m*N.xy;
  P.xy*=.94+.038*breath*(1.-core)+.053*flex*cos(a*7.-tm*4.7);
  P+=body;
  if(M>=16&&M<24){
    // A planted tip stays on its own world-space foothold until the next reach.
    float i=float(M-16),side=mod(i,2.)*2.-1.,k=floor(i*.5),u=uv.y;
    float stepTime=(tm-8.78)*1.32+.5*mod(i+k,2.)+k*.103;
    float stepN=floor(stepTime),s=fract(stepTime),swing=smoothstep(.56,.99,s);
    float lift=sin(swing*3.141593);
    float az=30.3-1.12*(stepN+swing)+.55*k+.19*sin(i*11.);
    vec3 end=k<1.5?vec3(side*(1.23+.19*k-lift*.22),.025+.37*lift,az):
      vec3(side*(1.91-.36*lift),k<2.5?1.13+.21*lift:2.64-.28*lift,az);
    end.z-=5.9*smoothstep(11.66+.053*k,12.42,tm);
    vec3 elbow=mix(body,end,u)+vec3(side*(.33+.10*sin(i+tm*6.)),.38*cos(i*3.)+.21*lift,-.43-.25*lift)*sin(u*3.14159);
    vec3 base=vec3(side*(.4+.28*sin(i*3.)),k<1.5?-.69:.46,.19);
    vec3 axis=normalize(end-body+vec3(side*.33,.38*cos(i*3.),-.43)*3.14159*cos(u*3.14159));
   vec3 sideN=normalize(cross(axis,vec3(.0,0.,1.))),upN=cross(axis,sideN);
   N=mat3(sideN,upN,axis)*normal;
   P=elbow+base*(1.-smoothstep(.0,.5,u))+sideN*pos.x+upN*pos.y;
  }else{
    // Delayed drag at the ends. Fold against actual corridor boundaries.
    P.z+=flex*(.29+.92*charge);
    P.x=clamp(P.x,-1.93,1.93);P.y=clamp(P.y,.018,3.13);
  }
 }
 if(mode==2){
   mat3 basis=mat3(handR,handU,beam);
   P=hand+basis*pos;
   N=basis*N;
 }
 vec3 delta=P*vec3(1.,mirror,1.)-eye;
 float z=dot(front,delta);
 gl_Position=vec4(lens*dot(right,delta)/aspect,lens*dot(top,delta),z*1.002-.08008,z);
}`;
const lighting=`
uniform float wetness,hazeDensity,beamPower;
float sq(float x){return x*x;}
float sat(float x){return clamp(x,0.,1.);}
float h(float v){return fract(sin(v*37.32+1.2)*4137.5);}
float strip(float z){return 2.+5.*floor((z+.5)/5.);}
float pulse(float z){
 float r=h(z+floor(tm*21.)*.17);
 float b=(.95+.028*sin(tm*62.+z)+.054*(r-.5))*(.22+.78*step(.28,h(z+1.7)));
 if((z==7.||z==22.)&&r<.23)b*=.12;
 b*=1.-.995*smoothstep(7.08,7.24,tm)*(1.-smoothstep(7.59,7.61,tm));
 b*=1.-.97*smoothstep(8.24,8.45,tm)*(1.-smoothstep(9.07,9.12,tm));
 if(tm>9.8)b*=.24+.76*smoothstep(.02,.32,r);
 return b;
}
float alarm(float z){return .48+.4*sq(sin(tm*2.9-z*.46))+.42*smoothstep(7.4,8.6,tm);}
const vec3 cold=vec3(.414,.765,.98),hot=vec3(1.,.146,.028);
`;
// Depth-only atlas: seven ceiling lamps and one spot mounted on the moving torch.
const shadows=`
uniform highp sampler2DShadow atlas;
uniform vec3 beam,lamp,handR,handU;
uniform float atlasStep;
float visibility(vec3 p,float tile,float bias,float spread){
 if(p.z<.065||tile<0.||tile>7.)return 1.;
 vec2 xy=p.xy/p.z*(tile==7.?1.04:.183)+.5;
 float border=max(abs(xy.x-.5),abs(xy.y-.5));
 if(border>.495)return 1.;
 vec2 tc=(vec2(mod(tile,3.),floor(tile/3.))+xy)/3.;
 float depth=1.001-.04004/max(.04,p.z-bias);
 float r=spread*atlasStep;
 float lit=texture(atlas,vec3(tc+vec2(-.35,-.91)*r,depth))+
  texture(atlas,vec3(tc+vec2(-.91,.35)*r,depth))+
  texture(atlas,vec3(tc+vec2(.35,.91)*r,depth))+
  texture(atlas,vec3(tc+vec2(.91,-.35)*r,depth));
 return mix(lit*.25,1.,smoothstep(.407,.495,border));
}
vec3 spotSpace(vec3 q){vec3 d=q-lamp;return vec3(dot(d,handR),dot(d,handU),dot(d,beam));}
float battery(){
 return beamPower*smoothstep(.25,.81,tm)*(1.-.993*smoothstep(10.89,11.26,tm))
  *(1.-.965*smoothstep(8.39,8.52,tm)*(1.-smoothstep(8.98,9.11,tm)));
}
float cookie(vec3 q){
 vec2 xy=q.xy/max(.01,q.z);
 float d=length(xy);
 float falloff=.74*exp(-sq(d/.149))+.29*(1.-smoothstep(.19,.425,d));
 return falloff*(.96+.12*exp(-sq((d-.263)*54.))+.016*cos(165.*d))*
  (1.-smoothstep(.38,.46,d))*smoothstep(.05,.24,q.z)*battery();
}
`;
const fs=`#version 300 es
precision highp float;
in vec3 P,N,C,localP;in vec2 uv;flat in int M;
uniform sampler2D grain,labels,reflectTex,signs,wearMap;
uniform vec3 eye,front;
uniform float tm,mirror,monsterZ;
uniform highp int mode;
uniform vec2 size;
out vec4 pixel;
`+lighting+shadows+`
vec4 tex(vec2 p){return texture(grain,p);}
// GGX distribution, Smith masking and Schlick Fresnel. A line emitter uses the
// closest point on its luminous strip to the reflected view for the specular lobe.
vec3 brdf(vec3 source,vec3 axis,vec3 flux,vec3 n,vec3 v,vec3 base,float rough,float metal,float gain){
 vec3 d=source-P;float rr=dot(d,d);
 vec3 l=d*inversesqrt(max(rr,.0001));
 float nl=sat(dot(n,l)),nv=max(.025,abs(dot(n,v)));
 vec3 ray=reflect(-v,n),ortho=axis-ray*dot(axis,ray);
 float t=clamp(-dot(d,ortho)/max(.00001,dot(ortho,ortho)),-1.,1.);
 vec3 H=normalize(v+normalize(d+t*axis));
 float nh=sat(dot(n,H)),vh=sat(dot(v,H));
 float a=rough*rough,aa=a*a;
 float D=aa/max(.00001,sq(nh*nh*(aa-1.)+1.));
 float Vis=.5/max(.0001,nl*sqrt(nv*nv*(1.-aa)+aa)+nv*sqrt(nl*nl*(1.-aa)+aa));
 vec3 f0=mix(vec3(.041),base,metal);
 vec3 F=f0+(1.-f0)*pow(1.-vh,5.);
 vec3 diffuse=base*(1.-metal*.86)*(1.-F);
 float width=length(axis)*inversesqrt(.5+rr);
 vec3 spec=F*D*Vis*(a/(a+.29*width))*gain;
 return flux*((diffuse+min(spec,vec3(4.5)))*nl+base*.014)/(.31+rr);
}
vec3 bump(vec3 normal,float height,float strength){
 vec3 dx=dFdx(P),dy=dFdy(P),r1=cross(dy,normal),r2=cross(normal,dx);
 float det=dot(dx,r1);
 vec3 grad=(dFdx(height)*r1+dFdy(height)*r2)*sign(det)/max(1.e-10,abs(det));
 return normalize(normal-grad*strength/(1.+length(grad)*strength));
}
void main(){
 if(mirror<0.&&P.y<.0)discard;
 vec3 n=normalize(N),v=normalize(eye*vec3(1,mirror,1)-P);
 float dist=length(eye*vec3(1,mirror,1)-P);
 vec3 an=abs(n);vec2 w=an.y>.72?P.xz:(an.z>.72?P.xy:P.zy);
 if(mode==1)w=localP.xy+localP.z*vec2(.38,.77);
 if(mode==2)w=vec2(atan(localP.y,localP.x)*.049,localP.z);
 vec4 detail=tex(w*.22),patina=tex(w*.051),fine=tex(w*1.58);
 float low=.59*patina.g+.3*detail.g+.11*fine.g;
 float dirt=tex(w*vec2(.51,.043)).g;
 float stain=smoothstep(.34,.69,low*.8+dirt*.2);
 float scab=smoothstep(.58,.685,dot(detail.rgb,vec3(.17,.39,.44))*.48+low*.52);
 vec3 paint=C*C;
 vec3 grit=texture(wearMap,w*.66).rgb;
 float damage=grit.r;
 float pit=grit.g;
 float height=.0;
 float rustScale=0.;
 // Convert local relief to a tangent-space normal rather than tinting the surface.
 float rimDist=min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y));
 float edgeWear=(1.-smoothstep(.0,.015,rimDist))*smoothstep(.49,.69,detail.g+grit.r*.27);
 float spec=.68,gloss=54.;
 if(M==1){
   if(mode==0&&P.y<.038&&P.y>.001)paint*=3.5;
   float grooves=1.-smoothstep(.001,.012,abs(fract(w.y*1.55)-.5));
   float streak=tex(w*vec2(1.98,.068)+.007*detail.gb).b;
   float crack=abs(tex(w*.18+.005*detail.bg).g-.39);
   float chip=smoothstep(.56,.68,streak*.34+detail.b*.27+patina.g*.39);
   float runoff=smoothstep(.39,.64,streak+.118*detail.b-.054*patina.g);
   float lee=smoothstep(.03,.13,abs(fract(P.z)-.5));
   float scale=smoothstep(.52,.62,.29*patina.g+.27*streak+.4*detail.b+.08*fine.g);
   float peel=smoothstep(.27,.82,scale+grit.g*.66);
   height=.28*runoff+.22*detail.b+.073*fine.r-.56*peel-.22*pit-.11*damage;
   paint*=.63+.45*lee+.4*runoff;
   paint*=.19+stain*.66+fine.r*.11+.23*streak;
   paint=mix(paint,vec3(.13,.064,.031)*(.27+fine.g),chip);
   paint*=1.-.39*(1.-smoothstep(.002,.011,crack))*smoothstep(.4,.62,patina.b);
   paint*=1.-grooves*.35;spec=.19;gloss=24.;
   paint=mix(paint,vec3(.074,.049,.032),scab*.85);
   paint=mix(paint,vec3(.099,.049,.021)*(.36+.89*fine.r),.76*peel);
   paint*=1.-.58*pit;spec=.31+.39*runoff;
 }else if(M==2||M==0){
   paint*=.63+.5*detail.g;paint=mix(paint,vec3(.13,.039,.012),scab*.81);
   float scratchMap=tex(w*vec2(.35,6.1)).b;
   float rustMask=smoothstep(.57,.69,.3*scratchMap+.29*detail.b+.26*patina.g+.15*fine.g);
   paint=mix(paint,vec3(.139,.067,.031)*(.2+fine.g),rustMask);
   paint*=.59+.56*scratchMap;
   rustScale=max(rustMask,smoothstep(.44,.71,patina.b*.44+detail.g*.3+scratchMap*.26+.25*pit));
   paint=mix(paint,vec3(.19,.064,.019)*(.19+.91*detail.b),rustScale*.92);
   paint+=vec3(.15,.139,.11)*(.28*damage+.62*edgeWear)*(1.-rustScale);
   height=.21*scratchMap+.084*detail.b-.41*rustScale-.16*damage-.32*pit;
   spec=(.77+.56*detail.g)*(1.-.74*rustMask);gloss=48.+99.*detail.g;
 }else if(M==5){
   vec2 grate=fract(P.xz*vec2(11.,18.));
   float bar=1.-smoothstep(.11,.18,min(abs(grate.x-.5),abs(grate.y-.5)));
   paint=vec3(.039,.047,.049)*(.056+.95*bar);height=bar;spec=.41*bar;
 }else if(M==6){
   paint=mix(vec3(.011),paint,step(.5,fract(uv.x*8.+uv.y*.63)))*(.42+.55*detail.r);
 }else if(M==7||M==8){
   float ink=texture(labels,vec2(uv.x,uv.y*.5+(M==8?.5:0.))).r;
   if(ink<.4||detail.g*.62+fine.r*.38<.32)discard;
   paint*=.75+.3*fine.g;
 }else if(M>=30){
   float num=float(M-30);
   vec2 st=(vec2(mod(num,3.),floor(num/3.))+uv)/3.;
   vec4 label=texture(signs,st);
   if(label.a<.45||detail.b*.4+fine.r*.42+damage<.18)discard;
   paint=label.rgb*label.rgb*(.76+fine.g*.22);
   paint*=1.-.64*rustScale-.69*pit-.37*damage;
   height=.12*detail.g-.25*pit;spec=.49;
 }else if(M==10||(M>=16&&M<24)){
   float filament=tex(vec2(uv.x*1.75,uv.y*.14)+.006*detail.bg).b;
   float tendons=pow(.5+.5*cos(uv.x*75.+detail.g*6.+uv.y*11.),5.);
   paint*=.38+1.31*filament;
   paint+=vec3(.077,.012,.005)*tendons*(.4+.6*detail.g);
   float vein=1.-smoothstep(.013,.057,abs(patina.g*.56+detail.b*.32+fine.g*.12-.427));
   float sinew=smoothstep(.49,.69,filament+.14*detail.g);
   height=.48*filament+.27*sinew+.14*vein+.079*fine.b;
   paint+=vec3(.106,.007,.004)*vein*sinew;
   paint*=.84+.73*detail.g;
   spec=1.17+1.05*filament;gloss=75.+105.*fine.g;
   n=normalize(n+(fine.gbr-.5)*.155+(detail.bgr-.5)*.15*tendons);
 }else if(M==11){
   float striae=texture(grain,vec2(uv.x*.73,uv.y*.053)).b;
   float enamel=smoothstep(.19,.78,uv.y+.15*(detail.g-.5)+.18*(striae-.5));
   paint*=mix(vec3(.139,.023,.016),vec3(1.,.889,.712),enamel);
   paint*=.81+.28*striae;
   height=.014*striae+.036*fine.g;
   spec=.88;gloss=132.;
 }else if(M==26){spec=2.17;gloss=243.;}
 float normalScale=M==1?.0067:mode==2?.00049:mode==1?.0029:.0028;
 n=bump(n,height,normalScale/(1.+.046*dist));
 float rim=pow(1.-sat(dot(n,v)),3.);
 float ao=(.36+.64*smoothstep(.0,.68,P.y))*(.47+.53*smoothstep(.0,.37,2.13-abs(P.x)));
 if(M==9){
  vec2 v0=P.xz;
  float puddle=clamp(wetness,0.,1.)*smoothstep(.427,.553,.52*tex(v0*.079).g+.31*tex(v0*.31).g+.17*detail.b+.258*(wetness-1.));
  vec2 ripple=(tex(v0*vec2(.33,.85)+vec2(.01,tm*.013)).gb-.5)*.031+(fine.bg-.5)*.018;
  vec2 dropId=floor(P.xz*1.76);vec2 offset=vec2(h(dropId.x+dropId.y*22.),h(dropId.x*19.-dropId.y));
  vec2 dir=fract(P.xz*1.76)-.24-.52*offset;
  float age=fract(tm*.86+offset.x*9.);
  ripple+=dir*.077*sin(157.*(length(dir)-age*.36))*exp(-sq((length(dir)-age*.36)*17.))*(1.-age);
  float joint=strip(P.z-1.54);
  vec2 origin=vec2(sin(joint*3.1)*.91,joint+1.54);
  vec2 delta=P.xz-origin;
  float impact=fract(tm*1.24+joint*.69);
  float dr=length(delta)-impact*.67;
  ripple+=delta/max(.001,length(delta))*.079*min(1.,wetness)*cos(145.*dr)*exp(-sq(dr*12.))*(1.-impact);
  vec2 cell=fract(P.xz*vec2(.82,.56)+.5)-.5;
  float seam=smoothstep(.488,.499,max(abs(cell.x),abs(cell.y)));
  float border=smoothstep(.469,.494,max(abs(cell.x),abs(cell.y)));
  float bank=sin(puddle*3.14159);
  float stone=.26*detail.g+.22*fine.b+.06*fine.r-.19*pit-.29*border-.39*seam;
  n=bump(vec3(0,1,0),stone*(1.-puddle)+.17*puddle,.0085);
  n=normalize(n+vec3(ripple.x,0.,ripple.y)*(1.05+bank*2.4));
  paint=vec3(.078,.083,.084)*(.39+.59*detail.b+.24*fine.r)*(1.-puddle*.79)*(1.-seam*.81);
  paint*=1.-.73*pit;
  ao=.83-.52*smoothstep(1.36,2.,abs(P.x));
  float line=1.-smoothstep(.034,.041,abs(abs(P.x)-1.445));
  float dash=step(.28,fract(P.z*.83));
  float scuff=smoothstep(.28,.59,.43*detail.b+.35*fine.g+.22*patina.g);
  paint=mix(paint,vec3(.69,.41,.096),line*dash*scuff);
  spec=mix(.13,.52,puddle);gloss=mix(18.,175.,puddle);
 }
 float bay=strip(P.z);
 float occ=1.-.59*exp(-sq((P.z-monsterZ)*.79)-sq(P.x*.9))*exp(-max(P.y,0.)*2.);
 float rough=clamp(sqrt(2./sqrt(gloss))+.09*(detail.g-.5),.21,.77);
 float metal=0.;
 if(M==1)rough=.67+.21*scab-.23*stain;
 if(M==2||M==0){rough=clamp(.256+.199*detail.g+.356*rustScale-.07*damage,.22,.85);metal=clamp((spec-.31)*.72,.0,.76);}
 if(M==9)rough=mix(.68,.18,smoothstep(.13,.5,spec));
 if(mode==1)rough=M==11?.32:.195+.15*detail.g;
 vec3 col=paint*(vec3(.054,.099,.142)*(.46+.54*n.y)+vec3(.025,.019,.015))*ao+.00063*cold;
 vec3 shadowPoint=P+normalize(N)*.012;
 for(int i=-1;i<=1;i++){
  float z=bay+float(i)*5.;
  if(z<1.||z>32.)continue;
  vec3 sky=vec3(0,2.91,z);
  vec3 q=shadowPoint-sky;
  float vis=visibility(vec3(q.x,q.z,-q.y),(z-2.)*.2,.009,1.32);
  float cone=.085+.915*smoothstep(.18,.86,-normalize(q).y);
  float power=pulse(z)*cone;
  col+=brdf(sky,vec3(.68,0,0),cold*power*4.66*(.086+.914*vis),n,v,paint,rough,metal,spec);
  col+=paint*cold*power*.17/(.65+dot(q,q));
  for(int j=0;j<2;j++){
   float s=j==0?-1.:1.;
   vec3 fixture=vec3(1.57*s,2.02,z);
   float gate=1.-.77*smoothstep(1.52,2.04,s*P.x);
   col+=brdf(fixture,vec3(0,.19,0),hot*alarm(z)*1.11*gate,n,v,paint,rough,metal,spec);
  }
 }
 vec3 spot=spotSpace(P);
 float torch=cookie(spot);
 if(torch>.0001&&mode!=2){
  float vis=visibility(spotSpace(shadowPoint),7.,.009,1.19);
  col+=brdf(lamp,vec3(0),vec3(.92,.974,1.)*torch*43.*(.047+.953*vis),n,v,paint,max(.3,rough),metal,spec*.43);
 }
 float arch=1.-.64*exp(-sq((P.z-bay)/.265))*smoothstep(1.77,2.08,abs(P.x));
 float shadow=1.-.67*exp(-sq((P.y-.46)/.12))*smoothstep(1.8,2.08,abs(P.x));
 col*=occ*(.45+.55*ao)*arch*shadow;
 if(mode==1){
   float r=length(localP.xy);
   col*=.086+.914*smoothstep(.13,.63,r);
   col+=vec3(.021,.007,.005)*pow(rim,2.)+cold*.069*rim*smoothstep(.36,.83,localP.y);
 }
 if(M==11||M==10)col*=.45+.51*detail.g+.26*fine.r;
 if(M==9){
  vec2 sp=gl_FragCoord.xy/size;
  vec2 jitter=n.xz*vec2(.18,.42);
  vec3 refl=texture(reflectTex,clamp(sp+jitter,.002,.998)).rgb;
  float wet=clamp(wetness,0.,1.)*smoothstep(.427,.553,.52*tex(P.xz*.079).g+.31*tex(P.xz*.31).g+.17*detail.b+.258*(wetness-1.));
  float f=.23+.7*pow(1.-sat(v.y),2.);
  float spread=.009*(1.-wet);
  vec3 refl2=texture(reflectTex,clamp(sp+jitter+vec2(-.002,spread),.002,.998)).rgb;
  vec3 refl3=texture(reflectTex,clamp(sp+jitter+vec2(.002,-spread),.002,.998)).rgb;
  refl=mix(refl,(refl+refl2+refl3)/3.,1.-wet);
  col+=refl*refl*(.028+1.08*wet)*f*1.19;
 }
 if(M==3)col=C*vec3(2.64,.95,.46)*alarm(bay)*2.91;
 if(M==4)col=C*pulse(bay)*4.4;
 if(mode==2){
  vec3 incident=col;
  float band=.067+.38*pow(max(0.,dot(n,normalize(vec3(-.58,1.,-.14)))),2.);
  float highlight=pow(sat(dot(n,normalize(vec3(-.23,.84,-.21)))),6.);
  float rib=pow(abs(sin(1590.*localP.z+5.*sin(44.*localP.x))),8.);
  float nick=smoothstep(.55,.8,tex(w*vec2(12.,1.4)).b*.55+.45*tex(w*21.).r);
  float backlit=.18+.82*pow(.5+.5*cos((P.z-2.)*1.2566),3.);
  col=paint*(band+.105*hot)+cold*.13*highlight*backlit+.092*hot*rim*alarm(bay);
  col+=cold*nick*.23*band;
  if(localP.z>.046&&localP.z<.076)col*=.79+.21*rib;
  col+=cold*pow(max(.0,dot(normalize(v+vec3(-.38,.8,.2)),n)),38.)*.46;
  vec4 oxide=tex(w*3.8);
  float wear=smoothstep(.735,.826,oxide.g*.61+tex(w*15.7).g*.39);
  col=mix(col,vec3(.27,.259,.233)*band,wear*.29);
  if(M==1){
   float leather=tex(w*3.18).g;
   col=col*.29+vec3(.073,.061,.053)*(.06+leather)*band;
   col+=cold*.025*pow(sat(n.y),2.)*leather+vec3(.018)*rim;
   col*=.56+.84*tex(w*38.).r;
  }
  col*=.48+.36*oxide.g+.26*tex(w*27.).r;
  col=col*.67+min(incident,vec3(.52))*(M==1?.18:.87);
  vec3 scores=texture(wearMap,w*9.3).rgb;
  float diamond=abs(sin(863.*w.x+686.*w.y)*sin(863.*w.x-686.*w.y));
  if(M==1){
    col*=.69+.56*diamond;
    float joint=abs(sin(localP.z*125.75-.55));
    col*=.68+.32*smoothstep(.06,.33,joint);
    col+=vec3(.018,.013,.007)*(diamond+scores.g)*band;
  }else{
    col+=vec3(.17,.164,.156)*scores.r*(.16+band);
    col*=.82+.28*diamond;
  }
  if(M==14)col=vec3(.17,1.3,.83);
 }
 // A final failing arc catches the head as it crosses the practical light.
 float flash=smoothstep(11.71,11.96,tm)*(1.-smoothstep(12.06,12.23,tm));
 if(flash>.0)col+=brdf(vec3(-1.4,2.24,21.05),vec3(0,.22,0),vec3(.55,.82,1.)*flash*7.3,n,v,paint,rough,metal,1.);
 if(M==26)col=col*.74+vec3(.22,.25,.26)*rim*rim;
 if(M==13)col=vec3(.001,.0002,.0003);
 if(M==12)col=vec3(1.75,.14,.009);
 float haze=1.-exp(-max(0.,dist-1.)*.048*hazeDensity);
 vec3 mist=vec3(.047,.103,.157)*(.37+.67*pulse(bay))+.006*hot*alarm(bay);
 float vapor=tex(vec2(P.x*.071+tm*.013,P.y*.086+P.z*.027-tm*.006)).g;
 col=mix(col,mist,clamp(haze*haze*.61+haze*(.19+.35*vapor),0.,.95));
 col+=cold*.026*torch*hazeDensity*(1.-exp(-dist*.145));
 pixel=vec4(sqrt(max(col,vec3(0))),1);
}`;
const flat=`#version 300 es
out vec2 tc;
void main(){tc=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(tc*2.-1.,0.,1.);}`;
const fx=`#version 300 es
precision highp float;
in vec2 tc;
out vec4 frag;
uniform sampler2D frame,blurTex,grain;
uniform highp sampler2D depthMap;
uniform vec2 size;
uniform float tm,lens,aspect;
uniform vec3 eye,front,right,top;
uniform int pass;
`+lighting+shadows+`
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
vec2 proj(vec3 V){vec3 a=V-eye;return vec2(dot(a,right),dot(a,top))*lens*.5/max(.05,dot(a,front));}
vec3 glow(vec2 p,vec3 loc,float radius,vec3 c){
 vec3 delta=loc-eye;float z=dot(delta,front);
 vec2 q=p-proj(loc);float d2=dot(q,q);
 float r=radius/max(z,1.);
 float g=pow(r*r/(d2+r*r),1.43);
 float rayZ=.04004/max(.001,1.001-texture(depthMap,clamp(.5+proj(loc)*vec2(1./aspect,1.),.0,1.)).r);
 float occlusion=mix(.035,1.,smoothstep(-.53,.0,rayZ-z));
 float streak=exp(-abs(q.y)*265.-abs(q.x)*16.);
 return c*occlusion*(.217*g+.045*streak)*smoothstep(.2,1.5,z)*exp(-.085*max(0.,z));
}
float depthAt(vec2 st){return .04004/max(.001,1.001-texture(depthMap,st).r);}
// Opposing samples cancel slopes while retaining dark contact edges.
float cavities(vec2 st,float z){
 float radius=clamp(.095/max(.26,z),.004,.047);
 float oc=0.;
 for(int i=0;i<9;i++){
  float a=float(i)*2.39996;
  vec2 dir=vec2(cos(a)*size.y/size.x,sin(a));
  float r=radius*(.083+.11*float(i));
  vec2 delta=z-vec2(depthAt(st+dir*r),depthAt(st-dir*r));
  float gap=r*z;
  delta*=1.-smoothstep(vec2(.065+gap*3.),vec2(.17+gap*7.),abs(delta));
  oc+=clamp((delta.x+delta.y-.003)/(.007+gap*1.65),0.,1.);
 }
 return exp(-oc*.228);
}
void main(){
 if(pass==0){
   vec3 b=vec3(0);
   for(int i=0;i<12;i++){
    float a=float(i)*2.4;
    vec3 s=texture(frame,tc+vec2(cos(a)*.5625,sin(a))*.0047*sqrt(float(i))).rgb;
    b+=max(s-.57,vec3(0));
   }
   // Integrate in camera space up to the first surface. Shadow samples stop
   // the shaft behind occluders. Store this low frequency field with bloom.
   float span=min(14.,depthAt(tc));
   vec3 ray=front+(right*(tc.x-.5)*aspect+top*(tc.y-.5))*2./lens;
   float fog=.0;
   float offset=hash(gl_FragCoord.xy);
   for(int i=0;i<16;i++){
    float u=(float(i)+offset)/16.,z=span*u*u;
    vec3 pos=eye+ray*z,sp=spotSpace(pos);
    float density=.54+texture(grain,pos.xy*.33+pos.z*.148+vec2(-tm*.042,.013*tm)).g;
    float energy=cookie(sp);
    float beamFog=energy*visibility(sp,7.,.012,1.)/(.38+sp.z*sp.z);
    float lightZ=strip(pos.z);
    vec3 p=vec3(pos.x,pos.z-lightZ,2.91-pos.y);
    float shaft=exp(-sq(length(p.xy)/(.51+.42*max(.0,p.z))))*pulse(lightZ);
    shaft*=smoothstep(.0,.22,p.z)*visibility(p,(lightZ-2.)*.2,.01,1.);
    fog+=2.*span*u*density*(beamFog*.059+shaft*.019)*exp(-.098*z);
   }
   frag=vec4(b/6.,min(1.,fog*.25));return;
 }
 vec2 p=(tc-.5)*vec2(aspect,1.),d=tc-.5;
 float radius=dot(p,p);
 vec2 uv=.5+d*(.977+.022*radius);
 float z0=depthAt(uv);
 vec2 ca=d*.0018*radius;
 vec3 c=vec3(texture(frame,uv+ca).r,texture(frame,uv).g,texture(frame,uv-ca).b);
 vec3 b=vec3(0);float scatter=.0;
 for(int i=0;i<12;i++){float a=float(i)*2.4;
   vec4 bloom=texture(blurTex,uv+vec2(cos(a)/aspect,sin(a))*.0068*sqrt(float(i)));
   b+=bloom.rgb;scatter+=bloom.a;
 }
 float focus=1.-smoothstep(.39,.66,z0);
 float coc=.44+focus*.89+.68*smoothstep(8.,27.,z0);
 vec3 aa=vec3(0);
 for(int j=0;j<8;j++){
  float a=2.39996*float(j);
  vec2 v=vec2(cos(a),sin(a))*coc*sqrt((float(j)+.5)/8.)/size;
  aa+=texture(frame,uv+v).rgb;
 }
 c=mix(c,aa*.125,.54+.33*focus);
 c=c*c*cavities(uv,z0)+b*.024+cold*scatter*.017*hazeDensity;
 vec2 q=(uv-.5)*vec2(aspect,1.);
 for(int i=0;i<6;i++){
   float z=strip(eye.z)+5.*float(i);
   if(z>32.1)continue;
   c+=glow(q,vec3(0,2.97,z),.66,cold*.44*pulse(z));
   for(int j=0;j<=1;j++)c+=glow(q,vec3(j==0?-1.69:1.69,2.06,z),.52,hot*1.28*alarm(z));
 }
 // Electrical arcs from a failing junction. Each spark follows a ballistic path.
 for(int burst=0;burst<3;burst++){
   float start=burst==0?1.56:(burst==1?4.82:7.14);
   float time=tm-start;
   if(time<0.||time>1.32)continue;
   vec3 src=burst==0?vec3(-1.45,2.84,9.25):(burst==1?vec3(1.41,2.63,19.43):vec3(.46,2.83,27.));
   vec2 xy=q-proj(src);
   c+=vec3(.44,.71,1.)*exp(-time*14.)*(.27+.7*sq(sin(94.*time)))*(.14+.08/(.012+dot(xy,xy)));
   for(int i=0;i<35;i++){
    float k=float(i)+start;
    float dt=time-.24*h(k*3.1);if(dt<0.)continue;
    vec3 speed=vec3((h(k)-.5)*4.1,-h(k*7.9)*2.45,(h(k*15.4)-.5)*3.);
    vec3 pos=src+dt*speed-vec3(0.,4.91*dt*dt,0.);
    if(pos.y<0.){
     float bounce=dt-(speed.y+sqrt(speed.y*speed.y+19.64*src.y))/9.82;
     pos.y=bounce*(1.38+1.32*h(k*8.1)-4.91*bounce);
     speed.y=9.82*dt+1.38+1.32*h(k*8.1)-9.82*bounce;
    }
    if(pos.y<.0||dot(pos-eye,front)<.1||dot(pos-eye,front)>z0+.06)continue;
    vec2 a=proj(pos),b=proj(pos+(speed-vec3(0,9.82*dt,0))*.017);
    vec2 v=b-a;vec2 delta=q-a-v*sat(dot(q-a,v)/(dot(v,v)+.0000001));
    c+=vec3(1.,.5,.092)*(.011/(.001+length(delta)))*exp(-length(delta)*560.)*exp(-2.4*dt);
   }
 }
 // Water falling from ceiling joints. Ripple and droplet share the same impact phase.
 for(int i=0;i<3;i++){
   float bay=strip(eye.z)+float(i)*5.;
   float x=sin(bay*3.1)*.91,impact=fract(tm*1.24+bay*.69);
   float fall=impact*.766,y=2.88-4.91*fall*fall;
   vec3 loc=vec3(x,y,bay+1.54);
   float z=dot(loc-eye,front);
   if(z<.43||z>z0+.04||bay>31.)continue;
   vec2 a=proj(loc),v=proj(loc+vec3(.0,.134*fall,.0))-a;
   vec2 diff=q-a-v*sat(dot(q-a,v)/(dot(v,v)+.0000001));
   c+=vec3(.56,.77,1.)*.347*exp(-sq(length(diff)*min(z,6.)*276.))*pulse(bay);
 }
 float dust=0.;
 for(int i=0;i<5;i++){
   float k=float(i);
   float z=fract(k*.211-eye.z*.14+.04*tm);
   vec2 pp=q*(z+.1)*12.+k*31.+vec2(.14*tm,.24*tm);
   vec2 id=floor(pp);float h0=hash(id);
   vec2 v=fract(pp)-.14-.7*vec2(hash(id+3.),hash(id+7.));
   dust+=exp(-dot(v,v)*6500.)*h0*smoothstep(.0,.22,z)*(1.-smoothstep(.75,1.,z));
 }
 c+=dust*.128*vec3(.62,.77,.85);
 c*=.979-.53*radius;
 c=max(vec3(0),c-.004);
 c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);
 c=pow(max(c,vec3(0)),vec3(.478));
 c=mix(c,vec3(dot(c,vec3(.26,.63,.11))),.13);
 c+=vec3(.009,.016,.023)+.015*(hash(gl_FragCoord.xy+floor(tm*30.)*7.)-.5);
 float blackOut=.991*smoothstep(8.44,8.58,tm)*(1.-smoothstep(8.97,9.09,tm));
 float fade=smoothstep(0.,.39,tm)*(1.-smoothstep(12.26,12.43,tm))*(1.-blackOut);
 frag=vec4(c*fade,1.);
}`;
function torchModel(){
 const a=new Mesh(),shaft=(z0,z1,r,c,m=2)=>a.pipe([0,0,z0],[0,0,z1],r,c,m,38);
 shaft(-.184,.036,.039,0x1d2022);
 shaft(.03,.096,.055,0x222325);
 shaft(.047,.075,.0558,0xc49035);
 for(let j=0;j<7;j++)shaft(.025+j*.0031,.0266+j*.0031,.0576,j===1?0x888778:0x1b2226);
 for(let j=0;j<3;j++)shaft(.075+j*.002,.076+j*.002,.0568,0x656155);
 for(let j=0;j<24;j++){
  let a0=T*j/24;
  a.pipe([.0554*cos(a0),.0554*sin(a0),.079],[.0554*cos(a0),.0554*sin(a0),.088],.00145,0x555653,2,8);
 }
 for(let j=0;j<4;j++){
  const x=j%2?.012:-.012,z=j<2?-.102:-.068;
  a.pipe([x,.044,z],[x,.047,z],.0019,0xb0ab94,2,8)
 }
 for(let i=0;i<4;i++)shaft(.082+i*.005,.086+i*.005,.056+(i==3?.003:0),i===3?0x626366:0x141619);
 for(let i=0;i<10;i++)shaft(-.045+i*.007,-.041+i*.007,.042,i===9?0x777769:0x24282b);
 for(let i=0;i<32;i++){
  let u=T*i/32,x=.0403*cos(u),y=.0403*sin(u);
  a.pipe([x,y,.006],[x,y,.034],.0026,0x47484a,2,7);
 }
 shaft(-.06,-.048,.042,0xb88729);
 shaft(-.167,-.061,.041,0x181b1c);
 shaft(-.164,-.146,.0425,0x42454b);
 a.box(0,.04,-.086,.026,.011,.047,0x46474a);
 a.box(0,.047,-.086,.019,.007,.035,0x16161a);
 for(let i=0;i<3;i++)a.box(0,.052,-.095+i*.009,.011,.001,.003,0x69efda,14);
 // Folded glove, fingertips and cuff.
 a.tube([[.017,-.049,-.048],[.025,-.043,-.086],[.036,-.056,-.139],[.064,-.084,-.211],[.117,-.105,-.294]],[.042,.066,.067,.06,.088],0x2b2824,1,18);
 for(let i=0;i<4;i++){
  let z=-.071-i*.0248, lift=[.009,.012,.006,-.0009][i],w=[.0137,.014,.0132,.0125][i];
  a.tube([[.035,-.047,z],[-.012,-.05,z-.002],[-.041,-.035,z-.004],[-.051,-.012,z-.001],[-.049,.004+lift,z+.002],[-.033,.018+lift,z+.004],[-.022,.024+lift,z+.004],[-.018,.024+lift,z+.004]],[.02,.016,.015,w,w,w*.98,w*.65,.002],0x323739,1,16);
  for(let s of [-1,1]){
   let dz=s*.009;
   a.tube([[-.034,-.046,z+dz],[-.052,-.034,z+dz],[-.060,-.014,z+dz],[-.058,.002+lift,z+.001+dz],[-.04,.022+lift,z+dz]],[.001,.0011,.0012,.001,.0008],0x504b3d,1,6);
  }
  for(let j=0;j<3;j++){
   const y=-.014+j*.003;
   a.pipe([-.063,y,z-.006],[-.063,y+.001,z+.006],.0008,0x555859,1,6)
  }
 }
 a.tube([[.062,-.059,-.133],[.055,.003,-.117],[.046,.033,-.091],[.029,.034,-.066]],[.029,.024,.021,.015],0x373833,1,14);
 return a;
}
function creature(){
 const a=new Mesh(),r=rand(802);
 const point=(t,r,z)=>[r*cos(t),r*sin(t),z];
 // Coiled cartilage rings, rooted tendrils, recurved teeth and throat.
 for(let k=0;k<12;k++){
  let p=[],thick=[],R=.28+k*.053;
  for(let i=0;i<=96;i++){
   let t=i*T/96,noise=sin(t*5+k*.39)*.027+cos(t*9+k*.8)*.017;
   p.push(point(t,R+noise,(k<6?.78-k*.129:.043*(k-6))+.029*sin(t*7+k*.9)));
   thick.push(.065+.016*cos(t*11.+k*2.));
  }
  a.tube(p,thick,k<6?0x581e1a:0x26252a,10,7,false);
 }
 a.pipe([0,0,.73],[0,0,.996],.41,0x100408,13,32);
 for(let j=0;j<4;j++)for(let i=0;i<36;i++){
  let t=(i+.4*(j%2)+r()*.6)*T/36,R=.527-.059*j+.039*sin(t*6)+.018*cos(t*9.),z=-.033+.145*j+.059*r(),l=.057+r()*.142+.053*pow(abs(sin(t*4)),7);
  // Each root grows from a separate fold of the gum.
  a.tube([point(t,R+.085,z+.11),point(t,R+.019,z+.019),point(t,R-.024,z-.017),point(t,R-.042,z-.024)],
    [.083,.055,.037,.023],j<2?0x702f2a:0x57241f,10,9,false);
  a.tube([point(t,R,z+.05),point(t,R-.029,z-.009),point(t+.013,R-.07,z-.055),point(t+.079*sin(t*12+j),R-l,z-.006+.052*cos(t*9.))],[.035,.031,.019,.001],j<2?0xc4b09a:0x8c6a50,11,6,false);
 }
 for(let i=0;i<29;i++){
  let x=r()*.8-.4,y=sqrt(.489*.489-x*x),length=(.075+.92*r()**1.8)*y*2;
  if(i%4===0)length=y*2;
  let p=[],radii=[];
  for(let j=0;j<=16;j++){
    let u=j/16;
    p.push([x+.026*sin(i*9)*u+.033*sin(PI*u)*cos(2*i),y-u*length,-.061-.067*sin(PI*u)]);
    radii.push(.0012+.006*(1-u)**5+.0034*u**7)
  }
  a.tube(p,radii,0x6e554f,26,5,false)
 }
 for(let j=0;j<99;j++){
  const t=T*(j+.74*r())/99,R=.65+r()*.22,reach=.27+r()*1.12,twist=r()-.5,depth=r()*1.8-.49;
  let p=[],radius=[],base=(j%3===0?.124:.032)+r()*.049;
  for(let i=0;i<=20;i++){
   let u=i/20,rad=R+reach*u;
   const b=t+twist*u+.113*sin(8*u+j*7)+.029*cos(19*u+j*3);
   p.push(point(b,rad,.24+.14*cos(10*u+j)+depth*u));
   radius.push(base*pow(1.-.991*u,1.23)*(.92+.11*sin(u*32.+j)));
  }
  a.tube(p,radius,j%6===1?0x651b19:0x242029,10,7,false);
 }
 // Eight muscular limbs. Local cross-sections follow the animated support curves.
 for(let i=0;i<8;i++){
  let points=[],radii=[];
  for(let j=0;j<=54;j++){
   let u=j/54;
   points.push([.043*sin(11*u+i)*sin(PI*u),.033*cos(17*u+i)*sin(PI*u),u*.001]);
   radii.push(.015+.134*(1-u)**.84*(.92+.10*cos(u*31+i))+.025*exp(-(((u-.84)/.07)**2)));
  }
  a.tube(points,radii,0x48242a,16+i,16)
 }
 // Fine secondary tendrils and asymmetric, tapering ridges.
 for(let i=0;i<95;i++){
  let t=r()*T,R=.59+r()*.33,L=.24+r()*.87,drift=r()-.5;
  let p=[],radii=[];
  for(let k=0;k<=12;k++){
   let u=k/12;
   p.push(point(t+drift*u+.064*sin(11*u+i),R+u*L,.042-.2*sin(3*u+i)+u*.43));
   radii.push(.017*(1-u)+.0004);
  }
  a.tube(p,radii,i%5?0x291e22:0x54302e,10,6,false);
 }
 return a
}
function compile(g,vert,frag){
 const p=g.createProgram();
 for(let [type,src] of [[g.VERTEX_SHADER,vert],[g.FRAGMENT_SHADER,frag]]){
  let s=g.createShader(type);g.shaderSource(s,src);g.compileShader(s);
  if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s));
  g.attachShader(p,s);g.deleteShader(s);
 }
 g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
 const uniforms={};for(let i=0;i<g.getProgramParameter(p,g.ACTIVE_UNIFORMS);i++){
  let u=g.getActiveUniform(p,i);uniforms[u.name]=[g.getUniformLocation(p,u.name),u.type]
 }
 return args=>{
  g.useProgram(p);
  for(let name in uniforms){
   let [loc,type]=uniforms[name],v=args[name];
   if(type===g.SAMPLER_2D||type===g.SAMPLER_2D_SHADOW||type===g.INT)g.uniform1i(loc,v);
   else if(type===g.FLOAT)g.uniform1f(loc,v);
   else if(type===g.FLOAT_VEC3)g.uniform3fv(loc,v);
   else g.uniform2fv(loc,v)
  }
 }
}
function noiseMap(){
 const n=512,r=rand(71),out=new Uint8Array(n*n*4);
 for(let c=0;c<3;c++){
  const field=new Float32Array(n*n);
  let strength=0;
  for(let m=c===0?512:4;m<=512;m*=2){
   const a=Float32Array.from({length:m*m},()=>r()-.5),amp=pow(m/4,c===1?-.43:-.18);
   strength+=amp*amp;
   for(let i=0;i<n*n;i++){
    const x=i%n*m/n,y=(i/n|0)*m/n,u=x|0,v=y|0,x1=(u+1)%m,y1=(v+1)%m;
    field[i]+=amp*((a[u+v*m]*(1-x+u)+a[x1+v*m]*(x-u))*(1-y+v)+(a[u+y1*m]*(1-x+u)+a[x1+y1*m]*(x-u))*(y-v))
   }
  }
  for(let i=0;i<n*n;i++)out[i*4+c]=255*sat(.5+.91*field[i]/sqrt(strength));
 }
 return out;
}
// Each contact drives the same camera, wrist and foley clock, even on a random seek.
const contacts=Array.from({length:25},(_,i)=>.237+i*.3229);
contacts.push(8.39,9.72,10.19,10.57,10.97,11.38,11.76,12.08);
function pose(t,options={}){
 let hip=0,shock=0,lag=0,sway=0;
 for(let i=0;i<contacts.length;i++){
  const dt=t-contacts[i];if(dt<-.14||dt>1.12)continue;
  const u=max(0,dt),f=i%2?1:-1;
  const w=(.93+.1*sin(i*32.2))*(i<23?1:i<26?.49:1.31);
  hip-=w*(exp(-((dt-.041)**2)/.0051)-.49*exp(-((dt-.197)**2)/.007));
  shock+=w*sin(34*u)*exp(-u*13);
  lag+=w*sin(23*u)*exp(-u*7.3);
  sway+=w*f*sin(10.2*u)*exp(-u*3.9)
 }
 const handheld=options.handheld??1;
 hip*=handheld;shock*=handheld;lag*=handheld;sway*=handheld;
 const puff=handheld*sin(3.92*t+.34*sin(2.3*t)),run=1-ease(7.1,8.37,t),panic=ease(9.43,11.9,t);
 const retreat=ease(9.63,12.51,t),charge=ease(11.38,12.29,t);
 const advance=3.06*min(t,7.15)+2.55*(1-(1-sat((t-7.15)/1.67))**2);
 const recoil=(start,speed,damp)=>{let x=max(0,t-start);return handheld*sin(x*speed)*exp(-x*damp)};
 const flinch=recoil(1.56,15,6)-recoil(4.82,14,5)+recoil(7.14,17,6);
 const jolt=recoil(9.05,13,5)+.81*recoil(11.32,18,6)+1.8*recoil(12.13,16,4);
 const look=ease(1.68,2.24,t)-ease(2.29,2.99,t),look2=ease(4.43,4.95,t)-ease(5.16,5.81,t);
 const drift=.18*sin(t*1.26)+.124*sin(t*.71)-.22*look+.16*look2;
 const eye=[drift+.062*sway+.057*jolt,1.548+.025*hip+.016*puff-.084*ease(7.11,7.95,t)+.11*ease(8.04,9.34,t)-.115*panic+.026*jolt,
   advance-retreat*2.84+.019*lag-.038*jolt];
 const yaw=.034*sin(t*2.45)+.224*look-.214*look2+.016*sway+.051*flinch-.052*jolt+.018*sin(t*11)*panic*handheld-.02*drift;
 const pitch=-.066+.019*shock+.026*puff+.017*lag+.07*ease(7.3,8.63,t)+.062*jolt-.034*flinch+.034*panic*sin(8.9*t)*handheld;
 const roll=.027*sway+.018*sin(t*2.24)-.038*look+.048*look2+.091*jolt+.027*flinch+.045*panic*sin(5.7*t)*handheld;
 const front=unit([yaw+(options.yaw||0),pitch+(options.pitch||0),1]),right=unit(cross([sin(roll),cos(roll),0],front)),top=cross(front,right);
 const drop=.42*(1-ease(.11,.87,t))+.56*ease(10.78,11.65,t);
 // Keep the emitter aligned with the barrel, including when the viewer pans.
 const aim=-.096+.058*sway+.026*lag-.073*flinch+.09*jolt-.069*sin(t*2.24)-.11*(look-look2);
 const rise=.035+.066*lag-.037*shock+.049*sin(3.96*t-.37)-.084*jolt-.39*drop;
 const beam=unit(add(front,add(mul(right,aim),mul(top,rise))));
 const handR=unit(cross(add(top,mul(right,.104*sway+.095*lag)),beam)),handU=cross(beam,handR);
 const hand=add(eye,add(mul(front,.427+.013*lag),add(mul(right,.226+.024*sway-.024*jolt),
  mul(top,-.154-drop+.014*lag-.008*shock+.01*puff+.026*ease(7.31,8.85,t)))));
 const lamp=add(hand,mul(beam,.109));
 const jaw=.21+.12*sin(5.87*t)+.54*(ease(9.28,9.72,t)-ease(10.08,10.61,t))+.83*ease(11.18,11.78,t);
 const monsterZ=30.96-2.36*ease(8.72,9.88,t)-1.39*ease(10.05,10.83,t)+.42*ease(10.81,11.33,t)-6.56*ease(11.36,12.52,t);
 const body=[.23*sin(4.16*t)+.106*cos(6.38*t)-.075*charge,1.47+.117*sin(t*6.38)+.14*jaw-.22*(ease(10.76,11.36,t)-ease(11.36,11.76,t)),monsterZ];
 return {eye,front,right,top,hand,handR,handU,beam,lamp,body,monsterZ,jaw,charge,panic}
}
window.sectorPose=pose;
function init(canvas,preview=false){
 const g=canvas.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
 if(!g)throw Error("需要 WebGL 2，请启用浏览器硬件加速");
 // Software rasterizers cannot sustain the full-size interactive pipeline.
 // Limit preview buffers only. Frame exports always honor the requested scale.
 const info=preview && g.getExtension('WEBGL_debug_renderer_info');
 const software=info&&/swiftshader|llvmpipe|software rasterizer|basic render driver|warp/i.test(g.getParameter(info.UNMASKED_RENDERER_WEBGL));
 if(software && Math.max(canvas.width,canvas.height)>800){
  const scale=800/Math.max(canvas.width,canvas.height);
  canvas.width=Math.round(canvas.width*scale);canvas.height=Math.round(canvas.height*scale)
 }
 const main=compile(g,vs,fs),post=compile(g,flat,fx);
 const env=corridor(),beast=creature(),lamp=torchModel(),floor=new Mesh();
 floor.quad([0,0,15],[4.25,0,0],[0,0,38],0x333333,9,true);
 for(let x of [env,beast,floor,lamp])x.upload(g);
 function bind(u,t){g.activeTexture(g.TEXTURE0+u);g.bindTexture(g.TEXTURE_2D,t)}
 function tex(u,w,h,data=null){
  let t=g.createTexture();bind(u,t);
  if(data instanceof HTMLCanvasElement)g.texImage2D(g.TEXTURE_2D,0,g.RGBA,g.RGBA,g.UNSIGNED_BYTE,data);
  else g.texImage2D(g.TEXTURE_2D,0,g.RGBA,w,h,0,g.RGBA,g.UNSIGNED_BYTE,data);
  for(let prop of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,prop,(u===0||u===8)?g.REPEAT:g.CLAMP_TO_EDGE);
  g.texParameteri(g.TEXTURE_2D,g.TEXTURE_MIN_FILTER,data?g.LINEAR_MIPMAP_LINEAR:g.LINEAR);
  if(data){
   g.generateMipmap(g.TEXTURE_2D);
   const ext=g.getExtension('EXT_texture_filter_anisotropic');
   if(ext)g.texParameterf(g.TEXTURE_2D,ext.TEXTURE_MAX_ANISOTROPY_EXT,min(4,g.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)))
  }return t;
 }
 tex(0,512,512,noiseMap());
 let label=document.createElement("canvas");label.width=label.height=1024;
 let l=label.getContext("2d");l.fillStyle="black";l.fillRect(0,0,1024,1024);
 l.fillStyle="#fff";l.font="1000 610px Arial";l.textAlign="center";l.fillText("07",512,466);
 l.font="900 180px Arial";l.fillText("LIFT  07",512,768);l.fillRect(125,806,774,8);
 l.font="bold 57px Arial";l.fillText("Q U A R A N T I N E",512,902);
 tex(1,1024,1024,label);
 const letters=document.createElement("canvas");letters.width=letters.height=1536;
 const art=letters.getContext('2d');
 for(let j=0;j<9;j++){
  art.save();art.translate(512*(j%3),512*Math.floor(j/3));art.textAlign='center';
  if(j<7){
   art.fillStyle='#c28337';art.fillRect(0,0,512,512);
   art.fillStyle='#16191a';art.fillRect(6,6,500,500);art.fillStyle='#caa260';art.fillRect(10,10,492,492);
   art.fillStyle='#1d2221';art.font='900 58px Arial';art.fillText('B A Y',256,104);
   art.fillRect(69,126,374,8);art.font='bold 302px Arial';art.fillText('0'+(j+1),256,377);
   art.font='bold 38px Arial';art.fillText('SERVICE  /  B',256,454)
  }else if(j===7){
   art.fillStyle='#e5dfa9';art.fill(new Path2D('M60 120 H310 V46 L456 181 L310 310 V237 H60Z'));
   art.font='bold 106px Arial';art.fillText('EXIT',250,427)
  }else{
   art.fillStyle='#b58a4b';art.fillRect(36,97,440,318);art.fillStyle='#1b1d1e';
   art.fillRect(41,106,430,300);art.fillStyle='#e5b55f';art.font='900 66px Arial';art.fillText('CAUTION',256,220);
   art.fillRect(76,243,360,7);art.font='bold 36px Arial';art.fillText('AUTO SEAL',256,316)
  }
  art.restore()
 }
 tex(7,1536,1536,letters);
 const distress=document.createElement('canvas');distress.width=distress.height=1024;
 const dc=distress.getContext('2d'),rnd=rand(26354);
 dc.fillStyle='black';dc.fillRect(0,0,1024,1024);dc.globalCompositeOperation='lighter';
 for(let i=0;i<9400;i++){
  let x=rnd()*1024,y=rnd()*1024,r=.18+rnd()**5*2.9;
  dc.fillStyle='rgba(0,255,0,'+(.12+rnd()*.71)+')';dc.beginPath();dc.ellipse(x,y,r,r*(.42+rnd()),rnd()*T,0,T);dc.fill();
  if(i>2100)continue;
  let len=3+136*rnd()**5,dir=PI*(rnd()-.5)*(i%3===0?.13:1);
  dc.strokeStyle='rgba(255,0,0,'+(.2+rnd()*.78)+')';dc.lineWidth=.27+rnd()**3*1.16;
  dc.beginPath();dc.moveTo(x,y);dc.lineTo(x+len*cos(dir),y+len*sin(dir));dc.stroke()
 }
 tex(8,1024,1024,distress);
 function target(u,w,h){
  w=Math.floor(w);h=Math.floor(h);
  let t=tex(u,w,h),f=g.createFramebuffer();g.bindFramebuffer(g.FRAMEBUFFER,f);
  g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,t,0);
  if(u===3){
   const d=g.createTexture();bind(5,d);
   g.texImage2D(g.TEXTURE_2D,0,g.DEPTH_COMPONENT24,w,h,0,g.DEPTH_COMPONENT,g.UNSIGNED_INT,null);
   for(const p of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,p,g.NEAREST);
   for(const p of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,p,g.CLAMP_TO_EDGE);
   g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,d,0);
  }else{
   let depth=g.createRenderbuffer();g.bindRenderbuffer(g.RENDERBUFFER,depth);
   g.renderbufferStorage(g.RENDERBUFFER,g.DEPTH_COMPONENT24,w,h);
   g.framebufferRenderbuffer(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.RENDERBUFFER,depth);
  }
  if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error("Incomplete target");
  return {t,f,w,h};
 }
 const shadowShader=compile(g,vs,`#version 300 es
 precision highp float;
 flat in int M;
 void main(){if(M==7||M==8||M==24||M==25||M>=30)discard;}`);
 const cell=software?384:canvas.width>1700?1024:768,grid=cell*3;
 const shadowFbo=g.createFramebuffer(),atlas=g.createTexture();
 bind(6,atlas);g.texImage2D(g.TEXTURE_2D,0,g.DEPTH_COMPONENT24,grid,grid,0,g.DEPTH_COMPONENT,g.UNSIGNED_INT,null);
 for(const p of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,p,g.LINEAR);
 for(const p of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])g.texParameteri(g.TEXTURE_2D,p,g.CLAMP_TO_EDGE);
 g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_MODE,g.COMPARE_REF_TO_TEXTURE);
 g.texParameteri(g.TEXTURE_2D,g.TEXTURE_COMPARE_FUNC,g.LEQUAL);
 g.bindFramebuffer(g.FRAMEBUFFER,shadowFbo);g.drawBuffers([g.NONE]);g.readBuffer(g.NONE);
 g.framebufferTexture2D(g.FRAMEBUFFER,g.DEPTH_ATTACHMENT,g.TEXTURE_2D,atlas,0);
 if(g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)throw Error("Shadow map unavailable");
 let baked=false,wasActive=false;
 function cast(args){
  g.bindFramebuffer(g.FRAMEBUFFER,shadowFbo);
  g.enable(g.SCISSOR_TEST);g.enable(g.POLYGON_OFFSET_FILL);g.polygonOffset(1.6,3);
  const active=args.tm>8.76;
  for(let i=0;i<8;i++){
   if(i!==7&&baked&&(i<4||(!active&&!wasActive)))continue;
   const x=cell*(i%3),y=cell*Math.floor(i/3);
   g.viewport(x,y,cell,cell);g.scissor(x,y,cell,cell);g.clear(g.DEPTH_BUFFER_BIT);
   const pov=i===7?{eye:args.lamp,front:args.beam,right:args.handR,top:args.handU,lens:2.08}:
    {eye:[0,2.91,2+i*5],front:[0,-1,0],right:[1,0,0],top:[0,0,1],lens:.366};
   const a={...args,...pov,aspect:1,mirror:1,mode:0};
   shadowShader(a);env.draw(g);
   if(active&&(i>=4)){a.mode=1;shadowShader(a);beast.draw(g)}
  }
  g.disable(g.POLYGON_OFFSET_FILL);g.disable(g.SCISSOR_TEST);
  baked=true;wasActive=active
 }
 const wireShader=compile(g,vs,`#version 300 es
precision highp float;
in vec3 P;uniform vec3 eye;
out vec4 col;
void main(){col=vec4(vec3(.23,.82,.82)*(.21+.79*exp(-.129*length(P-eye))),1.);}`);
 const W=canvas.width,H=canvas.height,mirror=target(2,W*.8,H*.8),scene=target(3,W,H),bloom=target(4,W*.25,H*.25);
 function use(a){g.bindFramebuffer(g.FRAMEBUFFER,a?a.f:null);g.viewport(0,0,a?a.w:W,a?a.h:H);g.clear(g.COLOR_BUFFER_BIT|g.DEPTH_BUFFER_BIT)}
 return (t,options={})=>{
  const motion=pose(t,options),{eye,front,top,right,monsterZ,panic}=motion;
  const args={...motion,wetness:options.wetness??1,hazeDensity:options.haze??1,beamPower:options.flashlight??1,aspect:W/H,tm:t,lens:(1.73+.23*ease(7.25,9.58,t)-.31*panic)*min(1,(W/H)**.68),grain:0,labels:1,reflectTex:2,frame:3,blurTex:4,depthMap:5,atlas:6,signs:7,wearMap:8,atlasStep:1/grid,size:[W,H],mode:0};
  g.enable(g.DEPTH_TEST);g.depthFunc(g.LEQUAL);
  cast(args);
  if(options.wire){
   use(null);args.mirror=1;
   const renderMeshes=wire=>{
    const shader=wire?wireShader:main;
    args.mode=0;shader(args);env.draw(g,wire);floor.draw(g,wire);
    if(t>8.76){args.mode=1;shader(args);beast.draw(g,wire)}
    if(t<12.){args.mode=2;shader(args);lamp.draw(g,wire)}
   };
   g.colorMask(false,false,false,false);g.enable(g.POLYGON_OFFSET_FILL);g.polygonOffset(1,2);
   renderMeshes(false);g.disable(g.POLYGON_OFFSET_FILL);g.colorMask(true,true,true,true);
   renderMeshes(true);g.bindVertexArray(null);return
  }
  for(let side of [-1,1]){
   use(side<0?mirror:scene);args.mirror=side;args.mode=0;
   // Never sample the active attachment.
   args.reflectTex=side<0?1:2;main(args);env.draw(g);
   if(side>0)floor.draw(g);
   if(t>8.76){args.mode=1;main(args);beast.draw(g)}
   if(side>0&&t<12.){args.mode=2;main(args);lamp.draw(g)}
  }
  g.bindVertexArray(null);g.disable(g.DEPTH_TEST);
  use(bloom);post({...args,blurTex:1,pass:0});g.drawArrays(g.TRIANGLES,0,3);
  use(null);post({...args,pass:1});g.drawArrays(g.TRIANGLES,0,3);
 };
}
window.createSector=init;
let film,draw,samples=1;
window.prepareStudio=m=>{
 film=document.createElement("canvas");
 const scale=m.render?.scene_scale||1;
 film.width=Math.round(m.width*scale);film.height=Math.round(m.height*scale);
 samples=m.render?.shutter_samples||1;
 draw=init(film,m.preview===true);
};
window.shots={run:({ctx,t,width,height,scene})=>{
 const time=t*(13-1/30);
 ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
 for(let i=0;i<samples;i++){
  const offset=((i+.5)/samples-.5)/60;
  draw(max(0,time+offset),{...scene.cinema,yaw:scene.camera?.yaw||0,pitch:scene.camera?.pitch||0});
  ctx.globalAlpha=1/(i+1);
  ctx.drawImage(film,0,0,width,height);
 }
 ctx.globalAlpha=1;
}};
})();
