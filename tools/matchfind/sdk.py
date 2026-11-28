import subprocess, os, sys, json, glob, re
import msl
T=msl.T; O=msl.O; wibo=msl.wibo; sjis=T+'/tools/sjiswrap.exe'
BASE=['-nodefaults','-proc','gekko','-align','powerpc','-enum','int','-fp','hardware','-Cpp_exceptions','off','-O4,p','-inline','auto','-pragma','cats off','-pragma','warn_notinlined off','-maxerrors','1','-nosyspath','-RTTI','off','-fp_contract','on','-str','reuse','-i','include_nf','-i','include','-i','include/MSL','-i','include/MSL/internal','-DBUILD_VERSION=0','-DVERSION_RSPE01_01','-ir','include/revolution/BTE','-DREVOLUTION','-DNDEBUG=1','-W','off']
def flags(path):
    if path.startswith('src/RVLFaceLib'):
        b=[x for x in BASE]; i=b.index('-Cpp_exceptions'); b[i+1]='on'
        return b+['-enc','SJIS','-fp_contract','off','-ipa','file']
    if path.startswith('src/homebuttonMiniLib'):
        return BASE+['-sdata','0','-sdata2','0','-enc','SJIS','-fp_contract','off','-ipa','file','-i','include/nw4r','-i','include/homebuttonMiniLib']
    if path.startswith('src/runtime') or path.startswith('src/MSL'):
        return BASE+['-use_lmw_stmw','on','-str','reuse,pool,readonly','-fp_contract','off','-D_IEEE_LIBM']
    if path.startswith('src/MetroTRK'):
        return BASE+['-use_lmw_stmw','on','-str','reuse,pool,readonly','-inline','deferred','-sdata','0']
    return BASE+['-enc','SJIS','-fp_contract','off','-ipa','file']
def run(path,comp,minsz=16):
    exe=T+'/compilers/'+comp+'/mwcceppc.exe'
    out='/tmp/sdk_%s_%s.o'%(comp.replace('/','_'),re.sub(r'\W','_',path))
    if os.path.exists(out): os.remove(out)
    ext=os.path.splitext(path)[1]
    lang=['-lang=c++'] if ext in('.cpp',) else ['-lang=c']
    r=subprocess.run([wibo,sjis,exe]+flags(path)+lang+['-c',path,'-o',out],capture_output=True,text=True,cwd=O,timeout=120)
    if not os.path.exists(out): return {'file':path,'comp':comp,'status':'compile_fail','err':(r.stdout+r.stderr)[-200:]}
    try: fn=msl.funcs(out)
    except Exception as e: return {'file':path,'comp':comp,'status':'parse_fail','err':str(e)}
    res=[]
    for n,(w,m) in fn.items():
        if len(w)*4<minsz: continue
        h=msl.search(w,m); res.append({'name':n,'size':len(w)*4,'hits':[hex(x) for x in h][:4]})
    os.remove(out)
    return {'file':path,'comp':comp,'status':'ok','funcs':res}
if __name__=='__main__':
    comps=sys.argv[1].split(','); listing=sys.argv[2]; outp=sys.argv[3]
    files=[l.strip() for l in open(listing) if l.strip()]
    done=set()
    if os.path.exists(outp):
        for l in open(outp): j=json.loads(l); done.add((j['file'],j['comp']))
    with open(outp,'a') as o:
        for f in files:
            for c in comps:
                if (f,c) in done: continue
                try: j=run(f,c)
                except Exception as e: j={'file':f,'comp':c,'status':'exc','err':str(e)}
                o.write(json.dumps(j)+'\n'); o.flush()
