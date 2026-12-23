"""import this first: every `except` of the project's own files, as loaded in THIS process only, says what it caught"""
import ast,sys,os,builtins,collections,importlib.machinery as im
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SEEN=collections.Counter(); sys.dont_write_bytecode=True; sys.pycache_prefix=os.path.join(__import__("tempfile").gettempdir(),"energycam_nopyc")
def note(where):
    t,e,tb=sys.exc_info(); n=t.__name__
    if n in ("StopIteration","RerunException","StopException","ModuleNotFoundError","ImportError","FileNotFoundError") and n!="FileNotFoundError": return
    last=("?",0)
    while tb:
        f=tb.tb_frame.f_code.co_filename
        if f.lower().startswith(HERE.lower()): last=(os.path.basename(f),tb.tb_lineno)
        tb=tb.tb_next
    SEEN[(n,"%s:%d"%last,where,str(e)[:80].replace("\n"," "))]+=1
builtins.__swallow__=note
class V(ast.NodeTransformer):
    def __init__(s,f): s.f=f
    def visit_ExceptHandler(s,n):
        s.generic_visit(n); c=ast.Expr(ast.Call(ast.Name("__swallow__",ast.Load()),[ast.Constant("%s:%d"%(s.f,n.lineno))],[])); ast.copy_location(c,n); ast.fix_missing_locations(c); n.body.insert(0,c); return n
old=im.SourceFileLoader.source_to_code
def stc(self,data,path,**k):
    p=os.path.abspath(str(path))
    if p.lower().startswith(HERE.lower()): return compile(V(os.path.basename(p)).visit(ast.parse(data)),path,"exec",dont_inherit=True)
    return old(self,data,path,**k)
im.SourceFileLoader.source_to_code=stc
def page():
    import streamlit.runtime.scriptrunner.magic as m
    was=m.add_magic
    def add(code,script_path):
        t=was(code,script_path); return V("rooms_dashboard.py").visit(t)
    m.add_magic=add
def report(least=1):
    for (k,at,by,msg),c in sorted(SEEN.items(),key=lambda x:(x[0][0],-x[1])):
        if c>=least: print("SWALLOWED %5d %-20s raised %-30s caught %-30s %s"%(c,k,at,by,msg))
