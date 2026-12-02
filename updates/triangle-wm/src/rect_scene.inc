 void window_shape(const std::string&shape){
  require(shape=="tile"||shape=="rect","window shape must be tile or rect");
  bool enabled=shape=="rect";if(enabled==rect_windows)return;
  require(!move_marker.active,"finish the pointer gesture before changing window shape");
  rect_windows=enabled;rect_tiles.clear();planned_owner.fill(0);
  for(auto&[id,w]:windows)w.plan_ready=false;
  for(auto&v:versions)v.fill(0);presented.fill(0);ui_stamps={};
  ui_dirty=ui_mask_dirty=ui_layout_dirty=true;
 }
 int visual_owner(unsigned tile,const V&ray)const{
  if(tile>=tiles)return 0;if(!rect_windows)return planned_owner[tile];
  for(auto it=order.rbegin();it!=order.rend();++it){
   const auto&w=windows.at(*it);if(!w.visible)continue;
   if(!w.has_content||w.shell_pending){
    if(std::binary_search(w.footprint.begin(),w.footprint.end(),tile))return *it;
   }else{
    const auto&t=w.transform;auto z=dot(ray,t.ax[0]);if(z<=0)continue;
    if(std::abs(dot(ray,t.ax[1]))*2<=z*t.tx&&std::abs(dot(ray,t.ax[2]))*2<=z*t.ty)return *it;
   }
  }
  return 0;
 }
 void rectangular_scene(Words&next,bool hide_resize){
  std::map<unsigned,RectTile> desired;planned_owner.fill(0);
  // Keep the established external-control placement. Ready scene pixels use
  // the exact content rectangle; the padded tile footprint is only the splash.
  for(int id:order){auto&w=windows.at(id);if(!w.visible||(hide_resize&&id==move_marker.window))continue;
   for(unsigned t:w.footprint)planned_owner[t]=id;
   if(w.has_content&&!w.shell_pending){
    prepare(w);
    for(auto&[t,p]:w.plan){auto&tile=desired[t];
     if(p.whole){tile.seed=-1;tile.layers.clear();}
     tile.layers.push_back({id,p.version});
    }
   }else for(unsigned t:w.footprint){auto&tile=desired[t];tile.seed=int(w.splash_pending?w.splash_color:w.color);tile.layers.clear();}
  }
  for(auto&[t,tile]:desired){
   if(!touched_flag[t]){scratch_touched.push_back(t);touched_flag[t]=1;}
   scratch_visible.push_back(t);
   auto previous=rect_tiles.find(t);
   tile.version=previous!=rect_tiles.end()&&tile.same(previous->second)?previous->second.version:++serial;
   planned_version[t]=tile.layers.empty()?0:tile.version;
   next[256+t]=tile.seed<0?UINT32_MAX:colors.at(unsigned(tile.seed))*1024;
  }
  rect_tiles.swap(desired);
 }
