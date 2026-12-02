#ifndef BOAYO_H
#define BOAYO_H
#include <stddef.h>
#include <stdint.h>
#if defined(__GNUC__)
#define BOAYO_API __attribute__((visibility("default")))
#else
#define BOAYO_API
#endif
#ifdef __cplusplus
extern "C" {
#endif
#define BOAYO_ABI_VERSION 1
#define BOAYO_DEG(n) ((n) * 4)
typedef struct boayo_window boayo_window;
typedef struct boayo_canvas boayo_canvas;
typedef struct { int32_t x,y,w,h; } boayo_rect;
typedef struct {
 uint32_t struct_size;
 const char *title, *socket_path;
 uint32_t width,height,background,splash;
 int32_t yaw_q2,pitch_q2,width_q2,height_q2,padding_q2;
 uint32_t at_view_center;
} boayo_options;
typedef struct {
 uint64_t generation,sequence,copied_bytes;
 uint32_t changed;
} boayo_receipt;
enum boayo_event_kind { BOAYO_EVENT_FOCUS=1, BOAYO_EVENT_CLICK=2,
 BOAYO_EVENT_TEXT=3, BOAYO_EVENT_KEY=4, BOAYO_EVENT_CLOSED=5 };
typedef struct {
 uint32_t kind,window_id;
 int32_t x,y;
 uint32_t shift,ctrl;
 char target[65],text[1025],key[32];
} boayo_event;
/* All objects belong to one thread. Errors: NULL or -1; details are thread-local.
 * A window owns its canvas; that borrowed pointer expires at window_close.
 * present(wait=0) waits for buffer acceptance, not physical display completion. */
BOAYO_API const char *boayo_version(void);
BOAYO_API uint32_t boayo_abi_version(void);
BOAYO_API const char *boayo_last_error(void);
BOAYO_API void boayo_options_init(boayo_options *options);
BOAYO_API boayo_window *boayo_window_open(const boayo_options *options);
BOAYO_API void boayo_window_close(boayo_window *window);
BOAYO_API int boayo_window_id(boayo_window *window);
BOAYO_API boayo_canvas *boayo_window_canvas(boayo_window *window);
BOAYO_API int boayo_window_present(boayo_window *window,int wait,boayo_receipt *receipt);
BOAYO_API int boayo_window_wait(boayo_window *window,uint64_t generation);
BOAYO_API int boayo_window_events(boayo_window *window,uint32_t timeout_ms,boayo_event *events,uint32_t capacity);
BOAYO_API int boayo_window_colors(boayo_window *window,uint32_t background,uint32_t splash);
BOAYO_API int boayo_window_move(boayo_window *window,int32_t yaw_q2,int32_t pitch_q2,int wait);
BOAYO_API int boayo_window_resize(boayo_window *window,int32_t width_q2,int32_t height_q2,int wait);
BOAYO_API int boayo_window_mapped(boayo_window *window,int mapped,int wait);
BOAYO_API int boayo_window_raise(boayo_window *window,int wait);
/* WM decides placement/activation. app_id names an entry in the WM catalog. */
BOAYO_API int boayo_window_activate(boayo_window *window,int wait);
BOAYO_API int boayo_window_launch(boayo_window *origin,const char *app_id,uint64_t *launch_id);
/* Independent canvases need no running WM. */
BOAYO_API boayo_canvas *boayo_canvas_create(uint32_t width,uint32_t height);
BOAYO_API void boayo_canvas_destroy(boayo_canvas *canvas);
BOAYO_API int boayo_canvas_clear(boayo_canvas *canvas,uint32_t color);
BOAYO_API int boayo_canvas_rect(boayo_canvas *canvas,boayo_rect rect,uint32_t color);
BOAYO_API int boayo_canvas_text(boayo_canvas *canvas,int32_t x,int32_t y,const char *utf8,uint32_t color,uint32_t scale,uint32_t paper);
BOAYO_API int boayo_canvas_button(boayo_canvas *canvas,const char *id,boayo_rect rect,const char *label,uint32_t paper,uint32_t ink,int enabled);
BOAYO_API int boayo_canvas_target(boayo_canvas *canvas,const char *id,boayo_rect rect,int enabled);
BOAYO_API int boayo_canvas_remove_target(boayo_canvas *canvas,const char *id);
/* Blit source starts at the first pixel of rect; stride >= rect.w. */
BOAYO_API int boayo_canvas_blit(boayo_canvas *canvas,boayo_rect rect,const uint8_t *source,size_t length,size_t stride);
BOAYO_API uint8_t *boayo_canvas_pixels(boayo_canvas *canvas);
BOAYO_API int boayo_canvas_damage(boayo_canvas *canvas,boayo_rect rect);
BOAYO_API int boayo_canvas_save_ppm(boayo_canvas *canvas,const char *path);
/* Maps RGB888 to the actual output palette (including its neutral ramp). */
BOAYO_API uint32_t boayo_color(uint32_t red,uint32_t green,uint32_t blue);
BOAYO_API int boayo_text_width(const char *utf8,uint32_t scale);
#ifdef __cplusplus
}
#endif
#endif
