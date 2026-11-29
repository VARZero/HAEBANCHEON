"""Exercise the application's real socket/memfd publication and retained frame."""
import os,subprocess,sys,tempfile
from example_test_support import Control
with tempfile.TemporaryDirectory() as folder:
 env={**os.environ,'BOAYO_SOCKET':folder+'/wm','TRIANGLE_WIRE':'binary'}
 wm=subprocess.Popen([sys.argv[1],'--mock'],env=env,stdout=subprocess.PIPE,text=True)
 assert wm.stdout.readline().startswith('TRIANGLE_BOAYO_READY')
 try:subprocess.run([sys.argv[2],folder],env=env,check=True,timeout=45)
 finally:
  ctl=Control(env['BOAYO_SOCKET']+'.control');ctl.call('shutdown');ctl.close();assert wm.wait(timeout=10)==0
