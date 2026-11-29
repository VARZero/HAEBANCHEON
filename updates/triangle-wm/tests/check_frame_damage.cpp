#include "../src/example_apps.hpp"
#include <cassert>
#include <iostream>
int main(int argc,char**argv){
 assert(argc==2);std::string path=std::string(argv[1])+"/damage-note.txt";
 {std::ofstream f(path);f<<"retained pixels\n";}
 example_apps::Model model("editor",path);app_ui::Window window("damage regression",360,240,255,41);app_ui::Canvas canvas(0,0);
 auto check=[&](){
  auto hint=model.update(canvas);auto app_pixels=canvas.pixels;window.present(canvas,hint);
  assert(canvas.pixels==app_pixels); // Focus decoration must never pollute retained content.
  auto full=model.render();
  if(window.focused_target=="save")full.rect(295,36,22,3,app_ui::library_style::accent);
  if(window.focused_target=="document")full.rect(169,197,22,3,app_ui::library_style::accent);
  assert(window.displayed==full.pixels);
 };
 check();model.insert("!");check();model.save();check();
 for(auto target:{"document","save","","document","save"}){window.focused_target=target;check();}
 model.key("SelectAll");check();model.insert("new\ntext");check();model.save();check();
 // Odd-width rows exercise unaligned comparisons and alternating app slots.
 app_ui::Window odd("odd stride regression",33,35,255,41);app_ui::Canvas small(33,35);small.clear(255);odd.present(small);
 for(int x=0;x<33;x++){small.rect(x,x%35,1,1,unsigned(x));odd.present(small);assert(odd.displayed==small.pixels);}
 boayo::Client ctl("damage-check",boayo::socket_path()+".control");
 auto r=ctl.call("destroy_window",{{"window_id",window.id}});ctl.call("wait_present",{{"generation",r.at("generation")}});
 r=ctl.call("destroy_window",{{"window_id",odd.id}});ctl.call("wait_present",{{"generation",r.at("generation")}});
 unlink(path.c_str());std::cout<<"PASS_FRAME_DAMAGE: hinted save and focus transitions equal full frame, clean retained canvas, odd strides and alternating slots"<<std::endl;
}
