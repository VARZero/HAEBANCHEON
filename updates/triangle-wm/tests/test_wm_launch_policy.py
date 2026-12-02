"""Policy is verified with an unchanged legacy binary and policy-free raw apps."""
import json,os,subprocess,sys,tempfile,time
from pathlib import Path
from example_test_support import Control,until

wm,apps,legacy=map(os.path.abspath,sys.argv[1:4])
fixture=str(Path(__file__).with_name('legacy_launch_fixture.py').resolve())
legacy_sdk=Path(sys.argv[4]).resolve() if len(sys.argv)>4 else None
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder);path=str(root/'wm');catalog=root/'apps.json';home=None
    entries=[]
    def entry(id,args):return dict(id=id,title=id[:6],command=args,color=219,icon16=['0000']*16)
    entries.append(entry('legacy',[legacy,'settings']))
    for name,mode in [('slow','normal'),('latest','normal'),('before','fail-before'),('after','fail-after'),('absolute','absolute')]:
        (root/name).mkdir();entries.append(entry(name,[sys.executable,fixture,name,str(root/name),mode]))
    entries.append(entry('broken',['/absent/boayo-app']))
    if legacy_sdk:
        entries.extend([entry('old-c',[str(legacy_sdk/'examples/counter-c')]),entry('old-cpp',[str(legacy_sdk/'examples/counter-cpp')]),entry('old-python',[sys.executable,str(legacy_sdk/'examples/counter.py')])])
    catalog.write_text(json.dumps(dict(version=1,apps=entries)))
    env={**os.environ,'BOAYO_SOCKET':path,'BOAYO_APPS':str(catalog),'TRIANGLE_EXAMPLES_BIN':apps,'BOAYO_LAUNCH_HOME':'999999'}
    if legacy_sdk:env.update(LD_LIBRARY_PATH=str(legacy_sdk/'lib'),BOAYO_LIBRARY=str(legacy_sdk/'lib/libboayo.so.1'),PYTHONPATH=str(legacy_sdk/'python'))
    log=(root/'wm.log').open('w+')
    server=subprocess.Popen([wm,'--mock'],env=env,stdout=log,stderr=log)
    until(lambda:Path(path+'.control').exists());ctl=Control(path+'.control');direct=Control(path)
    try:
        def state():return ctl.call('get_state')
        def wins():return state()['windows']
        def homewin():return next(w for w in wins() if w['title']=='BoAYO launcher')
        def window(id):return next(w for w in wins() if w['window_id']==id)
        def start_home(binary):
            process=subprocess.Popen([binary,'launcher'],env=env,stdout=(root/'home.log').open('a'),stderr=log)
            until(lambda:any(w['title']=='BoAYO launcher' and w['phase']=='content' for w in wins()))
            return process
        # An old Home binary is prevented from forking: WM consumes its app click.
        ctl.call('view_set',dict(yaw=18.25,pitch=-7.5));home=start_home(legacy);hid=homewin()['window_id']
        ctl.call('view_set',dict(yaw=23,pitch=-3.5));ctl.call('input_nav',dict(key='Enter'))
        launched=until(lambda:ctl.call('launch_status',dict(launch_id=1)) if state()['activation']['launch_contexts'] else None)
        child=until(lambda:[w for w in wins() if w['title']=='BoAYO settings' and w['phase']=='content']) [0]
        until(lambda:not homewin()['mapped'])
        assert (child['azimuth'],child['elevation'])==(18.25,-7.5),child
        # Parent PID proves that the WM, not the frozen Home, spawned this app.
        stat=Path(f"/proc/{launched['pid']}/stat").read_text().rsplit(')',1)[1].split()
        assert int(stat[1])==server.pid,(stat,server.pid)
        assert home.poll() is None and homewin()['window_id']==hid
        assert len(wins())==2,'legacy Home forked a duplicate application'
        ctl.do('destroy_window',dict(window_id=child['window_id']))
        if legacy_sdk:
            import hashlib
            artifacts=[legacy_sdk/'lib/libboayo.so.1.0.0',legacy_sdk/'examples/counter-c',legacy_sdk/'examples/counter-cpp',legacy_sdk/'python/boayo/__init__.py']
            frozen={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts}
            for name in ('old-c','old-cpp','old-python'):
                ctl.call('input_nav',dict(key='Home'));center=(homewin()['azimuth'],homewin()['elevation'])
                ctl.call('view_set',dict(yaw=center[0]+3,pitch=center[1]+1))
                before={w['window_id'] for w in wins()}
                ctl.call('launch_app',dict(window_id=hid,app_id=name))
                child=until(lambda:[w for w in wins() if w['window_id'] not in before and w['phase']=='content'])[0]
                until(lambda:not homewin()['mapped'])
                assert (child['azimuth'],child['elevation'])==center,(name,child)
                ctl.do('destroy_window',dict(window_id=child['window_id']))
            assert frozen=={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts}
            print('PASS_FROZEN_SDK_C_CPP_PYTHON no-library-or-app-rebuild WM-placement-first-content-Home-policy')
        ctl.do('destroy_window',dict(window_id=hid));home.wait(timeout=10)
        # New Home also relies on WM catalog and WM singleton/window response.
        home=start_home(apps);hid=homewin()['window_id']
        duplicate=subprocess.run([apps,'launcher'],env=env,capture_output=True,text=True,timeout=15)
        assert duplicate.returncode==0 and 'EXAMPLE_REUSED' in duplicate.stdout,duplicate
        assert len([w for w in wins() if w['title']=='BoAYO launcher'])==1
        def launch(name):return ctl.call('launch_app',dict(window_id=hid,app_id=name))
        def status(ticket):return ctl.call('launch_status',dict(launch_id=ticket['launch_id']))
        def created(name):return json.loads((root/name/'created.json').read_text()) if (root/name/'created.json').exists() else None
        # Home during process startup cancels both later focus and later dismissal.
        ctl.call('view_set',dict(yaw=9,pitch=3.5));ctl.call('input_nav',dict(key='Home'));slow=launch('slow')
        ctl.call('view_set',dict(yaw=14,pitch=-1));ctl.call('input_nav',dict(key='Home'))
        (root/'slow/create').touch();a=until(lambda:created('slow'))
        assert (a['azimuth'],a['elevation'])==(9,3.5),a
        (root/'slow/present').touch();until(lambda:(root/'slow/ready').exists())
        assert homewin()['mapped'] and state()['focused_window']==hid
        assert wins()[-1]['window_id']==hid,'late creation must not cover Home'
        assert status(slow)['state']=='ready-background'
        ctl.do('activate_window',dict(window_id=a['window_id']));until(lambda:not homewin()['mapped'])
        assert state()['focused_window']==a['window_id']
        ctl.do('destroy_window',dict(window_id=a['window_id']))
        # Latest launch wins even when older content arrives later.
        ctl.call('input_nav',dict(key='Home'));(root/'slow/created.json').unlink();(root/'slow/ready').unlink();(root/'slow/create').unlink();(root/'slow/present').unlink()
        slow2=launch('slow');latest=launch('latest');(root/'latest/create').touch();b=until(lambda:created('latest'))
        (root/'latest/present').touch();until(lambda:(root/'latest/ready').exists())
        (root/'slow/create').touch();a=until(lambda:created('slow'));(root/'slow/present').touch();until(lambda:(root/'slow/ready').exists())
        assert state()['focused_window']==b['window_id'] and wins()[-1]['window_id']==b['window_id']
        assert status(slow2)['state']=='ready-background' and status(latest)['state']=='active'
        for w in (a,b):ctl.do('destroy_window',dict(window_id=w['window_id']))
        # Exec and initialization failures leave Home visible.
        ctl.call('input_nav',dict(key='Home'))
        try:launch('broken')
        except AssertionError as error:assert 'launch failed' in str(error)
        else:raise AssertionError('invalid executable accepted')
        for name in ('before','after'):
            ticket=launch(name);(root/name/'create').touch();until(lambda:status(ticket)['state']=='failed')
            assert homewin()['mapped']
        # Legacy explicit positions and unmanaged direct-window defaults survive.
        absolute=launch('absolute');(root/'absolute/create').touch();a=until(lambda:created('absolute'))
        assert (a['azimuth'],a['elevation'])==(-30,2),a
        ctl.do('destroy_window',dict(window_id=a['window_id']));(root/'absolute/present').touch()
        ctl.call('view_set',dict(yaw=8.25,pitch=2.5))
        w=direct.do('create_window',dict(title='direct',at_view_center=True,azimuth=150,elevation=-20))
        assert (w['azimuth'],w['elevation'])==(8.25,2.5)
        explicit=direct.do('create_window',dict(title='modern absolute',placement='absolute',azimuth=-12.25,elevation=3.5))
        assert (explicit['azimuth'],explicit['elevation'])==(-12.25,3.5)
        default=direct.do('create_window',dict(title='modern default',placement='default',azimuth=150,elevation=-20))
        view=direct.do('create_window',dict(title='modern view',placement='view',azimuth=150,elevation=-20))
        assert (default['azimuth'],default['elevation'])==(8.25,2.5)
        assert (view['azimuth'],view['elevation'])==(8.25,2.5)
        print('PASS_WM_LAUNCH_POLICY legacy-binary-no-rebuild WM-parent-pid raw-client snapshot-context Home-cancel late-create-background latest-launch first-content failure singleton explicit-position direct-gaze activation')
    except Exception:
        print('DIAGNOSTIC',state()['activation'],wins(),ctl.call('navigation_status'),(root/'home.log').read_text(),(root/'wm.log').read_text(),flush=True)
        raise
    finally:
        for w in list(wins()):ctl.do('destroy_window',dict(window_id=w['window_id']))
        if home and home.poll() is None:home.terminate();home.wait(timeout=10)
        direct.close();ctl.call('shutdown');ctl.close();assert server.wait(timeout=10)==0
        log.close()
