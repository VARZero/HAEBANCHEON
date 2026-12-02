 // Window policy belongs to the service. No SDK token or environment hint is
 // required: SO_PEERCRED and the process group assigned at spawn bind clients.
 struct Launch {
  uint64_t id=0,epoch=0;pid_t pid=-1;int origin=0,window=0,exit_code=0;
  double yaw=0,pitch=0;bool reaped=false;std::string app,state="starting",error;
 };
 std::map<uint64_t,Launch> launches;
 uint64_t next_launch=1,activation_epoch=0;
 std::string last_launch_error;
 J catalog(){
  const char*path=getenv("BOAYO_APPS");if(!path)path="/etc/boayo/apps.json";
  std::ifstream file(path,std::ios::binary);require(bool(file),"cannot open WM app catalog");
  std::string bytes(65537,'\0');file.read(bytes.data(),bytes.size());bytes.resize(size_t(file.gcount()));
  require(bytes.size()<=65536,"app catalog exceeds 64 KiB");auto root=J::parse(bytes);
  require(root.at("version")==1&&root.at("apps").is_array()&&root.at("apps").size()<=24,"catalog version / app limit");
  std::set<std::string> ids;
  for(const auto&entry:root.at("apps")){
   auto id=entry.at("id").get<std::string>();require(!id.empty()&&id.size()<=32&&id.find('\0')==std::string::npos&&ids.insert(id).second,"invalid or duplicate app id");
   const auto&argv=entry.at("command");require(argv.is_array()&&!argv.empty()&&argv.size()<=32,"command must be an argument array");size_t total=0;
   for(const auto&arg:argv){auto s=arg.get<std::string>();total+=s.size();require(s.size()<=1024&&s.find('\0')==std::string::npos&&total<=8192,"command argument limit");}
   auto executable=argv.at(0).get<std::string>();require(executable=="@examples"||(!executable.empty()&&executable[0]=='/'),"use @examples or an absolute executable path");
  }
  return root;
 }
 J launch_description(const Launch&l){return json_object("launch_id",l.id,"app_id",l.app,"pid",l.pid,"origin_window",l.origin,"window_id",l.window,"state",l.state,"error",l.error,"exit_code",l.exit_code);}
 void reap_launches(){
  for(auto&[id,l]:launches)if(!l.reaped){
   int status=0;auto done=waitpid(l.pid,&status,WNOHANG);
   if(done==l.pid){l.reaped=true;l.exit_code=WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);
    if(l.window==0&&l.state!="closed"&&l.state!="failed"&&kill(-l.pid,0)<0&&errno==ESRCH){l.state="failed";l.error="application exited before creating a window";last_launch_error=l.error;}
   }
  }
 }
 uint64_t peer_launch(const Peer&p){
  if(p.pid<=0)return 0;pid_t group=getpgid(p.pid);if(group<0)return 0;
  for(auto&[id,l]:launches)if(l.pid==group)return id;
  return 0;
 }
 J launch_app(Peer&p,const J&a){
  auto&r=owned(p,a);int origin=a.at("window_id");auto&w=engine->windows.at(origin);
  require(w.visible&&w.has_content&&!w.shell_pending,"launch origin is not ready");
  auto app=a.at("app_id").get<std::string>();auto list=catalog();std::vector<std::string> args;
  for(const auto&entry:list.at("apps"))if(entry.at("id")==app)args=entry.at("command").get<std::vector<std::string>>();
  require(!args.empty(),"application not registered in WM catalog");
  reap_launches();
  for(auto it=launches.begin();launches.size()>=64&&it!=launches.end();){
   auto&l=it->second;if(l.reaped&&(!l.window||!records.count(l.window))&&kill(-l.pid,0)<0&&errno==ESRCH)it=launches.erase(it);else ++it;
  }
  require(launches.size()<64,"launch context limit");
  if(args[0]=="@examples"){const char*binary=getenv("TRIANGLE_EXAMPLES_BIN");args[0]=binary?binary:"/usr/bin/triangle-examples";}
  std::vector<char*> argv;for(auto&s:args)argv.push_back(s.data());argv.push_back(nullptr);
  std::vector<std::string> environment;
  for(char**e=::environ;*e;++e){std::string s=*e;if(s.rfind("BOAYO_LAUNCH_HOME=",0)&&s.rfind("BOAYO_SOCKET=",0))environment.push_back(std::move(s));}
  environment.push_back("BOAYO_SOCKET="+path);std::vector<char*> envp;for(auto&s:environment)envp.push_back(s.data());envp.push_back(nullptr);
  posix_spawn_file_actions_t files;require(posix_spawn_file_actions_init(&files)==0,"launch file actions");
  int rc=posix_spawn_file_actions_addopen(&files,0,"/dev/null",O_RDONLY,0);
  if(!rc)rc=posix_spawn_file_actions_addopen(&files,1,"/tmp/triangle-launcher-apps.log",O_WRONLY|O_CREAT|O_APPEND|O_NOFOLLOW,0600);
  if(!rc)rc=posix_spawn_file_actions_adddup2(&files,1,2);
  posix_spawnattr_t attributes;int attr_rc=posix_spawnattr_init(&attributes);
  if(!rc)rc=attr_rc;
  if(!rc)rc=posix_spawnattr_setpgroup(&attributes,0);
  if(!rc)rc=posix_spawnattr_setflags(&attributes,POSIX_SPAWN_SETPGROUP);
  Launch l;l.id=next_launch++;l.epoch=activation_epoch+1;l.app=app;l.origin=origin;l.yaw=w.yaw;l.pitch=w.pitch;
  if(!rc)rc=posix_spawn(&l.pid,args[0].c_str(),&files,&attributes,argv.data(),envp.data());
  posix_spawn_file_actions_destroy(&files);if(!attr_rc)posix_spawnattr_destroy(&attributes);
  require(rc==0,std::string("launch failed: ")+strerror(rc));
  // Restore application priority instead of inheriting the WM's nice -10.
  setpriority(PRIO_PROCESS,l.pid,10);
  activation_epoch=l.epoch;auto id=l.id;launches.emplace(id,std::move(l));last_launch_error.clear();return launch_description(launches.at(id));
 }
 bool home_click(int id,const J&event){
  if(!records.at(id).home||event.value("type",std::string())!="click")return false;
  int x=event.at("x"),y=event.at("y");
  for(const auto&t:focus_targets[id])if(x>=t.x&&x<t.x+t.w&&y>=t.y&&y<t.y+t.h&&t.id.rfind("app:",0)==0){
   try{launch_app(peers.at(records.at(id).owner),json_object("window_id",id,"app_id",t.id.substr(4)));}
   catch(const std::exception&e){last_launch_error=e.what();}
   return true; // Also stops old Home binaries from forking a second copy.
  }
  return false;
 }
 void place_application(Peer&p,const J&a,Window&w,Record&r){
  auto mode=a.value("placement",std::string("default"));
  require(mode=="default"||mode=="absolute"||mode=="view","invalid placement policy");
  // Legacy explicit coordinates remain explicit. Old SDK default requests use
  // at_view_center=true; their cached view coordinates never override context.
  bool absolute=mode=="absolute"||(!a.contains("placement")&&!a.value("at_view_center",false)&&(a.contains("azimuth")||a.contains("elevation")));
  auto launch=peer_launch(p);Launch*context=launch?&launches.at(launch):nullptr;
  bool primary=context&&!context->window;
  if(context){r.launch_id=launch;r.activation_epoch=context->epoch;}
  else r.activation_epoch=activation_epoch+1;
  if(!absolute){w.yaw=yaw;w.pitch=pitch;if(primary&&mode!="view"){w.yaw=context->yaw;w.pitch=context->pitch;}}
  else{w.yaw=a.value("azimuth",0.);w.pitch=a.value("elevation",0.);}
 }
 J activate(Peer&p,const J&a){
  auto&r=owned(p,a);int id=a.at("window_id");
  if(r.home){navigation_key(json_object("key","Home"));return description(id);}
  if(engine->move_marker.active)cancel_input();
  auto&w=engine->windows.at(id);r.activation_epoch=++activation_epoch;r.activation_pending=true;
  bool visible=w.visible;w.visible=true;focused=id;raise_gaze_window(id);
  if(!visible||w.has_content)changed();
  if(!focus_targets[id].empty())select_target(id,focus_targets[id].front().id);
  return description(id);
 }
 std::map<int,bool> prepare_home_handoff(bool shells){
  std::map<int,bool> hidden;if(shells)return hidden;
  auto it=records.find(focused);if(it==records.end())return hidden;
  const auto&r=it->second;const auto&w=engine->windows.at(focused);
  if(r.home||!r.activation_pending||r.activation_epoch!=activation_epoch||!w.has_content||!w.visible)return hidden;
  for(auto&[id,home]:records)if(home.home){auto&hw=engine->windows.at(id);hidden[id]=hw.visible;hw.visible=false;}
  return hidden;
 }
 void rollback_home_handoff(const std::map<int,bool>&hidden){for(auto [id,visible]:hidden)engine->windows.at(id).visible=visible;}
 void finish_activations(){
  for(auto&[id,r]:records){const auto&w=engine->windows.at(id);
   if(r.activation_pending&&w.has_content&&!w.shell_pending&&!w.splash_pending&&!r.pending.commits){
    r.activation_pending=false;r.activated=r.activation_epoch==activation_epoch&&focused==id;
    if(r.launch_id){auto&l=launches.at(r.launch_id);if(l.window==id)l.state=r.activated?"active":"ready-background";}
   }
  }
 }
