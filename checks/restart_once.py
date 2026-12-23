"""Restart the loop once through Windows' Task Scheduler (never WMI, never a second loop):

    python checks/restart_once.py <a scratch folder>
    schtasks /Run /TN "Disrupt Workplace watchdog test"      wait 25 s
    schtasks /Delete /TN "Disrupt Workplace watchdog test" /F

Not while night_jobs.py runs: it is the loop's child and would end with it.
"""
import sys, os, subprocess
from datetime import datetime
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); import loop_watchdog as wd
x=wd.task_xml("%s\\%s"%(os.environ["USERDOMAIN"],os.environ["USERNAME"]), os.path.join(os.path.dirname(sys.executable),"pythonw.exe"), datetime(2027,12,1))
x=x.replace("      <Repetition><Interval>PT10M</Interval></Repetition>\n","").replace('loop_watchdog.py"</Arguments>','loop_watchdog.py" --now</Arguments>')
assert "--now" in x and "PT10M" not in x
p=os.path.join(sys.argv[1],"once.xml"); open(p,"w",encoding="utf-16").write(x)
print(subprocess.run(["schtasks","/Create","/TN","Disrupt Workplace watchdog test","/XML",p,"/F"]).returncode)
