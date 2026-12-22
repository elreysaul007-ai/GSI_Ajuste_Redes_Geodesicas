"""Anade el receptor SOUTH Galaxy G1-SG1Z a receiver.ini de TBC (mismo modelo de ruido que S82X).
Uso: python preparar_receptor_sg1z.py carpeta_salida
No instala: escribe receiver.ini en carpeta_salida; copiarlo con permisos de administrador tras respaldar el original."""
import os,re,sys
p=os.environ['CommonProgramFiles(x86)']+'/Trimble/Config/receiver.ini'
t=open(p,'rb').read().decode('latin1')
if 'SG1Z' in t: sys.exit('receiver.ini de TBC ya tiene SG1Z: no hay nada que hacer.')
s=re.search(r'(?ms)^\[Galaxy G1-S82X\]\r\n.*?(?=^\[|\Z)',t).group(0)
def rec(n):
    b=re.search(r'(?ms)^\[%s\]\r\n(.*?)(?=^\[|\Z)'%re.escape(n),t).group(1); return re.sub(r'(?m)^(RxId|Alias0|IGSReceiver|AddDate)=.*\r\n','',b).strip()
print('mismo modelo S82D/S82X:',rec('Galaxy G1-S82D')==rec('Galaxy G1-S82X')); print(re.findall(r'(?m)^(?:RxId|Alias\w*|IGSReceiver|BB\w+|Enabled|Serial\w*)=.*?(?=\r)',s))
assert not re.search(r'(?m)^RxId=9901\r',t)
z=re.sub(r'(?m)^RxId=.*?(?=\r)','RxId=9901',s); z=re.sub(r'(?m)^Alias0=.*?(?=\r)','Alias0=SOUTH SG1Z_K508A',z); z=z.replace('[Galaxy G1-S82X]','[Galaxy G1-SG1Z]').replace('G1S82X_T970A','SG1Z_K508A')
assert 'S82X' not in z, z
t2=t.replace('380=Unknown\r\n','380=Galaxy G1-SG1Z\r\n381=Unknown\r\n',1); assert t2!=t and '\n381=' not in t
t2=t2.replace(s,s.rstrip('\r\n')+'\r\n\r\n'+z.rstrip('\r\n')+'\r\n\r\n',1)
open(sys.argv[1]+'/receiver.ini','wb').write(t2.encode('latin1')); print(z[:260], len(t2)-len(t))
