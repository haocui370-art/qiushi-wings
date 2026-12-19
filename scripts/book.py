"""Procedural 3D page opener. The gl context is supplied by the renderer."""
import numpy as np, moderngl as gl
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]/'assets'/'book'
def grid(n,m):
 u,v=np.meshgrid(np.linspace(0,1,n,dtype='f'),np.linspace(0,1,m,dtype='f'))
 ix=np.arange(n*m).reshape(m,n)[:-1,:-1].ravel()[:,None]+np.array([0,1,n,n,n+1,1])
 return np.stack((u,v),-1).reshape(-1,2),ix.astype('i')
class Book:
 def __init__(self,c,sz):
  self.c=c;self.sz=sz
  self.tx=c.texture(sz,4,dtype='f2')
  self.tx.repeat_x=self.tx.repeat_y=False
  self.fb=c.framebuffer([self.tx],c.depth_renderbuffer(sz))
  self.p=c.program(vertex_shader=(BASE/'page.vert').read_text('utf-8-sig'),fragment_shader=(BASE/'page.frag').read_text('utf-8-sig'))
  self.v=[]
  for typ,(n,m,cnt) in enumerate([(200,6,2*76),(200,5,2*76),(200,26,7),(200,2,7),(2,2,1)]):
   a,b=grid(n,m)
   v=c.vertex_array(self.p,[(c.buffer(a.tobytes()),'2f','a')],c.buffer(b.tobytes()))
   self.v.append((v,cnt))
  self.post=c.program(vertex_shader=vert,fragment_shader=(BASE/'book_post.frag').read_text('utf-8-sig'))
  self.quad=c.vertex_array(self.post,[])
  self.color=c.texture(sz,4)
  self.out=c.framebuffer([self.color])
 def draw(self,t):
  self.fb.use()
  self.fb.clear(0,0,0,0,depth=1)
  self.c.enable(gl.DEPTH_TEST)
  self.p['T']=t
  for k,(v,cnt) in enumerate(self.v):
   self.p['kind']=k
   v.render(instances=cnt)
  self.c.disable(gl.DEPTH_TEST)
  self.out.use()
  self.tx.use(0);self.post['T']=t
  self.quad.render(vertices=3)
  return self.color
vert="""#version 330
out vec2 uv;
void main(){
 uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
 gl_Position=vec4(uv*2.-1.,0.,1.);
}"""
