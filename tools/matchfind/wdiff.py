import sys,re,struct,subprocess
sys.path.insert(0,'/home/claude/work/cid')
import place2, msl
def wdiff(path,base,comp='GC/3.0a5.2',maxshow=12):
    out='/tmp/units/'+re.sub(r'\W','_',path)+'.o'; place2.compile_obj(path,comp,out)
    secs,syms,relocs,names=place2.load(out)
    ws,ms=place2.masks(secs['.text'],relocs['.text']); n=len(ws)
    d=place2.rd(base,n*4+64); dw=struct.unpack('>%dI'%(len(d)//4),d)
    fn={s['value']//4:s['name'] for s in syms if s['type']=='STT_FUNC' and s['shndx']==secs['.text']['idx']}
    bad=[i for i in range(n) if (dw[i]&ms[i])!=(ws[i]&ms[i])]
    cur=None; print(path,'words',n,'differ',len(bad))
    shown=0
    def dis(w,addr):
        open('/tmp/w.bin','wb').write(struct.pack('>I',w))
        o=subprocess.run([msl.B+'objdump','-D','-EB','-b','binary','-m','powerpc:750','/tmp/w.bin'],capture_output=True,text=True).stdout.split('\n')
        return [l.split('\t',2)[-1] for l in o if '\t' in l][-1] if o else ''
    for i in bad[:maxshow]:
        f=max([k for k in fn if k<=i],default=None)
        print('  +%x (%s) obj %-26s dol %s'%(i*4,fn.get(f),dis(ws[i],0),dis(dw[i],0)))
if __name__=='__main__': wdiff(sys.argv[1],int(sys.argv[2],16))
