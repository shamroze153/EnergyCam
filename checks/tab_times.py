"""How long every tab takes to open, first and again: python checks/tab_times.py
"""
import os,sys,time; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,os.getcwd())
import profile_view as pv
from streamlit.testing.v1 import AppTest
import nav_sections
tabs=[(None,None)]+[(c,t) for c in ("140-H","141-C/D") for t in ("Today","Overview","Monitor","Who comes when","Rooms","Desks","Empty time","Energy","Savings & peak","3D","AI Facility Manager","Office use","Assets","Reports","Numbers","Live","Simulator")]
def run(c,t):
    at=AppTest.from_file(os.path.abspath("rooms_dashboard.py"),default_timeout=200)
    if c: at.query_params["campus"]=c
    if t: at.query_params["view"]=t
    t0=time.time(); at.run(timeout=200); return time.time()-t0,len(at.exception)
for c,t in tabs:
    a,e=run(c,t); b,_=run(c,t); d,_=run(c,t); print("%-8s %-22s first %5.1f  then %4.1f %4.1f  %s"%(c or "",t or "front door",a,b,d,e or ""),flush=True)
