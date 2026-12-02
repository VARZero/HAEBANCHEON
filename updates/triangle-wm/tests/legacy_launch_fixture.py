"""Raw legacy protocol client: no SDK, launch token, pose query or Home policy."""
import json,mmap,os,sys,time
from pathlib import Path
from example_test_support import Control

title,folder,mode=sys.argv[1:]
folder=Path(folder)
def gate(name):
    deadline=time.monotonic()+30
    while not (folder/name).exists():
        if time.monotonic()>deadline:raise RuntimeError('gate timeout: '+name)
        time.sleep(.02)
gate('create')
if mode=='fail-before':raise SystemExit(3)
app=Control(os.environ['BOAYO_SOCKET'])
request=dict(title=title,surface_width=32,surface_height=24,azimuth=150,elevation=-20,at_view_center=True)
if mode=='absolute':request.update(azimuth=-30,elevation=2,at_view_center=False)
w=app.do('create_window',request);wid=w['window_id']
(folder/'created.json').write_text(json.dumps(w))
if mode=='fail-after':app.close();raise SystemExit(4)
gate('present')
surface=app.call('create_surface',dict(window_id=wid,format='RGB332'))
fd=os.open(surface['path'],os.O_RDWR);pixels=mmap.mmap(fd,surface['slot_bytes']*2);os.close(fd)
pixels[:32*24]=bytes([255])*(32*24)
app.do('commit_surface',dict(window_id=wid,sequence=1,slot=0,damage=[[0,0,32,24]]))
(folder/'ready').touch()
try:
    while not (folder/'exit').exists():
        if any(e['type']=='closed' for e in app.call('wait_events',dict(timeout_ms=100))['events']):break
finally:pixels.close();app.close()
