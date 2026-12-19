#version 330
in vec2 uv;
out vec4 frag;
uniform float T;
uniform sampler2D raw;
float hash(vec2 p){vec3 p3=fract(p.xyx*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
vec3 bg(vec2 p){
 vec2 q=p-.5;q.x*=1.777778;
 vec2 L=vec2(.42-.06*T,-.64);
 float a=atan(q.x-L.x,q.y-L.y);
 float beam=.74+.2*sin(a*7.+T)+.05*sin(26.*a+.5*T)+.08*cos(a*12.);
 vec3 col=vec3(.016,.034,.049)*(.6+.35*cos(q.x*6.+T*.34));
 col+=vec3(1.,.49,.16)*beam*(.055+.65*exp(-3.*length(q-L)))*smoothstep(.13,-.34,q.y);
 for(int i=0;i<4;i++){
  float z=float(i);
  vec2 f=(q+vec2(.21*z+T*.008,.18*z))*(4.+z*.81);
  vec2 id=floor(f);
  vec2 x=fract(f)-.5+.24*(hash(id)-.5);
  float light=hash(id+4.17);
  float b=length(x);
  float rad=.09+.24*hash(id+1.);
  col+=mix(vec3(.10,.26,.29),vec3(1.,.48,.16),.5+.5*cos(id.x*23.))*(.53+.39*smoothstep(rad-.08,rad,b))*.61*pow(light,7.)*smoothstep(rad+.08,rad-.047,b)*smoothstep(.04,-.26,q.y);
 }
 return col;
}
vec3 film(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){
 vec2 q=uv-.5;q.x*=1.77778;
 vec3 b=bg(uv);
 vec4 pix=texture(raw,uv);
 float def=abs(pix.a-2.+.023);
 float rad=clamp(.026*def,.00115,.022);
 vec3 col=vec3(0.);
 float tot=0.;
 float ang=hash(gl_FragCoord.xy)*6.283185;
 vec2 d=vec2(cos(ang),sin(ang));
 for(int i=0;i<42;i++){
  float r=sqrt((float(i)+.03)/42.)*rad;
  vec4 p=texture(raw,clamp(uv+r*d*vec2(.5625,1.),vec2(.0001),vec2(.9999)));
  d=mat2(-.73737,.67549,-.67549,-.73737)*d;
  float w=(p.a<.1?1.:.055+.945*smoothstep(r-.002,r+.0002,abs(p.a-2.+.023)*.034+.0006));
  col+=w*(p.a<.1?b:p.rgb);
  tot+=w;
 }
 col/=tot;
 vec2 L=vec2(.36-T*.09,-.32);
 float falloff=length((q-L)*vec2(1.1,1.));
 col+=vec3(1.,.54,.20)*(.15+.13*smoothstep(.15,2.9,T))*exp(-falloff*4.);
 col*=max(.16,1.-dot(q,q)*.83);
 col=pow(film(max(col*.63,vec3(0.))),vec3(.455));
 frag=vec4(col,1.);
}
