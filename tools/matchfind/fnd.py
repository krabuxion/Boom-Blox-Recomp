import sys,re,struct,subprocess,json
sys.path.insert(0,'/home/claude/work/cid')
import place2,msl
def dis_words(ws):
    open('/tmp/w.bin','wb').write(b''.join(struct.pack('>I',w) for w in ws))
    o=subprocess.run([msl.B+'objdump','-D','-EB','-b','binary','-m','powerpc:750','/tmp/w.bin'],capture_output=True,text=True).stdout
    return [l.split('\t',2)[-1].strip() for l in o.split('\n') if re.match(r'\s*[0-9a-f]+:\t',l)]
def run(path,comp='GC/3.0a5.2',src=None):
    out='/tmp/units/'+re.sub(r'\W','_',path)+'.o'
    if not place2.compile_obj(src or path,comp,out): print('compile fail'); return
    secs,syms,relocs,names=place2.load(out); t=secs['.text']
    ws,ms=place2.masks(t,relocs['.text'])
    fs=sorted([s for s in syms if s['shndx']==t['idx'] and s['type']=='STT_FUNC'],key=lambda s:s['value'])
    def hits(s):
        a=s['value']//4; b=a+s['size']//4; fw,fm=ws[a:b],ms[a:b]
        try: k=next(i for i,m in enumerate(fm) if m==0xFFFFFFFF)
        except StopIteration: return []
        r=[]
        for p in msl.idx.get(fw[k],[]):
            st=p-k
            if st>=0 and st+len(fw)<=len(msl.words) and all((msl.words[st+i]&fm[i])==(fw[i]&fm[i]) for i in range(len(fw))): r.append(msl.base[st]-s['value'])
        return r
    H={s['name']:hits(s) for s in fs}
    ok=[s for s in fs if H[s['name']] and s['size']>=16]
    from collections import Counter
    c=Counter(b for s in ok for b in H[s['name']] if len(H[s['name']])<8)
    base=c.most_common(1)[0][0] if c else None
    print(path,'text',hex(t['size']),'base',hex(base) if base else None,'funcs',[(s['name'],hex(s['value']),hex(s['size']),'OK' if base in H[s['name']] else 'MISS') for s in fs])
    if base is None: return
    for s in fs:
        if base in H[s['name']]: continue
        a=s['value']//4; n=s['size']//4
        d=place2.rd(base+s['value'],n*4+16); dw=struct.unpack('>%dI'%(len(d)//4),d)
        ow=dis_words(ws[a:a+n]); dd=dis_words(list(dw))
        print('--- %s  (obj %d words vs DOL region at %x)'%(s['name'],n,base+s['value']))
        import difflib
        for tag,i1,i2,j1,j2 in difflib.SequenceMatcher(None,ow,dd[:n+4],autojunk=False).get_opcodes():
            if tag!='equal': print(' ',tag,'obj',ow[i1:i2][:6],'dol',dd[j1:j2][:6])
if __name__=='__main__': run(sys.argv[1])
