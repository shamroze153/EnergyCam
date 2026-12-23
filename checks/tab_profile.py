"""What a cold opening spends its time on: python checks/tab_profile.py ["140-H|Energy"]
"""
import os,sys,time,cProfile,pstats,threading,io; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,os.getcwd()); H=os.getcwd()
from streamlit.testing.v1 import AppTest
P=[]
def boot(*a):
    p=cProfile.Profile(); P.append(p); p.enable()
at=AppTest.from_file(os.path.abspath("rooms_dashboard.py"),default_timeout=200)
if len(sys.argv)>1: at.query_params["campus"],at.query_params["view"]=sys.argv[1].split("|")
threading.setprofile(boot); t0=time.time(); at.run(timeout=200); w=time.time()-t0; threading.setprofile(None)
for p in P:
    try: p.disable()
    except Exception: pass
st=None; o=io.StringIO()
for p in P:
    try: st=pstats.Stats(p,stream=o) if st is None else (st.add(p) or st)
    except TypeError: pass
sh=lambda l: l.replace(H+"\\","").replace(os.path.join(sys.prefix,"Lib"),"~").replace("~\\site-packages\\","~")[:125]
st.sort_stats("cumulative").print_stats(260); print("===== first %.1f"%w)
print("\n".join(sh(l) for l in o.getvalue().splitlines()[8:] if ("rooms_dashboard.py" in l or "psycopg2" in l or "method 'execute'" in l or "fetch" in l or "_data.py" in l or "\\hfm_energy_project\\" in l or "imp" in l) and "site-packages\\streamlit" not in l)[:7000])
o.truncate(0); o.seek(0); st.sort_stats("tottime").print_stats(16); print("\n".join(sh(l) for l in o.getvalue().splitlines()[7:26]))
