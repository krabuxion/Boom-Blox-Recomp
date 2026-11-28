import sys,re,subprocess,struct
sys.path.insert(0,'/home/claude/work/cid')
import place2, msl
def run(path,base,extra=0x40,comp='GC/3.0a5.2'):
    out='/tmp/units/'+re.sub(r'\W','_',path)+'.o'; place2.compile_obj(path,comp,out)
    secs,syms,relocs,names=place2.load(out); n=secs['.text']['size']
    dis=lambda cmd:subprocess.run(cmd,capture_output=True,text=True).stdout
    o=dis([msl.B+'objdump','-d','-r',out])
    ol=[l for l in o.split('\n') if re.match(r'\s+[0-9a-f]+:\t',l)]
    d=place2.rd(base,n+extra); open('/tmp/dol_t.bin','wb').write(d)
    dl=dis([msl.B+'objdump','-D','-EB','-b','binary','-m','powerpc:750','--adjust-vma=%d'%base,'/tmp/dol_t.bin']).split('\n')
    dl=[l for l in dl if re.match(r'[0-9a-f]+:\t',l)]
    ins=lambda l:l.split('\t',2)[2] if l.count('\t')>=2 else ''
    A=[(int(l.split(':')[0],16),ins(l)) for l in ol]; Bd=[(int(l.split(':')[0],16)-base,ins(l)) for l in dl]
    import difflib
    sa=[x[1].split()[0] if x[1] else '' for x in A]; sb=[x[1].split()[0] if x[1] else '' for x in Bd]
    for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(None,[x[1] for x in A],[x[1] for x in Bd],autojunk=False).get_opcodes():
        if tag!='equal':
            print(tag,'obj',['%x %s'%(a,b) for a,b in A[i1:i2]][:6],'| dol',['%x %s'%(a,b) for a,b in Bd[j1:j2]][:6])
if __name__=='__main__': run(sys.argv[1],int(sys.argv[2],16))
