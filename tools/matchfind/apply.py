import json, re, sys, os, shutil, collections
P='/home/claude/work/dtk-template/'; BK='/home/claude/work/backup_pre_sdk/'
excl=set(json.load(open('/tmp/exclude.json'))) if os.path.exists('/tmp/exclude.json') else set()
import re as _re, bisect as _bis
def _spans():
    out=[]
    for l in open(BK+'symbols.txt'):
        m=_re.match(r'^(\S+) = (\.\w+):0x([0-9A-Fa-f]+);.*size:0x([0-9A-Fa-f]+)',l)
        if m: out.append((int(m.group(3),16),int(m.group(3),16)+int(m.group(4),16)))
    return sorted(out)
_SP=_spans(); _ST=[x[0] for x in _SP]
def _inside(addr):
    i=_bis.bisect_right(_ST,addr)-1
    for j in range(max(0,i-2),min(len(_SP),i+3)):
        a,b=_SP[j]
        if a<addr<b: return True
    return False
res=[]
badstart=[]
for r in json.load(open('/tmp/place_res3.json')):
    if not r['ok'] or r['file'] in excl: continue
    if any(_inside(b) for sn,b in r['base'].items() if sn in ('.text','.init')):
        badstart.append(r['file']); continue
    res.append(r)
if badstart: print('rejected (start inside an existing function):',[x.split('/')[-1] for x in badstart])
sym=open(BK+'symbols.txt').read().split('\n'); sp=open(BK+'splits.txt').read().rstrip('\n')+'\n'; cf=open(BK+'configure.py').read()
pat=re.compile(r'^(\S+) = (\.\w+):0x([0-9A-Fa-f]+);(.*)$')
byaddr={}; names=collections.Counter()
for i,l in enumerate(sym):
    m=pat.match(l)
    if m: byaddr.setdefault(int(m.group(3),16),[]).append(i); names[m.group(1)]+=1
auto=re.compile(r'^(fn_|lbl_|jumptable_|gap_|zz_|sdata_|lit_|@)')
log=[]
def rename(addr,new,why):
    if addr not in byaddr: log.append(('noentry',new,hex(addr),why)); return
    for i in byaddr[addr]:
        m=pat.match(sym[i]); old=m.group(1)
        if old==new: return
        if not auto.match(old): log.append(('conflict',old,new,hex(addr))); return
        if names[new]>0: log.append(('dupname',new,hex(addr))); return
        sym[i]=sym[i].replace(old+' = ',new+' = ',1); names[old]-=1; names[new]+=1; return
ranges=[]
starts=collections.defaultdict(list)
for r in res:
    for sn,b in r['base'].items(): starts[sn].append(b)
import bisect
symspans=[]
for l in sym:
    m=pat.match(l) if False else re.match(r'^(\S+) = (\.\w+):0x([0-9A-Fa-f]+);.*size:0x([0-9A-Fa-f]+)',l)
    if m: symspans.append((int(m.group(3),16),int(m.group(3),16)+int(m.group(4),16),m.group(2)))
symspans.sort()
_st=[x[0] for x in symspans]
def endof(r,sn):
    e0=endof0(r,sn)
    i=bisect.bisect_right(_st,e0-1)-1
    # find symbol containing e0 strictly inside
    for j in range(max(0,i-3),min(len(symspans),i+4)):
        a,b,_=symspans[j]
        if a<e0<b and a>=r['base'][sn]:
            nxt=[x for x in starts[sn] if x>=e0]
            e0=min(b,min(nxt)) if nxt else b
    if e0%4:
        nxt=[x for x in starts[sn] if x>=e0]
        e4=(e0+3)//4*4
        e0=min(e4,min(nxt)) if nxt else e4
    return e0
def endof0(r,sn):
    b=r['base'][sn]; e=b+r['size'][sn]; a=max(r['align'][sn],4)
    e2=(e+a-1)//a*a
    nxt=[x for x in starts[sn] if x>=e]
    if nxt: e2=min(e2,min(nxt))
    return e2
secorder=['.init','.text','.rodata','.data','.sdata','.sdata2','.sbss','.bss','.sbss2']
for r in res:
    unit=r['file'].replace('src/','',1)
    lines=[]
    for sn in secorder:
        if sn in r['base'] and r['size'][sn]:
            b=r['base'][sn]; e=endof(r,sn)
            lines.append('\t%-11s start:0x%08X end:0x%08X'%(sn,b,e)); ranges.append((b,e,unit,sn))
    sp+='\n%s:\n%s\n'%(unit,'\n'.join(lines))
    for n,(a,sn,size,ty) in r['defs'].items(): rename(a,n,unit)
    for n,al in r['ext'].items():
        if len(al)==1: rename(al[0],n,unit)
        else: log.append(('multiaddr',n,[hex(x) for x in al]))
# overlap check
ranges.sort()
ov=[(a,b) for a,b in zip(ranges,ranges[1:]) if a[1]>b[0] and a[3]==b[3]]
open(P+'config/RBKP69/symbols.txt','w').write('\n'.join(sym)); open(P+'config/RBKP69/splits.txt','w').write(sp)
# configure.py objects
def lib_of(f):
    if f.startswith('src/runtime'): return 'Runtime.PPCEABI.H'
    if f.startswith('src/MetroTRK'): return 'MetroTRK'
    return 'RVL_SDK'
groups=collections.defaultdict(list)
for r in res: groups[lib_of(r['file'])].append(r['file'].replace('src/','',1))
block=''
for lib,fl in groups.items():
    block+='    {\n        "lib": "%s",\n        "mw_version": "GC/3.0a5.2",\n        "cflags": %s,\n        "shift_jis": True,\n        "progress_category": "sdk",\n        "objects": [\n'%(lib,'cflags_rvl' if lib=='RVL_SDK' else ('cflags_rvl_rt' if lib.startswith('Runtime') else 'cflags_rvl_trk'))
    for f in sorted(fl): block+='            Object(Matching, "%s"),\n'%f
    block+='        ],\n    },\n'
cf=cf.replace('        ],\n    },\n]\n','        ],\n    },\n'+block+']\n',1) if '"MSL_C"' in cf else cf
flags='''
# SDK/runtime flags (GC/3.0a5.2); matched against the SDK code in the DOL
cflags_rvl_base = [
    "-nodefaults", "-proc gekko", "-align powerpc", "-enum int", "-fp hardware",
    "-Cpp_exceptions off", "-O4,p", "-inline auto", '-pragma "cats off"',
    '-pragma "warn_notinlined off"', "-maxerrors 1", "-nosyspath", "-RTTI off",
    "-fp_contract on", "-str reuse", "-i include", "-i include/MSL",
    "-i include/MSL/internal", f"-DBUILD_VERSION={version_num}", "-DVERSION_RSPE01_01",
    "-ir include/revolution/BTE", "-DREVOLUTION", "-DNDEBUG=1", "-W off",
]
cflags_rvl = [*cflags_rvl_base, "-enc SJIS", "-fp_contract off", "-ipa file"]
cflags_rvl_rt = [*cflags_rvl_base, "-use_lmw_stmw on", "-str reuse,pool,readonly", "-fp_contract off", "-D_IEEE_LIBM"]
cflags_rvl_trk = [*cflags_rvl_base, "-use_lmw_stmw on", "-str reuse,pool,readonly", "-inline deferred", "-sdata 0"]
'''
cf=cf.replace('# REL flags',flags+'\n# REL flags',1)
open(P+'configure.py','w').write(cf)
json.dump({'units':[r['file'] for r in res],'log':log,'overlaps':ov},open('/tmp/apply_log.json','w'),default=list)
print(len(res),'units;',collections.Counter(x[0] for x in log),'overlaps',len(ov))
