// This module uses the existing solids, adhesive tests and circle solver verbatim.
// The two foot stations follow the passive support law, never a desired trajectory.
#include "../foldscript-vault/stock.hpp"
#include <atomic>
#include <thread>
#include <iostream>
#include <iomanip>
using namespace vault;
namespace {
struct Params {
    double k,K,pull,drag,sign[2],limit,strainScale,stressCap,shearCap,loadFactor;
    double railY,railH,cap0,cap1,capH,toe,toeH,tail,half,guide,web,lower,upper,island,minspace;
    double preload,offset[2];
};
struct Test { Job in; double seat[2]; };
struct Frame {Angle t; double force[2]; int dir; Frame(double a,int b,double f,double g):t(a),force{f,g},dir(b){} };
struct Answer {
    string stage="clear",one="",two="";
    int visited=0,dir=0;
    double angle=-1,metric=0,peakShift=0,minForce=1.e99;
    void fail(string why,string a="",string b="",double x=0){
        stage=why;one=a;two=b;metric=x;
    }
    void write()const{
        std::cout<<stage<<" "<<(one.empty()?"-":one)<<" "<<(two.empty()?"-":two)
            <<" "<<visited<<" "<<dir<<" "<<angle<<" "<<metric<<" "<<peakShift<<" "<<minForce<<"\n";
    }
};
// Additional stock occupies conservative bay envelopes. Only the shoe/guide
// interface is dealt with internally by the one-axis contact and space model.
void guide(Stock& s,const Design& d,int i,double ref,const Params& p) {
    int face=i?Back:Front,orig=i?-2:-1;
    auto lane=d.link[i].x;
    double shift=ref-25.;
    auto block=[&](string key,Lane x,double y0,double y1,double z0,double z1) {
        auto n=int(s.stock.size());
        s.add(string(i?"B-":"A-")+key,x,20+i,-1,orig,face,(y0+y1)/2+shift,
              (i?-1:1)*(z0+z1)/2,y1-y0,z1-z0);
        for(int j=0;j<n;j++){
            const auto& a=s.stock[j];
            if(a.owner==20+i||a.owner==PadA+i)continue;
            if(overlap(x,a.x)>1e-8)s.pairs.push_back({n,j});
        }
    };
    double mid=(lane.lo+lane.hi)/2;
    block("spring-envelope",{mid-p.guide,mid+p.guide},8.0+p.minspace-shift,15.+p.pull,0,.4);
    block("keeper",lane,p.cap0,p.cap1,p.railH,p.railH+p.capH);
    for(int side:{-1,1}){
        Lane x=side==1?Lane{mid+p.guide,lane.hi}:Lane{lane.lo,mid-p.guide};
        block(side==1?"R":"L",x,p.railY,15.-p.tail,0,p.railH);
        if(p.sign[i]>0)block(side==1?"R-heel":"L-heel",x,15.-p.tail,15.,0,p.toeH);
        if(p.sign[i]<0)block(side==1?"R-stop":"L-stop",x,20.5,20.5+p.toe,0,p.toeH);
    }
}
Answer trial(const Design& d,const Pose& zero,const Params& p,const Test& job,
             const vector<Frame>& frames,bool log) {
    Answer r;
    try{
        auto in=job.in;
        auto island=in.slip;
        in.slip[0]=in.slip[1]=0;
        auto a=assemble(d,zero,in);
        auto& g=a.g;
        const auto fitted=g.foot;
        double base[2],seat[2],center[2];
        if(4+2*in.cover>5.0000001){r.fail("thickness","covers","",4+2*in.cover-5);return r;}
        for(int i=0;i<2;i++){
            seat[i]=p.sign[i]*job.seat[i];
            base[i]=p.sign[i]*island[i]-p.preload;
            center[i]=fitted[i]+job.seat[i];
            if(center[i]-25.+p.railY<8||center[i]-25.+p.cap0<8||
               fitted[i]-25.+p.lower+p.sign[i]*base[i]-p.island<8+p.minspace){
                r.fail("edge",nodes[i],"liner");return r;
            }
        }
        Stock solid(d,g,solve(d,g,Angle(0)),in);
        // Place a wider root strip off center, clear of the punched notch.
        // Rebuild pairs after changing X intervals, retaining only the original exemptions.
        bool moved=false;
        for(auto& m:solid.stock)if(m.name=="RF-patch"||m.name=="RB-patch"){
            int k=m.name=="RF-patch"?0:1;
            double delta=p.offset[k];m.x.lo+=delta;m.x.hi+=delta;
            if(m.x.lo<d.link[k].x.lo||m.x.hi>d.link[k].x.hi)throw std::domain_error("off lane");
            moved|=delta!=0;
        }
        if(moved){
            solid.pairs.clear();
            for(int i=0;i<int(solid.stock.size());i++)for(int j=0;j<i;j++){
                auto& a=solid.stock[i];auto& b=solid.stock[j];
                if(overlap(a.x,b.x)>1e-8&&!exempt(a,b))solid.pairs.push_back({i,j});
            }
        }
        for(int i=0;i<2;i++)guide(solid,d,i,center[i],p);
        if(!solid.unbonded.empty()){r.fail("bond",solid.unbonded[0]);return r;}
        for(const auto& f:frames){
            auto& t=f.t;
            r.angle=t.degrees;r.dir=f.dir;
            for(int i=0;i<2;i++){
                double force=p.sign[i]*f.force[i]*p.loadFactor+p.drag;
                double margin=p.k*(seat[i]-base[i])-force;
                r.minForce=std::min(margin,r.minForce);
                if(margin<=0){r.fail("unseated",nodes[i],"",margin);return r;}
                double compression=margin/(p.k+p.K);
                double x=seat[i]-compression;
                double stroke=std::max(std::abs(x-base[i]),std::abs(seat[i]+p.pull-base[i]));
                if(p.strainScale*stroke>p.limit){r.fail("strain",nodes[i],"",p.strainScale*stroke);return r;}
                if(p.k*stroke>p.shearCap){r.fail("shear",nodes[i],"",p.k*stroke);return r;}
                if(p.K*compression>p.stressCap){r.fail("bearing",nodes[i],"",p.K*compression);return r;}
                auto pos=p.sign[i]*x;
                auto near=p.upper+std::min(pos,job.seat[i]+p.sign[i]*p.pull)-p.web/2;
                if(near-p.lower-p.sign[i]*base[i]-p.island<p.minspace||
                    (p.sign[i]<0&&p.tail-p.pull<p.minspace)||
                    15.-p.cap1-std::max(compression,p.pull)<p.minspace){
                    r.fail("space",nodes[i]);return r;
                }
                g.foot[i]=fitted[i]+pos;
                r.peakShift=std::max(r.peakShift,std::abs(pos));
            }
            auto z=solve(d,g,t);
            for(int i=0;i<4;i++)if(!(z.h2[i]>0)){r.fail("reach",loops[i]);return r;}
            if(!r.angle){
                for(int i=0;i<12;i++){
                    auto q=z.j[i];
                    if(q.y<0||q.y>120||q.z<0||q.z>4){r.fail("envelope",nodes[i]);return r;}
                }
            }
            solid.place(z,t);r.visited++;
            auto w=solid.hit();
            if(w.depth>0){r.fail("solid",w.first,w.second,w.depth);return r;}
            if(!r.angle){
                auto e=solid.outside();
                if(e.depth>0){r.fail("edge",e.first,"outside",e.depth);return r;}
            }
            if(log){
                std::cout<<"pose "<<f.dir<<" "<<r.angle<<" "<<g.foot[0]-fitted[0]<<" "<<g.foot[1]-fitted[1];
                for(auto j:z.j)std::cout<<" "<<j.y<<" "<<j.z;
                std::cout<<"\n";
            }
        }
        r.angle=-1;r.dir=0;
    }catch(const std::domain_error&){r.fail("assembly");}
    return r;
}

void follow(){
    std::ios::sync_with_stdio(false);std::cin.tie(nullptr);
    std::cout<<std::setprecision(17);
    auto& in=std::cin;in.exceptions(std::ios::failbit|std::ios::badbit);
    int n,workers,count,log;
    in>>n>>workers>>count>>log;
    if(n<1||n>20000||workers<1||workers>16||count<1||count>50000||(log&&n!=1))
        throw std::invalid_argument("unsupported batch");
    Design d{};
    in>>d.rear>>d.bs>>d.bu>>d.bv>>d.bond>>d.trim;
    for(auto& v:d.base.foot)in>>v;
    for(auto& v:d.base.len)in>>v;
    for(auto& l:d.link)in>>l.sign>>l.laminated>>l.x.lo>>l.x.hi>>l.patchStart>>l.patchWidth;
    for(int i=0;i<8;i++){
        int v;in>>v;if(v< -1||v>=8)throw std::invalid_argument("bad patch");
        if(v>=0)d.patches.push_back(v);
    }
    Params p;
    in>>p.k>>p.K>>p.pull>>p.drag>>p.sign[0]>>p.sign[1]>>p.limit>>p.strainScale>>p.stressCap
      >>p.shearCap>>p.loadFactor>>p.railY>>p.railH>>p.cap0>>p.cap1>>p.capH>>p.toe>>p.toeH
      >>p.tail>>p.half>>p.guide>>p.web>>p.lower>>p.upper>>p.island>>p.minspace>>p.preload>>p.offset[0]>>p.offset[1];
    auto init=solve(d,d.base,Angle(0));
    vector<Frame> frames;
    for(int i=0;i<count;i++){
        double a,f,g;int dir;
        in>>a>>dir>>f>>g;frames.emplace_back(a,dir,f,g);
    }
    if(in.get()!='\n')throw std::invalid_argument("header");
    vector<Test> jobs(n);
    for(auto& job:jobs){
        double x[39];in.read(reinterpret_cast<char*>(x),sizeof(x));
        for(double a:x)if(!std::isfinite(a))throw std::invalid_argument("nonfinite input");
        auto& j=job.in;j.jig=true;
        for(int i=0;i<8;i++){
            j.error.foot[i]=x[i+1];j.error.len[i]=x[i+9];j.slip[i]=x[i+25];
        }
        for(int i=0;i<4;i++)j.target[i]={x[17+2*i],x[18+2*i]};
        j.paper=x[33];j.tape=x[34];j.glue=x[35];j.cover=x[36];
        job.seat[0]=x[37];job.seat[1]=x[38];
    }
    vector<Answer> results(n);
    vector<std::thread> pool;
    std::atomic<int> cursor{0};
    auto worker=[&](){
        for(int i=cursor++;i<n;i=cursor++)results[i]=trial(d,init,p,jobs[i],frames,log);
    };
    for(int i=1;i<workers;i++)pool.emplace_back(worker);
    worker();
    for(auto& th:pool)th.join();
    for(auto& result:results)result.write();
}
}
int main(){try{follow();return 0;}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 2;}}
