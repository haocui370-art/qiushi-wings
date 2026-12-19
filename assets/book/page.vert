#version 330
uniform float T;
uniform int kind;
in vec2 a;
out vec3 pos;
out vec2 st;
out vec4 props;
out float depth;
float hash(float p){return fract(sin(p*23.87)*12467.35);}
void main(){
 float i=float(gl_InstanceID); float h=hash(i+1.3);
 float pg=mod(i,76.0);float side=i>=76.?1.:-1.;
 bool fly=kind==2||kind==3;
 bool edge=kind==1||kind==3;
 float s=a.x;
 float v=edge?0.:a.y;
 float t=T;
 float phase=0.;
 if(fly){
  pg=76.+min(i,6.-i)*0.56;
  float r=clamp((t+0.55-i*.32)/1.57,0.,1.);
  phase=smoothstep(0.,1.,r);
  side=mix(1.,-1.,step(.5,phase));
 }
 if(kind==1) {
    pg=max(-1.,pg+(.5-a.y)*1.07);
    i=pg+(side>0.?76.:0.);
    h=hash(i+1.3);
  }
  float lift=pg/76.;
 float x=s*1.32;
 float turn=.5-.5*cos(3.14159265*min(1.,lift));
 float X=x-.133*turn*(1.-exp(-x*5.))+.0014*h*x;
 float spread=.35*pow(max(lift,0.),11.);
 float rise=.316*turn+.024;
 float curve=rise*(1.-exp(-x*4.5))*(1.-.68*x*x/1.75);
 float breath=(.018*cos(t*3.6+5.*x+i*.06)+.009*sin(7.*t-v*1.7+pg*.33))*x*spread;
 float spine=.012+pg*.00184;
 float Y=curve+breath+(.00065*(h-.5)+.00050*sin(i*13.45+x*14.+h*2.)+.001*sin(x*23.+i*.36))*smoothstep(0.,.18,s);
 float z=-v*1.88+.0009*(h-.5)+.0006*sin(x*7.+i*2.1)+.0004*sin(x*37.+2.*h);
 if(kind==1)z+=.0028;
 if(pg<3. && !fly)z+=.029;
 if(fly){
   float w=sin(phase*3.14159265);
   float b=phase*3.14159265+w*(.32-.48*s+.19*v+.07*sin(v*5.+t*3.));
   float up=Y*(1.-2.*phase);
   vec2 xy=mat2(cos(b),sin(b),-sin(b),cos(b))*vec2(X,up);
   X=xy.x;Y=xy.y+.010*w*x;
   Y+=x*0.015*(.6+.4*sin(t*4.-x*5.+i*1.2+v*2.));
   z-=.002;
 }else X*=side;
 float edgeh=edge?(.5-a.y)*(fly?.0028:.0005):0.;
 pos=vec3(X,Y+spine+edgeh,z);
 if(kind==4)pos=vec3(a.x*12.-6.,-.008,2.5-9.*a.y);
 st=vec2(s,v);
 props=vec4(lift,hash(float(gl_InstanceID)+1.3),phase,edge?a.y:-1.);
 float p=smoothstep(-1.1,4.8,t);
 float camz=1.92+1.94*p;
 vec3 eye=vec3((.07-.08*p),.50+.40*p,camz);
 vec3 target=vec3(0,.205,-.14);
 vec3 front=normalize(target-eye), right=normalize(cross(front,vec3(0,1,0))),up=normalize(cross(right,front));
 vec3 pt=pos-eye;
 float Z=dot(pt,front);
 depth=Z-length(target-eye)+.065;
 gl_Position=vec4(vec2(dot(pt,right),-dot(pt,up))*vec2(1.0,1.77777778)*2.93,Z*1.002-0.2,Z);
}
