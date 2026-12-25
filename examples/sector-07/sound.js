// A deterministic 13 s stereo score. Shared by Web Audio and the offline export.
function sectorSound() {
 const R=48000,N=R*13,T=Math.PI*2,{sin,exp,tanh,min,max}=Math;
 const tracks=[new Float32Array(N),new Float32Array(N)];
 let seed=41;
 const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/2147483648-1);
 function emit(at,len,pan,fn) {
  let slow=0,mid=0,hi=0,sub=0;
  for(let i=0,j=Math.round(at*R);i<len*R&&j<N;i++,j++){
   const n=rand();hi+=(n-hi)*.52;mid+=(n-mid)*.115;slow+=(n-slow)*.024;sub+=(n-sub)*.008;
   const value=fn(i/R,sub*15,(slow-sub)*10,(mid-slow)*4,(hi-mid)*2)*min(1,i/95,(len*R-i)/440);
   tracks[0][j]+=value*(1-pan);tracks[1][j]+=value*(1+pan)
  }
 }
 for(let p of [-.45,.45]){
  emit(0,13,p,(t,a,b,m,n)=>.022*a+.009*b+.009*m+.019*sin(T*(43.65+.24*p)*t)+.012*sin(T*(65.41+p*.13)*t));
  emit(6.62,5.81,p,(t,a,b,m,n)=>.046*(sin(T*(34.1*t+.39*t*t+p*.09*t))+.48*sin(T*70.3*t))*(.54+.46*sin(t*8.)));
 }
 function hit(t,v){emit(t,1.1,0,(u,a,b,m)=>v*(.3*sin(T*(46*u+2.1*(1-exp(-u*29))))*exp(-5.6*u)+.16*a*exp(-8*u)+.12*m*exp(-54*u)))}
 const steps=Array.from({length:25},(_,i)=>.237+i*.3229);
 steps.push(8.39,9.72,10.19,10.57,10.97,11.38,11.76,12.08);
 for(const [i,t] of steps.entries()){
  emit(t+.019,.25,i%2?.32:-.32,(u,a,b,m,n)=>(n*.024+.044*b)*exp(-17*u)*(.42+.58*sin(211*u+i)));
  emit(t+.061,.17,.1,(u,a,b,m,n)=>.033*(.4*m+sin(T*(562+37*i)*u))*exp(-46*u));
  emit(t,.32,(i%2?1:-1)*.23,(u,a,b,m,n)=>.14*a*exp(-u*26)+.065*b*exp(-u*21)+(.026*n+.041*m)*exp(-Math.abs(u-.051)*26));
  emit(t+.044,.41,.06,(u,a,b,m,n)=>(m*.015+n*.025)*exp(-u*10)*(.8+.2*sin(427*u)));
 }
 for(let [t,p] of [[1.56,-.45],[4.82,.47],[7.14,.15],[8.44,0],[9.04,0],[11.31,0],[12.22,0]]){
  hit(t,t<7?.45:.91);
  emit(t,.67,p,(u,a,b,m,n)=>(n*.132+m*.064)*exp(-10*u)*(.63+.37*sin(391*u))+.039*sin(T*783*u)*exp(-6*u));
  emit(t+.024,1.46,-p,(u,a,b,m,n)=>.051*(sin(T*223*u)+.52*sin(T*591*u)+.35*sin(T*1333*u))*exp(-5*u));
 }
 for(let i=0;i<9;i++)emit(9.02+i*.375,.33,0,(u,a,b,m,n)=>.105*sin(T*55*u)*exp(-u*12));
 // The contact groups alternate with the two pairs of planted limbs.
 for(let i=0;i<8;i++){
  const phase=.5*((i+Math.floor(i/2))%2)+Math.floor(i/2)*.103;
  for(let k=1;k<=4;k++){
   const at=8.78+(k-phase)/1.32;
   if(at<9||at>11.88)continue;
   emit(at,.38,i%2?.46:-.46,(u,a,b,m,n)=>.035*(b+.44*n)*exp(-u*16)+.057*a*exp(-u*11))
  }
 }
 for(let i=0;i<7;i++){
  let z=2+i*5;
  for(let n=0;n<17;n++){
   const at=(n-.69*z)/1.24;
   if(at<0||at>11.6||Math.abs(z+1.54-min(24.4,at*3.06))>3.9)continue;
   emit(at,.18,.5*sin(z*3.1),(u,a,b,m,h)=>.035*exp(-u*30)*(sin(T*(1020*u+1730*u*u))+.69*h))
  }
 }
 emit(11.78,.57,-.37,(u,a,b,m,n)=>.09*(n+.54*m)*exp(-8*u)*sin(u*219));
 let phase=0;
 emit(8.88,3.66,0,(u,a,b,m,n)=>{
  phase+=T*(38+8*sin(u*4)+3*sin(u*33)+6*a+11*u)/R;
  const throat=tanh(1.36*sin(phase)+.7*sin(phase*2.03)+.54*sin(phase*5)+.29*sin(phase*11)+.3*b+.23*m);
  return (.13+u*.037)*throat*min(1,u*3)*(.78+.22*sin(71*u))+.061*a
 });
 for(let i=0;i<N;i++)for(let k=0;k<2;k++){
  let v=tracks[k][i];
  if(i>3173)v+=.22*tracks[1-k][i-3173];
  if(i>8090)v+=.17*tracks[k][i-8090];
  const t=i/R,cut=min(1,max(.035,Math.abs(t-8.79)*5-.33));
  tracks[k][i]=.91*tanh(1.57*v)*min(1,t*5,(13-t)*2.8)*cut
 }
 return tracks;
}
if(typeof module!=="undefined")module.exports=sectorSound;
