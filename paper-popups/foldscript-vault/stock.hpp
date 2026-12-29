#pragma once
#include "kinematics.hpp"
namespace vault {
// Each rectangle is attached to a joint or a cover, with constant material
// dimensions. Its X interval never changes while the YZ section moves.
struct Material {
    string name;
    Lane x;
    int owner,crease,origin,frame;
    double station,offset,halfLength,halfThickness;
};
struct Pair {int a,b;};
struct Witness {
    string first,second;
    double depth=0;
};
inline double overlap(Lane a,Lane b){return std::min(a.hi,b.hi)-std::max(a.lo,b.lo);}
inline bool exempt(const Material& a,const Material& b){
    if(a.crease>=0&&a.crease==b.crease)return true;
    return (a.crease>=0)!=(b.crease>=0) && a.owner==b.owner;
}
struct World {
    Point p,u;
    double l,t,dy,dz;
};
inline double separation(const World& a,const World& b){
    // Separating axes of both rectangles. Early exclusions never skip a
    // positive overlap. Roundoff at touching edges is covered by the same
    // 1e-7 mm decision threshold as the source.
    const auto d=b.p-a.p;
    if(std::abs(d.y)>a.dy+b.dy+1e-9||std::abs(d.z)>a.dz+b.dz+1e-9)return 0;
    double c=std::abs(dot(a.u,b.u)),s=std::abs(dot(a.u,turn(b.u)));
    double x=std::abs(dot(d,a.u))-a.l-b.l*c-b.t*s;
    if(x>=-1e-7)return 0;
    double y=std::abs(dot(d,turn(a.u)))-a.t-b.l*s-b.t*c;
    if(y>=-1e-7)return 0;
    double z=std::abs(dot(d,b.u))-b.l-a.l*c-a.t*s;
    if(z>=-1e-7)return 0;
    return std::max({x,y,z,std::abs(dot(d,turn(b.u)))-b.t-a.l*s-a.t*c});
}
struct Stock {
    vector<Material> stock;
    vector<Pair> pairs;
    vector<string> unbonded;
    array<World,192> world;
    // Local origins -1 and -2 are the fixed front and moving rear hinge.
    void add(string name,Lane x,int owner,int crease,int origin,int frame,
             double center,double offset,double length,double thickness){
        if(!(length>0&&thickness>0&&x.hi>x.lo)||stock.size()>=world.size())
            throw std::domain_error("invalid stock");
        stock.push_back({std::move(name),x,owner,crease,origin,frame,
                         center,offset,length*.5,thickness*.5});
    }
    void checkLand(const Material& flap,bool shortBond,double pivot){
        double lo=flap.station-flap.halfLength,hi=flap.station+flap.halfLength;
        if(shortBond){
            if(flap.station>0)lo=std::max(lo,7.);
            else hi=std::min(hi,-7.);
        }
        lo+=pivot;hi+=pivot;
        double supported=0;
        for(const auto& base:stock){
            if(base.owner!=flap.owner||base.crease>=0||base.name.find(':')==string::npos)continue;
            double a=base.station-base.halfLength,b=base.station+base.halfLength;
            supported+=std::max(0.,overlap({lo,hi},{a,b}))*std::max(0.,overlap(flap.x,base.x));
        }
        if(hi<=lo || (hi-lo)*(flap.x.hi-flap.x.lo)-supported>1e-7)unbonded.push_back(flap.name);
    }
    Stock(const Design& d,const Dimensions& g,const Pose& zero,const Job& job){
        stock.reserve(100); pairs.reserve(1200);
        const double tape=job.tape,cover=job.cover,bond=d.bond;
        const Lane wide{0,190};
        const int liner=12;
        add("front",wide,Front,-1,-1,Front,59.4,-cover/2,121.2,cover);
        add("back",wide,Back,-1,-2,Back,60,cover/2,120,cover);
        add("spine",wide,Spine,-1,-1,Front,-.6,1.75,1.2,3.5);
        add("liner-front",wide,Front,liner,-1,Front,4,tape/2,8,tape);
        add("liner-spine",wide,Spine,liner,-1,Front,tape/2,2,tape,4);
        add("liner-back",wide,Back,liner,-2,Back,4,-tape/2,8,tape);
        // Notches stay at printed stations even under attachment errors.
        constexpr int child[]={S0,U1,U0,V1,V0,-1,-1,-1};
        constexpr int notch[]={2,4,5,7,6,-1,-1,-1};
        for(int k=0;k<8;k++){
            double trim=k<2?5.5:k>=6?d.trim:3.;
            double end=g.len[k]-trim;
            if(end<=trim)throw std::domain_error("trim consumes body");
            const auto& part=d.link[k];
            const auto x=part.x;
            const double th=part.laminated?2*job.paper+job.glue:job.paper;
            int piece=0;
            auto put=[&](double l,double h,Lane lane){
                if(h-l<1e-8||lane.hi-lane.lo<1e-8)return;
                add(string(labels[k])+":"+std::to_string(piece++),lane,k,-1,from[k],k,
                    .5*(l+h),th*.5*part.sign,h-l,th);
            };
            if(child[k]<0){put(trim,end,x);continue;}
            bool high=x.hi<d.link[child[k]].x.lo;
            double cut=high?x.hi-bond:x.lo+bond;
            double pos=d.base.foot[notch[k]];
            double y[]={trim,std::clamp(pos-4,trim,end),std::clamp(pos+4,trim,end),end};
            for(int q=0;q<3;q++){
                if(q!=1||high)put(y[q],y[q+1],{x.lo,cut});
                if(q!=1||!high)put(y[q],y[q+1],{cut,x.hi});
            }
        }
        for(int k:d.patches){
            const auto& p=d.link[k];
            double center=(p.x.lo+p.x.hi)*.5,w=p.patchWidth*.5;
            double base=2*job.paper+job.glue,extra=2*job.paper+2*job.glue;
            add(string(labels[k])+"-patch",{center-w,center+w},k,-1,from[k],k,
                d.base.len[k]*.5,p.sign*(base+extra*.5),d.base.len[k]-2*p.patchStart,extra);
        }
        constexpr int pads[]={RF,RB,S1},hinge[]={A,B,G};
        int padSign[3],frame[]={Front,Back,d.rear?Back:Front};
        for(int i=0;i<3;i++){
            int k=pads[i];
            padSign[i]=zero.j[to[k]].y<zero.j[from[k]].y?1:-1;
            add(labels[PadA+i],d.link[k].x,PadA+i,-1,hinge[i],frame[i],padSign[i]*7.25,
                frame[i]==Back?.2:-.2,5.5,.4);
        }
        // Two stepped leaves per crease. The iteration order fixes ties.
        struct Join {int id,a,b;};
        const Join joins[]={{A,PadA,RF},{B,PadB,RB},{C,RF,RB},{P,RF,S0},{G,PadG,S1},
            {D,S0,S1},{P2,S0,U0},{H,RB,U1},{E,U0,U1},{J3,U0,V0},{K3,S1,V1},{F3,V0,V1}};
        for(auto [id,a,b]:joins){
            auto lane=[&](int k){return d.link[k<8?k:pads[k-PadA]].x;};
            auto x=lane(a),y=lane(b);
            Lane lands[2];
            if(x.lo<=y.lo){
                lands[0]={x.hi-bond,x.hi};lands[1]={y.lo,y.lo+bond};
            }else{
                lands[0]={x.lo,x.lo+bond};lands[1]={y.hi-bond,y.hi};
            }
            Lane span{std::min(lands[0].lo,lands[1].lo),std::max(lands[0].hi,lands[1].hi)};
            for(int i=0;i<2;i++){
                int k=i?b:a;
                int fr,sign,ns;
                double pivot=0;
                bool middle=false;
                if(k>=PadA){
                    fr=frame[k-PadA];sign=padSign[k-PadA];ns=fr==Front?1:-1;
                }else{
                    fr=k;ns=-d.link[k].sign;
                    if(id==from[k])sign=1;
                    else if(id==to[k]){sign=-1;pivot=g.len[k];}
                    else{
                        middle=true;
                        pivot=g.foot[notch[k]];
                        sign=std::abs(g.len[k]-pivot)>=std::abs(pivot)?1:-1;
                    }
                }
                double near=k==V0||k==V1?d.trim:3.;
                string label=string(nodes[id])+"-leaf"+std::to_string(i);
                add(label+"-bridge",span,k,id,id,fr,sign*near/2,ns*tape/2,near,tape);
                add(label+"-tab",lands[i],k,id,id,fr,sign*(near+10)/2,ns*tape/2,10-near,tape);
                if(k<8)checkLand(stock.back(),k==RF||k==RB||middle,pivot);
            }
        }
        for(int i=0;i<int(stock.size());i++)for(int j=0;j<i;j++){
            const auto& a=stock[i];const auto& b=stock[j];
            if(overlap(a.x,b.x)>1e-8&&!exempt(a,b))pairs.push_back({i,j});
        }
    }
    void place(const Pose& z,const Angle& angle){
        Point axes[10];
        for(int k=0;k<8;k++)axes[k]=unit(z.j[to[k]]-z.j[from[k]]);
        axes[Front]=along;axes[Back]=angle.dir;
        for(size_t i=0;i<stock.size();i++){
            const auto& r=stock[i];
            Point u=axes[r.frame],origin=r.origin<0?(r.origin==-1?Point{0,0}:spine):z.j[r.origin];
            double l=r.halfLength,t=r.halfThickness;
            world[i]={origin+u*r.station+turn(u)*r.offset,u,l,t,
                      l*std::abs(u.y)+t*std::abs(u.z),l*std::abs(u.z)+t*std::abs(u.y)};
        }
    }
    Witness hit() const{
        for(auto pair:pairs){
            double s=separation(world[pair.a],world[pair.b]);
            if(s< -1e-7)return {stock[pair.a].name,stock[pair.b].name,-s};
        }
        return {};
    }
    Witness outside() const{
        for(size_t i=3;i<stock.size();i++){
            const auto& r=world[i];const auto& s=stock[i];
            double excess=std::max({r.dy-r.p.y,r.dy+r.p.y-120,r.dz-r.p.z,r.dz+r.p.z-4,
                                    -s.x.lo,s.x.hi-190});
            if(excess>1e-7)return {s.name,"closed volume",excess};
        }
        return {};
    }
};
} // namespace vault
