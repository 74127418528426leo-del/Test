// C++17 worker. Protocol is generated and validated by run.py.
#include "stock.hpp"
#include <iostream>
#include <iomanip>
#include <exception>
#include <thread>
#include <atomic>
#include <limits>
namespace vault {
struct Grid {
    vector<Angle> fine;
    vector<int> solid;
    Grid(int subdivision,bool sparse){
        vector<double> a={.001,.01,.05,.125,179.875,179.95,179.99,179.999};
        for(int i=0;i<=720*subdivision;i++)a.push_back(i/(4.*subdivision));
        std::sort(a.begin(),a.end());
        const vector<double> coarse={0,.001,.125,1,5,8.5,15,30,45,60,90,120,150,175,179.875,180};
        for(double t:a){
            if(!fine.empty()&&fine.back().degrees==t)continue;
            if(!sparse||std::binary_search(coarse.begin(),coarse.end(),t))solid.push_back(int(fine.size()));
            fine.emplace_back(t);
        }
    }
};
struct Result {
    string stage,why,a,b;
    vector<string> bad;
    double angle=-1,depth=0;
    int reach=0,solid=0,count=0;
    bool fitted=false;
    Trial trial{};
    void write(std::ostream& out)const{
        out<<"{\"ok\":"<<(stage=="clear"?"true":"false")<<",\"stage\":\""<<stage<<"\"";
        if(angle>=0)out<<",\"angle\":"<<angle;
        if(why.size())out<<",\"reason\":\""<<why<<"\"";
        if(a.size()&&b.empty())out<<",\"part\":\""<<a<<"\"";
        if(b.size())out<<",\"parts\":[\""<<a<<"\",\""<<b<<"\"],\"depth\":"<<depth;
        if(!bad.empty()){
            out<<",\"parts\":[";
            for(size_t i=0;i<bad.size();i++)out<<(i?",":"")<<'"'<<bad[i]<<'"';
            out<<"]";
        }
        out<<",\"reachPoses\":"<<reach<<",\"solidPoses\":"<<solid<<",\"pieces\":"<<count;
        if(fitted){
            out<<",\"moves\":{";
            for(int i=0;i<8;i++)out<<(i?",":"")<<'"'<<fields[i]<<"\":"<<trial.moves[i];
            out<<"}";
        }
        out<<"}\n";
    }
};
Result check(const Design& d,const Pose& zero,const Grid& grid,const Job& job,vector<Pose>& poses){
    Result r;
    try{
        r.trial=assemble(d,zero,job);
        r.fitted=job.jig;
    }catch(const std::domain_error& e){
        r.stage="jig-seat";r.why=e.what();return r;
    }
    // The historical decision visits all four closure constraints in loop
    // order before examining any solid. Retain its failure priority.
    int limit=4;
    for(size_t i=0;i<grid.fine.size();i++){
        const auto& angle=grid.fine[i];
        poses[i]=solve(d,r.trial.g,angle);
        r.reach++;
        for(int k=0;k<limit;k++){
            if(!(poses[i].h2[k]>0)){
                limit=k;r.stage="reach";r.a=loops[k];r.angle=angle.degrees;
                break;
            }
        }
        if(!limit)break;
    }
    if(limit<4)return r;
    for(int i=0;i<12;i++){
        Point p=poses[0].j[i];
        if(!(p.y>=0&&p.y<=120&&p.z>=0&&p.z<=4)){
            r.stage="closed-envelope";r.a=nodes[i];r.angle=0;return r;
        }
    }
    Stock s(d,r.trial.g,poses[0],job);
    r.count=int(s.stock.size());
    if(s.unbonded.size()){r.stage="glue-land";r.bad=s.unbonded;return r;}
    for(int i:grid.solid){
        s.place(poses[i],grid.fine[i]);
        r.solid++;
        auto hit=s.hit();
        if(hit.depth>0){
            r.stage="solid";r.a=hit.first;r.b=hit.second;r.depth=hit.depth;
            r.angle=grid.fine[i].degrees;return r;
        }
    }
    if(grid.solid.size()>16){
        s.place(poses[0],grid.fine[0]);
        auto edge=s.outside();
        if(edge.depth>0){
            r.stage="stock-outside";r.a=edge.first;r.b=edge.second;
            r.depth=edge.depth;r.angle=0;return r;
        }
    }
    r.stage="clear";return r;
}
inline void trace(const Design& d,const Grid& grid){
    Stock s(d,d.base,solve(d,d.base,grid.fine[0]),Job{});
    for(auto a:grid.fine){
        auto p=solve(d,d.base,a);
        for(double h:p.h2)if(!(h>0))throw std::domain_error("unreachable nominal trace");
        s.place(p,a);
        std::cout<<"{\"angle\":"<<a.degrees<<",\"joints\":{";
        for(int k=0;k<12;k++)
            std::cout<<(k?",":"")<<'"'<<nodes[k]<<"\":["<<p.j[k].y<<','<<p.j[k].z<<']';
        std::cout<<"},\"solids\":"<<s.stock.size()<<",\"testedPairs\":"<<s.pairs.size();
        if(a.degrees==0)std::cout<<",\"protrusionMm\":"<<s.outside().depth;
        auto hit=s.hit();
        std::cout<<",\"firstContact\":";
        if(hit.depth>0)std::cout<<"[\""<<hit.first<<"\",\""<<hit.second<<"\","<<hit.depth<<']';
        else std::cout<<"null";
        std::cout<<"}\n";
    }
}
void run(){
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::cout<<std::setprecision(17);
    Design d{};
    int n,workers,res,mode;
    auto& in=std::cin;
    in.exceptions(std::ios::failbit|std::ios::badbit);
    in>>n>>workers>>res>>mode;
    if(n<0||n>100000||workers<1||workers>32||res<1||res>16||mode<0||mode>2)
        throw std::invalid_argument("bad worker request");
    in>>d.rear>>d.bs>>d.bu>>d.bv>>d.bond>>d.trim;
    for(auto& v:d.base.foot)in>>v;
    for(auto& v:d.base.len)in>>v;
    for(auto& l:d.link)in>>l.sign>>l.laminated>>l.x.lo>>l.x.hi>>l.patchStart>>l.patchWidth;
    for(int i=0;i<8;i++){
        int k;in>>k;
        if(k< -1||k>=8)throw std::invalid_argument("patch index");
        if(k>=0)d.patches.push_back(k);
    }
    Grid grid(res,mode==0);
    auto zero=solve(d,d.base,grid.fine[0]);
    for(double h:zero.h2)if(!(h>0))throw std::domain_error("unreachable closed reference");
    if(mode==2){trace(d,grid);return;}
    static_assert(sizeof(double)==8 && std::numeric_limits<double>::is_iec559);
    if(in.get()!='\n')throw std::invalid_argument("missing header boundary");
    vector<Job> jobs(n);
    for(auto& p:jobs){
        double data[37];
        in.read(reinterpret_cast<char*>(data),sizeof(data));
        for(double value:data)if(!std::isfinite(value))throw std::invalid_argument("nonfinite job");
        p.jig=data[0]!=0;
        for(int j=0;j<8;j++){
            p.error.foot[j]=data[j+1];p.error.len[j]=data[j+9];p.slip[j]=data[j+25];
        }
        for(int j=0;j<4;j++)p.target[j]={data[17+2*j],data[18+2*j]};
        p.paper=data[33];p.tape=data[34];p.glue=data[35];p.cover=data[36];
    }
    vector<Result> results(n);
    std::atomic<int> cursor{0};
    vector<std::thread> pool;
    vector<std::exception_ptr> errors(workers);
    auto worker=[&](int w){
        try{
            vector<Pose> poses(grid.fine.size());
            for(int i=cursor++;i<n;i=cursor++)results[i]=check(d,zero,grid,jobs[i],poses);
        }catch(...){errors[w]=std::current_exception();}
    };
    for(int w=1;w<workers;w++)pool.emplace_back(worker,w);
    worker(0);
    for(auto& t:pool)t.join();
    for(auto e:errors)if(e)std::rethrow_exception(e);
    for(auto& r:results)r.write(std::cout);
}
} // namespace vault
int main(){
    try{vault::run();}
    catch(const std::exception& e){std::cerr<<"Unverified: "<<e.what()<<"\n";return 1;}
}
