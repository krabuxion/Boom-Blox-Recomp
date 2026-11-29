import re,sys,json
sys.path.insert(0,'/home/claude/work/cid')
import place2
P='/home/claude/work/dtk-template/'
def units():
    U={};cur=None
    for l in open(P+'config/RBKP69/splits.txt').read().split('\n'):
        m=re.match(r'^(\S+\.(?:c|cpp)):$',l)
        if m: cur=m.group(1); U[cur]={}; continue
        m=re.match(r'^\s+(\.\w+)\s+start:0x([0-9A-F]+) end:0x([0-9A-F]+)',l)
        if m and cur: U[cur][m.group(1)]=(int(m.group(2),16),int(m.group(3),16))
    return U
def fillfor(r):
    U=units(); T=r['text']; fill={}
    for sn in r['unplaced']:
        sz=r['sizes'][sn]; al=max(r['aligns'][sn],4)
        prev=max([u[sn][1] for u in U.values() if sn in u and '.text' in u and u['.text'][0]<T],default=None)
        nxt=min([u[sn][0] for u in U.values() if sn in u and '.text' in u and u['.text'][0]>T],default=None)
        if prev is None or nxt is None: continue
        cand=(prev+al-1)//al*al
        gap=nxt-cand
        print('  ',sn,'prev_end %x next_start %x size %x gap %x'%(prev,nxt,sz,gap))
        if 0<=gap-sz<al*2 or gap==sz: fill[sn]=cand
    return fill
if __name__=='__main__':
    for p in sys.argv[1:]:
        r=place2.analyze(p,'GC/3.0a5.2')
        if r['ok'] or 'unplaced' not in r: print(p,'->',r.get('why','ok')); continue
        f=fillfor(r); print(p,'fill',{k:hex(v) for k,v in f.items()})
        if f:
            r2=place2.analyze(p,'GC/3.0a5.2',f); print('  retry:','OK' if r2['ok'] else r2['why'])
            if r2['ok']:
                R=[x for x in json.load(open('/tmp/place_res3.json')) if x['file']!=p]; R.append(r2); json.dump(R,open('/tmp/place_res3.json','w'),default=list)
