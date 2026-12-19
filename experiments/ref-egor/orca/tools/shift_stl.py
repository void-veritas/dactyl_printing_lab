import struct,sys
src,dst,dx,dy=sys.argv[1],sys.argv[2],float(sys.argv[3]),float(sys.argv[4])
b=bytearray(open(src,'rb').read()); n=struct.unpack('<I',b[80:84])[0]
for i in range(n):
    for v in range(3):
        o=84+50*i+12+12*v; x,y,z=struct.unpack('<3f',b[o:o+12]); b[o:o+12]=struct.pack('<3f',x+dx,y+dy,z)
open(dst,'wb').write(b)
