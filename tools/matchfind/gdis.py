import sys,re,struct,subprocess
sys.path.insert(0,'/home/claude/work/cid')
import place2,msl
def dis(a,s,names=None):
    open('/tmp/d.bin','wb').write(place2.rd(a,s))
    o=subprocess.run([msl.B+'objdump','-D','-EB','-b','binary','-m','powerpc:750','--adjust-vma=%d'%a,'/tmp/d.bin'],capture_output=True,text=True).stdout
    for l in o.split('\n')[7:]:
        m=re.match(r'\s*([0-9a-f]+):\t([0-9a-f ]+)\t(.*)',l)
        if not m: continue
        addr=int(m.group(1),16); t=m.group(3)
        note=''
        mm=re.match(r'(lfs|lfd|lwz|lbz|lhz|stw|stfs|lha)\s+\S+,(-?\d+)\(r(2|13)\)',t)
        if mm:
            off=int(mm.group(2)); base=0x805ED800 if mm.group(3)=='2' else 0x805E9100
            ea=base+off
            if mm.group(1)=='lfs':
                v=struct.unpack('>f',place2.rd(ea,4))[0]; note='  ; %s = %g'%(hex(ea),v)
            elif mm.group(1)=='lfd':
                v=struct.unpack('>d',place2.rd(ea,8))[0]; note='  ; %s = %g'%(hex(ea),v)
            else: note='  ; global %s'%hex(ea)
        bl=re.match(r'bl\s+0x([0-9a-f]+)',t)
        if bl: note='  ; call %s'%(names.get(int(bl.group(1),16),'') if names else '')
        print('%08x: %s%s'%(addr,t,note))
if __name__=='__main__':
    dis(int(sys.argv[1],16),int(sys.argv[2],16))
