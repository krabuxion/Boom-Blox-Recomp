import subprocess, os, re, struct, sys, collections
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection
import msl, sdk
D=msl.d
_t=struct.unpack('>18I',D[0:72]); _a=struct.unpack('>18I',D[72:144]); _s=struct.unpack('>18I',D[144:216])
SEGS=[(_a[i],_t[i],_s[i],i) for i in range(18) if _s[i]]
def rd(addr,n):
    for a,t,s,i in SEGS:
        if a<=addr and addr+n<=a+s: return D[t+addr-a:t+addr-a+n]
def w(addr): return struct.unpack('>I',rd(addr,4))[0]
DATA_SECS={'.rodata','.data','.sdata','.sdata2','.init','.text'}
NOBITS={'.bss','.sbss','.sbss2'}
R_ADDR32,R_ADDR16,R_ADDR16_LO,R_ADDR16_HI,R_ADDR16_HA,R_REL24,R_SDA21=1,3,4,5,6,10,109
def load(obj):
    f=open(obj,'rb'); e=ELFFile(f)
    secs={}; 
    for s in e.iter_sections():
        if s.name in ('.text','.data','.rodata','.sdata','.sdata2','.sbss','.bss','.sbss2','.ctors','.dtors','extab','extabindex','.init'):
            secs[s.name]={'size':s['sh_size'],'align':s['sh_addralign'],'data':(s.data() if s['sh_type']!='SHT_NOBITS' else None),'idx':e.get_section_index(s.name)}
    symtab=e.get_section_by_name('.symtab'); syms=[]
    names={v['idx']:k for k,v in secs.items()}
    for sy in symtab.iter_symbols():
        sh=sy['st_shndx']; sh=0 if sh=='SHN_UNDEF' else (0xfff1 if sh=='SHN_ABS' else (0xfff2 if sh=='SHN_COMMON' else sh))
        syms.append({'name':sy.name,'shndx':sh,'value':sy['st_value'],'size':sy['st_size'],'bind':sy['st_info']['bind'],'type':sy['st_info']['type']})
    relocs=collections.defaultdict(list)
    for s in e.iter_sections():
        if isinstance(s,RelocationSection):
            tgt=e.get_section(s['sh_info']).name
            for r in s.iter_relocations():
                relocs[tgt].append((r['r_offset'],r['r_info_type'],r['r_info_sym'],r['r_addend']))
    return secs,syms,relocs,names
def masks(sec,relocs):
    d=sec['data']; n=len(d)//4
    ws=list(struct.unpack('>%dI'%n,d[:n*4])); ms=[0xFFFFFFFF]*n
    for off,typ,si,add in relocs:
        k=off//4
        if k>=n: continue
        if typ==R_REL24: ms[k]&=0xFC000003
        elif typ==R_SDA21: ms[k]&=0xFFE00000 if False else 0xFC000000|0x0 if False else 0xFFE00000
        elif typ in (R_ADDR16,R_ADDR16_LO,R_ADDR16_HI,R_ADDR16_HA):
            ms[k]&=0xFFFF0000 if off%4==2 else 0x0000FFFF
        elif typ==R_ADDR32: ms[k]=0
        else: ms[k]=0
    return ws,ms
def find_text(ws,ms,limit=8):
    try: k=next(i for i,m in enumerate(ms) if m==0xFFFFFFFF and ws[i] not in (0,0x4E800020,0x60000000))
    except StopIteration: return []
    hits=[]
    for p in msl.idx.get(ws[k],[]):
        st=p-k
        if st<0 or st+len(ws)>len(msl.words): continue
        if all((msl.words[st+i]&ms[i])==(ws[i]&ms[i]) for i in range(len(ws))): hits.append(msl.base[st])
        if len(hits)>=limit: break
    return hits
_didx=None
def dindex():
    global _didx
    if _didx is None:
        _didx={}
        for a,t,sz,i in SEGS:
            if a<0x80008000: continue
            for j in range(0,sz,4):
                _didx.setdefault(struct.unpack('>I',D[t+j:t+j+4])[0],[]).append(a+j)
    return _didx
def find_data(ws,ms):
    try: k=next(i for i,m in enumerate(ms) if m==0xFFFFFFFF and ws[i] not in (0,))
    except StopIteration: return []
    hits=[]
    for p in dindex().get(ws[k],[]):
        st=p-4*k; d=rd(st,len(ws)*4)
        if d is None: continue
        dw=struct.unpack('>%dI'%len(ws),d)
        if all((dw[i]&ms[i])==(ws[i]&ms[i]) for i in range(len(ws))): hits.append(st)
        if len(hits)>3: break
    return hits
def func_text_base(secs,syms,relocs,names):
    t=secs['.text']; ws,ms=masks(t,relocs['.text']); cands=None
    fs=[sy for sy in syms if sy['shndx']==t['idx'] and sy['type']=='STT_FUNC' and sy['size']>=4]
    for sy in sorted(fs,key=lambda x:-x['size']):
        a=sy['value']//4; b=a+sy['size']//4
        fw,fm=ws[a:b],ms[a:b]
        try: k=next(i for i,m in enumerate(fm) if m==0xFFFFFFFF)
        except StopIteration: continue
        hs=set()
        for p in msl.idx.get(fw[k],[]):
            st=p-k
            if st<0 or st+len(fw)>len(msl.words): continue
            if all((msl.words[st+i]&fm[i])==(fw[i]&fm[i]) for i in range(len(fw))): hs.add(msl.base[st]-sy['value'])
        if len(hs)>60: continue
        cands=hs if cands is None else cands&hs
        if cands is not None and len(cands)==0: return []
    return sorted(cands) if cands else []
def sec_of(syms,si,names):
    s=syms[si]
    if s['shndx'] in names.keys() or True:
        return names.get(s['shndx'])

def compile_obj(path,comp,out):
    exe=msl.T+'/compilers/'+comp+'/mwcceppc.exe'
    if os.path.exists(out): os.remove(out)
    ext=os.path.splitext(path)[1]; lang=['-lang=c++'] if ext=='.cpp' else ['-lang=c']
    r=subprocess.run([msl.wibo,sdk.sjis,exe]+sdk.flags(path)+lang+['-c',path,'-o',out],capture_output=True,text=True,cwd=msl.O,timeout=120)
    return os.path.exists(out)
def signed16(x): return x-0x10000 if x&0x8000 else x
def analyze(path,comp,fill=None):
    r=_analyze(path,comp,None,fill)
    if r['ok'] or not r.get('cands'): return r
    passed=[]
    for c in r['cands'][:8]:
        q=_analyze(path,comp,c)
        if q['ok']: passed.append(q)
    if len(passed)==1: return passed[0]
    return {'file':path,'ok':False,'why':'ambiguous: %d of %d candidates pass'%(len(passed),len(r['cands'])),'cands':r['cands'],'passed':passed}
def _analyze(path,comp,tb_override,fill=None):
    os.makedirs('/tmp/units',exist_ok=True)
    out='/tmp/units/'+re.sub(r'\W','_',path)+'.o'
    if not compile_obj(path,comp,out): return {'file':path,'ok':False,'why':'compile'}
    secs,syms,relocs,names=load(out)
    if '.text' not in secs or not secs['.text']['size']: return {'file':path,'ok':False,'why':'no text'}
    for bad in ('.ctors','.dtors','extab','extabindex'):
        if bad in secs and secs[bad]['size']: return {'file':path,'ok':False,'why':'has '+bad}
    ws,ms=masks(secs['.text'],relocs['.text']); hits=find_text(ws,ms)
    textmode='whole'
    if tb_override is not None: hits=[tb_override]
    elif len(hits)!=1:
        hits=func_text_base(secs,syms,relocs,names); textmode='funcs'
    if len(hits)!=1: return {'file':path,'ok':False,'why':'text hits %d'%len(hits),'cands':hits}
    tb=hits[0]; base={'.text':tb}; cand=collections.defaultdict(set); ext={}
    ha={}
    def target(sec,sbase,off,typ,si,add):
        ins=w((sbase+off)&~3)
        if typ==R_SDA21:
            ra=(ins>>16)&31; reg={2:0x805ED800,13:0x805E9100}.get(ra)
            if reg is None: return None
            return reg+signed16(ins&0xFFFF)
        if typ==R_REL24:
            li=ins&0x03FFFFFC; li-=0x4000000 if li&0x2000000 else 0; return sbase+off+li
        if typ==R_ADDR16_HA: ha[(si,add)]=ins&0xFFFF; return None
        if typ in (R_ADDR16_LO,):
            h=ha.get((si,add)); 
            return None if h is None else (h<<16)+signed16(ins&0xFFFF)
        if typ==R_ADDR32: return w(sbase+off)
        return None
    def process(secname):
        sb=base[secname]
        for off,typ,si,add in relocs.get(secname,[]):
            sy=syms[si]; t=target(secname,sb,off,typ,si,add)
            if t is None: continue
            if sy['shndx']==0: ext.setdefault(sy['name'],set()).add(t-add)
            else:
                sn=names.get(sy['shndx'])
                if sn and sn!='.text': cand[sn].add(t-sy['value']-add)
    # HA must precede LO in processing order: sort relocs by offset
    for k in relocs: relocs[k].sort(key=lambda r:(r[0]//4,0 if r[1]==R_ADDR16_HA else 1))
    process('.text')
    if '.init' in secs and secs['.init']['size']:
        wsi,msi=masks(secs['.init'],relocs.get('.init',[])); hi=find_text(wsi,msi)
        if len(hi)!=1: return {'file':path,'ok':False,'why':'init hits %d'%len(hi)}
        base['.init']=hi[0]; process('.init')
    for _ in range(3):
        for sn in list(cand):
            if sn not in base and len(cand[sn])==1: base[sn]=list(cand[sn])[0]
        for sn in ('.data','.rodata','.sdata','.sdata2'):
            if sn in base and sn in relocs and secs[sn]['data'] is not None: process(sn)
    for sn,c in cand.items():
        if len(c)>1: return {'file':path,'ok':False,'why':'ambiguous base %s %s'%(sn,[hex(x) for x in c])}
    unknown=[]
    for sn,s in secs.items():
        if sn=='.text' or not s['size'] or sn in base: continue
        if s['data'] is not None:
            ws2,ms2=masks(s,relocs.get(sn,[])); h=find_data(ws2,ms2)
            if len(h)!=1:
                # try pointer-based placement: ADDR32 relocs to sections with known base
                cands=None
                for off,typ,si,add in relocs.get(sn,[]):
                    if typ!=R_ADDR32: continue
                    sy=syms[si]; tn=names.get(sy['shndx'])
                    if sy['shndx']==0 or tn not in base: continue
                    val=base[tn]+sy['value']+add
                    pos=set(p-off for p in dindex().get(val,[]))
                    cands=pos if cands is None else cands&pos
                    if cands is not None and not cands: break
                if cands:
                    good=[]
                    for c in sorted(cands)[:20]:
                        d=rd(c,len(ws2)*4)
                        if d is None: continue
                        dw=struct.unpack('>%dI'%len(ws2),d)
                        if all((dw[i]&ms2[i])==(ws2[i]&ms2[i]) for i in range(len(ws2))): good.append(c)
                    h=good
            if len(h)==1: base[sn]=h[0]
            else: unknown.append(sn)
        else: unknown.append(sn)
    if unknown and fill:
        for sn in list(unknown):
            if sn in fill: base[sn]=fill[sn]; unknown.remove(sn)
    if unknown: return {'file':path,'ok':False,'why':'unplaced '+','.join(unknown),'unplaced':unknown,'text':base['.text'],'sizes':{k:v['size'] for k,v in secs.items()},'aligns':{k:v['align'] for k,v in secs.items()}}
    # verify data
    for sn,b in base.items():
        s=secs[sn]
        if s['data'] is None: continue
        ws2,ms2=masks(s,relocs.get(sn,[])); d=rd(b,len(s['data'])//4*4)
        if sn=='.text' and textmode=='funcs':
            cov=[0]*len(ws2)
            for sy in syms:
                if sy['shndx']==s['idx'] and sy['type']=='STT_FUNC':
                    for q in range(sy['value']//4,(sy['value']+sy['size'])//4): cov[q]=1
            ms2=[m if cov[i] else 0 for i,m in enumerate(ms2)]
        if d is None: return {'file':path,'ok':False,'why':'range %s'%sn}
        dw=struct.unpack('>%dI'%(len(d)//4),d)
        bad=[i for i in range(len(ws2)) if (dw[i]&ms2[i])!=(ws2[i]&ms2[i])]
        if bad: return {'file':path,'ok':False,'why':'bytes differ in %s at %d words (first off 0x%X)'%(sn,len(bad),bad[0]*4)}
    defs={}
    for sy in syms:
        if sy['bind'] in ('STB_GLOBAL','STB_WEAK') and sy['shndx'] not in (0,0xfff1):
            sn=names.get(sy['shndx'])
            if sn in base: defs[sy['name']]=(base[sn]+sy['value'],sn,sy['size'],sy['type'])
    return {'file':path,'ok':True,'comp':comp,'base':base,'size':{k:secs[k]['size'] for k in base},'align':{k:secs[k]['align'] for k in base},'defs':defs,'textmode':textmode,'ext':{k:sorted(v) for k,v in ext.items()}}
if __name__=='__main__':
    import json
    res=[]
    for p in sys.argv[2:]:
        r=analyze(p,sys.argv[1]); res.append(r)
        print(p, 'OK' if r['ok'] else 'FAIL '+r['why'], {k:hex(v) for k,v in r.get('base',{}).items()})
