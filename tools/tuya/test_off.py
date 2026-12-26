# Test for 29.35: a lamp switched on in the app goes off at its Off time by its own countdown. Needs the demo page in /tmp/s35 (see CLAUDE.md, Testing locally).
import asyncio
from playwright.async_api import async_playwright
L='demospotlight000lsc3'; P='demoxmastree0000lsc1'
ok=bad=0
def chk(n,c,x=''):
    global ok,bad
    ok+=bool(c); bad+=not c; print('OK  ' if c else 'FAIL',n,'' if c else x)
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); er=[]
        c=await b.new_context(viewport={'width':412,'height':900},is_mobile=True,has_touch=True,timezone_id='Europe/Berlin',geolocation={'latitude':52,'longitude':5},permissions=['geolocation'])
        await c.add_init_script("localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_first','{\"off\":1}')")
        g=await c.new_page(); g.on('pageerror',lambda e:er.append(str(e)))
        await g.clock.install(time='2026-12-26T09:50:00+01:00'); await g.goto('file:///tmp/s35/index.html'); await g.clock.run_for(9000)
        E=g.evaluate
        dev=lambda ks:E("([m,k])=>{const r=appCall('lsc',[m,'','','',JSON.stringify(k),'1'],5000);return r.then(x=>x.dps)}",[L,ks])
        async def raw():
            f=asyncio.ensure_future(dev(['31'])); 
            for _ in range(20):
                await g.clock.run_for(100)
                if f.done(): break
            return await f
        async def other(v):
            f=asyncio.ensure_future(E("([m,v])=>appCall('lsc',[m,'','',JSON.stringify(v),'','1'],5000)",[L,v]))
            for _ in range(20):
                await g.clock.run_for(100)
                if f.done(): break
            await f
        async def times(t,**k): await E("([m,t,k])=>{lscUpd(m,Object.assign({t,dw:1},k));lscPush(m)}",[L,t,k]); await g.clock.run_for(6000)
        T=lambda t,a,d='1111111',M=0,E_=1:{'E':E_,'M':M,'T':t,'D':d,'A':a,'B':0}
        left=lambda:E("m=>Math.round(lscLeft(lscOf(m)))",L); on=lambda:E("m=>lscIsOn(m)",L)
        now=lambda:E("()=>{const d=new Date();return d.getHours()*3600+d.getMinutes()*60+d.getSeconds()}")
        async def tap(): await E("m=>lscToggle(m)",L); await g.clock.run_for(1500)
        async def togo(h,m): return h*3600+m*60+8-await now()
        await E("m=>lscSet(m,false)",L); await g.clock.run_for(3000); chk('off',not await on())
        await times({'1':T('08:00',1),'2':T('10:00',0)}); chk('lamp off: writing times sends no countdown',not (await raw()).get('26'))
        await tap(); l,w=await left(),await togo(10,0); chk('icon on: countdown to 10:00:08',await on() and abs(l-w)<=2,f'{l} {w}')
        sch=await E("m=>document.querySelector(`.lsc-dev[data-lsc=\"${m}\"]`).innerText",L); chk('card: no auto-off line',' off in ' not in sch,sch); 
        await g.clock.run_for(5*60000); chk('still on at 09:55',await on())
        await g.clock.run_for(int((await togo(10,0)-12)*1000)); r=await raw(); chk('on until the Off time',r['20'] is True)
        await g.clock.run_for(14000); r=await raw(); chk('OFF seconds after 10:00',r['20'] is False,str(r)); await g.clock.run_for(16000); chk('card shows off',not await on())
        await g.clock.run_for(60000); r=await raw(); chk('stays off',r['20'] is False and not r['26'])
        # 3 minutes before
        n=await now(); m=n//60+3; t='%02d:%02d'%(m//60,m%60); await times({'1':T('08:00',1),'2':T(t,0)}); await tap(); l=await left(); chk('switched on 3 minutes before: short countdown',60<l<190,l)
        await tap(); r=await raw(); chk('icon off stops the countdown',r['20'] is False and not r['26'],str(r)); await g.clock.run_for(240000); r=await raw(); chk('so it does not come back on',r['20'] is False,str(r))
        # after today's Off time: tomorrow, unless that day is off
        await tap(); l=await left(); chk('after the Off time: tomorrow',86400-1200<l<86400,l); await tap()
        await times({'1':T('08:00',1),'2':T('09:00',0,'1111110')}); await tap(); l=await left(); chk('tomorrow (Sunday) on',80000<l<86400,l); await tap()
        await times({'1':T('08:00',1),'2':T('09:00',0,'0111111')}); await tap(); chk('no Off time tomorrow (Sunday): none',await left()==0,await left())
        # times changed while it is on
        await times({'1':T('08:00',1),'2':T('22:00',0)}); l,w=await left(),await togo(22,0); chk('Off time added while on',abs(l-w)<=3,f'{l} {w}')
        await times({'1':T('08:00',1),'2':T('23:00',0)}); l,w=await left(),await togo(23,0); chk('Off time later while on',abs(l-w)<=3,f'{l} {w}')
        await times({}); chk('times deleted while on: countdown stops',await left()==0 and await on(),await left())
        await times({'1':T('08:00',1),'2':T('22:00',0)}); await times({'1':T('08:00',1),'2':T('22:00',0)},ton=False); chk('schedules paused: countdown stops',await left()==0,await left()); await tap()
        # auto-off
        await times({'1':T('08:00',1),'2':T('22:00',0)},ton=True,ao=30); await tap(); l=await left(); chk('auto-off 30 min comes first',1700<l<=1800,l); await times({'1':T('08:00',1),'2':T('21:00',0)}); l=await left(); chk('auto-off stays when times change',1600<l<=1800,l); await tap()
        await E("m=>lscUpd(m,{ao:900})",L); await tap(); l,w=await left(),await togo(21,0); chk('auto-off 15 h: the Off time comes first',abs(l-w)<=3,f'{l} {w}'); await tap(); await E("m=>lscUpd(m,{ao:0})",L)
        # sun, switched off slot
        await times({'1':T('08:00',1),'2':T('00:30',0,M=2)}); await tap(); l=await left(); q=(await now()+l-8)/3600; chk('sunset + 30 min',16<q<18,q); await tap()
        await times({'1':T('08:00',1,E_=0),'2':T('22:00',0,E_=0)}); await tap(); chk('schedule switched off: none',await left()==0); await tap()
        # switched off in another app: our countdown must not switch it on again
        n=await now(); m=n//60+6; await times({'1':T('08:00',1),'2':T('%02d:%02d'%(m//60,m%60),0)}); await tap(); await other({'20':False}); await g.clock.run_for(20000); r=await raw(); chk('off in the LSC app: countdown stopped',r['20'] is False and not r['26'],str(r)); await g.clock.run_for(8*60000); r=await raw(); chk('and it stays off',r['20'] is False)
        # brightness slider from off, scene
        await times({'1':T('08:00',1),'2':T('22:00',0)}); await E("m=>lscDo(m,{bri:40},true)",L); await g.clock.run_for(1500); l,w=await left(),await togo(22,0); chk('slider switches it on: countdown too',abs(l-w)<=3,f'{l} {w}'); await E("m=>lscDo(m,{bri:60},true)",L); await g.clock.run_for(7000); l,w=await left(),await togo(22,0); chk('brightness later: countdown keeps going',abs(l-w)<=3,f'{l} {w}'); await tap()
        # a plug is not touched
        await E("m=>{lscUpd(m,{t:{1:{E:1,M:0,T:'08:00',D:'1111111',A:1,B:0},2:{E:1,M:0,T:'22:00',D:'1111111',A:0,B:0}}})}",P); chk('plug: nothing extra',await E("m=>JSON.stringify(lscAoVals(lscOf(m)))",P)=='{}')
        print('page errors',er); print(ok,'ok',bad,'bad'); await b.close()
asyncio.run(main())
