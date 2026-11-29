#include <boayo.hpp>
#include <iostream>
#include <string>
int main(){try{
 boayo::Window window("C++ 카운터");auto canvas=window.canvas();int count=0;
 canvas.clear();canvas.text(24,24,"버튼을 눌러보세요");
 canvas.button("add",{24,164,144,48},"더하기");canvas.button("reset",{184,164,152,48},"초기화");
 auto draw=[&]{canvas.rect({24,82,312,56},255);canvas.text(24,90,std::to_string(count).c_str(),37,2,255);};
 draw();window.present(true);std::cout<<"READY window="<<window.id()<<std::endl;
 for(;;){for(auto&e:window.events()){
  if(e.kind==BOAYO_EVENT_CLOSED)return 0;
  if(e.kind==BOAYO_EVENT_CLICK){if(std::string(e.target)=="add")count=count<999999?count+1:0;else if(std::string(e.target)=="reset")count=0;else continue;draw();std::cout<<"COUNT "<<count<<std::endl;}
 }window.present();}
}catch(const std::exception&e){std::cerr<<e.what()<<std::endl;return 1;}}
