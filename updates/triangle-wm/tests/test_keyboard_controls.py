"""Real WM: external-control navigation and WM-owned preview/commit/cancel."""
import json,mmap,os,subprocess,sys,tempfile
from pathlib import Path
from example_test_support import Control,until

with tempfile.TemporaryDirectory() as tmp:
 env={**os.environ,'BOAYO_SOCKET':tmp+'/wm'}
 log=open(tmp+'/wm.log','w+');wm=subprocess.Popen([os.path.abspath(sys.argv[1]),'--mock'],env=env,stdout=log,stderr=log)
 until(lambda:Path(tmp+'/wm.control').exists());ctl=Control(tmp+'/wm.control');app=Control(tmp+'/wm');maps=[]
 def nav(key,**args):
  r=ctl.call('input_nav',dict(key=key,**args));assert r.get('accepted'),r;return r
 def state():return ctl.call('get_state')
 def window():return next(w for w in state()['windows'] if w['window_id']==wid)
 def status():return ctl.call('navigation_status')
 def ready():ctl.call('wait_present',dict(generation=state()['generation']))
 def create(title):
  r=app.do('create_window',dict(title=title,surface_width=100,surface_height=100,width_deg=28,height_deg=20,padding_deg=3));id=r['window_id']
  s=app.call('create_surface',dict(window_id=id,format='RGB332'));fd=os.open(s['path'],os.O_RDWR);p=mmap.mmap(fd,s['slot_bytes']*2);os.close(fd);maps.append(p);p[:10000]=b'\xff'*10000
  app.do('commit_surface',dict(window_id=id,sequence=1,slot=0,damage=[[0,0,100,100]]));return id
 try:
  hid=create('BoAYO launcher');app.call('set_focusables',dict(window_id=hid,targets=[dict(id='home',x=0,y=0,w=20,h=20)]))
  wid=create('Keyboard controls');targets=[dict(id=id,x=x,y=y,w=20,h=20) for id,x,y in [('a',5,5),('b',65,5),('c',5,65),('d',65,65)]]
  app.call('set_focusables',dict(window_id=wid,targets=targets));assert status()['target']=='a'
  app.call('set_focusables',dict(window_id=wid,targets=[dict(id='save',x=70,y=5,w=20,h=20),dict(id='body',x=5,y=35,w=90,h=60)]))
  nav('ArrowDown');assert status()['target']=='body';nav('ArrowUp');assert status()['target']=='save','outside close stole navigation from Save'
  app.call('set_focusables',dict(window_id=wid,targets=targets));assert status()['target']=='a'

  nav('ArrowUp');assert status()['target']=='$close';nav('ArrowDown');assert status()['target']=='a'
  nav('ArrowDown');assert status()['target']=='c';nav('ArrowDown');assert status()['target']=='$move'
  nav('ArrowRight');assert status()['target']=='$resize'
  ctl.do('input_visibility',dict(visible=False));old=window();pointer=ctl.call('input_status')['display_enabled'];r=nav('Enter',source='keyboard-test',sequence=1)
  assert r['window_operation']['active'] and r['window_operation']['mode']=='resize'
  assert nav('Enter',source='keyboard-test',sequence=1)['duplicate'],'retry toggled the operation'
  nav('ArrowRight');nav('ArrowDown');ready_generation=ctl.call('input_status')['generation'];ctl.call('wait_feedback',dict(generation=ready_generation))
  preview=ctl.call('input_status')['preview'];assert preview['active'] and preview['mode']=='solid-resize'
  assert preview['resize_control']['visible'] and preview['resize_overlay_tiles']
  assert [(c['window_id'],c['action']) for c in ctl.call('input_status')['controls']]==[(wid,'resize')]
  assert window()['width_deg']==old['width_deg'],'preview changed committed geometry'
  # Updates remain queued during the frozen preview; only their latest bytes
  # become visible in the one final transform publication.
  for sequence,slot,color in [(2,1,3),(3,0,224)]:
   maps[-1][slot*10000:(slot+1)*10000]=bytes([color])*10000
   app.call('commit_surface',dict(window_id=wid,sequence=sequence,slot=slot,damage=[[0,0,100,100]]))
  app.call('set_focusables',dict(window_id=wid,targets=targets));assert status()['target']=='$resize','app repaint reset WM selection'
  accepted=ctl.call('input_submit',dict(x=10,y=10));ctl.call('wait_input',dict(ticket=accepted['accepted_ticket']))
  assert ctl.call('input_status')['preview']['target']==preview['target'],'pointer motion changed keyboard preview'
  done=nav('Enter');ctl.call('wait_present',dict(generation=done['commit_generation']));assert window()['width_deg']>old['width_deg'] and window()['height_deg']>old['height_deg']
  assert not status()['window_operation']['active'] and not ctl.call('input_status')['preview']['active']
  red=2166136261
  for _ in range(1024):red=((red^224)*16777619)&0xffffffff
  assert red in ctl.call('snapshot')['tile_hashes'],'final publication did not use the latest queued content'
  nav('ArrowLeft');assert status()['target']=='$move'
  # A one-shot control connection may start the WM-owned operation; the next
  # device/connection can continue it after that source disconnects.
  once=Control(tmp+'/wm.control');assert once.call('input_nav',dict(key='Enter'))['window_operation']['active'];once.close()
  old=window();before=state()['performance']['last_render']
  for key in ['ArrowRight','ArrowRight','ArrowRight','ArrowUp']:nav(key)
  ctl.call('wait_feedback',dict(generation=ctl.call('input_status')['generation']))
  after=state()['performance']['last_render'];assert window()['azimuth']==old['azimuth']
  for name in ['plan_builds_total','footprint_calls_total','run_submissions_total']:assert before[name]==after[name],name
  done=nav('Enter');ctl.call('wait_present',dict(generation=done['commit_generation']));assert window()['azimuth']>old['azimuth'] and window()['elevation']>old['elevation']
  assert ctl.call('input_status')['display_enabled']==pointer
  # Home cancels rather than committing a pending operation.
  old=window();nav('Enter');nav('ArrowLeft');nav('Home');ready();assert not status()['window_operation']['active']
  assert window()['azimuth']==old['azimuth'] and state()['focused_window']==hid
  # Home has no outside chrome and still never exposes WM targets.
  nav('ArrowUp');assert not status()['target'].startswith('$')
  ctl.do('activate_window',dict(window_id=wid));nav('ArrowDown');nav('ArrowDown')
  while status()['target']!='$move':nav('ArrowDown')
  nav('Enter');nav('ArrowRight');ctl.call('view_set',dict(yaw=1,pitch=0));assert not status()['window_operation']['active'];ready()
  # Enter with no current component selects chrome without accidentally closing.
  app.call('set_focusables',dict(window_id=wid,targets=[]));nav('Home');ctl.do('activate_window',dict(window_id=wid))
  assert 'closed' not in nav('Enter');assert window()['window_id']==wid
  nav('ArrowUp');assert status()['target']=='$close';assert nav('Enter')['closed']==wid
  print('PASS_KEYBOARD_CONTROLS spatial-close-move-resize WM-owned S-preview latest-content commit Home-cancel view-cancel input-dedup repaint-retention pointer-isolation no-op-Enter captionless-Home')
 finally:
  app.close();ctl.call('shutdown');ctl.close();wm.wait(timeout=10)
  for p in maps:p.close()
  log.close()
