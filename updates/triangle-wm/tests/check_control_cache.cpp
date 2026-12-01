// Independent full-cell oracle: no sparse bounds, coordinate or glyph cache.
#define TRIANGLE_ENGINE_ONLY
#ifndef MARKER_ENGINE_HEADER
#define MARKER_ENGINE_HEADER "../src/triangle_wm.cpp"
#endif
#include MARKER_ENGINE_HEADER
#include <cassert>
#include <random>

static std::map<unsigned,UiPaint> reference(Engine&e){
 std::map<unsigned,UiPaint> result;
 std::set<unsigned> candidates;
 for(auto&b:e.ui_controls){candidates.insert(b.tile);for(auto&edge:tile_neighbors[b.tile])for(auto t:edge)if(t<tiles)candidates.insert(t);}
 for(auto t:candidates){
  const auto&d=e.ui_descriptor(t);std::vector<UiControl> buttons;
  for(auto&b:e.ui_controls)if(e.planned_owner[t]==b.window&&affected(d,{b.x-19,b.y-19,39,39}))buttons.push_back(b);
  for(unsigned row=0;row<32;row++)for(unsigned col=0;col<=row;col++)for(unsigned inv=0;inv<2;inv++){
   if(col+inv>row)continue;unsigned cell=row*row+2*col+inv;
   std::array<int64_t,3> q{};for(unsigned k=0;k<3;k++)q[k]=int32_t(d[6+4*k])+int64_t(row)*int32_t(d[7+4*k])+int64_t(col)*int32_t(d[8+4*k])+int64_t(inv)*int32_t(d[9+4*k]);
   auto u=q[0],v=q[1],z=q[2];if(z<=0||u<0||v<0||u>z*1279||v>z*719)continue;
   bool near=false;for(auto&b:buttons)near|=u>=int64_t(b.x-19)*z&&u<=int64_t(b.x+19)*z&&v>=int64_t(b.y-19)*z&&v<=int64_t(b.y+19)*z;
   if(!near)continue;int x=int((u+z/2)/z),y=int((v+z/2)/z),color=-1;
   for(auto&b:buttons){
    auto&w=e.windows.at(b.window);auto content=w.plan.find(t);
    if(w.has_content&&content!=w.plan.end()){
     const auto&cd=content->second.descriptor;std::array<int64_t,3> a{};
     for(unsigned k=0;k<3;k++)a[k]=int32_t(cd[6+4*k])+int64_t(row)*int32_t(cd[7+4*k])+int64_t(col)*int32_t(cd[8+4*k])+int64_t(inv)*int32_t(cd[9+4*k]);
     if(covered(cd,a))continue;
    }
    int dx=x-b.x,dy=y-b.y;bool hover=e.pointer.visible&&std::abs(e.pointer.x-b.x)<=wm_controls::hit_radius&&std::abs(e.pointer.y-b.y)<=wm_controls::hit_radius;
    bool focus=b.kind==1&&e.keyboard_close_window==b.window;
    if(std::abs(dx)<=wm_controls::plate_radius&&std::abs(dy)<=wm_controls::plate_radius)color=0;
    if(wm_controls::ink(b.kind,dx,dy)||((hover||focus)&&std::max(std::abs(dx),std::abs(dy))==17))color=(hover&&e.pointer.down)||focus?2:1;
   }
   if(color>=0)result[t].mask[color][cell/32]|=1u<<(cell%32);
  }
 }
 for(auto&[t,p]:result)for(unsigned i=0;i<32;i++){uint32_t above=0;for(int c=3;c>=0;c--){p.mask[c][i]&=~above;above|=p.mask[c][i];}}
 return result;
}
int main(){
 Engine e(true);e.reserve_window_colors();e.ui_enabled=true;e.pointer.visible=false;e.pointer.display=false;
 e.operate({{"op","create"},{"id",1},{"width",28},{"height",20},{"padding",3},{"color",36}});
 e.attach(e.windows.at(1),{{"width",64},{"height",48},{"components",J::array()}});
 unsigned frames=0;
 auto check=[&]{
  e.ui_layout_dirty=e.ui_mask_dirty=e.ui_dirty=true;e.render(false);
  auto expected=reference(e);assert(expected.size()==e.ui_paints.size());
  for(auto&[t,p]:expected){assert(e.ui_paints.count(t));assert(p.mask==e.ui_paints.at(t).mask);}
  assert(e.ui_button_cache.size()<=256);++frames;
 };
 check();auto reused=e.ui_button_mask_reused;check();assert(e.ui_button_mask_reused>reused);
 for(int mode=0;mode<4;mode++){
  auto b=e.ui_controls.front();e.pointer.visible=mode>0;e.pointer.x=b.x;e.pointer.y=b.y;e.pointer.down=mode==2;e.keyboard_close_window=mode==3?b.window:0;check();
 }
 e.pointer.visible=false;e.pointer.down=false;e.keyboard_close_window=0;
 // A changed content clip must never replay an old cut-out glyph.
 std::mt19937 rng(0x25ca);
 for(unsigned i=0;i<48;i++){
  auto&w=e.windows.at(1);w.yaw=int(rng()%25)-12;w.pitch=int(rng()%13)-6;w.width=18+rng()%13;w.height=12+rng()%9;w.padding=1+rng()%4;
  w.footprint=e.footprint(w);w.plan_ready=false;check();
 }
 e.operate({{"op","create"},{"id",2},{"yaw",7},{"width",24},{"height",18},{"color",164}});
 e.attach(e.windows.at(2),{{"width",64},{"height",48},{"components",J::array()}});
 for(unsigned i=0;i<8;i++){std::reverse(e.order.begin(),e.order.end());check();e.set_ui_view(int(i)-4,int(i%3)-1);check();}
 e.windows.at(1).controls_enabled=false;check();e.windows.at(1).controls_enabled=true;check();
 e.operate({{"op","close"},{"id",2}});check();
 e.windows.at(1).has_content=false;check();e.windows.at(1).has_content=true;check();
 std::cout<<"PASS_CONTROL_CACHE: "<<frames<<" frames match full-cell oracle across geometry, content clipping, hover, pressed, keyboard focus, overlap, view and hidden controls\n";
}
