#include "boayo.h"
#include "app_ui.hpp"
#include <deque>
#include <limits>
using namespace boayo;
namespace {
thread_local char error_text[1024]{};
template<class F> int protect(F f){try{error_text[0]=0;f();return 0;}catch(const std::exception&e){std::snprintf(error_text,sizeof(error_text),"%s",e.what());return -1;}catch(...){std::snprintf(error_text,sizeof(error_text),"unknown SDK error");return -1;}}
void color(unsigned n){require(n<256,"color must be 0..255");}
std::string string_arg(const char*p,size_t max,const char*what){require(p,what);size_t n=strnlen(p,max+1);require(n<=max,what);std::string s(p,n);require(ui_text::valid(s),"invalid UTF-8");return s;}
std::string target_id(const char*p){auto s=string_arg(p,64,"target id must be 1..64 bytes");require(!s.empty()&&s[0]!='$',"invalid target id");for(unsigned char c:s)require(c>=32&&c!=127,"invalid target id");return s;}
J angle(int32_t n){return wire::number(int64_t(n)*(int64_t(1)<<22));}
void pose(int32_t yaw,int32_t pitch){require(yaw>=-720&&yaw<=720&&pitch>=-320&&pitch<=320,"position outside yaw +/-180, pitch +/-80 degrees");}
void size_angles(int32_t w,int32_t h){require(w>=4&&w<=400&&h>=4&&h<=400,"angular size must be 1..100 degrees");}
}
struct boayo_canvas {
 app_ui::Canvas value;DamageRect dirty{};bool targets_dirty=true,borrowed=false;
 boayo_canvas(unsigned w,unsigned h,unsigned background=255):value(w,h),dirty{0,0,int(w),int(h)}{value.clear(background);}
 void mark(DamageRect r){r=intersect(r,{0,0,int(value.width),int(value.height)});if(r.w>0&&r.h>0)dirty=unite(dirty,r);}
};
struct boayo_window {
 app_ui::Window value;boayo_canvas canvas;bool focus_dirty=true,remote_closed=false;
 std::deque<boayo_event> pending;
 boayo_window(const boayo_options&o,const J&config):value(o.title,o.width,o.height,o.background,o.splash,config,o.socket_path?o.socket_path:""),canvas(o.width,o.height,o.background){canvas.borrowed=true;}
};
namespace {
boayo_canvas&cv(boayo_canvas*c){require(c,"null canvas");return *c;}
boayo_window&win(boayo_window*w){require(w,"null window");return *w;}
DamageRect clipped(boayo_canvas&c,boayo_rect r){require(r.w>0&&r.h>0,"rectangle size must be positive");int64_t x=std::max<int64_t>(0,r.x),y=std::max<int64_t>(0,r.y),right=std::min<int64_t>(c.value.width,int64_t(r.x)+r.w),bottom=std::min<int64_t>(c.value.height,int64_t(r.y)+r.h);if(right<=x||bottom<=y)return {};return {int(x),int(y),int(right-x),int(bottom-y)};}
void in_bounds(boayo_canvas&c,boayo_rect r){require(r.x>=0&&r.y>=0&&r.w>0&&r.h>0&&int64_t(r.x)+r.w<=c.value.width&&int64_t(r.y)+r.h<=c.value.height,"rectangle outside canvas");}
void target(boayo_canvas&c,const std::string&id,boayo_rect r,bool enabled){in_bounds(c,r);J t={{"id",id},{"x",r.x},{"y",r.y},{"w",r.w},{"h",r.h},{"enabled",enabled}};for(auto&old:c.value.targets)if(old.at("id")==id){if(old!=t){old=std::move(t);c.targets_dirty=true;}return;}require(c.value.targets.size()<128,"at most 128 targets");c.value.targets.push_back(std::move(t));c.targets_dirty=true;}
void config(boayo_window&w,J args,bool wait){args["window_id"]=w.value.id;auto r=w.value.client.call("configure_window",std::move(args));if(wait)w.value.wait_visible(r.at("generation"));}
template<size_t N>void copy_text(char(&dst)[N],const J&e,const char*key){auto s=e.value(key,std::string());require(s.size()<N,"event field exceeds SDK capacity");std::memcpy(dst,s.c_str(),s.size()+1);}
void read_events(boayo_window&w,unsigned timeout){
 if(w.remote_closed)return;
 for(auto&e:w.value.events(timeout)){
  if(e.at("window_id")!=w.value.id)continue;
  boayo_event v{};v.window_id=w.value.id;auto t=e.value("type",std::string());
  if(t=="focus"){v.kind=BOAYO_EVENT_FOCUS;w.focus_dirty=true;}
  else if(t=="click")v.kind=BOAYO_EVENT_CLICK;
  else if(t=="text")v.kind=BOAYO_EVENT_TEXT;
  else if(t=="key")v.kind=BOAYO_EVENT_KEY;
  else if(t=="closed"){v.kind=BOAYO_EVENT_CLOSED;w.remote_closed=true;}
  else continue;
  v.x=e.value("x",0);v.y=e.value("y",0);v.ctrl=e.value("ctrl",false);v.shift=e.value("shift",false);
  copy_text(v.target,e,"target");copy_text(v.text,e,"text");copy_text(v.key,e,"key");
  if(v.kind==BOAYO_EVENT_CLICK&&!v.target[0]){
   for(auto it=w.value.published_targets.rbegin();it!=w.value.published_targets.rend();++it){
    auto&r=*it;
    if(r.value("enabled",true)&&app_ui::inside(v.x,v.y,r.at("x"),r.at("y"),r.at("w"),r.at("h"))){
     auto id=r.at("id").get<std::string>();std::memcpy(v.target,id.c_str(),id.size()+1);break;
    }
   }
  }
  w.pending.push_back(v);
 }
}
}
extern "C" {
const char*boayo_version(){return "1.0.0";}
uint32_t boayo_abi_version(){return BOAYO_ABI_VERSION;}
const char*boayo_last_error(){return error_text;}
void boayo_options_init(boayo_options*o){if(o){*o={};o->struct_size=sizeof(*o);o->title="Boayo app";o->width=360;o->height=240;o->background=255;o->splash=41;o->width_q2=112;o->height_q2=80;o->padding_q2=12;o->at_view_center=1;}}
boayo_window*boayo_window_open(const boayo_options*o){boayo_window*p=nullptr;protect([&]{require(o&&o->struct_size==sizeof(*o),"options ABI size mismatch");auto title=string_arg(o->title,255,"title must be at most 255 bytes");require(!title.empty()&&title!="BoAYO launcher","invalid or reserved title");require(o->width&&o->height&&o->width<=1024&&o->height<=1024,"canvas size must be 1..1024");color(o->background);color(o->splash);pose(o->yaw_q2,o->pitch_q2);size_angles(o->width_q2,o->height_q2);require(o->padding_q2>=0&&o->padding_q2<=40,"padding must be 0..10 degrees");J c={{"placement",o->at_view_center?"default":"absolute"},{"at_view_center",bool(o->at_view_center)},{"width_deg",angle(o->width_q2)},{"height_deg",angle(o->height_q2)},{"padding_deg",angle(o->padding_q2)}};if(!o->at_view_center){c["azimuth"]=angle(o->yaw_q2);c["elevation"]=angle(o->pitch_q2);}p=new boayo_window(*o,c);});return p;}
void boayo_window_close(boayo_window*w){delete w;}
int boayo_window_id(boayo_window*w){int id=-1;protect([&]{id=win(w).value.id;});return id;}
boayo_canvas*boayo_window_canvas(boayo_window*w){boayo_canvas*c=nullptr;protect([&]{c=&win(w).canvas;});return c;}
int boayo_window_present(boayo_window*p,int wait,boayo_receipt*out){
 return protect([&]{
  auto&w=win(p);auto&c=w.canvas;bool changed=false;w.value.last_copied_bytes=0;
  if(!w.remote_closed){
   try{
    if(c.dirty.w||c.targets_dirty||w.focus_dirty||w.value.style_pending){
     auto scan=c.dirty.w?c.dirty:DamageRect{0,0,1,1};
     changed=w.value.present(c.value,scan,false);c.dirty={};c.targets_dirty=false;w.focus_dirty=false;
    }
    if(wait)w.value.wait_visible(w.value.last_generation);
   }catch(const std::exception&e){
    // Closing may race a content submission. Only a confirmed closed event
    // converts that error into a normal close; all other failures propagate.
    if(std::string(e.what())!="window not found")throw;
    read_events(w,0);if(!w.remote_closed)throw;
    changed=false;w.value.last_copied_bytes=0;
   }
  }
  if(out)*out={w.value.last_generation,w.value.sequence,w.value.last_copied_bytes,uint32_t(changed)};
 });
}
int boayo_window_wait(boayo_window*p,uint64_t g){return protect([&]{auto&w=win(p);require(g<=w.value.last_generation,"generation was not submitted by this window");w.value.wait_visible(g);});}
int boayo_window_colors(boayo_window*p,uint32_t b,uint32_t s){return protect([&]{color(b);color(s);win(p).value.colors(b,s);});}
int boayo_window_move(boayo_window*p,int32_t y,int32_t h,int wait){return protect([&]{pose(y,h);config(win(p),{{"azimuth",angle(y)},{"elevation",angle(h)}},wait);});}
int boayo_window_resize(boayo_window*p,int32_t w,int32_t h,int wait){return protect([&]{size_angles(w,h);config(win(p),{{"width_deg",angle(w)},{"height_deg",angle(h)}},wait);});}
int boayo_window_mapped(boayo_window*p,int mapped,int wait){return protect([&]{config(win(p),{{"mapped",bool(mapped)}},wait);});}
int boayo_window_raise(boayo_window*p,int wait){return protect([&]{auto&w=win(p);auto r=w.value.client.call("raise_window",{{"window_id",w.value.id}});if(wait)w.value.wait_visible(r.at("generation"));});}
int boayo_window_activate(boayo_window*p,int wait){return protect([&]{auto&w=win(p);auto r=w.value.client.call("activate_window",{{"window_id",w.value.id}});if(wait)w.value.wait_visible(r.at("generation"));});}
int boayo_window_launch(boayo_window*p,const char*app_id,uint64_t*id){return protect([&]{auto&w=win(p);require(id,"null launch receipt");auto name=string_arg(app_id,32,"app id must be at most 32 bytes");auto r=w.value.client.call("launch_app",{{"window_id",w.value.id},{"app_id",name}});*id=r.at("launch_id").get<uint64_t>();});}
int boayo_window_events(boayo_window*p,uint32_t ms,boayo_event*out,uint32_t cap){
 int count=-1;
 if(protect([&]{auto&w=win(p);require(out&&cap&&cap<=128&&ms<=1000,"event capacity 1..128, timeout 0..1000 ms");
  if(w.pending.empty())read_events(w,ms);
  count=0;while(count<int(cap)&&!w.pending.empty()){out[count++]=w.pending.front();w.pending.pop_front();}
 })<0)return -1;
 return count;
}
boayo_canvas*boayo_canvas_create(uint32_t w,uint32_t h){boayo_canvas*c=nullptr;protect([&]{require(w&&h&&w<=1024&&h<=1024,"canvas size must be 1..1024");c=new boayo_canvas(w,h);});return c;}
void boayo_canvas_destroy(boayo_canvas*c){protect([&]{if(c){require(!c->borrowed,"window owns this canvas");delete c;}});}
int boayo_canvas_clear(boayo_canvas*p,uint32_t n){return protect([&]{auto&c=cv(p);color(n);c.value.clear(n);c.value.targets=J::array();c.targets_dirty=true;c.mark({0,0,int(c.value.width),int(c.value.height)});});}
int boayo_canvas_rect(boayo_canvas*p,boayo_rect r,uint32_t n){return protect([&]{auto&c=cv(p);color(n);auto box=clipped(c,r);if(box.w){c.value.rect(box.x,box.y,box.w,box.h,n);c.mark(box);}});}
int boayo_canvas_text(boayo_canvas*p,int32_t x,int32_t y,const char*text,uint32_t n,uint32_t scale,uint32_t paper){return protect([&]{auto&c=cv(p);color(n);require(paper<=256,"paper must be 0..256 (256 uses clear color)");require(scale>=1&&scale<=4,"font scale must be 1..4");auto s=string_arg(text,4096,"text must be at most 4096 bytes");require(x>=-16384&&x<=16384&&y>=-16384&&y<=16384,"text position outside limits");int maxw=0,lines=1,w=0;for(size_t i=0;i<s.size();){auto cp=ui_text::next(s,i);if(cp=='\n'){maxw=std::max(maxw,w);w=0;lines++;}else w+=(cp=='\t'?40:boayo_font::advance(cp))*int(scale);}maxw=std::max(maxw,w);c.value.label(x,y,s,n,scale,paper);c.mark({x,y,maxw+16*int(scale),lines*18*int(scale)});});}
int boayo_canvas_target(boayo_canvas*p,const char*id,boayo_rect r,int enabled){return protect([&]{target(cv(p),target_id(id),r,enabled);});}
int boayo_canvas_remove_target(boayo_canvas*p,const char*id){return protect([&]{auto&c=cv(p);auto s=target_id(id);auto&ts=c.value.targets;for(auto it=ts.begin();it!=ts.end();++it)if(it->at("id")==s){ts.erase(it);c.targets_dirty=true;break;}});}
int boayo_canvas_button(boayo_canvas*p,const char*id,boayo_rect r,const char*label,uint32_t paper,uint32_t ink,int enabled){return protect([&]{auto&c=cv(p);color(paper);color(ink);auto s=string_arg(label,255,"button label too long");require(r.w>=24&&r.h>=32,"button must be at least 24 x 32 pixels");require(s.find_first_of("\n\t")==std::string::npos&&ui_text::width(s,1)<=r.w-12,"button label does not fit");target(c,target_id(id),r,enabled);c.value.rect(r.x,r.y,r.w,r.h,paper);c.value.centered(r.x,r.y+(r.h-16)/2,r.w,s,ink,1,paper);c.mark({r.x,r.y,r.w,r.h});});}
int boayo_canvas_blit(boayo_canvas*p,boayo_rect r,const uint8_t*src,size_t length,size_t stride){return protect([&]{auto&c=cv(p);in_bounds(c,r);require(src&&stride>=size_t(r.w)&&stride<=std::numeric_limits<size_t>::max()/size_t(r.h),"invalid blit stride");require(length>=stride*size_t(r.h-1)+size_t(r.w),"blit source too short");for(int y=0;y<r.h;y++)std::memmove(c.value.pixels.data()+size_t(r.y+y)*c.value.width+r.x,src+size_t(y)*stride,r.w);c.mark({r.x,r.y,r.w,r.h});});}
uint8_t*boayo_canvas_pixels(boayo_canvas*p){uint8_t*out=nullptr;protect([&]{out=cv(p).value.pixels.data();});return out;}
int boayo_canvas_damage(boayo_canvas*p,boayo_rect r){return protect([&]{auto&c=cv(p);in_bounds(c,r);c.mark({r.x,r.y,r.w,r.h});});}
int boayo_canvas_save_ppm(boayo_canvas*p,const char*path){return protect([&]{cv(p).value.ppm(string_arg(path,4096,"invalid output path"));});}
uint32_t boayo_color(uint32_t r,uint32_t g,uint32_t b){uint32_t best=0;protect([&]{require(r<256&&g<256&&b<256,"RGB channels must be 0..255");unsigned error=~0u;for(unsigned i=0;i<256;i++){auto rgb=output_palette(i);int dr=int(r)-int(rgb>>16),dg=int(g)-int((rgb>>8)&255),db=int(b)-int(rgb&255);unsigned e=dr*dr+dg*dg+db*db;if(e<error){error=e;best=i;}}});return best;}
int boayo_text_width(const char*text,uint32_t scale){int width=-1;protect([&]{require(scale>=1&&scale<=4,"font scale must be 1..4");auto s=string_arg(text,4096,"text must be at most 4096 bytes");require(s.find_first_of("\n\t")==std::string::npos,"width accepts a single line without tabs");width=ui_text::width(s,scale);});return width;}
}
