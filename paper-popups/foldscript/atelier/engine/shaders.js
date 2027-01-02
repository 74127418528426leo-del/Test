const vert='#version 300 es\n'+
'precision highp float;layout(location=0)in vec3 p;layout(location=1)in vec4 al;uniform mat4 cam,lamp;uniform vec2 sc;uniform vec3 sep;uniform highp int kind;out vec3 wp;out vec3 sp;out vec4 v;'+
'void main(){float s=sc.x,c=sc.y;float x=p.x,y=p.y,z=p.z;float g=c*1.8;wp=p;v=al;'+
'if(kind==3){y+=8.*al.z/(1.+c*c);z+=sqrt(al.w*al.w+64.*al.z*al.z*c*c/(1.+c*c));}if(kind==0||kind==3){float f=inversesqrt(1.+c*c);float h=(y+78.)*c+z*f;wp=vec3(s*s*x-c*h,y-z*c*f,c*s*x+s*h);}'+
'if(kind==1){wp=vec3((s*s-c*c)*x-2.*s*c*z,y,2.*s*c*x+(s*s-c*c)*z);}'+
'if(kind==5||kind==6){float X=(x+y)*.70710678118655,Y=-78.+(x-y)*.70710678118655,q=z*inversesqrt(1.+c*c);wp=vec3((kind==5?-1.:s*s-c*c)*X-c*q,Y-c*q,(kind==5?0.:2.*s*c)*X+s*q);}'+
'sp=(lamp*vec4(wp,1.)).xyz*.5+.5;gl_Position=cam*vec4(wp,1.);}';
const frag='#version 300 es\n'+
'precision highp float;precision highp sampler2DShadow;in vec3 wp;in vec3 sp;in vec4 v;uniform highp int kind;uniform sampler2D spread,jacket,back;uniform sampler2DShadow depth;uniform vec3 eye;uniform float picked;out vec4 outColor;'+
'float grain(vec2 p){vec3 a=fract(vec3(p.xyx)*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}'+
'void main(){vec3 cr=cross(dFdx(wp),dFdy(wp));vec3 n=normalize(cr);if(dot(n,eye)<0.)n=-n;vec3 L=normalize(vec3(-.48,-.58,1.));vec3 b=v.rgb;bool floorMat=kind==4;'+
'if(floorMat)b=mix(vec3(1.,.978,.923),vec3(.826,.785,.728),smoothstep(40.,370.,length(wp.xy)));'+
'else if(kind!=3&&v.z>.8)b=vec3(.91,.68,.34);else b=texture(spread,vec2(v.x,1.-v.y)).rgb;'+
'float vis=0.;float radius=floorMat?.006:.00125;float slope=1.-abs(dot(n,L));float bias=floorMat?.0022:.00049+.00085*slope;'+
'if(any(greaterThan(abs(sp.xy-.5),vec2(.495))))vis=1.;else{for(int i=0;i<9;i++){float a=float(i)*2.4;vis+=texture(depth,vec3(sp.xy+radius*sqrt((float(i)+.25)/9.)*vec2(cos(a),sin(a)),sp.z-bias));}vis/=9.;}'+
'float soft=.75+.26*max(0.,dot(n,L))+.057*n.z;float lit=soft*mix(.74,1.0,vis);if(kind==0||kind==3||kind==5||kind==6){float gleam=pow(max(0.,dot(n,normalize(L+eye))),20.);b+=gleam*.075*vec3(1.,.88,.48);lit*=.92+.08*smoothstep(0.,19.,wp.z);if(b.r>.89&&b.g>.81)lit=mix(lit,1.05,.75);}else if(!floorMat)lit=.942+.073*max(0.,dot(n,L))-.28*(1.-vis);'+
'if(floorMat)lit=mix(.73,1.,vis);outColor=vec4(mix(b*lit,vec3(1.,.74,.09),.68*picked)+(grain(gl_FragCoord.xy)-.5)*.011,1.);}';
