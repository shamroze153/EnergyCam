"""The two tabs behind a password, opened in this process with a password of its own (never the
real one): python checks/behind_the_door.py "140-H" Progress people=3 progress_more
"""
import sys,os,time; os.environ["PROGRESS_PASSWORD"]="test-door-only"; os.environ["MANAGEMENT_PASSWORD"]="test-door-only"; os.environ["DISRUPT_EDITION"]="full"
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import swallow; swallow.page()
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,os.getcwd())
from streamlit.testing.v1 import AppTest
camp,view=sys.argv[1],sys.argv[2]; steps=sys.argv[3:]
at=AppTest.from_file(os.path.abspath("rooms_dashboard.py"),default_timeout=250); at.query_params["campus"]=camp; at.query_params["view"]=view
def say(what,t):
    w=[x.value[:150] for x in at.warning]+[x.value[:150] for x in at.error]+[x.value[:150] for x in list(at.caption)+list(at.markdown) if "could not be" in x.value]
    print("%-8s %-20s %-22s %3.0f s | %d exc | %3d md %3d btn %d tgl"%(camp,view,what,time.time()-t,len(at.exception),len(at.markdown),len(at.button),len(at.toggle)),w or "",flush=True)
    for e in at.exception[:2]: print("     ",type(e).__name__,e.message[:120])
t=time.time(); at.run(timeout=250); say("the door",t)
box=[x for x in at.text_input if x.label=="Password"]; print("   password boxes:",len(box))
if box:
    t=time.time(); box[0].input("test-door-only"); b=[x for x in at.button if "→" in (x.label or "") and "Unlock" in x.label or "Open" in (x.label or "")]; (b[0].click() if b else box[0]).run(timeout=250); say("inside",t)
def press(prefix,n,what):
    k=[x.key for x in at.button if (x.key or "").startswith(prefix)]
    print("   %d buttons %s*"%(len(k),prefix))
    if len(k)>n: t=time.time(); at.button(key=k[n]).click().run(timeout=250); say(what+" %d"%n,t); return True
def bad(): return [x.value[:160] for x in at.warning if "could not be drawn" in x.value]+[e.message[:120] for e in at.exception]
least=[int(s[7:]) for s in steps if s.startswith("people=")]
if least:
    cards=[x.key for x in at.button if (x.key or "").startswith("prod_card_")]; print("   departments:",len(cards)); T0=time.time(); seen=0; wrong=0; slow=0
    for n,c in enumerate(cards):
        at.button(key=c).click().run(timeout=250)
        if bad(): wrong+=1; print("   department",n,bad(),flush=True)
        ids=[x.key for x in at.button if (x.key or "").startswith("prod_emp_")]
        for m,k in enumerate(ids[:least[0]]):
            t=time.time(); at.button(key=k).click().run(timeout=250); seen+=1; slow=max(slow,time.time()-t)
            if bad(): wrong+=1; print("   department",n,"person",m,bad(),flush=True)
            if m==0:
                for x in [x.key for x in at.toggle if (x.label or "").startswith("Details")]:
                    at.toggle(key=x).set_value(True).run(timeout=250)
                    if bad(): wrong+=1; print("   department",n,"person",m,"details",bad(),flush=True)
            if not any(x.key=="prod_up" for x in at.button): print("   no way back from",n,m); break
            at.button(key="prod_up").click().run(timeout=250)
        at.button(key="prod_back").click().run(timeout=250)
    print("   %d departments, %d report cards opened in %.0f s, slowest %.1f s, %d with a part missing"%(len(cards),seen,time.time()-T0,slow,wrong),flush=True)
for k in [s for s in steps if s.startswith("progress_")]:
    if any(x.key==k for x in at.toggle): t=time.time(); at.toggle(key=k).set_value(True).run(timeout=250); say(k,t)
    else: print("   no toggle",k,[x.key for x in at.toggle])
print("done"); swallow.report()
