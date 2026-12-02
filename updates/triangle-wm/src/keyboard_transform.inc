 struct KeyboardTransform {bool active=false;int window=0,kind=0,x=0,y=0;};
 KeyboardTransform keyboard_transform;
 static int keyboard_control_kind(const std::string&target){return target=="$close"?1:target=="$move"?2:target=="$resize"?3:0;}
 J keyboard_transform_status()const{return json_object("active",keyboard_transform.active,"window_id",keyboard_transform.window,"mode",keyboard_transform.active?(keyboard_transform.kind==2?"move":"resize"):"none","step_pixels",24);}
 J begin_keyboard_transform(int id,int kind){
  auto control=std::find_if(engine->ui_controls.begin(),engine->ui_controls.end(),[&](const auto&c){return c.window==id&&c.kind==kind;});
  require(control!=engine->ui_controls.end(),"window control is not visible");
  auto&w=engine->windows.at(id);Capture next{};next.id=id;next.kind=kind;next.x=control->x;next.y=control->y;
  next.yaw=w.yaw;next.pitch=w.pitch;next.width=w.width;next.height=w.height;
  next.press_ray=engine->ui_ray(next.x,next.y);auto center=w.transform.ax[0];auto depth=dot(center,engine->view_axes[0]);
  require(depth>0,"window center behind view");next.center_plane=center*(1/depth);next.target_ray=next.center_plane;
  capture=next;keyboard_transform={true,id,kind,next.x,next.y};last_input_us=microseconds_now();
  auto tile=kind==2?engine->ui_pick_ray(center):control->tile;
  engine->marker_begin(id,kind,tile,w.splash_color);if(kind==3)engine->marker_resize(w,true);
  changed(false,false);auto result=navigation_status();result["accepted"]=true;return result;
 }
 J keyboard_transform_key(const std::string&key){
  last_input_us=microseconds_now();
  require(records.count(keyboard_transform.window),"window closed during keyboard operation");
  if(key=="Enter"){
   int id=keyboard_transform.window;auto proposed=proposal(keyboard_transform.x,keyboard_transform.y);Engine::validate(proposed);
   auto&w=engine->windows.at(id);bool different=w.yaw!=proposed.yaw||w.pitch!=proposed.pitch||w.width!=proposed.width||w.height!=proposed.height;
   uint64_t ticket=0;
   if(different){queue_transform(id,std::move(proposed));ticket=++transform_ticket;transform_error.clear();}
   else engine->marker_cancel();
   keyboard_transform={};capture={};changed(different,different);
   auto result=navigation_status();result["accepted"]=true;result["commit_generation"]=generation;
   if(ticket)result["transform_ticket"]=ticket;return result;
  }
  int dx=key=="ArrowRight"?24:key=="ArrowLeft"?-24:0,dy=key=="ArrowDown"?24:key=="ArrowUp"?-24:0;
  int x=keyboard_transform.x+dx,y=keyboard_transform.y+dy;require(std::abs(x)<=32768&&std::abs(y)<=32768,"keyboard operation limit");
  bool redraw=false;
  if(keyboard_transform.kind==2){capture.target_ray=capture.center_plane+(engine->ui_ray(x,y)-capture.press_ray);redraw=engine->marker_update(engine->ui_pick_ray(capture.target_ray));}
  else{auto target=proposal(x,y);Engine::validate(target);redraw=engine->marker_resize(target);}
  keyboard_transform.x=x;keyboard_transform.y=y;
  if(redraw){engine->ui_mask_dirty=true;changed(false,false);}
  auto result=navigation_status();result["accepted"]=true;return result;
 }
