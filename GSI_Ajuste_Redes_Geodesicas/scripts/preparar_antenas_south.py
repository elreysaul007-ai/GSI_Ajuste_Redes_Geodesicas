"""Prepara la antena SOUTH SG1Z (y alias de S82X) para Antenna.ini de TBC a partir de ATX del NGS.
Uso: python preparar_antenas_south.py carpeta_atx carpeta_salida
.ife = PCV absoluta del ATX; .ngs/.pct = relativa (se suma el desplazamiento constante que usa Trimble,
deducido de sus propias tablas de STHG1S82X). No instala: solo escribe en carpeta_salida."""
import re,sys,os,glob
CFG=os.environ['CommonProgramFiles(x86)']+'/Trimble/Config/'
src,out=sys.argv[1:3]; os.makedirs(out,exist_ok=True)
def atx(p):
    r={};f=None
    for l in open(p,encoding='latin1'):
        tag=l[60:].strip()
        if tag=='START OF FREQUENCY': f=l.split()[0]
        elif tag=='NORTH / EAST / UP' and f: r[f]=[list(map(float,l[:30].split()))]
        elif l.strip().startswith('NOAZI') and f: r[f].append(list(map(float,l.split()[1:])))
        elif tag=='END OF FREQUENCY': f=None
        elif tag=='TYPE / SERIAL NO': name=l[:20].rstrip()
    return name,r['G01'],r['G02']
def tabla(p):
    t=open(p,encoding='latin1').read(); off=[list(map(float,x.split())) for x in re.findall(r'NominalOffset =(.*)',t)]
    e0=int(re.search(r'ElevationRange =\s*(\d+)',t).group(1)); b=t.split('AZ=0')[1].split(';L2')
    return off,[list(map(float,re.findall(r'-?\d+\.\d',x)))[(10-e0)//5:] for x in b]
def ife(a):
    n,l1,l2=a; up=l1[0][2]
    return [[l1[0][0],l1[0][1],0.0],[l2[0][0],l2[0][1],l2[0][2]-up]],[l1[1][::-1],l2[1][::-1]]
A={}
for p in glob.glob(src+'/*.atx'): a=atx(p); A[a[0]]=a
X=A['STHG1S82X_T970A NONE']; Z=A['STHG1SG1Z-K508A NONE']
IX=tabla(CFG+'sthg1s82x.ife'); NX=tabla(CFG+'sthg1s82x.ngs'); c=ife(X)
mx=max(abs(u-v) for k in(0,1) for i in(0,1) for u,v in zip(c[k][i],IX[k][i])); print('conversion S82X vs .ife de Trimble, dif max mm: %.3f'%mx); assert mx<0.0601
D=[[[round(u-v,1) for u,v in zip(NX[k][i],IX[k][i])] for i in(0,1)] for k in(0,1)]
# control: el mismo desplazamiento debe reproducir S82D
for t in('sthg1s82d',):
    a,b=tabla(CFG+t+'.ife'),tabla(CFG+t+'.ngs'); m=max(abs(a[k][i][j]+D[k][i][j]-b[k][i][j]) for k in(0,1) for i in(0,1) for j in range(len(D[k][i]))); print('desplazamiento en',t,'dif max mm: %.2f'%m); assert m<0.21
I=ife(Z); N=[[[u+v for u,v in zip(I[k][i],D[k][i])] for i in(0,1)] for k in(0,1)]
def esc(ext,T,src):
    f=lambda v:''.join('%6.1f'%x for x in v[:10])+'\n'+'  '+''.join('%6.1f'%x for x in v[10:])
    f=lambda v:'\n'.join('  '+''.join('%6.1f'%(x+0.0) for x in v[i:i+10])[0:] for i in range(0,len(v),10)).replace('\n  ','\n')[2:]
    s=''';%s
;Creation time      : 20/12/2026 (Geospatial Industry)
;Calibrated antenna : STH Galaxy G1-SG1Z
;Source             : %s

;Mean phase center (mm) North  East    Up
L1NominalOffset =      %6.1f%6.1f%6.1f
L2NominalOffset =      %6.1f%6.1f%6.1f

;Elevation range (deg)   Start  Stop  Step
ElevationRange =            10    90     5

;Azimuth step size (deg)
AzimuthStep = 0

;Azimuth/elevation corrections (mm)

AZ=0

;L1
%s
;L2
%s
'''%(Z[0],src,*T[0][0],*T[0][1],f(T[1][0]),f(T[1][1]))
    open(f'{out}/sthg1sg1z.{ext}','w',newline='\r\n',encoding='latin1').write(s)
esc('ife',I,'NGS ATX (absoluta)'); esc('ngs',N,'Converted from Absolute calibration'); esc('pct',N,'Copied from NGS')
t=open(CFG+'Antenna.ini','rb').read().decode('latin1')
if 'SG1Z' in t: sys.exit('Antenna.ini de TBC ya tiene SG1Z: no hay nada que hacer.')
s=re.search(r'(?ms)^\[STH Galaxy G1-S82X\]\r\n.*?AddDate=[^\r]*\r\n',t).group(0)
s2=s.replace('RINEXName=STHG1S82X_T970A NONE\r\n','RINEXName=STHG1S82X_T970A NONE\r\nRINEXName=S82X_K508A\r\n'); assert s2!=s
z=s.replace('S82X_T970A','SG1Z-K508A').replace('G1-S82X','G1-SG1Z').replace('sthg1s82x','sthg1sg1z')
z=z.replace('RINEXName=STHG1SG1Z-K508A NONE\r\n','RINEXName=STHG1SG1Z-K508A NONE\r\nRINEXName=SG1Z_K508A\r\n')
for a,b in((r'CharCode=\w+','CharCode=Z9'),(r'Type=\d+','Type=9901'),(r'MeasMethod0=0.00000,[\d.]+','MeasMethod0=0.00000,%.5f'%(Z[1][0][2]/1000)),(r'AddDate=.*?(?=\r)','AddDate=2026/12/20')): z,n=re.subn(r'(?m)^'+a,b,z); assert n==1
assert not re.search(r'(?m)^(Type=9901|CharCode=Z9)\r',t)
g=re.search(r'(?ms)^\[RINEX\]\r\n.*?(?=^\[)',t).group(0); last=re.findall(r'(?m)^Ant(\d+)=.*\r\n',g); n=max(map(int,last)); L=re.search(r'(?m)^Ant%d=.*\r\n'%n,g).group(0)
g2=g.replace(L,L+'Ant%d=STH Galaxy G1-SG1Z,0,default=0\r\n'%(n+1))
t2=t.replace(s,s2).replace(g,g2).rstrip('\r\n')+'\r\n\r\n'+z
open(out+'/Antenna.ini','wb').write(t2.encode('latin1')); print(z)
