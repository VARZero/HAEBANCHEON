#include <boayo.h>
#include <stdio.h>
#include <string.h>
static int draw_count(boayo_canvas*c,int count){
 char text[40];snprintf(text,sizeof(text),"%d",count);
 return boayo_canvas_rect(c,(boayo_rect){24,82,312,56},255)<0?-1:
        boayo_canvas_text(c,24,90,text,37,2,255);
}
int main(void){
 boayo_options options;boayo_options_init(&options);options.title="C 카운터";
 /* S/B are app settings; creation shows S, first present shows B + content. */
 options.splash=41;options.background=255;
 boayo_window*w=boayo_window_open(&options);if(!w)goto fail;
 boayo_canvas*c=boayo_window_canvas(w);int count=0;boayo_receipt receipt;
 if(boayo_canvas_clear(c,255)<0||boayo_canvas_text(c,24,24,"버튼을 눌러보세요",37,1,255)<0||
    boayo_canvas_button(c,"add",(boayo_rect){24,164,144,48},"더하기",219,37,1)<0||
    boayo_canvas_button(c,"reset",(boayo_rect){184,164,152,48},"초기화",219,37,1)<0||
    draw_count(c,count)<0||boayo_window_present(w,1,&receipt)<0)goto close_fail;
 printf("READY window=%d bytes=%llu\n",boayo_window_id(w),(unsigned long long)receipt.copied_bytes);fflush(stdout);
 for(;;){
  boayo_event events[32];int n=boayo_window_events(w,1000,events,32);if(n<0)goto close_fail;
  for(int i=0;i<n;i++){
   if(events[i].kind==BOAYO_EVENT_CLOSED){boayo_window_close(w);return 0;}
   if(events[i].kind==BOAYO_EVENT_CLICK){
    if(!strcmp(events[i].target,"add"))count=count<999999?count+1:0;
    else if(!strcmp(events[i].target,"reset"))count=0;else continue;
    if(draw_count(c,count)<0)goto close_fail;
    printf("COUNT %d\n",count);fflush(stdout);
   }
  }
  if(boayo_window_present(w,0,&receipt)<0)goto close_fail;
 }
close_fail: fprintf(stderr,"%s\n",boayo_last_error());boayo_window_close(w);return 1;
fail: fprintf(stderr,"%s\n",boayo_last_error());return 1;
}
