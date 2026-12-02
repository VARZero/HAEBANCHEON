"""A visible external control belongs to its window, above a rear rectangle."""
import json,math,mmap,os,subprocess,sys,tempfile
from pathlib import Path
from example_test_support import Control,until

with tempfile.TemporaryDirectory() as tmp:
 env={**os.environ,'BOAYO_SOCKET':tmp+'/wm','TRIANGLE_WINDOW_SHAPE':'rect'}
 wm=subprocess.Popen([os.path.abspath(sys.argv[1]),'--mock'],env=env,stdout=subprocess.DEVNULL)
 until(lambda:Path(tmp+'/wm.control').exists());ctl=Control(tmp+'/wm.control');app=Control(tmp+'/wm');maps=[]
 try:
  ids=[]
  for width,height in [(60,50),(28,20)]:
   w=app.do('create_window',dict(title='rectangle',surface_width=64,surface_height=48,width_deg=width,height_deg=height,padding_deg=3));ids.append(w['window_id'])
   s=app.call('create_surface',dict(window_id=ids[-1],format='RGB332'));fd=os.open(s['path'],os.O_RDWR);pixels=mmap.mmap(fd,s['slot_bytes']*2);os.close(fd);maps.append(pixels);pixels[:64*48]=bytes([255])*(64*48)
   app.do('commit_surface',dict(window_id=ids[-1],sequence=1,slot=0,damage=[[0,0,64,48]]))
   app.call('set_focusables',dict(window_id=ids[-1],targets=[dict(id='body',x=0,y=0,w=64,h=48)]))
  control=next(c for c in ctl.call('input_status')['controls'] if c['window_id']==ids[-1] and c['action']=='close')
  u=(control['x']-639.5)*2*math.tan(math.radians(24))/1280
  v=(359.5-control['y'])*2*math.tan(math.radians(18))/720
  yaw=round(math.degrees(math.atan2(u,1))*4)/4;pitch=round(math.degrees(math.atan2(v,math.hypot(u,1)))*4)/4
  ctl.call('view_set',dict(yaw=yaw,pitch=pitch))
  assert ctl.call('get_state')['focused_window']==ids[-1],'visible close control focused the rear window'
  print('PASS_RECT_CONTROL_GAZE front-close-over-rear-body')
 finally:
  app.close();ctl.call('shutdown');ctl.close();wm.wait(timeout=10)
  for pixels in maps:pixels.close()
