// Offline triangle visibility test. Each invocation receives ONE rigid element.
// Compile without fast-math. Double precision with margins for float rendering.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;

struct V {
    double p[3]{};
    double operator[](int k)const{return p[k];}
    double& operator[](int k){return p[k];}
    V operator+(V b)const{return {p[0]+b[0],p[1]+b[1],p[2]+b[2]};}
    V operator-(V b)const{return {p[0]-b[0],p[1]-b[1],p[2]-b[2]};}
    V operator*(double k)const{return {p[0]*k,p[1]*k,p[2]*k};}
};
static double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static double norm(V a){return sqrt(dot(a,a));}
static V cross(V a,V b){
    return {a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]};
}
using Surface=array<V,3>;
static V center(const Surface& s){return (s[0]+s[1]+s[2])*(1./3);}
struct Face {
    Surface s;
    V normal,mid;
    bool eligible=false;
};
static vector<Face> faces;
static vector<int> ids;
static constexpr double clearance=0.0003;

struct Box {
    V lo={1e20,1e20,1e20}, hi={-1e20,-1e20,-1e20};
    int begin=0,end=0,left=-1,right=-1;
    void add(V p) {
        for(int i=0;i<3;i++){lo[i]=min(lo[i],p[i]);hi[i]=max(hi[i],p[i]);}
    }
    bool hit(V o,V d,double nearT,double farT)const {
        for(int k=0;k<3;k++){
            if(abs(d[k])<1e-15){
                if(o[k]<lo[k] || o[k]>hi[k])return false;
            }else{
                double a=(lo[k]-o[k])/d[k],b=(hi[k]-o[k])/d[k];
                nearT=max(nearT,min(a,b));
                farT=min(farT,max(a,b));
                if(nearT>farT)return false;
            }
        }
        return true;
    }
};
static vector<Box> tree;
static int build(int l,int r) {
    int node=int(tree.size());
    tree.emplace_back();
    Box box,centers;
    for(int i=l;i<r;i++){
        const auto &f=faces[ids[i]];
        for(auto x:f.s)box.add(x);
        centers.add(f.mid);
    }
    if(r-l<=8){box.begin=l;box.end=r;}
    else {
        V extent=centers.hi-centers.lo;
        int k=max_element(extent.p,extent.p+3)-extent.p;
        int m=(l+r)/2;
        nth_element(ids.begin()+l,ids.begin()+m,ids.begin()+r,[k](int a,int b){
            return faces[a].mid[k]<faces[b].mid[k];});
        box.left=build(l,m);box.right=build(m,r);
    }
    tree[node]=box;
    return node;
}

// Reject grazing and edge-only hits as ambiguous.
static int trace(int node,int skip,V o,V d,double from,double& to) {
    const Box& box=tree[node];
    if(!box.hit(o,d,from,to))return -1;
    if(box.left>=0){
        int a=trace(box.left,skip,o,d,from,to);
        return a>=0?a:trace(box.right,skip,o,d,from,to);
    }
    int hit=-1;
    for(int i=box.begin;i<box.end;i++){
        int id=ids[i];
        if(id==skip)continue;
        const auto& f=faces[id];
        double nd=dot(d,f.normal);
        if(abs(nd)<1e-10)continue;
        double t=dot(f.s[0]-o,f.normal)/nd;
        if(t<=from || t>=to)continue;
        V p=o+d*t;
        bool inside=true;
        for(int e=0;e<3;e++)
            if(dot(cross(f.s[(e+1)%3]-f.s[e],p-f.s[e]),f.normal)<=1e-15){
                inside=false;break;
            }
        if(inside)return id;
    }
    return hit;
}

// Treat visibility from either side as a veto. Sampling is deliberately
// conservative, but a sub-pixel slit can still fall between directions.
static bool blocked(int id,V p,int count,double phase) {
    for(int i=0;i<count;i++){
        double z=(i+.5)*2/count-1,r=sqrt(1-z*z),a=i*2.399963229728653+phase,farT=1e20;
        if(trace(0,id,p,{r*cos(a),r*sin(a),z},clearance,farT)<0)return false;
    }
    return true;
}
static bool candidate(int id){
    const Face& f=faces[id];
    if(!f.eligible || !blocked(id,f.mid,64,0))return false;
    for(int i=0;i<3;i++){
        V a=f.s[i],b=f.s[(i+1)%3];
        if(!blocked(id,a,48,.378) || !blocked(id,(a+b)*.5,48,1.0))return false;
    }
    if(!blocked(id,f.mid,768,0.873))return false;
    for(int i=0;i<3;i++){
        V a=f.s[i],b=f.s[(i+1)%3];
        if(!blocked(id,a,384,.789) || !blocked(id,(a+b)*.5,256,2.045))return false;
    }
    return true;
}
static bool surrounded(int id){
    const Face& f=faces[id];
    double width=0;
    for(int i=0;i<3;i++)width=max(width,norm(f.s[i]-f.s[(i+1)%3]));
    // Keep long spans. Subdivide remaining triangles to probe the interior,
    // silhouette margins, all vertices and edges, not just the centroid.
    if(width>.42)return false;
    for(int i=0;i<3;i++){
        V a=f.s[i],b=f.s[(i+1)%3];
        V side=a-f.mid;
        V margin=a+side*(.00035/(norm(side)+1e-9));
        if(!blocked(id,margin,512,2.75+i) || !blocked(id,(a+b)*.5,1024,1.271+i))return false;
    }
    if(!blocked(id,f.mid,4096,1.653))return false;
    int steps=max(3,int(ceil(width/.036)));
    for(int i=0;i<=steps;i++)for(int j=0;j<=steps-i;j++){
        int k=steps-i-j;
        V p=(f.s[0]*i+f.s[1]*j+f.s[2]*k)*(1./steps);
        for(V d:{f.normal,f.normal*(-1),V{1,0,0},V{-1,0,0},V{0,1,0},V{0,-1,0},V{0,0,1},V{0,0,-1}}){
            double farT=1e20;
            if(trace(0,id,p,d,clearance,farT)<0)return false;
        }
        int rays=max({i,j,k})==steps ? 2048 : 512;
        if(!blocked(id,p,rays,.145+i*.894+j*.231))return false;
    }
    return true;
}
int main(int argc,char** argv){
    if(argc!=3)return 2;
    ifstream in(argv[1],ios::binary);
    int n=0,m=0;
    auto read=[&](auto& a){in.read(reinterpret_cast<char*>(&a),sizeof(a));};
    read(n);read(m);
    if(!in || n<=0 || m<=0 || n>2000000 || m>2000000)return 2;
    vector<V> points(n);
    for(auto& p:points)read(p);
    faces.resize(m);
    for(int i=0;i<m;i++){
        Face& f=faces[i];
        int x[3],flags=0;
        read(x);read(flags);
        if(!in)return 2;
        for(int j=0;j<3;j++){
            if(x[j]<0 || x[j]>=n)return 2;
            f.s[j]=points[x[j]];
        }
        V normal=cross(f.s[1]-f.s[0],f.s[2]-f.s[0]);
        if(!flags || norm(normal)<1e-12)continue;
        f.normal=normal*(1./norm(normal));f.mid=center(f.s);
        f.eligible=flags==2;
        ids.push_back(i);
    }
    build(0,int(ids.size()));
    vector<unsigned char> result(m);
    #pragma omp parallel for schedule(dynamic,16)
    for(int i=0;i<m;i++)result[i]=candidate(i);
    // Never allow two proposed deletions to hide one another.
    tree.clear();
    ids.erase(remove_if(ids.begin(),ids.end(),[&](int id){return result[id]!=0;}),ids.end());
    build(0,int(ids.size()));
    #pragma omp parallel for schedule(dynamic,4)
    for(int i=0;i<m;i++)if(result[i])result[i]=surrounded(i);
    ofstream out(argv[2],ios::binary);
    out.write(reinterpret_cast<const char*>(result.data()),result.size());
    return out?0:1;
}
