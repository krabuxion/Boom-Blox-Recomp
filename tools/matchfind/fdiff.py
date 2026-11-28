import sys, subprocess, re, struct
sys.path.insert(0,'/home/claude/work/cid')
import place2, msl
def show(path,fname,comp='GC/3.0a5.2'):
    out='/tmp/units/'+re.sub(r'\W','_',path)+'.o'
    place2.compile_obj(path,comp,out)
    secs,syms,relocs,names=place2.load(out)
    t=secs['.text']; fs=[s for s in syms if s['shndx']==t['idx'] and s['type']=='STT_FUNC']
    ws,ms=place2.masks(t,relocs['.text'])
    cands=place2.func_text_base(secs,syms,relocs,names)
    # base from other functions: use hits of any matched function
    bases=set()
    for s in fs:
        if s['name']==fname or s['size']<16: continue
        a=s['value']//4; b=a+s['size']//4; fw,fm=ws[a:b],ms[a:b]
        try: k=next(i for i,m in enumerate(fm) if m==0xFFFFFFFF)
        except StopIteration: continue
        for p in msl.idx.get(fw[k],[]):
            st=p-k
            if st>=0 and all((msl.words[st+i]&fm[i])==(fw[i]&fm[i]) for i in range(len(fw))): bases.add(msl.base[st]-s['value'])
    print(fname,'candidate unit bases',[hex(b) for b in sorted(bases)][:4])
    f=[s for s in fs if s['name']==fname][0]
    for b in sorted(bases)[:1]:
        addr=b+f['value']; d=place2.rd(addr,f['size'])
        open('/tmp/dol_f.bin','wb').write(d)
        a=subprocess.run([msl.B+'objdump','-D','-b','binary','-m','powerpc:750','--adjust-vma=%d'%addr,'/tmp/dol_f.bin'],capture_output=True,text=True).stdout
        o=subprocess.run([msl.B+'objdump','-d',out],capture_output=True,text=True).stdout
        o=o.split('<%s>:'%fname)[1].split('\n\n')[0]
        print('--- DOL @%x'%addr); print('\n'.join(l.split('\t',2)[-1] if '\t' in l else l for l in a.split('\n')[7:7+f['size']//4]))
        print('--- compiled'); print('\n'.join(l.split('\t',2)[-1] for l in o.split('\n')[1:1+f['size']//4]))
show(sys.argv[1],sys.argv[2])
