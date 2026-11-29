#include "../src/example_apps.hpp"
#include <cassert>
#include <iostream>
using example_apps::Model;
int main(int argc,char**argv){
 assert(argc==2);std::string folder=argv[1],path=folder+"/editor-note.txt";{std::ofstream file(path);}
 Model e("editor",path);assert(!e.modified&&e.saved_on_disk);assert(e.render().pixels[14*360+273]==app_ui::library_style::saved);
 e.insert("one TWO\nthree\n");assert(e.modified&&e.render().pixels[14*360+273]==app_ui::library_style::dirty);
 e.cursor=5;e.key("SelectWord");assert(e.selection()==std::make_pair(size_t(4),size_t(7)));
 auto selected=e.render();e.selecting=false;auto normal=e.render();
 // Every selected cell exchanges the actual foreground/background, rather than applying a tint.
 auto forward=app_ui::coverage_colors(37,255),reverse=app_ui::coverage_colors(255,37);
 for(int y=57;y<78;y++)for(int x=20+4*int(Model::cell_width);x<20+7*int(Model::cell_width);x++){bool found=false;for(unsigned i=0;i<4;i++)if(normal.pixels[y*360+x]==forward[i]){assert(selected.pixels[y*360+x]==reverse[i]);found=true;}assert(found);}
 e.cursor=5;e.key("SelectWord");e.render().ppm(folder+"/editor-selected.ppm");e.insert("new");assert(e.text=="one new\nthree\n");
 e.save();assert(!e.modified&&!e.save_failed&&e.render().pixels[14*360+273]==app_ui::library_style::saved);e.render().ppm(folder+"/editor-saved.ppm");
 e.key("Backspace");assert(e.modified);e.insert("w");assert(!e.modified); // Restore the saved bytes.
 e.key("Home");e.key("ArrowRight",true);assert(e.selection().second-e.selection().first==1);e.key("Delete");assert(e.text=="ne new\nthree\n");
 e.text=std::string(Model::columns+9,'x');e.cursor=Model::columns-1;e.selecting=false;e.scroll=0;e.key("ArrowRight",true);e.key("ArrowRight",true);e.key("ArrowRight",true);
 assert(e.selection()==std::make_pair(size_t(Model::columns-1),size_t(Model::columns+2)));assert(e.lines().size()==2);assert(e.document_position()==std::make_pair(size_t(1),size_t(Model::columns+3)));
 e.event({{"type","click"},{"x",20+Model::cell_width},{"y",58+Model::line_height}});assert(e.cursor==Model::columns+1&&!e.selecting);
 e.key("SelectAll");e.insert("ok");assert(e.text=="ok");e.key("Home");e.key("ArrowRight",true,true);assert(e.selection()==std::make_pair(size_t(0),size_t(2)));
 // An empty Shift selection must not swallow the next ordinary arrow press.
 e.selecting=false;e.cursor=0;e.key("ArrowLeft",true);e.key("ArrowRight");assert(e.cursor==1&&!e.selecting);
 e.key("ArrowLeft",true);e.key("ArrowRight",true);assert(e.selection().first==e.selection().second);e.key("ArrowRight");assert(e.cursor==2&&!e.selecting);
 e.key("ArrowRight",true);e.key("ArrowLeft");assert(e.cursor==1&&!e.selecting);
 Model missing("editor",folder+"/missing/note.txt");assert(missing.modified&&!missing.saved_on_disk);missing.save();assert(missing.save_failed&&missing.render().pixels[14*360+273]==app_ui::library_style::dirty);
 assert(output_palette(224)==0xff0000&&output_palette(28)==0x00ff00&&output_palette(3)==0x0000ff);
 unlink(path.c_str());std::cout<<"PASS_EDITOR_USABILITY: larger wrap/click/cursor, inverse word selection, replacement/deletion, shift/control range, saved/dirty/failure colors, logical row/column, RGB palette"<<std::endl;
}
