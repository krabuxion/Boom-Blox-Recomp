import struct,re,sys,collections
def segs(d):
    t=struct.unpack('>18I',d[0:72]); a=struct.unpack('>18I',d[72:144]); s=struct.unpack('>18I',d[144:216])
    return [(i,t[i],a[i],s[i]) for i in range(18) if s[i]]
A=open('build/RBKP69/main.dol','rb').read(); B=open('orig/RBKP69/sys/main.dol','rb').read()
sa,sb=segs(A),segs(B)
print('sizes',len(A),len(B))
for x,y in zip(sa,sb):
    if x[2:]!=y[2:]: print('SECTION DIFF',x,y)
units={};cur=None
for l in open('config/RBKP69/splits.txt').read().split('\n'):
    m=re.match(r'^(\S+\.(?:c|cpp)):$',l)
    if m: cur=m.group(1); units[cur]=[]; continue
    m=re.match(r'^\s+(\.\w+)\s+start:0x([0-9A-F]+) end:0x([0-9A-F]+)',l)
    if m and cur: units[cur].append((int(m.group(2),16),int(m.group(3),16)))
bad=collections.Counter(); firsts={}
if [x[2:] for x in sa]==[y[2:] for y in sb]:
    for (i,ta,a,s),(j,tb,a2,s2) in zip(sa,sb):
        da=A[ta:ta+s]; db=B[tb:tb+s]
        for k in range(0,s,4):
            if da[k:k+4]!=db[k:k+4]:
                addr=a+k; o=[u for u,rs in units.items() if any(x<=addr<y for x,y in rs)]
                key=o[0] if o else 'AUTO'; bad[key]+=1; firsts.setdefault(key,addr)
    for k,v in bad.most_common(): print(k,v,hex(firsts[k]))
