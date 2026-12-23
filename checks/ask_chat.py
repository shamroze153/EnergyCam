"""The chat's real answers on the page's real data; nothing is saved: python checks/ask_chat.py "140-H" <file of
questions, one a line, " || " between turns> [900]
"""
import os,sys; os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,os.getcwd())
import chatbot as cb
from streamlit.testing.v1 import AppTest
got={}
real=cb.render; import chat_help
def grab(make_ctx,*a,**k):
    if "ctx" in got: return
    got["ctx"]=1; c=make_ctx(); c["save"]=lambda *a:None; print("LASTS",[(m,c["last"](m[0])) for m in c["meters"]],sorted(n for n in c["room_names"] if "inance" in n)); out=[]
    for q in Q:
        s=cb.new_state()
        for part in q.split(" || "): 
            try: s,r,b=cb.step(s,part,c)
            except Exception as e: r=["!!! %s %s"%(type(e).__name__,e)]
            out.append((part,r))
    got["out"]=out; got["nudge"]=k.get("nudge")
cb.render=grab; import glob; sys._energycam_files={os.path.abspath(f):os.path.getmtime(f) for f in glob.glob(os.path.join(os.getcwd(),"*.py"))}
Q=[q.strip() for q in open(sys.argv[2],encoding="utf-8-sig").read().splitlines() if q.strip()]
at=AppTest.from_file(os.path.abspath("rooms_dashboard.py"),default_timeout=300); at.query_params["campus"]=sys.argv[1]; at.query_params["view"]="Today"; at.run(timeout=300)
print("exceptions",len(at.exception),"nudge",got.get("nudge"))
for q,r in got.get("out",[]):
    t="\n   ".join(str(x) if not isinstance(x,dict) else "{%s}"%", ".join(x)[:60] for x in r); print("\n>>",q,"\n  ",t[:int(sys.argv[3]) if len(sys.argv)>3 else 900])
