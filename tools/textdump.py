import struct,sys
exec(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'textscan.py')).read().split('G=0')[0])
f=sys.argv[1]; start=int(sys.argv[2],16); cnt=int(sys.argv[3])
d=open(f,'rb').read(); i=start; k=0
while i+16<=len(d) and k<cnt:
    typ,c=struct.unpack_from('<HH',d,i+2)
    if typ==1 and ok(c):
        j=i; s=[]; xy=[]
        while j+16<=len(d):
            t2,c2,x,y=struct.unpack_from('<HHBB',d,j+2)
            if t2==1 and ok(c2): s.append(c2); xy.append((x,y)); j+=16
            else: break
        if len(s)>=2:
            t=b''.join(struct.pack('>H',c) for c in s).decode('cp932','replace')
            print('%07x y=%3d x0=%3d %s'%(i,xy[0][1],xy[0][0],t)); k+=1; i=j; continue
    i+=2
