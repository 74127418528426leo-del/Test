"""Ideal zero-thickness linkages. Millimetres and radians, spine along x."""
from math import sin,cos,sqrt,pi
V=[dict(name='Acute',alpha=20,gamma=35),
   dict(name='Right',alpha=30,gamma=45),
   dict(name='Obtuse',alpha=40,gamma=65),
   dict(name='Diagonal lift',alpha=45,gamma=90)]
ROOFS=[dict(name='Symmetric',a=14,b=14,c=40,d=40),
       dict(name='Asymmetric',a=12,b=18,c=36,d=30)]
L,H,T,START,END=36,49,6,4,33
BOX=dict(b=12,depth=20,height=44,width=68,tab=6)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,k):return tuple(x*k for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return sqrt(dot(a,a))
def vfold(alpha,gamma,t):
 a,g=alpha*pi/180,gamma*pi/180
 A=(cos(a),sin(a),0)
 B=(cos(a),sin(a)*cos(t),sin(a)*sin(t))
 # Stable limiting normal at the closed position.
 n=cross(A,B)
 n=mul(n,1/norm(n)) if norm(n)>1e-10 else (sin(a),-cos(a),0)
 w=mul(add(A,B),cos(g)/(1+dot(A,B)))
 U=sub(w,mul(n,sqrt(max(0,1-dot(w,w)))))
 return mul(A,L),mul(B,L),mul(U,H)
def roof(a,b,c,d,t):
 A=(a,0);B=(b*cos(t),b*sin(t))
 v=sub(B,A);dist=norm(v)
 if dist<1e-10:return (A,B,(a+c,0))
 e=mul(v,1/dist);s=(c*c-d*d+dist*dist)/(2*dist)
 y=sqrt(max(0,c*c-s*s))
 C=add(A,add(mul(e,s),mul((e[1],-e[0]),y)))
 return A,B,C
def box(t):
 b,d,h=BOX['b'],BOX['depth'],BOX['height']
 s,c=sin(t/2),cos(t/2);ny=-b/h*s;nz=sqrt(1-ny*ny)
 k=s*ny+c*nz;m=s*nz-c*ny
 A=(b,0);B=(b+d,0);C=(b+h*k,h*m);D=(b+d+h*k,h*m)
 R=(b*cos(t),b*sin(t))
 return A,B,C,D,R,(k,m)
