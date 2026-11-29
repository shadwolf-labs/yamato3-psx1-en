import struct,sys
d=open('work/disc1/SLPS_027.61','rb').read(); base=0x80100000
w=[struct.unpack_from('<I',d,0x800+i)[0] for i in range(0,len(d)-0x800,4)]
def fstart(a):
    i=(a-base)>>2
    while i>0:
        x=w[i]
        if x>>16==0x27bd and (x&0x8000): return base+i*4
        if x==0x03e00008: return base+(i+2)*4
        i-=1
def callers(f):
    jal=0x0c000000|((f>>2)&0x3ffffff)
    return [base+i*4 for i,x in enumerate(w) if x==jal]
def tree(a,depth,seen):
    f=fstart(a)
    cs=callers(f)
    print('  '*depth+'%x (func %x) <- %d callers'%(a,f,len(cs)))
    if depth<3 and f not in seen:
        seen.add(f)
        for c in cs[:8]: tree(c,depth+1,seen)
for a in map(lambda s:int(s,16),sys.argv[1:]): tree(a,0,set())
