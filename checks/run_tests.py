"""Every test, six side by side (about a minute): python checks/run_tests.py <a folder for its times> [6] [only:test_a.py,test_b.py]

test_camera.py is a tool, not a test: "1 failed" of it is green.
"""
import glob,subprocess,sys,time,os
from concurrent.futures import ThreadPoolExecutor
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); only=[a[5:].split(",") for a in sys.argv if a.startswith("only:")]
jobs=[[t] for t in sorted(glob.glob("test_*.py")) if t!="test_progress.py" and (not only or t in only[0])]
if not only or "test_progress.py" in only[0]: jobs=[["test_progress.py","%d/4"%k] for k in (1,2,3,4)]+jobs
def run(j):
    t=time.time(); p=subprocess.run([sys.executable,*j],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,creationflags=0x4000); return j,p.returncode,time.time()-t,p.stdout.decode("utf-8","replace")
import json
TF=os.path.join(sys.argv[1],"times.json"); W=json.load(open(TF)) if os.path.exists(TF) else {}
jobs.sort(key=lambda j:-W.get(" ".join(j),999)); T=time.time(); bad=0
with ThreadPoolExecutor(int(sys.argv[2])) as ex:
    for j,c,s,o in ex.map(run,jobs):
        W[" ".join(j)]=round(s,1)
        if c: bad+=1; print("FAILED",j,c); print("\n".join([l for l in o.splitlines() if "FAIL" in l or "->" in l or "Error" in l][:12]) or o[-900:])
json.dump(W,open(TF,"w")); print("longest",sorted(W.items(),key=lambda x:-x[1])[:8])
print(len(jobs),"runs,",bad,"failed,","%.0f s"%(time.time()-T))
