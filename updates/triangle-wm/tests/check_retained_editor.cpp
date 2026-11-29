#include "../src/example_apps.hpp"
#include <cassert>
#include <iostream>
int main(int argc,char**argv){
 assert(argc==2);std::string path=std::string(argv[1])+"/retained-editor.txt";
 {std::ofstream file(path);file<<"one TWO\nthree\n";}
 example_apps::Model model("editor",path);app_ui::Canvas retained(0,0);
 auto check=[&](){model.update(retained);auto full=model.render();assert(retained.pixels==full.pixels&&retained.targets==full.targets);};
 check();model.insert("!");check();model.save();check(); // Only the save button changes.
 model.cursor=5;model.key("SelectWord");check();model.save();check();
 model.insert("replacement");check();model.key("SelectAll");check();model.insert("short");check();model.save();check();
 model.background=36;check();model.background=255;check();
 model.insert(std::string(170,'x'));check();model.key("Home");check();model.key("End");check();model.save();check();
 model.path=std::string(argv[1])+"/absent/retained.txt";model.save();check(); // Retry label must replace all old glyphs.
 model.path=path;model.save();check();
 // Mismatches at every word edge, including odd/unaligned row strides.
 for(size_t offset=0;offset<4;offset++)for(size_t width:{1u,3u,4u,5u,359u,360u,361u}){
  std::vector<uint8_t>a(width+8,255),b=a;
  assert(app_ui::first_difference(a.data()+offset,b.data()+offset,width)==width);
  for(size_t x=0;x<width;x++){b[offset+x]=0;assert(app_ui::first_difference(a.data()+offset,b.data()+offset,width)==x);b[offset+x]=255;}
 }
 unlink(path.c_str());std::cout<<"PASS_RETAINED_EDITOR: incremental pixels equal full render across save, failure, selection, edits, scrolling and colors; aligned/unaligned damage comparisons"<<std::endl;
}
