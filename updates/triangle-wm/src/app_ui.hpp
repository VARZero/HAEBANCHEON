#pragma once
#include "ipc.hpp"
#include "content.hpp"
#include "ui_text.hpp"
#include "document_font_generated.hpp"
#include <sys/mman.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <memory>
#include <fstream>
#include <chrono>
#include <cstdlib>
#include <climits>

namespace app_ui {
inline bool profile_enabled(){static bool enabled=getenv("BOAYO_APP_PROFILE")!=nullptr;return enabled;}
inline uint64_t profile_us(){return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
// The allocator aligns these byte buffers. Compare a word at a time on RV32,
// then inspect only a mismatching word. The byte fallback also supports odd strides.
inline size_t first_difference(const uint8_t*a,const uint8_t*b,size_t n){
 size_t i=0;
#if defined(__GNUC__)
 using Word=uint32_t __attribute__((__may_alias__));
 if(!((uintptr_t(a)|uintptr_t(b))&3))for(;i+4<=n;i+=4)if(*reinterpret_cast<const Word*>(a+i)!=*reinterpret_cast<const Word*>(b+i))break;
#endif
 for(;i<n&&a[i]==b[i];++i){}return i;
}
// App-owned defaults for the selected “차분한 서재” design, quantized once to RGB332.
namespace library_style {
inline constexpr unsigned paper=255,ink=37,muted=109,soft=219,accent=46,warm=250,splash=41,saved=45,dirty=168;
}
// At most two palette searches on the first use of a color pair. Text drawing
// then uses four cached integer colors, without per-pixel blending or floats.
inline std::array<uint8_t,4> coverage_colors(unsigned foreground,unsigned background){
 struct Entry {unsigned key=65536;std::array<uint8_t,4> colors{};};
 static thread_local std::array<Entry,8> cache{};static thread_local unsigned next=0;
 unsigned key=foreground*256+background;for(const auto&e:cache)if(e.key==key)return e.colors;
 std::array<uint8_t,4> colors{uint8_t(background),0,0,uint8_t(foreground)};
 auto fg=output_palette(foreground),bg=output_palette(background);
 for(unsigned level=1;level<3;level++){
  int rgb[3];for(unsigned ch=0;ch<3;ch++){unsigned shift=16-ch*8;rgb[ch]=int((((fg>>shift)&255)*level+((bg>>shift)&255)*(3-level)+1)/3);}
  unsigned best=0,error=~0u;for(unsigned i=0;i<256;i++){auto p=output_palette(i);int dr=rgb[0]-int(p>>16),dg=rgb[1]-int((p>>8)&255),db=rgb[2]-int(p&255);unsigned distance=dr*dr+dg*dg+db*db;if(distance<error){error=distance;best=i;}}
  colors[level]=uint8_t(best);
 }
 cache[next]={key,colors};next=(next+1)%cache.size();return colors;
}
// Terminal cells retain the compact ASCII font; UI labels use the resident Korean font.
inline const char* letter(char c){
 static const char* lower[]={
 "00000E011F111F","10101E1111111E","00000F1010100F","01010F1111110F",
 "00000E111F100F","0608081E080808","00000F11110F01","10101E11111111",
 "04000C0404040E","0200060202120C","10101214181412","0C04040404040E",
 "00001A15151111","00001E11111111","00000E1111110E","00001E11111E10",
 "00000F11110F01","00001619101010","00000F100E011E","08081E08080906",
 "0000111111130D","00001111110A04","0000111115150A","0000110A040A11",
 "00001111110F01","00001F0204081F"};
 if(c>='a'&&c<='z')return lower[c-'a'];
 switch(c){
 case '!':return "04040404040004";case '?':return "0E110102040004";
 case ',':return "00000000000C08";case ';':return "00040400040408";
 case '+':return "0004041F040400";case '=':return "00001F001F0000";
 case '_':return "0000000000001F";case '(':return "02040808080402";
 case ')':return "08040202020408";case '[':return "0E08080808080E";
 case ']':return "0E02020202020E";case '<':return "01020408040201";
 case '>':return "10080402040810";case '"':return "0A0A0000000000";
 case '\'':return "04040000000000";case '#':return "0A1F0A0A1F0A00";
 case '%':return "19190204081313";case '*':return "00150E1F0E1500";
 case '\\':return "10100804020101";case '|':return "04040404040404";
 case '{':return "02040408040402";case '}':return "08040402040408";
 case '@':return "0E11171B17100F";case '$':return "040F140E051E04";
 case '&':return "0C12140C15120D";case '^':return "040A1100000000";
 case '`':return "08040000000000";case '~':return "00000916000000";
 default:return glyph(c);
 }
}
struct Canvas {
 J targets=J::array();
 void target(const std::string&id,int x,int y,int w,int h,bool enabled=true){targets.push_back(J{{"id",id},{"x",x},{"y",y},{"w",w},{"h",h},{"enabled",enabled}});}
 unsigned width=360,height=240;unsigned background=36;std::vector<uint8_t> pixels;
 Canvas(unsigned w=360,unsigned h=240):width(w),height(h),pixels(size_t(w)*h,36){}
 void clear(unsigned color){background=color;std::fill(pixels.begin(),pixels.end(),uint8_t(color));}
 void rect(int x,int y,int w,int h,unsigned color){
  auto r=intersect({x,y,w,h},{0,0,int(width),int(height)});
  for(int row=r.y;row<r.y+r.h;row++)std::fill_n(pixels.begin()+size_t(row)*width+r.x,r.w,uint8_t(color));
 }
 void text(int x,int y,const std::string&s,unsigned color=255,unsigned scale=1){
  int start=x;for(unsigned char c:s){if(c=='\n'){x=start;y+=9*scale;continue;}if(c=='\t'){x+=24*scale;continue;}
   const char*g=letter(char(c));for(int row=0;row<7;row++){unsigned bits=hex_digit(g[2*row])*16+hex_digit(g[2*row+1]);for(int col=0;col<5;col++)if(bits&(1u<<(4-col)))rect(x+col*scale,y+row*scale,scale,scale,color);}x+=6*scale;
  }
 }
 void button(int x,int y,int w,const std::string&label,bool selected=false){rect(x,y,w,25,selected?3:0);text(x+9,y+9,label,selected?0:255);}
 template<class Row>void coverage_glyph(int x,int y,const Row*g,unsigned w,unsigned h,unsigned scale,const std::array<uint8_t,4>&colors){
  for(unsigned row=0;row<h;row++){if(!g[row])continue;for(unsigned col=0;col<w;){unsigned level=unsigned((g[row]>>(2*(w-1-col)))&3);if(!level){++col;continue;}unsigned first=col++;while(col<w&&unsigned((g[row]>>(2*(w-1-col)))&3)==level)++col;rect(x+int(first*scale),y+int(row*scale),int((col-first)*scale),int(scale),colors[level]);}}
 }
 void label(int x,int y,const std::string&s,unsigned color=37,unsigned scale=1,unsigned paper=256){
  auto colors=coverage_colors(color,paper<256?paper:background);
  int start=x;for(size_t i=0;i<s.size();){auto cp=ui_text::next(s,i);if(cp=='\n'){x=start;y+=18*scale;continue;}if(cp=='\t'){x+=40*scale;continue;}
   auto*large=scale==2?boayo_font::glyph_large(cp):nullptr;
   if(large)coverage_glyph(x,y,large,32,32,1,colors);else coverage_glyph(x,y,boayo_font::glyph(cp),16,16,scale,colors);
   x+=boayo_font::advance(cp)*scale;
  }
 }
 void centered(int x,int y,int w,const std::string&s,unsigned color=37,unsigned scale=1,unsigned paper=256){label(x+(w-ui_text::width(s,scale))/2,y,s,color,scale,paper);}
 void facet(int x,int y,int size,unsigned color){for(int row=0;row<size;row++){int cut=std::max(0,size/6-std::min(row,size-1-row));rect(x+cut,y+row,size-2*cut,1,color);}}
 void cut_rect(int x,int y,int w,int h,unsigned color){for(int row=0;row<h;row++){int cut=std::max(0,4-std::min(row,h-1-row));rect(x+cut,y+row,w-2*cut,1,color);}}
 void document_char(int x,int y,unsigned char ch,unsigned color,unsigned paper=256){
  if(ch<32||ch>126)ch='?';auto&g=boayo_document_font::bitmap[ch-32];
  coverage_glyph(x,y,g,12,20,1,coverage_colors(color,paper<256?paper:background));
 }
 void ppm(const std::string&path)const{
  std::ofstream f(path,std::ios::binary);require(bool(f),"cannot open preview output");f<<"P6\n"<<width<<' '<<height<<"\n255\n";
  for(unsigned i:pixels){auto c=output_palette(i);char rgb[3]={char(c>>16),char(c>>8),char(c)};f.write(rgb,3);}require(bool(f),"preview write failed");
 }
};
inline bool inside(int x,int y,int rx,int ry,int w,int h){return x>=rx&&y>=ry&&x<rx+w&&y<ry+h;}
inline bool ascii(const std::string&s){for(unsigned char c:s)if(!((c>=32&&c<=126)||c=='\n'||c=='\t'))return false;return true;}
struct Window {
 J published_targets=J::array();std::string focused_target;DamageRect displayed_focus{};
 std::string service_path;Client client;int id=0,fd=-1,launch_home=0;size_t slot_bytes=0;uint8_t*mapped=nullptr;uint64_t sequence=0;
 std::vector<uint8_t> displayed;unsigned width,height;uint64_t submitted_bytes=0;
 bool style_pending=false;unsigned pending_background=36,pending_splash=228;
 uint64_t last_generation=0,last_copied_bytes=0;
 Window(const std::string&title,unsigned w,unsigned h,unsigned background,unsigned splash,const J&options=J::object(),const std::string&path=""):service_path(path.empty()?socket_path():path),client(title,service_path),width(w),height(h){
  bool home=title=="BoAYO launcher";
  if(const char*value=getenv("BOAYO_LAUNCH_HOME")){char*end=nullptr;errno=0;long n=strtol(value,&end,10);if(!home&&!errno&&end&&!*end&&n>0&&n<=INT_MAX)launch_home=int(n);unsetenv("BOAYO_LAUNCH_HOME");}
  J config={{"title",title},{"surface_width",w},{"surface_height",h},{"width_deg",home?26:28},{"height_deg",home?18:20},{"padding_deg",home?2:3},{"background_index",background},{"splash_index",splash}};
  bool from_home=false;
  if(!home&&options.value("at_view_center",true)){
   if(launch_home){
    auto context=client.call("get_state");
    for(const auto&origin:context.at("windows"))if(origin.at("window_id")==launch_home&&origin.at("title")=="BoAYO launcher"){
     config["azimuth"]=origin.at("azimuth");config["elevation"]=origin.at("elevation");config["at_view_center"]=false;from_home=true;break;
    }
   }
   if(!from_home){
    // Direct launches, or a missing Home, retain the current-view default.
    // Explicit coordinates also support an already-running older WM.
    auto context=client.call("app_events");auto &view=context.at("view");
    config["azimuth"]=view.at(0);config["elevation"]=view.at(1);config["at_view_center"]=true;
   }
  }
  config.update(options);
  if(from_home)config["at_view_center"]=false;
  auto created=client.call("create_window",std::move(config));
  id=created.at("window_id");client.call("wait_feedback",{{"generation",created.at("generation")}});
  auto info=client.call("create_surface",{{"window_id",id},{"format","RGB332"}});slot_bytes=info.at("slot_bytes");
  fd=open(info.at("path").get<std::string>().c_str(),O_RDWR|O_CLOEXEC);require(fd>=0,"open application surface");
  void*address=mmap(nullptr,slot_bytes*2,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
  if(address==MAP_FAILED){close(fd);fd=-1;throw std::runtime_error("map application surface");}mapped=static_cast<uint8_t*>(address);
 }
 ~Window(){if(mapped)munmap(mapped,slot_bytes*2);if(fd>=0)close(fd);}
 void complete_launch(){
  if(!launch_home)return;int home=launch_home;launch_home=0;
  try{
   Client control("launcher-handoff",service_path+".control");
   // A Home press during loading takes precedence over automatic dismissal.
   if(control.call("navigation_status").at("window_id")!=id)return;
   auto hidden=control.call("configure_window",{{"window_id",home},{"mapped",false}});
   control.call("wait_present",{{"generation",hidden.at("generation")}});
  }catch(const std::exception&e){fprintf(stderr,"Home handoff: %s\n",e.what());}
 }
 std::vector<DamageRect> damage(const Canvas&c,DamageRect scan={})const{
  require(c.width==width&&c.height==height,"application frame size changed");
  if(displayed.empty())return {{0,0,int(width),int(height)}};
  scan=scan.w&&scan.h?intersect(scan,{0,0,int(width),int(height)}):DamageRect{0,0,int(width),int(height)};
  std::vector<DamageRect> regions;DamageRect all{};
  for(int y=scan.y;y<scan.y+scan.h;y++){
   int first=scan.x,last=scan.x+scan.w-1;size_t row=size_t(y)*width;
   first+=int(first_difference(c.pixels.data()+row+first,displayed.data()+row+first,scan.w));
   if(first==scan.x+scan.w)continue;
   while(last>first&&c.pixels[row+last]==displayed[row+last])last--;
   DamageRect r{first,int(y),last-first+1,1};all=unite(all,r);
   if(!regions.empty()&&regions.back().y+regions.back().h==r.y){
    auto previous=regions.back(),joined=unite(previous,r);
    // A few unchanged edge bytes cost less than another IPC rectangle and
    // another pass over every projected tile. Keep large gaps separate.
    if(size_t(joined.w)*joined.h<=size_t(previous.w)*previous.h+size_t(r.w)*r.h+32){regions.back()=joined;continue;}
   }
   regions.push_back(r);
  }
  if(regions.size()>128)return {all};return regions;
 }
 void wait_visible(uint64_t generation){if(!generation)return;client.call("wait_present",{{"generation",generation}});if(sequence)complete_launch();}
 bool present(Canvas&c,DamageRect scan={},bool wait=true){
  last_copied_bytes=0;
  uint64_t started=profile_enabled()?profile_us():0;
  if(c.targets!=published_targets){auto state=client.call("set_focusables",{{"window_id",id},{"targets",c.targets}});published_targets=c.targets;if(state.at("window_id")==id)focused_target=state.at("target").get<std::string>();}
  // Apply the 66-byte focus mark temporarily. Retained app pixels stay clean,
  // without copying the complete frame just to add this decoration.
  struct Restore {Canvas&c;DamageRect r{};std::array<uint8_t,66> bytes{};~Restore(){for(int y=0;y<r.h;y++)std::memcpy(c.pixels.data()+size_t(r.y+y)*c.width+r.x,bytes.data()+y*r.w,r.w);}} restore{c};
  for(auto&t:c.targets)if(t.at("id")==focused_target&&t.value("enabled",true)){
   int x=t.at("x"),y=t.at("y"),w=t.at("w"),h=t.at("h");restore.r=intersect({x+w/2-11,y+h-3,22,3},{0,0,int(width),int(height)});
   auto r=restore.r;for(int row=0;row<r.h;row++)std::memcpy(restore.bytes.data()+row*r.w,c.pixels.data()+size_t(r.y+row)*width+r.x,r.w);
   c.rect(r.x,r.y,r.w,r.h,library_style::accent);break;
  }
  if(scan.w&&scan.h&&(displayed_focus.x!=restore.r.x||displayed_focus.y!=restore.r.y||displayed_focus.w!=restore.r.w||displayed_focus.h!=restore.r.h))scan=unite(scan,unite(displayed_focus,restore.r));
  uint64_t decorated_at=started?profile_us():0;
  auto changes=damage(c,scan);if(changes.empty()){displayed_focus=restore.r;if(!style_pending)return false;changes.push_back({0,0,1,1});}unsigned slot=sequence%2;J regions=J::array();
  uint64_t damaged_at=started?profile_us():0;
  for(auto r:changes){for(int y=r.y;y<r.y+r.h;y++)std::memcpy(mapped+slot*slot_bytes+size_t(y)*width+r.x,c.pixels.data()+size_t(y)*width+r.x,r.w);regions.push_back({r.x,r.y,r.w,r.h});}
  J request={{"window_id",id},{"sequence",sequence+1},{"slot",slot},{"damage",regions}};
  if(style_pending){request["background_index"]=pending_background;request["splash_index"]=pending_splash;}
  uint64_t copied_at=started?profile_us():0;
  auto reply=client.call("commit_surface",request);uint64_t committed_at=started?profile_us():0;
  sequence++;displayed.resize(c.pixels.size());
  for(auto r:changes)for(int y=r.y;y<r.y+r.h;y++)std::memcpy(displayed.data()+size_t(y)*width+r.x,c.pixels.data()+size_t(y)*width+r.x,r.w);
  displayed_focus=restore.r;style_pending=false;last_copied_bytes=reply.at("copied_bytes").get<uint64_t>();submitted_bytes+=last_copied_bytes;last_generation=reply.at("generation").get<uint64_t>();
  if(wait)wait_visible(last_generation);
  if(started)fprintf(stderr,"APP_PRESENT sequence=%llu decorate_us=%llu damage_us=%llu copy_request_us=%llu commit_us=%llu wait_us=%llu regions=%u bytes=%llu\n",(unsigned long long)sequence,(unsigned long long)(decorated_at-started),(unsigned long long)(damaged_at-decorated_at),(unsigned long long)(copied_at-damaged_at),(unsigned long long)(committed_at-copied_at),(unsigned long long)(profile_us()-committed_at),unsigned(changes.size()),(unsigned long long)reply.at("copied_bytes").get<uint64_t>());
  return true;
 }
 bool present(Canvas&&c,DamageRect scan={}){return present(c,scan);}
 bool present(const Canvas&source,DamageRect scan={}){Canvas copy=source;return present(copy,scan);}
 J events(unsigned timeout_ms=1000){auto events=client.call(timeout_ms?"wait_events":"poll_events",timeout_ms?J{{"timeout_ms",timeout_ms}}:J::object()).at("events");for(auto&e:events)if(e.at("window_id")==id&&e.value("type",std::string())=="focus")focused_target=e.at("target").get<std::string>();return events;}
 void colors(unsigned background,unsigned splash){require(background<256&&splash<256,"application color bounds");pending_background=background;pending_splash=splash;style_pending=true;}
};
}
