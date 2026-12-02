#include "desktop_apps.hpp"
#include <cassert>
#include <filesystem>
int main(int argc,char**argv){
 assert(argc==2);assert(ui_text::valid("보아요 메모 설정"));assert(!ui_text::valid(std::string("\xed\xa0\x80")));assert(!ui_text::valid(std::string("\xc0\xaf")));
 assert(ui_text::width("보아요")==48);assert(ui_text::width("정면으로")==64);
 auto glyph=boayo_font::glyph(0xd7a3);assert(glyph!=boayo_font::glyph('?'));unsigned ink=0;for(int i=0;i<16;i++)ink+=glyph[i]!=0;assert(ink>5);
 std::string path=argv[1];desktop_apps::Desktop home("launcher",path,"/no-executable");home.reload();auto first=home.render();assert(first.targets.size()==5&&first.targets[0].at("id")=="app:editor");
 for(auto&t:first.targets){assert(int(t.at("x"))+int(t.at("w"))<=360);assert(int(t.at("y"))+int(t.at("h"))<=240);}
 assert(home.splash==app_ui::library_style::splash&&home.background==255);
 assert(home.catalog.entries[0].color==app_ui::library_style::warm);
 for(size_t i=1;i<home.catalog.entries.size();++i)assert(home.catalog.entries[i].color==app_ui::library_style::soft);
 for(int ch=33;ch<127;++ch){unsigned bits=0;for(auto row:boayo_document_font::bitmap[ch-32])bits|=row;assert(bits&&!(bits&~0xffffffu));assert(boayo_font::glyph_large(ch));}
 assert(boayo_font::glyph_large(0xbcf4)&&boayo_font::glyph_large(0xc544)&&boayo_font::glyph_large(0xc694));
 for(auto cp:{'0','8'}){unsigned rows=0;auto*g=boayo_font::glyph_large(cp);for(unsigned i=0;i<32;i++)rows+=g[i]!=0;assert(rows>=26);}
 auto shades=app_ui::coverage_colors(37,255),reversed=app_ui::coverage_colors(255,37);assert(shades[0]==255&&shades[3]==37);for(unsigned i=0;i<4;i++)assert(shades[i]==reversed[3-i]);
 for(unsigned i=1;i<4;i++)assert(shades[i]!=shades[i-1]);
 app_ui::Canvas large,doubled;large.clear(255);doubled.clear(255);large.label(0,0,"보아요",37,2);int px=0;for(auto cp:{0xbcf4u,0xc544u,0xc694u}){doubled.coverage_glyph(px,0,boayo_font::glyph(cp),16,16,2,shades);px+=32;}assert(large.pixels!=doubled.pixels);
 first.ppm(std::filesystem::path(path).parent_path().string()+"/library-home.ppm");
 desktop_apps::Desktop preview("control",path,"/no-executable");preview.render().ppm(std::filesystem::path(path).parent_path().string()+"/library-control.ppm");
 auto original=home.catalog.entries;auto doc=boayo::J::parse(std::ifstream(path));doc["apps"][0]["title"]="새 메모";
 {std::ofstream file(path);file<<doc;}
 assert(!home.tick(home.next_refresh-std::chrono::seconds(1)));assert(home.catalog.entries==original);
 assert(home.tick(home.next_refresh));assert(home.catalog.entries[0].title=="새 메모");
 {std::ofstream file(path);file<<"broken";}
 home.tick(home.next_refresh);assert(home.catalog.entries[0].title=="새 메모");
 desktop_apps::Desktop control("control",path,"/no-executable");auto actions=control.render().targets;assert(actions.size()==2&&actions[0]["id"]=="front"&&actions[1]["id"]=="power");
 std::cout<<"PASS_UI_DESIGN: library palette, resident document glyph bounds, Hangul, Home layout bounds, timed catalog refresh, invalid catalog recovery, two control actions"<<std::endl;
}
