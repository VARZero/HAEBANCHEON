"""SDK ABI and real WM socket integration; native and RV32 use the same test."""
import ctypes
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

SDK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SDK.parent/'tests'))
from example_test_support import Control, until, screen
import boayo

def raises(kind, fn):
    try: fn()
    except kind: return
    raise AssertionError('expected '+str(kind))

def main():
    wm, c_app, cpp_app = sys.argv[1:4]
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder)
        # No server needed for rendering, argument validation or CLI edits.
        assert boayo.q2('-12.25') == -49 and boayo.q2(28) == 112 and boayo.q2('0.50') == 2
        raises(ValueError,lambda:boayo.q2(12.25));raises(ValueError,lambda:boayo.q2('0.1'))
        canvas=boayo.Canvas(360,240);canvas.clear();canvas.text(20,20,'가독성 한글',scale=2,paper=255)
        canvas.button('test',20,100,144,48,'확인')
        for i in range(140): canvas.button('test',20,100,144,48,'확인')  # upsert, not 140 targets
        raises(boayo.Error,lambda:canvas.button('$close',20,100,144,48,'확인'))
        raises(boayo.Error,lambda:canvas.target('bad',359,0,2,2))
        raises(boayo.Error,lambda:canvas.blit(0,0,8,8,b'123'))
        raises(ValueError,lambda:canvas.text(0,0,'bad\0text'))
        canvas.blit(0,0,8,8,b'\x2e'*64);canvas.save_ppm(root/'font.ppm')
        data=(root/'font.ppm').read_bytes();assert data.startswith(b'P6\n360 240\n255\n') and len(set(data[17:]))>4
        canvas.close();canvas.close();raises(boayo.Error,lambda:canvas.clear())
        assert boayo.color(255,255,255)==255
        cli=SDK/'boayo-sdk' if (SDK/'boayo-sdk').exists() else Path('/usr/bin/boayo-sdk');catalog=root/'apps.json'
        env={**os.environ,'BOAYO_SDK_SHARE':str(SDK),'PYTHONDONTWRITEBYTECODE':'1'}
        def tool(*args,ok=True):
            r=subprocess.run([sys.executable,str(cli),*args],env=env,capture_output=True,text=True)
            assert (r.returncode==0)==ok,(args,r.stdout,r.stderr)
            return r
        tool('register','--catalog',str(catalog),'--id','sdk','--name','카운터','--command','/usr/bin/python3','/data/counter.py')
        before=catalog.read_bytes()
        tool('register','--catalog',str(catalog),'--id','bad','--name','너무너무긴앱이름','--command','/bin/true',ok=False)
        assert catalog.read_bytes()==before
        tool('register','--catalog',str(catalog),'--id','sdk','--name','숫자','--command','/bin/true')
        assert len(json.loads(catalog.read_text())['apps'])==1
        tool('unregister','--catalog',str(catalog),'--id','sdk');assert not json.loads(catalog.read_text())['apps']
        for language in ['c','cpp','python']:
            tool('new','demo-'+language,'--language',language,'--directory',folder)
        tool('new','demo-c','--language','c','--directory',folder,ok=False)
        tool('info')
        # Run the actual daemon, not a stub of the SDK protocol.
        tool('register','--catalog',str(catalog),'--id','sdk-child','--name','외부 앱','--command',str(Path(c_app).resolve()))
        path=folder+'/wm';env['BOAYO_SOCKET']=path;env['BOAYO_APPS']=str(catalog)
        log=(root/'wm.log').open('w+')
        server=subprocess.Popen([wm,'--mock'],env=env,stdout=log,stderr=log)
        ctl=None;app=None
        try:
            until(lambda:Path(path+'.control').exists());ctl=Control(path+'.control')
            ctl.do('view_set',dict(yaw=12.25,pitch=0))
            with boayo.Window('SDK 통합',socket_path=path,background=250,splash=41) as window:
                c=window.canvas;c.clear(250);c.text(24,24,'한글 SDK',paper=250)
                c.button('add',24,164,144,48,'더하기');c.button('reset',184,164,152,48,'초기화')
                receipt=window.present(wait=True);assert receipt.changed and receipt.copied_bytes==86400
                state=ctl.call('get_state');w=state['windows'][0]
                assert w['azimuth']==12.25 and w['phase']=='content' and w['background_index']==250 and w['splash_index']==41
                window.events(0);assert not window.present().changed
                # Retained redraw: only the changed block is copied.
                c.rect(4,60,8,8,46);r=window.present();assert r.changed and r.copied_bytes==64,r
                window.wait(r.generation)
                c.rect(4,60,8,8,46);assert not window.present().changed
                # Latest contents, not a FIFO of full frames; slots can be reused after acceptance.
                for color in [45,168,46]:c.rect(4,60,8,8,color);latest=window.present()
                window.wait(latest.generation)
                assert ctl.call('get_state')['performance']['last_content_batch']['converted_pixels']<=86400
                c.button('add',24,164,144,48,'더하기');assert not window.present().changed
                ctl.call('input_nav',dict(key='Enter'))
                received=window.events(1000);assert any(e.kind=='click' and e.target=='add' for e in received)
                ctl.call('input_nav',dict(key='ArrowRight'));received=window.events(1000)
                assert any(e.kind=='focus' and e.target=='reset' for e in received)
                r=window.present();assert 0<r.copied_bytes<=360*3,r
                ctl.call('input_nav',dict(key='Enter'));assert any(e.target=='reset' and e.kind=='click' for e in window.events(1000))
                ctl.call('input_text',dict(text='hello SDK'));assert any(e.text=='hello SDK' for e in window.events(1000))
                ctl.call('input_key',dict(key='Save'));assert any(e.key=='Save' for e in window.events(1000))
                for _ in range(3):ctl.call('input_nav',dict(key='Enter'))
                one=(boayo._Event*1)()
                for _ in range(3):assert boayo._api().boayo_window_events(window._get(),0,one,1)==1 and one[0].kind==2
                assert boayo._api().boayo_window_events(window._get(),0,one,1)==0
                # Pointer clicks have no wire target; SDK resolves the last published bounds.
                xy=screen(80,185);ctl.do('input_button',dict(**xy,pressed=True));ctl.do('input_button',dict(**xy,pressed=False))
                received=window.events(1000);assert any(e.kind=='click' and e.target=='add' for e in received),received
                window.colors(255,45);window.present(wait=True)
                assert ctl.call('get_state')['windows'][0]['splash_index']==45
                window.move(boayo.q2('-10.25'),0,wait=True);window.resize(120,88,wait=True)
                window.mapped(False,wait=True);window.mapped(True,wait=True);window.raise_window(wait=True)
                w=ctl.call('get_state')['windows'][0];assert w['azimuth']==-10.25 and w['width_deg']==30 and w['height_deg']==22
                raises(ValueError,lambda:window.move(1.5,0))
                raises(boayo.Error,lambda:window.wait(latest.generation+100000))
                # Deterministic close/submission race, even without consuming closed first.
                c.rect(0,0,4,4,45)
                ctl.do('destroy_window',dict(window_id=window.id));assert not window.present().changed
                assert any(e.kind=='closed' for e in window.events(1000))
                window.close();window.close();raises(boayo.Error,lambda:c.clear())
            until(lambda:not ctl.call('get_state')['windows'])
            # Moving a loading app must not dismiss Home before first content.
            home=Control(path)
            try:
                hid=home.do('create_window',dict(title='BoAYO launcher',surface_width=64,surface_height=64))['window_id']
                origin=home.call('get_state')['windows'][0]
                ctl.do('view_set',dict(yaw=8.25,pitch=-3.5))
                os.environ['BOAYO_LAUNCH_HOME']=str(hid)
                with boayo.Window('SDK 초기 준비',socket_path=path) as loading:
                    placed=next(w for w in ctl.call('get_state')['windows'] if w['window_id']==loading.id)
                    assert (placed['azimuth'],placed['elevation'])==(8.25,-3.5), 'SDK must not infer launch policy from BOAYO_LAUNCH_HOME'
                    loading.move(0,0,wait=True)
                    loading.activate(wait=True)
                    assert home.call('configure_window',dict(window_id=hid))['mapped']
                    loading.present(wait=True)
                    assert not home.call('configure_window',dict(window_id=hid))['mapped']
            finally:
                os.environ.pop('BOAYO_LAUNCH_HOME',None)
                home.close()
            until(lambda:not ctl.call('get_state')['windows'])
            # SDK forwards launch requests; only WM chooses origin and activation.
            ctl.do('view_set',dict(yaw=12.25,pitch=-2.5))
            with boayo.Window('SDK 실행 요청',socket_path=path) as origin:
                origin.present(wait=True)
                ctl.do('view_set',dict(yaw=17.25,pitch=0))
                ticket=origin.launch('sdk-child')
                def child_ready():
                    return [w for w in ctl.call('get_state')['windows'] if w['window_id']!=origin.id and w['phase']=='content']
                child=until(child_ready)[0]
                assert (child['azimuth'],child['elevation'])==(12.25,-2.5),child
                assert ctl.call('launch_status',dict(launch_id=ticket))['state']=='active'
                ctl.do('destroy_window',dict(window_id=child['window_id']))
            until(lambda:not ctl.call('get_state')['windows'])
            # All three shipped languages operate with real focus and close events.
            for command in [[c_app],[cpp_app],[sys.executable,str(SDK/'examples/counter.py')]]:
                ctl.do('view_set',dict(yaw=0,pitch=0))
                output=(root/'app.log').open('w+')
                app=subprocess.Popen(command,env=env,stdout=output,stderr=output)
                until(lambda:'READY window=' in (root/'app.log').read_text())
                wid=until(lambda:ctl.call('navigation_status')['window_id'])
                until(lambda:ctl.call('get_state')['windows'][0]['phase']=='content')
                ctl.call('input_nav',dict(key='Enter'))
                until(lambda:'COUNT 1' in (root/'app.log').read_text())
                ctl.call('input_nav',dict(key='ArrowRight'));ctl.call('input_nav',dict(key='Enter'))
                until(lambda:'COUNT 0' in (root/'app.log').read_text())
                ctl.do('destroy_window',dict(window_id=wid));assert app.wait(timeout=30)==0,(root/'app.log').read_text()
                app=None;output.close();until(lambda:not ctl.call('get_state')['windows'])
            # Failed open never leaves an owned window or a dangling Python handle.
            raises(boayo.Error,lambda:boayo.Window(socket_path=folder+'/missing'))
            print('PASS_BOAYO_SDK C-C++-Python Korean RGB332 partial-64B focus-small latest-accept-display pointer-keyboard close Q2 catalog')
        finally:
            if app and app.poll() is None:app.terminate();app.wait(timeout=10)
            if ctl:ctl.close()
            if server.poll() is None:server.terminate()
            assert server.wait(timeout=30)==0
            log.close()

if __name__=='__main__':main()
