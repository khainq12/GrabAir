from pathlib import Path
import csv, io
AXES=[
 ('Z','MZ','D01','PA1','TIM2_CH2','PB12','PA8'),
 ('X1','MX1','D02.1','PA2','TIM2_CH3','PB13','PA9'),
 ('X2','MX2','D02.2','PA3','TIM2_CH4','PB14','PA10'),
 ('D','MD','D02.3','PA6','TIM3_CH1','PB15','PB10'),
 ('CX','MCX','D02.4','PA7','TIM3_CH2','PB0','PB5'),
 ('CY','MCY','D02.5','PB6','TIM4_CH1','PB1','PB7')]
ports=['A1','A2','A3','B1','B2','B3']
ins=[(device+'.'+k,k+'_'+action) for device,action in [('E30','BOX'),('E31','CLOSED'),('E32','LOCKED')] for k in ports]+[('E35','TRAY_BOX')]
for code,names in [('b','Z_TOP_SHELF Z_MIDDLE Z_BOTTOM_SHELF Z_ROOF'),('c','X1_LEFT X1_CENTER X1_RIGHT X2_LEFT X2_CENTER X2_RIGHT'),('d','HATCH_L_SHUT HATCH_L_OPEN HATCH_R_SHUT HATCH_R_OPEN'),('e','CX_L_HOME CX_L_IN CX_R_HOME CX_R_IN CY_FRONT_HOME CY_FRONT_IN CY_REAR_HOME CY_REAR_IN')]:
 ins.extend([('E36'+code+'.'+str(i+1),s) for i,s in enumerate(names.split())])
def mcp(i):
 return '0x%02X.GP%s%d'%(32+i//14,'AB'[i%14//7],i%7)
def op(i):return '0x%02X.GP%s7'%(32+i//2,'AB'[i%2])
def opt(i):return 'E16.%d.CH%02d'%(i//16+1,i%16+1)
def write():
 data=[]
 def net(name,src,dst,kind,detail='',state='R0'):
  data.append([f'W{len(data)+1:03}',name,src,dst,kind,state,detail])
 for i,(ax,m,d,step,timer,direction,enable) in enumerate(AXES):
  for src,sig in [(step,'STEP'),(direction,'DIR'),(enable,'EN')]:
   name=ax+'_'+sig
   if i==0:
    net(name,'E05.'+src,'E15.IN_'+sig,'3V3',timer if sig=='STEP' else 'Check inactive state')
    for p in '+-':
     n={'STEP':'PUL','DIR':'DIR','EN':'ENA'}[sig]+p
     net(name+p,'E15.OUT_'+n,'D01.'+n,'opto','Confirm E15 topology, polarity and drive current','HOLD')
   else:
    net(name,'E05.'+src,d+'.'+('nENBL' if sig=='EN' else sig),'3V3',timer if sig=='STEP' else 'Active low, external inhibit at boot' if sig=='EN' else 'Verify direction')
  for n,p in enumerate(['A+','A-','B+','B-'] if i==0 else ['A1','A2','B1','B2']):
   net(ax+'_COIL_'+str(n+1),d+'.'+p,m+'.'+['A1','A2','B1','B2'][n],'T07.%d / T09.%d'%(i+1,i+1),'Identify phase pairs before terminating. No hot plug.','HOLD')
  net(ax+'_SUPPLY','Q06.%02d'%(i+1),d+('.DC' if i==0 else '.VMOT'),'36 VDC' if i==0 else '24 VDC','Confirm supply type and branch ratings','HOLD')
  net(ax+'_RETURN',d+'.power_return','E02.0V' if i==0 else 'E01.0V','DC','Check exact input labels','HOLD')
  if i:
   for pin in ['nRESET','nSLEEP','MODE0','MODE1','MODE2','nFAULT','logic_GND']:
    dest={'nRESET':'RUN_PERMIT_3V3','nSLEEP':'RUN_PERMIT_3V3','nFAULT':'TP_'+ax,'logic_GND':'GND_LOGIC'}.get(pin,'GND_LOGIC')
    net(ax+'_'+pin,d+'.'+pin,dest,'logic','Review carrier bias, default off, full-step baseline','HOLD')
   for p in ['+','-']:net(ax+'_CAP'+p,'D04.'+str(i)+'.'+p,d+('.VMOT' if p=='+' else '.power_return'),'100uF 50V','Place at carrier, check D03 for existing capacitor')
 for i,(dev,tag) in enumerate(ins):
  wire='T13.%02d / T11.%02d'%(i+1,i+1)
  net(tag,dev+'.OUT',opt(i)+'.IN',wire,'Verify PNP/NPN or dry contact, not a safety input','HOLD')
  net(tag+'_ISO',opt(i)+'.OUT',mcp(i),'3V3','I2C polled')
  if dev.startswith(('E30','E35')):net(tag+'_SUPPLY','SENSOR_24V',dev+'.V+',wire,'Optical','HOLD');net(tag+'_RTN',dev+'.0V','SENSOR_0V',wire,'Optical','HOLD')
  else:net(tag+'_COM','SWITCH_EXCITATION',dev+'.COM',wire,'Dry contact, choose NO or NC and input mode','HOLD')
 for i,k in enumerate(ports):
  net('UNLOCK_'+k,op(i),'E17.IN'+str(i+1),'3V3','Require default off')
  net('LOCK_'+k+'_FEED','Q06.08','L10.'+k+'.V+','T20 / T10','E18.'+k+' suppression per lock','HOLD')
  net('LOCK_'+k+'_SW','L10.'+k+'.RETURN','E17.OUT'+str(i+1),'T20 / T10','Confirm coil and driver current','HOLD')
 for i in range(3):
  for p,q in [('PB8','SCL'),('PB9','SDA')]:net('I2C1_'+q,'E05.'+p,f'E06.{i+1}.'+q,'3V3','Single shared pull-up network')
  for ref in ['VDD','VSS','nRESET','A0','A1','A2']:
   dest=('3V3' if ref=='VDD' or (ref.startswith('A') and i&(1<<int(ref[-1]))) else 'POR_3V3' if ref=='nRESET' else 'GND_LOGIC')
   net(f'MCP{i+1}_'+ref,f'E06.{i+1}.'+ref,dest,'logic','Check strap on module')
 for i,p in enumerate(['PB3','PB4','PA15','PB2']):
  tag='SKID_'+['LF','LR','RF','RR'][i]
  net(tag,'E37.'+str(i+1),opt(41+i)+'.IN','field','Interface and connector missing from T11','HOLD')
  net(tag+'_FB',opt(41+i)+'.OUT','E05.'+p,'3V3','Verify SWD only, PB2 boot strap must be isolated at reset','HOLD')
 for ch in ['E+','E-','A+','A-']:net('SCALE_'+ch,'E33.'+ch,'E34.'+ch,'T12','Confirm wire colours with cell documentation','HOLD')
 for v in [('SENSOR_SOURCE','Q09','Q06.10','24 VDC'),('HX_DATA','E34.DOUT','E05.PA4','3V3'),('HX_CLK','E05.PA5','E34.PD_SCK','3V3'),('E_STOP_A','E21.NC1','E07.CH1','safety'),('E_STOP_B','E21.NC2','E07.CH2','safety'),('RESET','E22','E07.RESET','safety'),('UPPER_LIMIT','E36a.1 / T11.42','E40.Z_UP','safety'),('LOWER_LIMIT','E36a.2 / T11.43','E40.Z_DOWN','safety'),('BRAKE','E19','MZ.brake','T08'),('BRAKE_FEED','Q06.07','E19','24 VDC'),('Z_ARREST','Z16','E40','protection'),('LOGIC','Q06.09','Q10','aux'),('SENSORS','Q06.10','SENSOR_24V','24 VDC'),('UPS_IT','E04','E27','IT'),('PI','E27','E11','5.1 V'),('ROUTER','E04','E09.adapter','IT'),('LAN','E09.LAN','E11.RJ45','E26'),('WAN','Site','E09.WAN','E25'),('UI','E11.DSI','E20.DSI','E23'),('UI_POWER','E11','E20','E24'),('USB','E11.USB','E05.PA11/PA12','E14'),('CONTROL','Q09','Q06.09','aux'),('F411','Q10','E05.supply','5 V candidate'),('ADC','3V3','E34.logic','3V3'),('COIL_CONTROL','E07','Q03.1/2','safety'),('FEEDBACK','Q03.1/2','E07.EDM','safety')]:
  net(*v,'Functional group only. Verify selected hardware, protections and return paths.','HOLD')
 for k in ports+['SERVICE']:net('GUARD_'+k,'E39.'+k,'E40.'+k,'safety','Independent from E31, channels pending risk assessment','HOLD')
 for k in ['X','Y']:net('FORCE_'+k,'E38.'+k,'E40.'+k,'limit','Select independent limiter and test fixture','HOLD')
 pinlist=[x for a in AXES for x in (a[3],a[5],a[6])]+['PA4','PA5','PB8','PB9','PA11','PA12','PB3','PB4','PB2','PA15']
 assert len(pinlist)==len(set(pinlist)) and len(ins)==41 and len({mcp(i) for i in range(41)}|{op(i) for i in range(6)})==47
 buf=io.StringIO(newline='')
 w=csv.writer(buf);w.writerow(['ID','Signal','From','To','Interface','Status','Notes']);w.writerows(data)
 Path('wiring.csv').write_text(buf.getvalue(),encoding='utf-8-sig',newline='')
 print(len(data),len(ins),len(pinlist),sum(r[5]=='HOLD' for r in data))
if __name__=='__main__':write()


