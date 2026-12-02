#define TRIANGLE_ENGINE_ONLY
#ifndef RECT_ENGINE_HEADER
#define RECT_ENGINE_HEADER "../src/triangle_wm.cpp"
#endif
#include RECT_ENGINE_HEADER
#include <cassert>

static void check(Engine&e){
 e.render();unsigned tested=0;
 for(unsigned t=0;t<tiles;t++){
  Words expected(256,0);
  for(int id:e.order){auto&w=e.windows.at(id);if(!w.visible)continue;
   if(!w.has_content||w.shell_pending){
    if(std::binary_search(w.footprint.begin(),w.footprint.end(),t))std::fill(expected.begin(),expected.end(),(w.splash_pending?w.splash_color:w.color)*0x01010101u);
   }else{
    auto p=w.plan.find(t);if(p==w.plan.end())continue;
    auto d=p->second.descriptor;d[0]=0;d[1]=0;d[5]=0;project_reference(w.surface.pixels,expected,d);
   }
  }
  auto address=e.metadata[256+t];
  for(unsigned word=0;word<256;word++){
   auto actual=address==UINT32_MAX?0:e.mock_memory[BO_SCENE0+e.active][header+address/4+word];
   if(actual!=expected[word]){std::cerr<<"RECT_ORACLE tile="<<t<<" word="<<word<<" expected="<<expected[word]<<" actual="<<actual<<std::endl;std::abort();}
  }
  tested++;
 }
 assert(tested==tiles);
}
static void geometry(Engine&e,int id,int yaw,int pitch,int width=28,int height=20){
 auto&w=e.windows.at(id);w.yaw=yaw;w.pitch=pitch;w.width=width;w.height=height;w.footprint=e.footprint(w);w.plan_ready=false;
}
int main(){
 Engine e(true);e.reserve_window_colors();e.window_shape("rect");
 for(int id:{1,2}){Window w{};w.id=id;w.color=id==1?228:3;w.splash_color=41;w.width=28;w.height=20;w.padding=3;w.yaw=id==1?-4:5;w.pitch=id==1?2:-2;
  w.footprint=e.footprint(w);w.surface.init(96,64,w.color);w.surface.revision=++e.serial;w.has_content=true;e.windows.emplace(id,std::move(w));e.order.push_back(id);
 }
 check(e);check(e);
 e.set_ui_view(-13,2);auto lower=e.view_axes[0];assert(e.visual_owner(e.ui_pick_ray(lower),lower)==1);
 e.set_ui_view(21,-2);auto empty=e.view_axes[0];assert(e.visual_owner(e.ui_pick_ray(empty),empty)==0);
 auto before=e.commits;check(e);assert(e.commits==before);
 for(int i=0;i<8;i++){
  geometry(e,2,i%2?7:-6,i%3-1,24+i,18+i);check(e);
  auto&w=e.windows.at(1);auto damage=w.surface.put({{"id",1},{"x",5},{"y",8},{"w",32},{"h",16},{"color",i%2?255:0}});e.damage(w,damage);check(e);
  std::reverse(e.order.begin(),e.order.end());check(e);
 }
 // A loading window is still an opaque S-colored whole-tile splash.
 auto&w=e.windows.at(2);w.has_content=false;w.shell_pending=true;w.splash_pending=true;check(e);
 w.has_content=true;w.shell_pending=false;w.splash_pending=false;check(e);
 w.visible=false;check(e);w.visible=true;check(e);
 // Shape changes reuse inactive buffers without stale edge pixels.
 e.window_shape("tile");e.render();e.window_shape("rect");check(e);
 e.windows.erase(2);e.order.erase(std::find(e.order.begin(),e.order.end(),2));check(e);
 e.windows.clear();e.order.clear();check(e);
 std::cout<<"PASS_RECT_SCENE full-cell-reference overlap-order move-resize damage loading-S two-banks shape-switch close-empty no-op-cache"<<std::endl;
}
