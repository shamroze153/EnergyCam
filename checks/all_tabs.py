"""Every tab of one campus and every ?only= page, for exceptions and parts that could not be
drawn: python checks/all_tabs.py "140-H" | "141-C/D" | only
"""
import sys,os,time; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import swallow; swallow.page()
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,os.getcwd())
from streamlit.testing.v1 import AppTest
import nav_sections as n
camp=sys.argv[1]; what=[("view",v) for _,_,vs in n.SECTIONS for v in vs] if camp!="only" else [("only",o) for o in ("actimes","seats","ac","emergency","ceo")]+[("","")]
skip=set(sys.argv[2].split(",")) if len(sys.argv)>2 else set()
for k,v in what:
    if v in skip: continue
    for theme in ("light",):
        at=AppTest.from_file(os.path.abspath("rooms_dashboard.py"),default_timeout=200)
        if camp!="only": at.query_params["campus"]=camp
        if k: at.query_params[k]=v
        t=time.time()
        try: at.run(timeout=200)
        except Exception as e: print("%-8s %-20s %s"%(camp,v,str(e)[:90]),flush=True); continue
        w=[x.value[:170] for x in at.warning]+[x.value[:170] for x in at.error]+[x.value[:150] for x in list(at.caption)+list(at.markdown) if "could not be" in x.value]
        print("%-8s %-20s %3.0f s | %d exc | %3d md %3d html %2d btn"%(camp,v or "front door",time.time()-t,len(at.exception),len(at.markdown),len(at.get("iframe")),len(at.button)),"|" if w else "",w or "",flush=True)
        for e in at.exception[:2]: print("     ",e.message[:160])
print("done",camp,flush=True)

swallow.report()
