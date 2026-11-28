import subprocess, os, struct, sys, glob, re
T='/home/claude/work/dtk-template/build'; O='/home/claude/work/ogws'
wibo=T+'/tools/wibo'; B=T+'/binutils/powerpc-eabi-'
d=open('/home/claude/work/dtk-template/orig/RBKP69/sys/main.dol','rb').read()
t=struct.unpack('>18I',d[0:72]); a=struct.unpack('>18I',d[72:144]); s=struct.unpack('>18I',d[144:216])
words=[];base=[]
# code sections only: .init and .text (first two text segments)
for i in range(7):
    if s[i]:
        for j in range(0,s[i],4): words.append(struct.unpack('>I',d[t[i]+j:t[i]+j+4])[0]); base.append(a[i]+j)
idx={}
for n,w in enumerate(words): idx.setdefault(w,[]).append(n)
def funcs(obj):
    rel=subprocess.run([B+'readelf','-rW',obj],capture_output=True,text=True).stdout
    sec=None; relocs={}
    for l in rel.splitlines():
        m=re.match(r"Relocation section '\.rela(\.text[^']*)'",l)
        if m: sec=m.group(1); relocs.setdefault(sec,[]); continue
        m=re.match(r'([0-9a-f]{8})\s+[0-9a-f]+\s+(R_PPC\w+)',l)
        if m and sec: relocs[sec].append((int(m.group(1),16),m.group(2)))
    syms=subprocess.run([B+'nm','-S','--size-sort',obj],capture_output=True,text=True).stdout
    out={}
    for l in subprocess.run([B+'objdump','-t','-w',obj],capture_output=True,text=True).stdout.splitlines():
        m=re.match(r'([0-9a-f]{8}) (.{7}) (\.text\S*)\s+([0-9a-f]{8})\s+(\S+)',l)
        if m and 'F' in m.group(2): out[m.group(5)]=(m.group(3),int(m.group(1),16),int(m.group(4),16))
    secdata={}
    for name in set(v[0] for v in out.values()):
        subprocess.run([B+'objcopy','-O','binary','-j',name,obj,'/tmp/sec.bin'])
        secdata[name]=open('/tmp/sec.bin','rb').read()
    res={}
    for f,(sn,off,sz) in out.items():
        if sz<16: continue
        b=secdata[sn][off:off+sz]
        ws=list(struct.unpack('>%dI'%(len(b)//4),b[:len(b)//4*4])); ms=[0xFFFFFFFF]*len(ws)
        for ro,rt in relocs.get(sn,[]):
            if off<=ro<off+sz:
                k=(ro-off)//4
                if rt=='R_PPC_REL24': ms[k]=0xFC000003
                elif 'SDA21' in rt: ms[k]=0xFC000000|0x001F0000 ^ 0x001F0000 if False else 0xFFE00000 & 0xFFFFFFFF ^ 0
                else: ms[k]=0xFFFF0000
        res[f]=(ws,ms)
    return res
def search(ws,ms):
    try: k=next(i for i,m in enumerate(ms) if m==0xFFFFFFFF)
    except StopIteration: return []
    hits=[]
    for p in idx.get(ws[k],[]):
        st=p-k
        if st<0 or st+len(ws)>len(words): continue
        if all((words[st+i]&ms[i])==(ws[i]&ms[i]) for i in range(len(ws))): hits.append(base[st])
    return hits
if __name__=='__main__':
    comps=sys.argv[1].split(','); files=sys.argv[2].split(',')
    for c in comps:
        exe=T+'/compilers/'+c+'/mwcceppc.exe'
        tot=0;det=[]
        for f in files:
            out='/tmp/m_%s_%s.o'%(c.replace('/','_'),f)
            args=[wibo,exe,'-nodefaults','-proc','gekko','-align','powerpc','-enum','int','-fp','hardware','-Cpp_exceptions','off','-O4,p','-inline','auto','-pragma','cats off','-pragma','warn_notinlined off','-maxerrors','1','-nosyspath','-RTTI','off','-use_lmw_stmw','on','-str','reuse,pool,readonly','-fp_contract','off','-D_IEEE_LIBM','-i','include','-i','include/MSL','-i','include/MSL/internal','-DBUILD_VERSION=0','-DNDEBUG=1','-DREVOLUTION','-c','src/MSL/%s.c'%f,'-o',out]
            r=subprocess.run(args,capture_output=True,text=True,cwd=O)
            if not os.path.exists(out): det.append(f+':FAIL'); continue
            fn=funcs(out); n=sum(1 for k,(w,m) in fn.items() if search(w,m)); tot+=n
            det.append('%s:%d/%d'%(f,n,len(fn)))
        print(c.ljust(16),'total',tot,' '.join(det),flush=True)
