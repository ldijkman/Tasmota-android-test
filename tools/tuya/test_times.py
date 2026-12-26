# Test for 29.34: times changed in the LSC / Tuya app show up in our Schedules. Needs the demo page in /tmp/s34 (index.html + demo-bridge.js, see CLAUDE.md, Testing locally).
import asyncio,json,base64
from playwright.async_api import async_playwright
P='demoxmastree0000lsc1'; L='demospotlight000lsc3'
def b64(b): return base64.b64encode(bytes(b)).decode()
def cell(s,e,on,off,days=127,en=1,ch=0):
    return [ch<<1|en,days,s>>8,s&255,e>>8,e&255,on>>8,on&255,off>>8,off&255]
def plug(*c): return b64(sum(c,[]))
def wake(h,m,days=127,en=1,fade=1,b=80): return [en,days,fade,h,m,2,80,100,b,0,0,0]
def slp(h,m,days=127,en=1,fade=1,x=0): return [en,days,fade,h,m,2,80,100,1,0,0]+[0]*x
def lst(*n): return b64([0,len(n)]+sum(n,[]))
FORM="""(()=>SCHEDS.map(n=>{const e=document.getElementById('en'+n).checked,a=slotValues('on'+n),b=slotValues('off'+n);return e||a.time!='00:00'||b.time!='00:00'?`${n}${e?'':'(off)'} ${a.mode||''}${a.time}-${b.mode||''}${b.time} ${daysStr(n)}`:0}).filter(Boolean).join(' | '))()"""
ok=bad=0
def chk(n,c,x=''):
    global ok,bad
    if c: ok+=1
    else: bad+=1
    print('OK  ' if c else 'FAIL',n,x if not c else '')
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); er=[]
        async def page():
            c=await b.new_context(viewport={'width':412,'height':900},is_mobile=True,has_touch=True,geolocation={'latitude':52,'longitude':5},permissions=['geolocation'])
            await c.add_init_script("localStorage.setItem('tas_tips_seen','1');localStorage.setItem('tas_first','{\"off\":1}')")
            g=await c.new_page(); g.on('pageerror',lambda e:er.append(str(e))); await g.goto('file:///tmp/s34/index.html'); await g.wait_for_timeout(9000); return g
        async def other(g,m,v): await g.evaluate("([m,v])=>appCall('lsc',[m,'','',JSON.stringify(v),'','1'],5000)",[m,v])   # the LSC app writes
        async def raw(g,m,k): return (await g.evaluate("([m,k])=>appCall('lsc',[m,'','','','['+k+']','1'],5000)",[m,k]))['dps'].get(k)
        async def open_(g,m,w=4500):
            await g.evaluate("m=>openSchedView('lsc:'+m)",m); await g.wait_for_timeout(w); return await g.evaluate(FORM)
        async def close(g): await g.evaluate("closeSchedView()"); await g.wait_for_timeout(2500)
        async def note(g): return await g.evaluate("document.getElementById('schedRelayNote').textContent")
        async def save(g): await g.evaluate("saveTimers()"); await g.wait_for_function("!schedSaving",timeout=60000); await g.wait_for_timeout(700)
        async def setT(g,m,t): t={str(k):v for k,v in t.items()}; await g.evaluate("async([m,t])=>{lscUpd(m,{t,dw:1});await lscPush(m)}",[m,t]); await g.wait_for_timeout(300)
        T=lambda t,a,d='1111111',M=0:{'E':1,'M':M,'T':t,'D':d,'A':a,'B':0}
        g=await page()
        # --- his own plug
        await setT(g,P,{1:T('05:00',1),2:T('06:30',0),3:T('16:00',1),4:T('22:00',0)})
        chk('same bytes as his real plug',await raw(g,P,'42')=='AX8BLAGIAFoAAgF/A8AFKgFoAAI=')
        f=await open_(g,P); chk('nothing changed',f=='1 05:00-06:30 1111111 | 2 16:00-22:00 1111111',f); await close(g)
        await other(g,P,{'42':plug(cell(300,392,90,2),cell(960,1322,360,2,0b0111110))})
        f=await open_(g,P); chk('days removed in the LSC app',f=='1 05:00-06:30 1111111 | 2 16:00-22:00 0111110',f); print('    ',await note(g)); await g.screenshot(path='/tmp/s34/a.png'); await close(g)
        await other(g,P,{'42':plug(cell(960,1322,360,2,0b0111110))}); f=await open_(g,P); chk('schedule 1 deleted there',f=='2 16:00-22:00 0111110',f); await close(g)
        await other(g,P,{'42':plug(cell(960,1322,360,2,0b0111110,0))}); f=await open_(g,P); chk('switched off there: inactive, times kept',f=='2(off) 16:00-22:00 0111110',f)
        await g.evaluate("document.getElementById('en2').checked=true;schedState(2)"); await save(g); chk('active again from our app',await raw(g,P,'42')==plug(cell(960,1322,360,2,0b0111110)),await raw(g,P,'42')); await close(g)
        await other(g,P,{'42':plug(cell(960,1200,30,10),cell(1000,1322,322,1))}); f=await open_(g,P); n=await note(g); chk('real cycle is not shown as a schedule',f=='1 16:40-22:02 1111111' ,f); chk('but is named','16:00–20:00 (30 min on, 10 min off' in n,n); await g.screenshot(path='/tmp/s34/b.png')
        await g.evaluate("document.getElementById('off1').value='23:00'"); await save(g); chk('our Save keeps that cycle',await raw(g,P,'42')==plug(cell(1000,1382,380,2),cell(960,1200,30,10)),await raw(g,P,'42')); await close(g)
        await other(g,P,{'42':''}); f=await open_(g,P); chk('all deleted there',f=='',f); chk('no old cycle note','Also inside' not in await note(g)); await close(g)
        # sunrise stays
        await setT(g,P,{1:T('00:30',1,M=2),2:T('23:00',0)}); r=base64.b64decode(await raw(g,P,'42')); await other(g,P,{'42':b64([r[0],0b0000010]+list(r[2:]))}); f=await open_(g,P); chk('sunset stays sunset when only days change',f.startswith('1 200:30-23:00 0100000'),f); await close(g)
        # one wrong read
        before=await g.evaluate("m=>JSON.stringify(lscOf(m).t)",P)
        await g.evaluate("""m=>{const o=appCall;let n=0;window.__o=o;appCall=async(f,a,t)=>{const r=await o(f,a,t);if(f==='lsc'&&a[0]===m&&!a[3]&&++n===1)r.dps['42']='';return r}}""",P)
        f=await open_(g,P); chk('one wrong read changes nothing',before==await g.evaluate("m=>JSON.stringify(lscOf(m).t)",P)); await g.evaluate("()=>{appCall=__o}"); await close(g)
        # no answer
        await g.evaluate("""m=>{window.__o=appCall;appCall=async(f,a,t)=>{if(f==='lsc'&&a[0]===m)throw new Error('no answer from the device');return __o(f,a,t)}}""",P)
        f=await open_(g,P); n=await note(g); chk('no answer: saved copy + note',f.startswith('1 2') and n.startswith('⚠ No answer'),f+n[:60]); await g.evaluate("()=>{appCall=__o}"); await close(g)
        # our change that is not in the plug yet wins
        await g.evaluate("m=>{const t=lscOf(m).t;t[2].T='22:15';lscUpd(m,{t,dw:1})}",P); f=await open_(g,P,1500); chk('our unsent change is not lost','22:15' in f,f); await close(g); await g.wait_for_timeout(16000)
        # refresh without opening
        await other(g,P,{'42':plug(cell(600,662,60,2))}); await g.wait_for_timeout(36000); t=await g.evaluate("m=>[JSON.stringify(lscOf(m).t),document.querySelector(`.lsc-dev[data-lsc=\"${m}\"] .sch`).innerText]",P); chk('card follows by itself','10:00' in t[0] and ('10:00' in t[1] or '11:00' in t[1]),str(t))
        # --- lamp
        await setT(g,L,{1:T('07:00',1),2:T('23:15',0)}); w0=await raw(g,L,'32'); s0=await raw(g,L,'31'); f=await open_(g,L); chk('lamp unchanged',f=='1 07:00-23:15 1111111',f); await close(g)
        await other(g,L,{'32':lst(wake(7,0,62)),'31':lst(slp(23,15,62))}); f=await open_(g,L); chk('lamp: days removed',f=='1 07:00-23:15 0111110',f); print('    ',(await note(g))[:200]); await close(g)
        await other(g,L,{'32':lst(wake(7,0,62)),'31':b64([0,0])}); f=await open_(g,L); n=await note(g); chk('lamp: only On left is named, not shown wrong',f=='' and 'on 07:00, Mo Tu We Th Fr' in n,f+n)
        await g.evaluate("""()=>{const n=2;document.getElementById('en2').checked=true;schedState(2);setSlot('on2',{Mode:0,Time:'18:00'});setSlot('off2',{Mode:0,Time:'20:00'});for(let q=0;q<7;q++)document.getElementById(`d2_${q}`).checked=true}"""); await save(g)
        w=base64.b64decode(await raw(g,L,'32')); chk('lamp: our Save keeps the lone On',w[1]==2 and list(w[14:26])==wake(7,0,62),str(list(w))); await close(g)
        await other(g,L,{'32':lst(wake(6,30,127,1,2,40)),'31':lst(slp(22,0,127,1,2,1))}); f=await open_(g,L); x=await g.evaluate("m=>{const x=lscOf(m);return [x.fd,x.t,x.s12]}",L); chk('lamp: other times, fade 10 min, 40 %','06:30-22:00 1111111' in f and x[0]==2 and [v for v in x[1].values() if v['A']==1][0]['B']==40 and x[2]==1,f+str(x)); await close(g)
        # --- a device that is new in our app, with times made in the LSC app
        g=await page(); await other(g,P,{'42':plug(cell(480,542,60,2,62))}); await g.evaluate("m=>{const a=lscList(),x=a.find(y=>y.m===m);['t','dv','dm','dc','dw','sd'].forEach(k=>delete x[k]);lscSave(a)}",P)
        f=await open_(g,P); chk('new device: times found',f=='1 08:00-09:00 0111110',f); await close(g)
        # strip with 4 outlets: one outlet only
        S='demoworkbench000lsc2'; await g.evaluate("m=>{const a=lscList(),x=a.find(y=>y.m===m);x.c['42']={c:'cycle_time',s:0};lscSave(a)}",S); await setT(g,S,{1:T('08:00',1),2:T('09:00',0)}); r=base64.b64decode(await raw(g,S,'42')); chk('strip: 4 cells',len(r)==40)
        await other(g,S,{'42':b64(list(r[:40])+cell(600,700,98,2,127,1,2))}); f=await open_(g,S); chk('strip: time of one outlet stays separate',f=='1 08:00-09:00 1111111' and 'Also inside' in await note(g),f+await note(g)); print('    ',await note(g)); await g.screenshot(path='/tmp/s34/c.png'); await close(g)
        print('page errors',er); print(ok,'ok',bad,'bad'); await b.close()
asyncio.run(main())
