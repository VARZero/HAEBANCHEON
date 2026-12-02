#pragma once
#include "boayo.h"
#include <stdexcept>
#include <vector>
namespace boayo {
inline void check(int rc){if(rc<0)throw std::runtime_error(boayo_last_error());}
class Canvas {
 boayo_canvas*handle_;
public:
 explicit Canvas(boayo_canvas*p):handle_(p){}
 void clear(unsigned color=255){check(boayo_canvas_clear(handle_,color));}
 void rect(boayo_rect r,unsigned color){check(boayo_canvas_rect(handle_,r,color));}
 void text(int x,int y,const char*s,unsigned ink=37,unsigned scale=1,unsigned paper=256){check(boayo_canvas_text(handle_,x,y,s,ink,scale,paper));}
 void button(const char*id,boayo_rect r,const char*label,unsigned paper=219,unsigned ink=37,bool enabled=true){check(boayo_canvas_button(handle_,id,r,label,paper,ink,enabled));}
 void target(const char*id,boayo_rect r,bool enabled=true){check(boayo_canvas_target(handle_,id,r,enabled));}
 boayo_canvas*native_handle(){return handle_;}
};
class Window {
 boayo_window*handle_;
public:
 explicit Window(const boayo_options&o):handle_(boayo_window_open(&o)){if(!handle_)throw std::runtime_error(boayo_last_error());}
 explicit Window(const char*title):Window([&]{boayo_options o;boayo_options_init(&o);o.title=title;return o;}()){}
 ~Window(){boayo_window_close(handle_);}
 Window(const Window&)=delete;Window&operator=(const Window&)=delete;
 Canvas canvas(){return Canvas(boayo_window_canvas(handle_));}
 int id(){return boayo_window_id(handle_);}
 boayo_receipt present(bool wait=false){boayo_receipt r{};check(boayo_window_present(handle_,wait,&r));return r;}
 void wait(uint64_t generation){check(boayo_window_wait(handle_,generation));}
 std::vector<boayo_event> events(unsigned timeout=1000){std::vector<boayo_event> e(128);int n=boayo_window_events(handle_,timeout,e.data(),e.size());check(n);e.resize(n);return e;}
 void colors(unsigned b,unsigned s){check(boayo_window_colors(handle_,b,s));}
 void move(int yaw_q2,int pitch_q2,bool wait=false){check(boayo_window_move(handle_,yaw_q2,pitch_q2,wait));}
 void resize(int width_q2,int height_q2,bool wait=false){check(boayo_window_resize(handle_,width_q2,height_q2,wait));}
 void mapped(bool visible,bool wait=false){check(boayo_window_mapped(handle_,visible,wait));}
 void raise(bool wait=false){check(boayo_window_raise(handle_,wait));}
 void activate(bool wait=false){check(boayo_window_activate(handle_,wait));}
 uint64_t launch(const char*app_id){uint64_t id=0;check(boayo_window_launch(handle_,app_id,&id));return id;}
};
}
