// Independent corner projections against the optimized interval test.
#include "../stock.hpp"
#include <random>
#include <iostream>
#include <cassert>
using namespace vault;

Lane project(const World& a, Point axis){
    Lane range{1.e9,-1.e9};
    for(int i:{-1,1})for(int j:{-1,1}){
        double r=dot(a.p+a.u*(i*a.l)+turn(a.u)*(j*a.t),axis);
        range.lo=std::min(range.lo,r);
        range.hi=std::max(range.hi,r);
    }
    return range;
}
int main(){
    std::mt19937_64 gen(517);
    std::uniform_real_distribution<double> pick(-1,1);
    auto one=[&](){
        Point p={10*pick(gen),10*pick(gen)};
        Point u=Angle(180*pick(gen)).dir;
        double l=8+7*pick(gen),t=.3+.29*pick(gen);
        return World{p,u,l,t,l*std::abs(u.y)+t*std::abs(u.z),l*std::abs(u.z)+t*std::abs(u.y)};
    };
    int hits=0;
    for(int i=0;i<50000;i++){
        auto a=one(),b=one();
        double margin=-1.e9;
        for(auto u:{a.u,b.u,turn(a.u),turn(b.u)}){
            auto x=project(a,u),y=project(b,u);
            margin=std::max({margin,x.lo-y.hi,y.lo-x.hi});
        }
        double s=separation(a,b);
        assert((margin< -1e-7)==(s< -1e-7));
        if(margin< -1e-7){
            assert(std::abs(s-margin)<1e-9);
            hits++;
        }
    }
    assert(hits>0&&hits<50000);
    std::cout<<"50000 independent comparisons, "<<hits<<" contacts\n";
}
