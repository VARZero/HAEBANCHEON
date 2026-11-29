#pragma once
#include "app_ui.hpp"
#include <cstdio>
#include <sstream>

namespace example_apps {
using app_ui::Canvas;
struct Stats {
 uint64_t uptime=0,available_kib=0,total_kib=0,cpu_total=0,cpu_idle=0;int cpu_percent=-1;
 void sample(){
  std::ifstream up("/proc/uptime");std::string value;if(up>>value)uptime=std::stoull(value);
  std::ifstream memory("/proc/meminfo");std::string line;
  while(std::getline(memory,line)){std::istringstream row(line);std::string key;uint64_t n;if(row>>key>>n){if(key=="MemTotal:")total_kib=n;if(key=="MemAvailable:")available_kib=n;}}
  std::ifstream proc("/proc/stat");std::getline(proc,line);std::istringstream row(line);std::string cpu;row>>cpu;uint64_t fields[8]{};for(auto&n:fields)row>>n;
  uint64_t total=0;for(auto n:fields)total+=n;uint64_t idle=fields[3]+fields[4];
  if(cpu_total&&total>cpu_total&&idle>=cpu_idle&&idle-cpu_idle<=total-cpu_total)cpu_percent=int(100*(total-cpu_total-(idle-cpu_idle))/(total-cpu_total));
  cpu_total=total;cpu_idle=idle;
 }
};
struct Model {
 std::string kind,path,text,saved_text,status="Ready";size_t cursor=0,scroll=0,anchor=0;bool modified=false,pointer=true,selecting=false,saved_on_disk=false,save_failed=false,document_active=true;
 unsigned background=app_ui::library_style::paper,splash=app_ui::library_style::splash,applied_background=app_ui::library_style::paper;Stats stats;bool apply_colors=false,apply_pointer=false;
 struct EditorFrame {bool valid=false;std::string text;size_t cursor=0,anchor=0,scroll=0;bool selecting=false;unsigned background=0;} editor_frame;
 static constexpr size_t document_limit=16384;static constexpr unsigned columns=22,rows=6,cell_width=14,line_height=23;
 Model(std::string app,std::string filename="/tmp/boayo-note.txt"):kind(std::move(app)),path(std::move(filename)){
  require(kind=="editor"||kind=="settings"||kind=="dashboard","choose editor, settings or dashboard");
  if(kind=="editor")load();if(kind=="dashboard")stats.sample();
 }
 void load(){
  std::ifstream f(path,std::ios::binary);
  if(f){std::string bytes(document_limit+1,'\0');f.read(bytes.data(),bytes.size());bytes.resize(size_t(f.gcount()));require(bytes.size()<=document_limit&&app_ui::ascii(bytes),"editor accepts ASCII files up to 16 KiB");text=std::move(bytes);saved_on_disk=true;saved_text=text;}
  else {require(access(path.c_str(),F_OK)!=0&&errno==ENOENT,"cannot read note");text="Hello, HAEBANCHEON.\nEdit this note and press Save.\n";}
  cursor=text.size();anchor=cursor;modified=!saved_on_disk;
 }
 std::pair<size_t,size_t> selection()const{if(!selecting)return {cursor,cursor};auto a=std::min(anchor,text.size()),b=std::min(cursor,text.size());return {std::min(a,b),std::max(a,b)};}
 void dirty(){modified=!saved_on_disk||text!=saved_text;save_failed=false;status=modified?"Modified":"Saved";}
 bool erase_selection(){auto [first,last]=selection();selecting=false;if(first==last)return false;text.erase(first,last-first);cursor=anchor=first;dirty();return true;}
 static bool word(char c){return (c>='a'&&c<='z')||(c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_';}
 void select_word(){if(!document_active||text.empty())return;size_t at=std::min(cursor,text.size()-1),first=at,last=at+1;if(word(text[at])){while(first&&word(text[first-1]))--first;while(last<text.size()&&word(text[last]))++last;}anchor=first;cursor=last;selecting=true;}
 std::pair<size_t,size_t> document_position()const{size_t row=1,col=1;for(size_t i=0;i<std::min(cursor,text.size());++i)if(text[i]=='\n'){++row;col=1;}else ++col;return {row,col};}
 struct Line {size_t start,length;};
 std::vector<Line> lines()const{
  std::vector<Line> out;size_t i=0;
  while(i<text.size()){size_t start=i;while(i<text.size()&&text[i]!='\n'&&i-start<columns)i++;out.push_back({start,i-start});if(i<text.size()&&text[i]=='\n')i++;}
  if(out.empty()||text.back()=='\n'||out.back().length==columns)out.push_back({text.size(),0});return out;
 }
 std::pair<size_t,size_t> position(const std::vector<Line>&ls)const{
  for(size_t i=0;i<ls.size();i++){size_t end=ls[i].start+ls[i].length;bool line_end=end<text.size()?text[end]=='\n':i+1==ls.size()||ls[i].length<columns;if(cursor>=ls[i].start&&(cursor<end||(cursor==end&&line_end)))return {i,cursor-ls[i].start};}
  return {ls.size()-1,0};
 }
 void insert(const std::string&s){
  auto [first,last]=selection();if(!app_ui::ascii(s)||text.size()-(last-first)+s.size()>document_limit){status="ASCII / 16 KiB limit";return;}
  erase_selection();text.insert(cursor,s);cursor+=s.size();anchor=cursor;document_active=true;dirty();
 }
 void save(){
  std::string temp=path+".boayo-"+std::to_string(getpid());int fd=open(temp.c_str(),O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
  if(fd<0){status="Save failed";save_failed=true;return;}bool ok=true;size_t off=0;
  while(off<text.size()){auto n=write(fd,text.data()+off,text.size()-off);if(n<0&&errno==EINTR)continue;if(n<=0){ok=false;break;}off+=size_t(n);}
  if(ok&&fsync(fd))ok=false;if(close(fd))ok=false;
  if(ok&&rename(temp.c_str(),path.c_str()))ok=false;
  if(!ok){unlink(temp.c_str());status="Save failed";save_failed=true;return;}saved_on_disk=true;saved_text=text;modified=false;save_failed=false;status="Saved";
 }
 void key(const std::string&k,bool shift=false,bool ctrl=false){
  if(k=="Save"){save();return;}
  if(k=="SelectWord"){select_word();return;}if(k=="SelectAll"){if(document_active){anchor=0;cursor=text.size();selecting=true;}return;}
  if((k=="Backspace"||k=="Delete")&&erase_selection())return;
  bool motion=k=="ArrowLeft"||k=="ArrowRight"||k=="ArrowUp"||k=="ArrowDown"||k=="Home"||k=="End";
  if(motion&&!shift&&selecting&&(k=="ArrowLeft"||k=="ArrowRight")){auto range=selection();selecting=false;if(range.first!=range.second){cursor=k=="ArrowLeft"?range.first:range.second;anchor=cursor;return;}}
  if(motion&&shift&&!selecting){anchor=cursor;selecting=true;}
  if(k=="Backspace"&&cursor){text.erase(--cursor,1);dirty();}
  else if(k=="Delete"&&cursor<text.size()){text.erase(cursor,1);dirty();}
  else if(k=="ArrowLeft"&&cursor){--cursor;if(ctrl){while(cursor&& !word(text[cursor]))--cursor;while(cursor&&word(text[cursor-1]))--cursor;}}
  else if(k=="ArrowRight"&&cursor<text.size()){if(ctrl){while(cursor<text.size()&&word(text[cursor]))++cursor;while(cursor<text.size()&&!word(text[cursor]))++cursor;}else ++cursor;}
  else if(k=="Enter")insert("\n");else if(k=="Tab")insert("    ");
  else if(k=="Home"||k=="End"||k=="ArrowUp"||k=="ArrowDown"){
   auto ls=lines();auto [row,col]=position(ls);
   if(k=="Home")cursor=ls[row].start;else if(k=="End")cursor=ls[row].start+ls[row].length;
   else {if(k=="ArrowUp"&&row)row--;if(k=="ArrowDown"&&row+1<ls.size())row++;cursor=ls[row].start+std::min(col,ls[row].length);}
  }
  if(motion&&!shift){selecting=false;anchor=cursor;}
 }
 void event(const J&e){
  std::string type=e.value("type",std::string());
  if(kind=="editor"){
   if(type=="text")insert(e.at("text"));if(type=="key")key(e.at("key"),e.value("shift",false),e.value("ctrl",false));
   if(type=="click"){int x=e.at("x"),y=e.at("y");if(app_ui::inside(x,y,268,14,76,25)){document_active=false;save();}
    else if(app_ui::inside(x,y,16,56,328,144)){auto ls=lines();size_t row=std::min(ls.size()-1,scroll+size_t(std::max(0,y-58)/line_height));cursor=ls[row].start+std::min(ls[row].length,size_t(std::max(0,x-20)/cell_width));anchor=cursor;selecting=false;document_active=true;}}
  }else if(type=="click"){
   int x=e.at("x"),y=e.at("y");
   if(kind=="settings"){
    const unsigned splashes[4]={app_ui::library_style::splash,3,164,255},backgrounds[4]={app_ui::library_style::paper,36,73,84};
    for(int i=0;i<4;i++){if(app_ui::inside(x,y,146+i*46,62,38,30))splash=splashes[i];if(app_ui::inside(x,y,146+i*46,112,38,30))background=backgrounds[i];}
    if(app_ui::inside(x,y,16,159,210,28)){pointer=!pointer;apply_pointer=true;}
    if(app_ui::inside(x,y,268,201,76,25))apply_colors=true;
   }else if(app_ui::inside(x,y,250,14,94,25))stats.sample();
  }
 }
 void paint_save(Canvas&c)const{
  bool saved=saved_on_disk&&!modified&&!save_failed;unsigned fill=saved?app_ui::library_style::saved:app_ui::library_style::dirty;
  c.cut_rect(268,14,76,25,fill);c.centered(268,18,76,save_failed?"재시도":"저장",255,1,fill);
 }
 DamageRect update(Canvas&c){
  auto &f=editor_frame;
  bool status_only=kind=="editor"&&f.valid&&c.width==360&&c.height==240&&f.text==text&&f.cursor==cursor&&f.anchor==anchor&&f.scroll==scroll&&f.selecting==selecting&&f.background==background;
  if(status_only)paint_save(c);else c=render();
  if(kind=="editor")f={true,text,cursor,anchor,scroll,selecting,background};
  return status_only?DamageRect{268,14,76,25}:DamageRect{};
 }
 Canvas render(){
  Canvas c;unsigned bg=kind=="settings"?applied_background:background;c.clear(bg);unsigned rgb=source_color(bg);unsigned ink=(((rgb>>16)&255)*299+((rgb>>8)&255)*587+(rgb&255)*114)>140000?37:255;
  auto action=[&](int x,int y,int w,const std::string&s,bool selected=false){unsigned fill=selected?app_ui::library_style::accent:app_ui::library_style::soft;c.cut_rect(x,y,w,25,fill);c.centered(x,y+4,w,s,selected?255:37,1,fill);};
  if(kind=="editor"){c.target("save",268,14,76,25);c.target("document",16,56,328,144);}
  else if(kind=="settings"){for(int i=0;i<4;i++){c.target("splash"+std::to_string(i),146+i*46,62,38,30);c.target("background"+std::to_string(i),146+i*46,112,38,30);}c.target("pointer",16,159,210,28);c.target("apply",268,201,76,25);}
  else c.target("refresh",250,14,94,25);
  c.label(16,10,kind=="editor"?"메모":kind=="settings"?"설정":"대시보드",ink,2);
  if(kind=="editor"){
   paint_save(c);auto ls=lines();auto [row,col]=position(ls);
   if(row<scroll)scroll=row;if(row>=scroll+rows)scroll=row-rows+1;
   auto range=selection();for(size_t i=scroll;i<ls.size()&&i<scroll+rows;i++)for(size_t j=0;j<ls[i].length;j++){int x=20+int(j)*cell_width,y=58+int(i-scroll)*line_height;size_t at=ls[i].start+j;bool chosen=at>=range.first&&at<range.second;if(chosen)c.rect(x,y-1,cell_width,21,ink);c.document_char(x,y,text[at]=='\t'?' ':uint8_t(text[at]),chosen?bg:ink,chosen?ink:bg);}
   c.rect(20+int(col)*cell_width,57+int(row-scroll)*line_height,2,21,ink);
   auto pos=document_position();auto counter=std::to_string(pos.first)+"/"+std::to_string(pos.second);c.label(344-ui_text::width(counter),214,counter,bg==255?app_ui::library_style::muted:ink);
  }else if(kind=="settings"){
   c.label(16,69,"스플래시",ink);c.label(16,119,"배경",ink);
   const unsigned a[4]={app_ui::library_style::splash,3,164,255},b[4]={app_ui::library_style::paper,36,73,84};
   for(int i=0;i<4;i++){c.facet(146+i*46,62,30,a[i]);c.facet(146+i*46,112,30,b[i]);if(splash==a[i])c.rect(151+i*46,97,20,2,ink);if(background==b[i])c.rect(151+i*46,147,20,2,ink);}
   action(16,159,210,pointer?"포인터 켜짐":"포인터 꺼짐",pointer);action(268,201,76,"적용");
  }else{
   action(250,14,94,"갱신");c.label(16,61,"가동 시간",ink);c.label(16,81,std::to_string(stats.uptime)+"초",ink);
   c.label(16,112,"CPU",ink);c.label(16,132,stats.cpu_percent<0?"측정 중":std::to_string(stats.cpu_percent)+"%",ink);
   c.label(16,163,"사용 가능한 메모리",ink);c.label(16,183,std::to_string(stats.available_kib/1024)+" / "+std::to_string(stats.total_kib/1024)+" MiB",ink);
   c.rect(16,212,328,8,182);if(stats.total_kib)c.rect(16,212,int(328*std::min(stats.available_kib,stats.total_kib)/stats.total_kib),8,151);
  }
  return c;
 }
};
}
