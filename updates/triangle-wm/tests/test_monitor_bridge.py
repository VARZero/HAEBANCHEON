"""The actual relay carries fixed-angle BWM1 and navigation on one connection."""
import json,os,signal,subprocess,sys,tempfile
from pathlib import Path
from example_test_support import Control
import binary_test_wire as wire
with tempfile.TemporaryDirectory() as folder:
 env={**os.environ,'BOAYO_SOCKET':folder+'/wm','TRIANGLE_WIRE':'binary'}
 wm=subprocess.Popen([sys.argv[1],'--mock'],env=env,stdout=subprocess.PIPE,text=True)
 assert wm.stdout.readline().startswith('TRIANGLE_BOAYO_READY')
 app=subprocess.Popen([sys.argv[2],'launcher'],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 assert app.stdout.readline().startswith('EXAMPLE_READY ')
 ctl=Control(env['BOAYO_SOCKET']+'.control');bridge=None
 try:
  bridge=subprocess.Popen([sys.argv[3],env['BOAYO_SOCKET']+'.control'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
  assert bridge.stdout.readline()==b'BRIDGE_READY\n'
  seq=0
  def call(op,args):
   global seq
   seq+=1;frame=wire.encode(dict(id=seq,app='monitor-test',op=op,args=args))
   # Fragment the UART line across reads, including a half hex byte.
   line=b'@'+frame.hex().encode()+b'\n'
   for first in range(0,len(line),7):bridge.stdin.write(line[first:first+7]);bridge.stdin.flush()
   reply=bridge.stdout.readline();assert reply.startswith(b'BRIDGE_REPLY '),reply
   data=bytes.fromhex(reply.split()[1].decode());result=wire.decode(data[8:])
   assert result['id']==seq and result['ok'],result
   return result['result']
  for yaw,pitch in [(12.25,-6.5),(-14,6),(0,0)]:
   result=call('view_set',dict(yaw=yaw,pitch=pitch));assert result['yaw']==yaw and result['pitch']==pitch
   assert call('input_nav',dict(key='Home'))['accepted']
   state=ctl.call('get_state');assert len(state['windows'])==1
   assert state['windows'][0]['azimuth']==yaw and state['windows'][0]['elevation']==pitch
  bridge.stdin.write(b'quit\n');bridge.stdin.flush();assert bridge.stdout.readline()==b'BRIDGE_EXIT\n';assert bridge.wait(timeout=5)==0;bridge=None
  # A bad frame cannot be forwarded to the WM or keep the relay alive.
  bad=subprocess.Popen([sys.argv[3],env['BOAYO_SOCKET']+'.control'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
  assert bad.stdout.readline()==b'BRIDGE_READY\n'
  bad.stdin.write(b'@0000000000000000\n');bad.stdin.flush();assert bad.stdout.readline()==b'BRIDGE_EXIT\n';assert bad.wait(timeout=5)==1
  assert len(ctl.call('get_state')['windows'])==1
  print('PASS_MONITOR_BRIDGE: fragmented BWM1, signed quarter-degree view, Home at current gaze, persistent connection, quit and malformed frame')
 finally:
  if bridge and bridge.poll() is None:bridge.send_signal(signal.SIGTERM);bridge.wait(timeout=5)
  app.terminate();app.wait(timeout=10);ctl.call('shutdown');ctl.close();assert wm.wait(timeout=10)==0
