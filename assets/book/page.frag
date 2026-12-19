#version 330
in vec3 pos;in vec2 st;in vec4 props;in float depth;
uniform float T;
uniform int kind;
out vec4 frag;
float hash(vec2 p){vec3 p3=fract(p.xyx*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float noise(vec2 p){
 vec2 f=fract(p),q=floor(p);f=f*f*(3.-2.*f);
 return mix(mix(hash(q),hash(q+vec2(1,0)),f.x),mix(hash(q+vec2(0,1)),hash(q+vec2(1)),f.x),f.y);}
void main(){
 vec3 n=normalize(cross(dFdx(pos),dFdy(pos)));
 if(n.y<0.)n=-n;
 float f=props.x,h=props.y,q=props.z,edge=props.w;
 float x=abs(pos.x);
 vec3 light=vec3(.59+.29*cos(T*1.7),1.12,-1.53);
 vec3 dir=normalize(light-pos);
 float rim=pow(1.-abs(dot(n,normalize(vec3(.02,.78,3.1)-pos))),4.);
 float dust=hash(floor(pos.xz*1923.));
 float scatter=noise(pos.xz*96.)*.24+.12*dust+.8;
 float lit=max(0.,dot(dir,n));
 float trans=abs(dot(dir,n));
 float fold=smoothstep(0.,.11,x);
 float illum=exp(-1.3*pow(abs(pos.x-light.x*.3+.15*sin(T*1.9)),2.));
 float flicker=smoothstep(-1.,1.,sin(T*8.9+pos.x*3.+pos.z)*.68+sin(T*4.+pos.z));
 float warm=illum*(.49+.38*flicker+.36*smoothstep(1.3,3.2,T));
 vec3 gold=vec3(1.,.61,.26);
 vec3 blue=vec3(.062,.089,.108);
 vec3 col;
 if(kind==4){
  float wood=noise(pos.xz*vec2(4.,110.))*.50+.27*noise(pos.xz*vec2(1.,46.))+.1*noise(pos.xz*vec2(23.,920.));
  float ref=exp(-4.*pow(abs(pos.x-.2),2.)-6.*abs(pos.z-.24));
  col=(vec3(.024,.019,.015)+.12*gold*ref+.034*blue)*(.37+wood)*smoothstep(-.06,.31,pos.z);
 }else if(edge>=0.){
  float d=pow(f,2.5);
  float ao=.12+.88*smoothstep(0.,.4,x);
  float glint=.27+1.15*h*h+.30*sin(235.*pos.y+pos.x*9.);
  float tooth=pow(1.-edge,3.);
  float fibers=noise(pos.xy*vec2(50.,1300.));
  float contact=.68+.32*cos(edge*4.3);
  col=(blue*(.27+.65*fold)+gold*vec3(1.,.92,.9)*(.1+warm*(.4+d))*(.15+ao)*(.38+.68*f)*glint)*contact*(.62+.6*fibers);
  col+=tooth*gold*vec3(1.,1.,1.4)*(.035+warm)*glint*ao*(.25+d);
  col*=.37;
  if(f<.04)col=mix(vec3(.022,.026,.036),vec3(.33,.155,.036),smoothstep(.014,.017,f)*smoothstep(.028,.022,f));
  if(kind==3)col+=vec3(1.,.59,.26)*1.6*warm*(.32+trans+sin(q*3.14159));
 }else{
  float moving=sin(q*3.14159265);
  float back=kind==2?(.22+moving*.9):.0;
  float ao=.18+.82*smoothstep(0.,.25,st.x);
  vec3 paper=vec3(1.,.947,.795);
  col=paper*(blue*(.9+trans)+vec3(1.,.69,.36)*warm*(.29+lit*.70+rim*.43+(trans+.38)*back)*2.0)*(.24+ao*.76);
  // Bands of type with an unprinted front margin
  vec2 txt=st*vec2(51.,63.);
  float lines=smoothstep(.10,.16,st.x)*smoothstep(.92,.88,st.x)*smoothstep(.086,.092,st.y)*smoothstep(.94,.90,st.y);
  float ink=smoothstep(.30,.16,abs(fract(txt.x)-.5))*smoothstep(.40,.32,abs(fract(txt.y)-.5))*smoothstep(.09,.24,hash(floor(txt)+h));
  ink*=.45+.55*dust;
  col*=1.-.84*lines*ink;
  col*=.32+.68*smoothstep(.94,1.,f);
  col+=gold*warm*2.*(1.-smoothstep(.0003,.003,st.y));
  col*=scatter*.79;
 }
 frag=vec4(col,depth+2.);
}
