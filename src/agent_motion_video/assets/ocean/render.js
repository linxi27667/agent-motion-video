(() => {
  const { program, random } = AMV3D;
  const quad = `#version 300 es
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);}`;
  const common = `
precision highp float;
uniform float time,aspect,focal,focus,aperture,density,phase,power;
uniform vec3 eye,front,right,up,boat,whale,key,tint;
uniform vec2 resolution;
uniform sampler2D noiseMap;
float sq(float x){return x*x;}
float sat(float x){return clamp(x,0.,1.);}
vec3 direction(vec2 st){return normalize(front*focal+right*(st.x-.5)*2.*aspect+up*(st.y-.5)*2.);}
vec3 transmit(float d){return exp(-vec3(.182,.079,.058)*d*density);}
vec3 noise3(vec2 p){return texture(noiseMap,p).rgb;}
vec3 water(vec3 d){
 float sun=pow(sat(dot(d,key)),14.);
 float glow=pow(sat(dot(d,key)),80.);
 float v=smoothstep(-.51,1.,d.y+.07);
 vec2 q=(d.xz+eye.xz*.009)/max(.32,.65+d.y);
 float surface=noise3(q*.14+time*.006).g;
 return mix(vec3(.0009,.006,.013),vec3(.009,.138,.214),v*v)*(.75+.44*surface)
   +vec3(.053,.285,.334)*sun+vec3(.31,.72,.73)*glow;
}
`;
  const vs =
    `#version 300 es
` +
    common +
    `
layout(location=0) in vec3 pos;
layout(location=1) in vec3 normal;
layout(location=2) in vec3 color;
layout(location=3) in vec2 texcoord;
layout(location=4) in vec3 props;
layout(location=5) in float id;
out vec3 P,N,C,K,L;
out vec2 st;
flat out int M;
uniform float pitch,roll;
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
vec3 pose(vec3 p){
 if(M<10){
  if(M==4){vec2 o=vec2(.084,sign(p.z)*.619);p.yz=o+rot(time*33.)*(p.yz-o);}
  p.yz=rot(roll)*p.yz;p.xy=rot(pitch)*p.xy;
  p+=boat;
 }else if(M<20){
  float distanceFromHead=clamp((5.81-p.x)/15.,0.,1.);
  float a=phase-4.26*distanceFromHead;
  float peduncle=smoothstep(.47,1.,distanceFromHead);
  p.y+=(.048+1.54*peduncle)*sin(a)+.047*sin(phase*.6);
  p.z+=.28*distanceFromHead*sin(a*.58);
  // Gaze follows the approaching vessel.
  if(abs(p.x-3.05)<.46&&abs(p.y-.16)<.38&&abs(p.z)>1.69){
   float gaze=.033*tanh((time-10.06)*4.);
   if(M==12||M==16)p.x+=gaze;
  }
  if(M==14)p.y+=.76*sin(phase*.73-.48*abs(p.z))*smoothstep(1.52,4.82,abs(p.z));
  if(M==15)p.y+=.23*sin(a+.9)*abs(p.z);
  p.xy=rot(.034*cos(phase-.4))*p.xy;
  p+=whale;
 }else if(M==22){p.x+=.082*sin(p.z+time*1.88)*texcoord.y;}
 else if(M==23){
  p+=vec3(time*.88,.18*sin(p.z+time*1.2),.084*cos(p.x+6.*time));
 }
 return p;
}
void main(){
 M=int(id+.5);P=pose(pos);L=pos;st=texcoord;C=color;K=props;
 vec3 a=cross(normal,abs(normal.y)>.91?vec3(1,0,0):vec3(0,1,0));
 vec3 b=cross(normal,a);
 N=normalize(cross(pose(pos+.003*a)-P,pose(pos+.003*b)-P));
 vec3 q=P-eye;float z=dot(q,front);
 gl_Position=vec4(dot(q,right)*focal/aspect,dot(q,up)*focal,z*1.001-.08004,z);
}`;
  const fs =
    `#version 300 es
` +
    common +
    `
in vec3 P,N,C,K,L;in vec2 st;flat in int M;
out vec4 frag;
vec3 roughen(vec3 n,float h,float amplitude){
 vec3 u=dFdx(P),v=dFdy(P);
 vec3 x=cross(v,n),y=cross(n,u);
 float det=dot(u,x);
 vec3 g=sign(det)*(dFdx(h)*x+dFdy(h)*y)/max(abs(det),1.e-10);
 return normalize(n-amplitude*g/(1.+amplitude*length(g)));
}
vec3 light(vec3 n,vec3 v,vec3 l,vec3 flux,vec3 paint,float rough,float metallic){
 vec3 H=normalize(v+l);
 float nl=sat(dot(n,l)),nv=max(.03,dot(n,v)),nh=sat(dot(n,H)),vh=sat(dot(v,H));
 float aa=sq(sq(rough));
 float D=aa/max(1.e-7,sq(nh*nh*(aa-1.)+1.));
 float V=.5/max(.00001,nl*sqrt(nv*nv*(1.-aa)+aa)+nv*sqrt(nl*nl*(1.-aa)+aa));
 vec3 F=mix(vec3(.04),paint,metallic);
 F=F+(1.-F)*pow(1.-vh,5.);
 return flux*nl*(paint*(1.-metallic*.91)*(1.-F)+min(vec3(3.),F*D*V));
}
void main(){
 vec3 v=normalize(eye-P),n=normalize(N);float dist=length(eye-P);
 if(dot(v,n)<0.)n=-n;
 vec3 paint=C*C;float rough=K.x,metal=K.y,emit=K.z;
 // Rest-space triplanar mapping keeps pores and scratches attached through deformation.
 vec3 w=pow(abs(n),vec3(4));w/=max(.0001,w.x+w.y+w.z);
 float scale=M<10?1.:M<20?.47:.18;
 vec3 q=L*scale;
 vec3 patina=noise3(q.zy*.19)*w.x+noise3(q.xz*.19)*w.y+noise3(q.xy*.19)*w.z;
 vec3 fine=noise3(q.zy*1.95)*w.x+noise3(q.xz*1.95)*w.y+noise3(q.xy*1.95)*w.z;
 float height=patina.b*.25+fine.b*.13;
 float swell=noise3(P.xz*.066+vec2(time*.013,0.)).g;
 float net=noise3((P.xz-P.y*.38)*.158+.047*swell-time*.009).g;
 float caustic=pow(sat(1.-abs(net-.514)*9.),3.)*(.27+.73*swell);
 if(M<10){
  if(M==1)paint=tint*tint;
  float scratch=noise3(L.xy*vec2(.44,5.)).b;
  float wear=smoothstep(.60,.72,patina.g*.51+fine.r*.23+scratch*.26);
  if(M!=2){
   paint=mix(paint,vec3(.13,.087,.065),.8*wear)*(.64+.58*patina.b);
   rough+=.27*wear; height+=.21*wear+.09*scratch;
  }else height*=.073;
  if(M==1){
   float bands=abs(fract((L.x+.013)*3.3)-.5);
   float seam=1.-smoothstep(.001,.008,bands);
   paint*=1.-.73*seam;height-=.57*seam;
   float panel=1.-smoothstep(.02,.024,abs(abs(L.x-.172)-.027));
   paint=mix(paint,vec3(.64,.66,.59),panel*.74);
  }
  if(M==5)emit*=.17+1.9*pow(sat(sin(time*6.28)),11.);
 }else if(M<20){
  float pale=1.-smoothstep(-1.38,-.36,L.y+(patina.g-.5)*.42);
  if(M==10||M==14||M==15){
    paint=mix(paint,vec3(.54,.583,.51),pale*.82);
    float dapple=smoothstep(.511,.755,patina.g*.48+fine.g*.23+patina.b*.29);
    paint*=.37+patina.b*.94+.31*fine.b;
    paint+=vec3(.17,.217,.24)*dapple;
    float striation=noise3(L.xy*vec2(.097,.74)).g;
    height+=.23*striation+.14*fine.g;
    rough=clamp(.17+patina.g*.35+.08*striation,.18,.59);
    if(M==14)paint*=.78+.137*cos(L.z*15.+L.x*5.);
  }
  if(M==12){
   float theta=atan(L.y-.1766,L.x-3.0507);
   paint*=.24+.49*fine.g+.57*sq(sin(68.*theta+6.*patina.g))+.13*sin(169.*theta);
   emit=.45;
  }
  if(M==13)emit*=.14+1.21*pow(.5+.5*sin(phase*.86+L.x*.84),4.);
 }else{
  paint*=.32+patina.g*.72+fine.g*.47;
  height+=.41*patina.g+.44*fine.b;
 }
 n=roughen(n,height,M<10?.0019:M<20?.009:.091);
 float fres=pow(1.-sat(dot(n,v)),3.);
 float ao=.48+.52*smoothstep(-5.1,-2.22,P.y);
 vec3 col=paint*vec3(.095,.186,.21)*(.59+.41*n.y)*ao;
 vec3 sun=vec3(1.07,1.71,1.78)*(.47+.76*swell+caustic*.93);
 col+=light(n,v,key,sun,paint,rough,metal);
 vec3 rim=normalize(vec3(-.68,.45,-.68));
 col+=light(n,v,rim,vec3(.12,.49,.61),paint,rough,metal);
 if(M<10){
  col+=light(n,v,normalize(vec3(.47,.38,.81)),vec3(.87,.76,.62),paint,rough,metal);
  col+=paint*vec3(.14,.081,.033);
 }
 vec3 reflection=reflect(-v,n);
 if(M==10){
   float r=length((L.xy-vec2(3.05,.16))*vec2(1.,1.35));
   float wrinkles=sin(112.*r+8.*patina.g+1.3*fine.g);
   float fold=(1.-smoothstep(.37,.78,r))*smoothstep(1.55,1.8,abs(L.z));
   col*=1.-fold*(.23+.24*wrinkles);
   col+=vec3(.014,.025,.026)*smoothstep(.57,.79,fine.g)*(.34+patina.g);
 }
 if(M==2||M==11||M==12||M==16){
  float stripe=exp(-sq((reflection.y-.47+patina.g*.03)*22.));
  col+=water(reflection)*(.55+1.31*fres)+vec3(.05,.14,.16)*stripe*(.61+patina.g);
  if(M==2){
   float inside=(1.-smoothstep(.096,.11,abs(L.y+.12)))*(1.-smoothstep(.28,.33,abs(L.z)));
   float instruments=step(.63,fract(L.z*31.))*step(.5,fract(L.y*16.));
   col+=vec3(.038,.18,.17)*inside*instruments*(1.-fres)*smoothstep(.44,.7,patina.g);
  }
 }
 if(M>=10){
  vec3 d=boat-P;float rr=dot(d,d);
  float cone=smoothstep(.84,.98,dot(normalize(-d),normalize(vec3(1.,-.145,0))));
  col+=light(n,v,normalize(d),vec3(2.7,3.1,3.4)*power*cone*6./(1.+rr),paint,rough,metal);
 }
 col+=vec3(.025,.101,.12)*fres*(.6+.4*n.y);
 col+=paint*emit;
 vec3 trans=transmit(dist);
 col=mix(water(-v),col,trans);
 frag=vec4(sqrt(max(col,vec3(0.))),1.);
}`;
  const fx =
    `#version 300 es
` +
    common +
    `
in vec2 uv;out vec4 frag;
uniform sampler2D colorMap;
uniform highp sampler2D depthMap;
uniform float exposure;
float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711056,.00583715))));}
float depth(vec2 p){return .04002/max(.00047,1.0005-texture(depthMap,p).r);}
vec3 sampleAt(vec2 p,vec3 d){
 vec3 value=texture(colorMap,p).rgb;
 return depth(p)>75.?water(d):value*value;
}
void main(){
 vec2 p=(uv-.5)*vec2(aspect,1.);
 vec3 ray=direction(uv);
 float z=depth(uv),lengthRay=min(39.,z/dot(front,ray));
 float blur=clamp(aperture*abs(1./max(z,.28)-1./focus),.44,6.);
 vec3 color=sampleAt(uv,ray),halo=vec3(0);
 for(int i=0;i<10;i++){
  float a=float(i)*2.39996;
  vec2 v=vec2(cos(a),sin(a))*sqrt(float(i)+.65);
  vec2 q=uv+v*blur*.33/resolution;
  color+=sampleAt(q,ray);
  vec3 b=texture(colorMap,uv+v*.004*vec2(1./aspect,1.)).rgb;
  halo+=max(vec3(0),b*b-.43);
 }
 color=color/11.+halo*.042;
 // Attenuated scattering, occluded by the first visible surface.
 float jitter=hash(gl_FragCoord.xy+floor(time*30.)*3.),rays=0.,cone=0.;
 for(int i=0;i<14;i++){
  float t=(float(i)+jitter)/14.,distance=lengthRay*t;
  vec3 point=eye+ray*distance;
  vec2 st=point.xz-key.xz*(point.y-8.)/key.y;
  float a=noise3(st*vec2(.063,.047)+vec2(.006*time,.002*time)).g;
  float b=noise3(st*.11-vec2(time*.006,0.)).b;
  float shafts=smoothstep(.39,.8,.78*a+.22*b);
  float beam=noise3(st*vec2(.13,.028)+.003*time).g;
  shafts+=3.6*smoothstep(.71,.92,beam)*smoothstep(-3.,6.,point.y);
  rays+=shafts*exp(-distance*.1)*smoothstep(-4.,5.,point.y);
  vec3 q=point-boat;
  q.y+=q.x*.133;q.z=abs(q.z)-.452;q.y+=.242;
  float r=.084+q.x*.186;
  cone+=exp(-dot(q.yz,q.yz)/max(.001,r*r))*smoothstep(.77,1.04,q.x)*exp(-.47*max(0.,q.x)-.068*distance);
 }
 color+=(rays*vec3(.009,.028,.036)+cone*vec3(.105,.188,.224)*power)*lengthRay*density/14.;
 // Marine snow uses world-oriented drift. Depth clips the layers behind solid geometry.
 float dust=0.;
 for(int j=0;j<6;j++){
  float k=float(j)+1.,d=k*1.42-.67;
  vec2 st=(p*d/focal+eye.xy*.39)*6.4+41.8*k+vec2(.16*time,.12*time);
  vec2 cell=floor(st);float h=hash(cell);
  vec2 r=fract(st)-.18-.64*vec2(hash(cell+1.7),hash(cell-2.55));
  float disk=exp(-dot(r,r)*(k<1.5?1190.:4280./k));
  dust+=disk*h*h*h*h*h*smoothstep(d-.22,d+.22,z)*(.38+.62*sat(ray.y+.5));
 }
 color+=dust*vec3(.093,.169,.17);
 color*=exposure*(1.-.48*dot(uv-.5,uv-.5));
 color=max(color-.001,vec3(0));
 color=(color*(2.51*color+.03))/(color*(2.43*color+.59)+.14);
 color=pow(max(color,vec3(0.)),vec3(.49));
 color+=(hash(gl_FragCoord.xy+floor(time*30.)*3.)-.5)*.012;
 frag=vec4(color,1.);
}`;
  function noise() {
    const N = 512,
      r = random(141),
      pixels = new Uint8Array(N * N * 4);
    for (let c = 0; c < 3; c++) {
      const row = new Float32Array(N * N);
      let total = 0;
      for (let k = c === 0 ? 512 : 4; k <= 512; k *= 2) {
        const amp = (k / 4) ** (c === 1 ? -0.53 : -0.19),
          buf = Float32Array.from({ length: k * k }, () => r() - 0.5);
        total += amp * amp;
        for (let i = 0; i < N * N; i++) {
          const u = ((i % N) * k) / N,
            v = (((i / N) | 0) * k) / N,
            x = u | 0,
            y = v | 0,
            x1 = (x + 1) % k,
            y1 = (y + 1) % k;
          row[i] +=
            amp *
            ((buf[x + y * k] * (x1 === x ? 1 : 1 - u + x) + buf[x1 + y * k] * (u - x)) * (1 - v + y) +
              (buf[x + y1 * k] * (1 - u + x) + buf[x1 + y1 * k] * (u - x)) * (v - y));
        }
      }
      for (let j = 0; j < N * N; j++)
        pixels[4 * j + c] = 255 * Math.max(0, Math.min(1, 0.5 + (row[j] / Math.sqrt(total)) * 0.9));
    }
    return pixels;
  }
  function create(canvas, models, shaders = {}) {
    const gl = canvas.getContext("webgl2", { alpha: false, preserveDrawingBuffer: true, antialias: false });
    if (!gl) throw Error("请启用 WebGL2");
    const main = program(gl, shaders.vertex || vs, shaders.surface || fs);
    const finish = program(gl, quad, shaders.post || fx);
    const { width: w, height: h } = canvas;
    const buffers = Object.fromEntries(Object.entries(models).map(([k, m]) => [k, m.upload(gl)]));
    function texture(slot, depth = false, data = null) {
      const obj = gl.createTexture();
      gl.activeTexture(gl.TEXTURE0 + slot);
      gl.bindTexture(gl.TEXTURE_2D, obj);
      gl.texImage2D(
        gl.TEXTURE_2D,
        0,
        depth ? gl.DEPTH_COMPONENT24 : gl.RGBA8,
        data ? 512 : w,
        data ? 512 : h,
        0,
        depth ? gl.DEPTH_COMPONENT : gl.RGBA,
        depth ? gl.UNSIGNED_INT : gl.UNSIGNED_BYTE,
        data,
      );
      gl.texParameteri(
        gl.TEXTURE_2D,
        gl.TEXTURE_MIN_FILTER,
        data ? gl.LINEAR_MIPMAP_LINEAR : depth ? gl.NEAREST : gl.LINEAR,
      );
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, depth ? gl.NEAREST : gl.LINEAR);
      if (data) gl.generateMipmap(gl.TEXTURE_2D);
      else
        for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T])
          gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
      return obj;
    }
    const fbo = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    texture(0, false, noise());
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texture(1), 0);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, texture(2, true), 0);
    if (gl.checkFramebufferStatus(gl.FRAMEBUFFER) !== gl.FRAMEBUFFER_COMPLETE)
      throw Error("Incomplete scene buffer");
    return (shot, visible = Object.keys(buffers)) => {
      const args = { noiseMap: 0, colorMap: 1, depthMap: 2, resolution: [w, h], aspect: w / h, ...shot };
      gl.enable(gl.DEPTH_TEST);
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      main(args);
      for (const name of visible) buffers[name].draw();
      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.disable(gl.DEPTH_TEST);
      finish(args);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
  }
  window.OceanLight = { create, vertex: vs, surface: fs, post: fx };
})();
