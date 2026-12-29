#pragma once
// Planar, fixed-length loop solver. No motion data or prerecorded verdicts.
#include <algorithm>
#include <array>
#include <cmath>
#include <stdexcept>
#include <string>
#include <vector>
namespace vault {
using std::array;
using std::string;
using std::vector;
struct Point {
    double y,z;
    Point operator+(Point p)const{return {y+p.y,z+p.z};}
    Point operator-(Point p)const{return {y-p.y,z-p.z};}
    Point operator*(double k)const{return {y*k,z*k};}
};
constexpr Point up{0,1},along{1,0},spine{0,4};
inline Point turn(Point p){return {-p.z,p.y};}
inline double dot(Point a,Point b){return a.y*b.y+a.z*b.z;}
inline double norm(Point a){return std::sqrt(dot(a,a));}
inline Point unit(Point a){double n=std::max(norm(a),1.e-15);return {a.y/n,a.z/n};}
enum Node {A,B,C,P,G,H,D,P2,E,J3,K3,F3};
constexpr const char* nodes[]={"A","B","C","P","G","H","D","P2","E","J3","K3","F3"};
enum Body {RF,RB,S0,S1,U0,U1,V0,V1,Front,Back,Spine,PadA,PadB,PadG};
constexpr const char* labels[]={"RF","RB","S0","S1","U0","U1","V0","V1","front","back","spine","pad-A","pad-B","pad-G"};
constexpr int from[]={A,B,P,G,P2,H,J3,K3},to[]={C,C,D,D,E,E,F3,F3};
constexpr const char* fields[]={"a","b","q","g","qh","q2","j3","k3"};
constexpr const char* loops[]={"R","S","U","V"};
struct Lane {double lo,hi;};
struct Link {
    int sign,laminated;
    Lane x;
    double patchStart,patchWidth;
};
struct Dimensions {array<double,8> foot,len;};
struct Design {
    Dimensions base;
    int rear,bs,bu,bv;
    double bond,trim;
    Link link[8];
    vector<int> patches;
};
struct Job {
    bool jig=false;
    Dimensions error{};
    array<Point,4> target{};
    array<double,8> slip{};
    double paper=.22,tape=.10,glue=.02,cover=.45;
};
struct Angle {
    double degrees;
    Point dir,inside;
    explicit Angle(double a):degrees(a){
        const double t=a*(std::acos(-1.)/180.);
        dir={std::cos(t),std::sin(t)};
        inside={dir.z,-dir.y};
    }
};
struct Pose {Point j[12]; double h2[4];};
inline Point circle(Point a,Point b,double l,double m,int sign,double& h2){
    Point r=b-a;
    double d=norm(r);
    if(d<1.e-15){h2=-1;return a;}
    Point u{r.y/d,r.z/d};
    double x=(l*l-m*m+d*d)/(2*d);
    h2=l*l-x*x;
    return a+u*x+turn(u)*(sign*std::sqrt(std::max(0.,h2)));
}
// Keep attachment stations fixed in mm after the fixture is removed.
inline Pose solve(const Design& d,const Dimensions& g,const Angle& a){
    Pose p;
    auto j=p.j;
    const auto& x=g.foot;
    const auto& l=g.len;
    j[A]={x[0],.4};j[B]=spine+a.dir*x[1]+a.inside*.4;
    j[C]=circle(j[A],j[B],l[0],l[1],-1,p.h2[0]);
    j[P]=j[A]+unit(j[C]-j[A])*x[2];
    j[G]=d.rear?spine+a.dir*x[3]+a.inside*.4:Point{x[3],.4};
    j[H]=j[B]+unit(j[C]-j[B])*x[4];
    j[D]=circle(j[P],j[G],l[2],l[3],d.bs,p.h2[1]);
    j[P2]=j[P]+unit(j[D]-j[P])*x[5];
    j[E]=circle(j[P2],j[H],l[4],l[5],d.bu,p.h2[2]);
    j[J3]=j[P2]+unit(j[E]-j[P2])*x[6];
    j[K3]=j[G]+unit(j[D]-j[G])*x[7];
    j[F3]=circle(j[J3],j[K3],l[6],l[7],d.bv,p.h2[3]);
    return p;
}
inline double station(Point origin,Point u,Point goal,double l,double near){
    Point r=goal-origin;
    double b=dot(r,u),v=dot(r,turn(u)),h=l*l-v*v;
    if(h<0)throw std::domain_error("station circle misses rail");
    double x=b+std::sqrt(h),y=b-std::sqrt(h);
    return std::abs(x-near)<=std::abs(y-near)?x:y;
}
struct Trial {
    Dimensions g;
    array<double,8> moves{};
};
inline Trial assemble(const Design& d,const Pose& zero,const Job& in){
    Trial trial;
    auto& g=trial.g;
    auto& x=g.foot;
    auto& l=g.len;
    for(int i=0;i<8;i++){
        x[i]=d.base.foot[i]+in.error.foot[i];
        l[i]=d.base.len[i]+in.error.len[i];
        if(l[i]<=0)throw std::domain_error("nonpositive link");
    }
    if(!in.jig)return trial;
    const Point c=zero.j[C]+in.target[0],dd=zero.j[D]+in.target[1],
                e=zero.j[E]+in.target[2],f=zero.j[F3]+in.target[3];
    for(int k:{0,1}){
        double dy=c.z-(k?3.6:.4),h=l[k]*l[k]-dy*dy;
        if(h<=0)throw std::domain_error("root reach");
        x[k]=c.y-std::sqrt(h);
    }
    const Angle shut(0);
    auto z=solve(d,g,shut);
    auto j=z.j;
    x[2]=station(j[A],unit(j[C]-j[A]),dd,l[2],x[2]);
    x[3]=station({0,d.rear?3.6:.4},along,dd,l[3],x[3]);
    z=solve(d,g,shut);
    x[5]=station(j[P],unit(j[D]-j[P]),e,l[4],x[5]);
    x[4]=station(j[B],unit(j[C]-j[B]),e,l[5],x[4]);
    z=solve(d,g,shut);
    x[6]=station(j[P2],unit(j[E]-j[P2]),f,l[6],x[6]);
    x[7]=station(j[G],unit(j[D]-j[G]),f,l[7],x[7]);
    for(int i=0;i<8;i++){
        trial.moves[i]=(x[i]-d.base.foot[i])-in.error.foot[i];
        if(std::abs(trial.moves[i])>3)throw std::domain_error("foot travel exceeds 3 mm");
        x[i]+=in.slip[i];
    }
    return trial;
}
} // namespace vault
