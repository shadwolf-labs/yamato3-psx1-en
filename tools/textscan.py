import glob,struct
def ok(c):
    a,b=c>>8,c&0xff
    return (0x81<=a<=0x84 or 0x88<=a<=0x9f or 0xe0<=a<=0xea) and 0x40<=b<=0xfc and b!=0x7f
G=0;U={};per={}
for f in sorted(glob.glob('*.DAT')):
    d=open(f,'rb').read(); n=0; strs=0
    i=0
    while i+16<=len(d):
        typ,c,x,y=struct.unpack_from('<HHBB',d,i+2)
        if typ==1 and ok(c) and x%8==0:
            j=i; s=[]
            while j+16<=len(d):
                t2,c2=struct.unpack_from('<HH',d,j+2)
                if t2==1 and ok(c2): s.append(c2); j+=16
                else: break
            if len(s)>=2:
                strs+=1; n+=len(s); U.setdefault(tuple(s),f)
                i=j; continue
        i+=2
    if n: print(f,strs,'strings',n,'chars')
    G+=n
print('total',G,'unique strings',len(U),'unique chars',sum(len(u) for u in U))
import collections
c=collections.Counter(U.values()); print(c)
