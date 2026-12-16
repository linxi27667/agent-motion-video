// Original 12 s miniature for felt keys, bells and water. Stereo at 48 kHz.
function fireflySound(){
 const R=48000,N=R*12,T=Math.PI*2,{sin,exp,tanh,min}=Math;
 let seed=3,wind=0;
 const tracks=[new Float32Array(N),new Float32Array(N)];
 function note(start,note,amp,life,pan,metal){
  const p=T*440*2**((note-69)/12),a=Math.floor(start*R);
  for(let i=a;i<min(N,a+life*R*6);i++){
   let t=(i-a)/R,x=p*t;
   let y=amp*min(1,t*140)*exp(-t/life)*(sin(x)+.32*sin(2.002*x)+metal*exp(-5*t)*sin(3.53*x));
   tracks[0][i]+=y*(1-pan);tracks[1][i]+=y*(1+pan)
  }
 }
 const chords=[[45,52,60,64,71,76],[41,48,57,60,67,76],[36,43,52,59,64,79],[43,50,57,62,71,74],[41,48,57,64,72,79],[36,43,55,64,71,76]];
 chords.forEach((a,j)=>a.forEach((n,k)=>note(.04+2*j+[0,.25,.5,.75,1.25,1.5][k],n,.084,1.08-.05*k,.3*sin(k*7+j),.23)));
 for(const [i,t] of [2.40,4.27,6.46,8.17].entries()){
  note(t,41+i,.13,.12,0,.05);
  for(let j=0;j<5;j++)note(t+.046*j,78+sin(i+4*j)*9,.026,.052,.51*sin(j+4*i),.4)
 }
 ;[.33,1.34,3.08,5.13,6.88,8.72,9.54,9.87,10,10.12,10.26,10.42,10.64].forEach((t,i)=>note(t,[83,88,84,86,91,88,79,83,84,88,91,95,96][i],.061,.49,.37*sin(i),.52));
 for(let i=0;i<N;i++){
  wind=.985*wind+.003*((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296-.5);
  for(let k=0;k<2;k++)tracks[k][i]=tanh(1.6*(tracks[k][i]+wind+(i>14300?.23*tracks[1-k][i-14300]:0)))*min(1,i/2000,(N-i)/40600);
 }
 return tracks;
}
if(typeof module!=="undefined")module.exports=fireflySound;
