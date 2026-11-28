import sys,os,json,shutil
sys.path.insert(0,'/home/claude/work/cid')
import place2
P='/home/claude/work/dtk-template/'; O='/home/claude/work/ogws/'
def trymod(path,comp='GC/3.0a5.2',register=True):
    """path like src/revolution/BASE/PPCArch.c ; analyzes the edited copy in dtk-template/src"""
    scratch=path.replace('.c','_mod.c').replace('.cpp','_mod.cpp')
    shutil.copy(P+path,O+scratch)
    try: r=place2.analyze(scratch,comp)
    finally: os.remove(O+scratch)
    r['file']=path
    print(path,'OK' if r['ok'] else 'FAIL '+r['why'],{k:hex(v) for k,v in r.get('base',{}).items()})
    if r['ok'] and register:
        R=[x for x in json.load(open('/tmp/place_res3.json')) if x['file']!=path]; R.append(r)
        json.dump(R,open('/tmp/place_res3.json','w'),default=list)
    return r
if __name__=='__main__': trymod(sys.argv[1])
