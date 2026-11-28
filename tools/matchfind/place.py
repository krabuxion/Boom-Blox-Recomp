import subprocess, re, struct, sys, collections
import msl
D=msl.d; t=struct.unpack('>18I',D[0:72]); a=struct.unpack('>18I',D[72:144]); s=struct.unpack('>18I',D[144:216])
def rd(addr,n):
    for i in range(18):
        if s[i] and a[i]<=addr<a[i]+s[i]: o=t[i]+addr-a[i]; return D[o:o+n]
def w(addr): return struct.unpack('>I',rd(addr,4))[0]
def analyze(f):
    obj='/tmp/q_%s.o'%f
    fn=msl.funcs(obj)
    # text base: first function found
    sec=subprocess.run([msl.B+'objdump','-t','-w',obj],capture_output=True,text=True).stdout
    syms={}
    for l in sec.splitlines():
        m=re.match(r'([0-9a-f]{8}) (.{7}) (\S+)\s+([0-9a-f]{8})\s+(\S+)',l)
        if m: syms[m.group(5)]=(m.group(3),int(m.group(1),16))
    fa={}
    for n,(ws,ms) in fn.items():
        h=msl.search(ws,ms)
        if h: fa[n]=h[0]
    if not fa: return None
    n0=min(fa,key=lambda k:syms[k][1]); text_base=fa[n0]-syms[n0][1]
    rel=subprocess.run([msl.B+'readelf','-rW',obj],capture_output=True,text=True).stdout
    sizes={}
    for l in subprocess.run([msl.B+'readelf','-SW',obj],capture_output=True,text=True).stdout.splitlines():
        m=re.search(r'\] (\.\w+)\s+\w+\s+\w+\s+\w+\s+(\w+)',l)
        if m: sizes[m.group(1)]=int(m.group(2),16)
    pend={}; bases=collections.defaultdict(set)
    for l in rel.splitlines():
        m=re.match(r'([0-9a-f]{8})\s+\w+\s+(R_PPC_\w+)\s+\w+\s+(\S+) \+ (-?\d+)',l)
        if not m: continue
        off=int(m.group(1),16); typ=m.group(2); sym=m.group(3); add=int(m.group(4))
        if sym not in syms or syms[sym][0]==".text": continue
        sname,sval=syms[sym]
        ins=w((text_base+off)&~3)
        if 'SDA21' in typ:
            ra=(ins>>16)&31; imm=ins&0xFFFF; imm-= 0x10000 if imm&0x8000 else 0
            reg={2:0x805ED800,13:0x805E9100}.get(ra)
            if reg is None: continue
            bases[sname].add(reg+imm-sval-add)
        elif typ=='R_PPC_ADDR16_HA': pend[(sym,add)]=('ha',ins&0xFFFF)
        elif typ=='R_PPC_ADDR16_LO':
            pend.setdefault((sym,add),None)
            lo=ins&0xFFFF; lo-=0x10000 if lo&0x8000 else 0
            h=pend.get((sym,add))
            if h: bases[sname].add((h[1]<<16)+lo-sval-add)
    return text_base,{k:v for k,v in bases.items()},sizes
if __name__=='__main__':
    for f in sys.argv[1:]:
        r=analyze(f)
        if not r: print(f,'no code match'); continue
        tb,b,sz=r; print(f,'text %08X size %X'%(tb,sz['.text']),{k:[hex(x) for x in v] for k,v in b.items()},{k:hex(v) for k,v in sz.items() if k in('.rodata','.sdata2','.data','.sdata')})
