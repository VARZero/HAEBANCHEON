"""Home launches inherit Home's position; direct apps follow the gaze."""
import json,mmap,os,shlex,subprocess,sys,tempfile,time
from pathlib import Path
from example_test_support import Control,until
wm,apps=map(os.path.abspath,sys.argv[1:3]);legacy='--legacy' in sys.argv
with tempfile.TemporaryDirectory() as folder:
 path=folder+'/wm';catalog=Path(folder)/'apps.json';log=Path(folder)/'home.log'
 invalid=Path(folder)/'bad.txt';invalid.write_bytes(b'\xff');marker=Path(folder)/'attempted'
 entries=[]
 for id,command in [('settings',['@examples','settings']),('broken',['/absent/boayo-command']),('bad-init',['/bin/sh','-c',f'printf ready > {shlex.quote(str(marker))}; exec {shlex.quote(apps)} editor --file {shlex.quote(str(invalid))}'])]:
  entries.append(dict(id=id,title=id,command=command,color=219,icon16=['0000']*16))
 catalog.write_text(json.dumps(dict(version=1,apps=entries)))
 env={**os.environ,'BOAYO_SOCKET':path,'BOAYO_APPS':str(catalog),'TRIANGLE_EXAMPLES_BIN':apps}
 server=subprocess.Popen([wm,'--mock'],env=env,stdout=subprocess.PIPE,text=True)
 assert server.stdout.readline().startswith('TRIANGLE_BOAYO_READY')
 ctl=Control(path+'.control');raw=Control(path);home=None;mapping=None
 try:
  ctl.call('view_set',dict(yaw=18.25,pitch=-7.5))
  with log.open('w') as output:home=subprocess.Popen([apps,'launcher'],env=env,stdout=output,stderr=output)
  until(lambda:'EXAMPLE_READY' in log.read_text())
  def windows():return ctl.call('get_state')['windows']
  def launcher():return next(w for w in windows() if w['title']=='BoAYO launcher')
  hid=launcher()['window_id'];assert launcher()['mapped']
  # Exec failure and failure before constructing a window must leave Home up.
  ctl.call('input_nav',dict(key='ArrowRight'));ctl.call('input_nav',dict(key='Enter'))
  until(lambda:'launch failed' in log.read_text());assert launcher()['mapped'] and len(windows())==1
  ctl.call('input_nav',dict(key='ArrowRight'));ctl.call('input_nav',dict(key='Enter'));until(marker.exists)
  until(lambda:not Path(f'/proc/{home.pid}/task/{home.pid}/children').read_text().strip())
  assert launcher()['mapped'] and len(windows())==1
  # Change the gaze without moving Home first, then activate an icon by keyboard.
  for yaw,pitch in [(31.5,6.25),(-22.5,11.25)]:
   ctl.call('input_nav',dict(key='Home'))
   origin=launcher();center=(origin['azimuth'],origin['elevation'])
   ctl.call('view_set',dict(yaw=yaw,pitch=pitch))
   before={w['window_id'] for w in windows()}
   ctl.call('input_nav',dict(key='Enter'))
   def ready():
    new=[w for w in windows() if w['window_id'] not in before]
    return new if new and new[0]['phase']=='content' and not launcher()['mapped'] else None
   child=until(ready)[0]
   assert center!=(yaw,pitch)
   assert (child['azimuth'],child['elevation'])==center,child
   assert ctl.call('get_state')['focused_window']==child['window_id']
   assert home.poll() is None and launcher()['window_id']==hid
   ctl.call('input_nav',dict(key='Home'));assert launcher()['mapped']
   assert (launcher()['azimuth'],launcher()['elevation'])==(yaw,pitch)
  if not legacy:
   ctl.call('view_set',dict(yaw=8.25,pitch=2.5))
   created=raw.do('create_window',dict(title='direct app',surface_width=32,surface_height=32))
   assert (created['azimuth'],created['elevation'])==(8.25,2.5)
   assert launcher()['mapped'],'creation alone must not dismiss Home'
   info=raw.call('create_surface',dict(window_id=created['window_id'],format='RGB332'))
   fd=os.open(info['path'],os.O_RDWR);mapping=mmap.mmap(fd,info['slot_bytes']*2);os.close(fd);mapping[:1024]=b'\xff'*1024
   # A Home press during loading takes precedence over this background commit.
   ctl.call('input_nav',dict(key='Home'))
   raw.do('commit_surface',dict(window_id=created['window_id'],slot=0,sequence=1,damage=[[0,0,32,32]]))
   assert launcher()['mapped'] and ctl.call('get_state')['focused_window']==hid
   override=raw.do('create_window',dict(title='atomic view placement',azimuth=0,elevation=0,at_view_center=True))
   assert (override['azimuth'],override['elevation'])==(8.25,2.5)
  print('PASS_HOME_ACTIVATION'+('_LEGACY_WM' if legacy else '')+': Home-centered child, direct gaze placement, ready-only Home dismissal, Home reuse, failed launch kept visible, explicit and atomic placement')
 finally:
  if mapping is not None:mapping.close()
  for w in list(windows()):
   if w['title']!='BoAYO launcher':ctl.do('destroy_window',dict(window_id=w['window_id']))
  if home and home.poll() is None:home.terminate();home.wait(timeout=10)
  raw.close();ctl.call('shutdown');ctl.close();assert server.wait(timeout=10)==0
