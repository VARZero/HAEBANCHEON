// Native board timings: no UART, image capture, app font drawing or host polling
// occurs inside the measured intervals. RGB332 canvas is 360 x 240 throughout.
#include "ipc.hpp"
#include <sys/mman.h>
#include <fcntl.h>
#include <chrono>
#include <iostream>
#include <cstring>
using namespace boayo;
static uint64_t clock_us(){return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now().time_since_epoch()).count();}
static void wait(Client&c,const J&r){c.call("wait_present",{{"generation",r.at("generation")}});}
int main(int argc,char**argv){try{
 unsigned n=argc>1?unsigned(std::stoul(argv[1])):3;require(n>=1&&n<=9,"samples 1..9");
 Client ctl("shape-benchmark",socket_path()+".control"),app("shape-benchmark");J samples=J::array();
 auto state=ctl.call("get_state");require(state["windows"].size()==1&&state["windows"][0]["title"]=="BoAYO launcher","start with only Home open");int home=state["windows"][0]["window_id"];
 auto initial=ctl.call("input_status");wait(ctl,ctl.call("input_visibility",{{"visible",false}}));ctl.call("view_set",{{"yaw",0},{"pitch",0}});
 auto measure=[&](const std::string&mode,const std::string&action,auto fn){uint64_t start=clock_us();auto r=fn();uint64_t accepted=clock_us();wait(ctl,r);uint64_t end=clock_us();
  auto performance=ctl.call("get_state")["performance"];
  samples.push_back(J{{"shape",mode},{"action",action},{"accept_us",accepted-start},{"complete_us",end-start},{"render",performance["last_render"]}});
 };
 // Alternate mode order between trials to reduce one-sided warming bias.
 for(unsigned trial=0;trial<n;trial++)for(const std::string mode:(trial%2?std::vector<std::string>{"rect","tile"}:std::vector<std::string>{"tile","rect"})){
  wait(ctl,ctl.call("set_window_shape",{{"shape",mode}}));ctl.call("input_nav",{{"key","Home"}});wait(ctl,{{"generation",ctl.call("get_state")["generation"]}});
  int id=0;measure(mode,"tile_splash",[&]{auto r=app.call("create_window",{{"title","Shape benchmark"},{"surface_width",360},{"surface_height",240},{"width_deg",28},{"height_deg",20},{"padding_deg",3},{"placement","absolute"},{"azimuth",0},{"elevation",0},{"background_index",255},{"splash_index",41}});id=r["window_id"];return r;});
  auto surface=app.call("create_surface",{{"window_id",id},{"format","RGB332"}});size_t bytes=surface["slot_bytes"];
  int fd=open(surface["path"].get<std::string>().c_str(),O_RDWR|O_CLOEXEC);require(fd>=0,"surface open");auto*p=static_cast<uint8_t*>(mmap(nullptr,bytes*2,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0));require(p!=MAP_FAILED,"surface mmap");unsigned seq=0;
  auto commit=[&](int x,int y,int w,int h,unsigned color){unsigned slot=seq%2;for(int row=y;row<y+h;row++)std::memset(p+slot*bytes+row*360+x,color,w);
   return app.call("commit_surface",{{"window_id",id},{"slot",slot},{"sequence",++seq},{"damage",{{x,y,w,h}}}});};
  measure(mode,"first_content_360x240",[&]{return commit(0,0,360,240,255);});
  measure(mode,"button_144x48",[&]{return commit(24,164,144,48,219);});
  measure(mode,"body_308x138",[&]{return commit(24,50,308,138,250);});
  measure(mode,"full_360x240",[&]{return commit(0,0,360,240,146);});
  measure(mode,"move_final_4deg",[&]{return ctl.call("configure_window",{{"window_id",id},{"azimuth",4},{"elevation",1}});});
  measure(mode,"resize_final_32x24deg",[&]{return ctl.call("configure_window",{{"window_id",id},{"width_deg",32},{"height_deg",24}});});
  wait(app,app.call("destroy_window",{{"window_id",id}}));munmap(p,bytes*2);close(fd);
  std::cerr<<"SHAPE_TRIAL_DONE "<<trial<<" "<<mode<<std::endl;
 }
 wait(ctl,ctl.call("set_window_shape",{{"shape","rect"}}));ctl.call("input_nav",{{"key","Home"}});wait(ctl,ctl.call("input_visibility",{{"visible",initial["display_enabled"]}}));
 std::cout<<"WINDOW_SHAPE_BENCH "<<J{{"samples",samples},{"trials_per_shape",n},{"scope","native same-WM request through full presentation; UART/capture/app drawing excluded"}}.dump()<<std::endl;return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<std::endl;return 1;}}
