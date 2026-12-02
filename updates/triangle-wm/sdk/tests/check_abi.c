#include <boayo.h>
#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
int main(void){
 assert(boayo_abi_version()==1);
 assert(boayo_window_activate(NULL,0)==-1);
 uint64_t launch_id=0;assert(boayo_window_launch(NULL,"app",&launch_id)==-1);
 boayo_options o;boayo_options_init(&o);assert(o.struct_size==sizeof(o)&&o.width==360&&o.width_q2==112);
 o.struct_size=0;assert(!boayo_window_open(&o)&&strstr(boayo_last_error(),"ABI"));
 assert(!boayo_canvas_create(0,240));assert(!boayo_canvas_create(1025,240));
 boayo_canvas*c=boayo_canvas_create(64,64);assert(c);
 uint8_t*p=boayo_canvas_pixels(c);for(int i=0;i<4096;i++)assert(p[i]==255);
 assert(boayo_canvas_rect(c,(boayo_rect){INT_MAX,INT_MAX,INT_MAX,INT_MAX},46)==0);
 assert(boayo_canvas_rect(c,(boayo_rect){INT_MIN,INT_MIN,INT_MAX,INT_MAX},46)==0);
 assert(boayo_canvas_rect(c,(boayo_rect){-2,-2,4,4},46)==0);
 assert(p[0]==46&&p[1]==46&&p[64]==46&&p[2]==255);
 assert(boayo_canvas_rect(c,(boayo_rect){0,0,1,1},256)==-1);
 assert(boayo_canvas_text(c,0,0,"\xc0\xaf",37,1,255)==-1);
 assert(boayo_canvas_text(c,0,0,"가독성",37,1,255)==0);
 assert(boayo_text_width("한글",1)==32&&boayo_text_width("W",1)==15);
 assert(boayo_text_width("a\nb",1)==-1);
 assert(boayo_canvas_damage(c,(boayo_rect){63,63,2,2})==-1);
 uint8_t bytes[64];memset(bytes,45,sizeof(bytes));
 assert(boayo_canvas_blit(c,(boayo_rect){0,0,8,8},bytes,63,8)==-1);
 assert(boayo_canvas_blit(c,(boayo_rect){0,0,8,8},bytes,64,8)==0&&p[7*64+7]==45);
 for(int i=0;i<140;i++)assert(boayo_canvas_target(c,"same",(boayo_rect){0,0,10,10},1)==0);
 assert(boayo_canvas_target(c,"$close",(boayo_rect){0,0,10,10},1)==-1);
 assert(boayo_canvas_save_ppm(c,"/nonexistent/boayo.ppm")==-1);
 boayo_canvas_destroy(c);
 assert(boayo_window_present(NULL,0,NULL)==-1);
 puts("PASS_SDK_C_ABI integer-bounds UTF8 palette blit validation lifetime");
 return 0;
}
