import subprocess, os, struct, sys, glob
T='/home/claude/work/dtk-template/build'
wibo=T+'/tools/wibo'; objdump=T+'/binutils/powerpc-eabi-objdump'
d=open('/home/claude/work/dtk-template/orig/RBKP69/sys/main.dol','rb').read()
secs=[]
t=struct.unpack('>18I',d[0:72]); a=struct.unpack('>18I',d[72:144]); s=struct.unpack('>18I',d[144:216])
for i in range(18):
    if s[i]: secs.append((a[i],d[t[i]:t[i]+s[i]]))
text=b''.join(x[1] for x in secs[:2]+secs[2:3]) if False else None
def find(b):
    res=[]
    for addr,data in secs:
        i=0
        while True:
            i=data.find(b,i)
            if i<0: break
            res.append(addr+i); i+=4
    return res
def strip0(b):
    while len(b)>4 and b[-4:]==b'\0\0\0\0': b=b[:-4]
    return b
src=sys.argv[1]
for comp in sorted(glob.glob(T+'/compilers/Wii/*')+glob.glob(T+'/compilers/GC/*')):
    exe=comp+'/mwcceppc.exe'
    if not os.path.exists(exe): continue
    name=comp.split('/compilers/')[1]
    for opt in ['-O4,p']:
        out='o_%s.o'%name.replace('/','_')
        r=subprocess.run([wibo,exe,'-nodefaults','-proc','gekko',opt,'-fp','hard','-enum','int','-c',src,'-o',out],capture_output=True,text=True)
        if not os.path.exists(out): print(name,'FAIL',r.stdout[-150:]+r.stderr[-150:]); continue
        # per-function bytes via objdump
        txt=subprocess.run([objdump,'-d','-z','--no-show-raw-insn',out],capture_output=True,text=True).stdout
        raw=subprocess.run([objdump,'-d','-z',out],capture_output=True,text=True).stdout
        funcs={};cur=None
        for line in raw.splitlines():
            if line.endswith('>:'): cur=line.split('<')[1][:-2]; funcs[cur]=b''
            elif cur and ':\t' in line:
                parts=line.split('\t')
                if len(parts)>1 and len(parts[1].replace(' ',''))==8:
                    try: funcs[cur]+=bytes.fromhex(parts[1].replace(' ',''))
                    except: pass
        funcs={f:strip0(b) for f,b in funcs.items()}
        hits={f:[hex(x) for x in find(b)] for f,b in funcs.items() if b}
        print(name,{f:(len(funcs[f]),len(h)) for f,h in hits.items()})
