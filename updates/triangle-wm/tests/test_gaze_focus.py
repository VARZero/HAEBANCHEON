"""Real fixed WM sockets: gaze hit ownership, keyboard routing and event backpressure."""
import mmap,os,subprocess,sys,tempfile
from example_test_support import Control,until

def main():
 wm=os.path.abspath(sys.argv[1])
 with tempfile.TemporaryDirectory() as folder:
  path=folder+'/wm';env={**os.environ,'BOAYO_SOCKET':path};log=open(folder+'/wm.log','w+')
  server=subprocess.Popen([wm,'--mock'],env=env,stdout=log,stderr=log);clients=[];maps=[]
  try:
   until(lambda:os.path.exists(path+'.control'));ctl=Control(path+'.control');a=Control(path);b=Control(path);clients=[ctl,a,b]
   def create(client,title,yaw):
    wid=client.do('create_window',dict(title=title,azimuth=yaw,elevation=0,width_deg=16,height_deg=14,padding_deg=4,surface_width=64,surface_height=64))['window_id']
    info=client.call('create_surface',dict(window_id=wid,format='RGB332'));fd=os.open(info['path'],os.O_RDWR);pixels=mmap.mmap(fd,info['slot_bytes']*2);os.close(fd);maps.append(pixels);pixels[:4096]=b'\xff'*4096
    client.do('commit_surface',dict(window_id=wid,slot=0,sequence=1,damage=[[0,0,64,64]]))
    client.call('set_focusables',dict(window_id=wid,targets=[dict(id='first',x=4,y=4,w=20,h=20),dict(id='second',x=36,y=4,w=20,h=20)]))
    return wid
   aid=create(a,'Gaze A',-25);bid=create(b,'Gaze B',25)
   def pose(yaw):return ctl.call('view_set',dict(yaw=yaw,pitch=0))
   def nav():return ctl.call('navigation_status')
   def key(key):return ctl.call('input_nav',dict(key=key))
   def state():return ctl.call('get_state')
   def events(client):return client.call('poll_events')['events']
   def order():return [w['window_id'] for w in state()['windows']]
   original=state()['windows'];pose(-25);assert nav()['window_id']==aid and nav()['target']=='first'
   assert nav()['gaze_raises'] and order()[-1]==aid
   key('ArrowRight');pose(-24.75);assert nav()['target']=='second','same-window pose reset component focus'
   events(a);events(b);key('Enter');ctl.call('input_text',dict(text='gaze-A'))
   received=events(a);assert any(e['type']=='click' and e['target']=='second' for e in received)
   assert any(e['type']=='text' and e['text']=='gaze-A' for e in received);assert not events(b)
   assert pose(25)['focused_window']==bid and nav()['target']=='first';key('Enter')
   assert any(e['type']=='click' and e['window_id']==bid for e in events(b));assert order()==[aid,bid]
   assert [(w['azimuth'],w['elevation'],w['width_deg'],w['height_deg']) for w in state()['windows']]==[(w['azimuth'],w['elevation'],w['width_deg'],w['height_deg']) for w in original]
   # Display and pointer position do not drive gaze focus; empty scene retains it.
   ctl.do('input_visibility',dict(visible=False));ctl.do('input_move',dict(x=10,y=10));pose(-25);key('ArrowRight');pose(110)
   assert nav()['window_id']==aid and nav()['target']=='second' and nav()['gaze_window']==0
   assert not ctl.call('input_status')['display_enabled']
   # Foreground overlap, hidden windows, scene changes without a view change.
   pose(-25);b.do('configure_window',dict(window_id=bid,azimuth=-25));assert nav()['window_id']==aid
   ctl.do('raise_window',dict(window_id=bid));assert nav()['window_id']==bid
   b.do('configure_window',dict(window_id=bid,mapped=False));assert nav()['window_id']==aid
   pose(-16);assert nav()['gaze_window']==aid,('padded background did not belong to its window',nav())
   pose(-25);b.do('configure_window',dict(window_id=bid,mapped=True));assert nav()['window_id']==aid
   ctl.do('raise_window',dict(window_id=bid));assert nav()['window_id']==bid
   b.do('configure_window',dict(window_id=bid,azimuth=25));assert nav()['window_id']==aid
   # A busy client must not turn a gaze switch into a failed view operation or
   # send Enter to the old window. Retry after draining uses the latest gaze.
   events(a);events(b)
   for _ in range(128):ctl.call('input_text',dict(text='x'))
   pose(25);assert nav()['gaze_pending'] and nav()['window_id']==aid
   assert not key('Enter')['accepted'];assert not [e for e in events(b) if e['type']=='click']
   pose(110);events(a);until(lambda:not nav()['gaze_pending']);assert nav()['window_id']==aid
   pose(25);assert nav()['window_id']==bid and not nav()['gaze_pending']
   events(a);events(b)
   for _ in range(128):ctl.call('input_text',dict(text='B'))
   pose(-25);assert nav()['gaze_pending']
   try:ctl.call('input_text',dict(text='must-not-go-to-B'))
   except AssertionError as error:assert 'gaze focus waiting' in str(error)
   else:raise AssertionError('text was delivered before the gaze switch completed')
   events(b);until(lambda:not nav()['gaze_pending']);assert nav()['window_id']==aid
   assert not [e for e in events(b) if e.get('text')=='must-not-go-to-B']
   pose(25)
   # Looking at an exposed part raises that window over the shared center.
   a.do('configure_window',dict(window_id=aid,azimuth=-5));b.do('configure_window',dict(window_id=bid,azimuth=5))
   geometry={w['window_id']:(w['azimuth'],w['elevation'],w['width_deg'],w['height_deg']) for w in state()['windows']}
   pose(-12);assert nav()['window_id']==aid and order()[-1]==aid
   pose(0);assert nav()['window_id']==aid and order()[-1]==aid
   key('ArrowRight');before=state()['generation']
   for _ in range(5):pose(0);assert nav()['window_id']==aid and nav()['target']=='second' and order()[-1]==aid
   assert state()['generation']==before,'same-window gaze repeatedly reordered the scene'
   pose(12);assert nav()['window_id']==bid and order()[-1]==bid
   pose(0);assert nav()['window_id']==bid and order()[-1]==bid
   assert {w['window_id']:(w['azimuth'],w['elevation'],w['width_deg'],w['height_deg']) for w in state()['windows']}==geometry
   # Removing the visible foreground selects and raises the exposed window.
   b.do('destroy_window',dict(window_id=bid));assert nav()['window_id']==aid and order()[-1]==aid
   print('PASS_GAZE_FOCUS center-owner padding occlusion hide close empty-background component-retention hidden-pointer text-Enter-routing raise-on-focus stable-overlap bounded-latest-retry')
  finally:
   for pixels in maps:pixels.close()
   for client in clients:client.close()
   if server.poll() is None:server.terminate()
   assert server.wait(timeout=10)==0
   log.close()

if __name__=='__main__':main()
