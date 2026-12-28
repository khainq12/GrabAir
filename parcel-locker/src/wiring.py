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
# Logical numbering from the WeAct MiniF4 V2.0 schematic. Check the silkscreen.
HEADER={
 'P1':'PB12 PB13 PB14 PB15 PA8 PA9 PA10 PA11 PA12 PA15 PB3 PB4 PB5 PB6 PB7 PB8 PB9 5V GND 3V3'.split(),
 'P2':'5V GND 3V3 PB10 PB2 PB1 PB0 PA7 PA6 PA5 PA4 PA3 PA2 PA1 PA0 NRST PC15 PC14 PC13 VB'.split(),
 'P3':'3V3 PA13 PA14 GND'.split()}
SKIDS=['PB3','PB4','PA15','0x22.GPB6']
def pins():
 p={
 'PA0':('KEY','KEY on board · active low'),
 'PA4':('HX_DOUT','E34 DOUT'), 'PA5':('HX_SCK','E34 PD_SCK'),
 'PA11':('USB D−','J1 USB-C · internal'), 'PA12':('USB D+','J1 USB-C · internal'),
 'PA13':('SWDIO','ST-Link SWDIO'), 'PA14':('SWCLK','ST-Link SWCLK'),
 'PB2':('BOOT1','NC · strap on board'), 'PB8':('I2C1 SCL','E06.1–4 SCL'), 'PB9':('I2C1 SDA','E06.1–4 SDA'),
 'PC13':('LED','LED on board · active low'), 'PC14':('OSC32 IN','NC · LSE'), 'PC15':('OSC32 OUT','NC · LSE'),
 '5V':('VBUS','NC · USB power only'),'VB':('VBAT','NC'), 'NRST':('RESET','NC · reset button'),
 'GND':('GND','Logic 0 V'), '3V3':('3V3','Logic 3.3 V')}
 for i,(ax,m,d,step,timer,direction,enable) in enumerate(AXES):
  for pin,sig in [(step,'STEP'),(direction,'DIR'),(enable,'EN')]:
   assert pin not in p
   target=('E15 IN_'+sig if i==0 else d+' '+('nENBL' if sig=='EN' else sig))
   p[pin]=(ax+' '+sig,target)
 for i,pin in enumerate(SKIDS[:3]):p[pin]=('SKID '+['LF','LR','RF'][i],opt(41+i)+' OUT')
 rows=[]
 for bank,names in HEADER.items():
  for i,name in enumerate(names,1):
   signal,dst=p[name]
   if bank=='P3' and i==1:dst='ST-Link VTref · sense only'
   if bank=='P3' and i==4:dst='ST-Link GND'
   if bank=='P2' and i==3:dst='NC · 3V3 shared'
   if bank=='P2' and i==2:dst='Logic 0 V · E34'
   rows.append([bank+'.'+str(i).zfill(2),name,signal,dst])
 return rows
def make_header():
 lines=['# Generated from the Black Pill V2.0 netlist. Do not edit by hand.', 'MAX_G = 2500','AXES = (']
 for ax,m,d,step,timer,direction,enable in AXES:
  lines.append('    '+repr((ax,step[1:],direction[1:],enable[1:]))+',')
 lines+=[')',"FEET = ('B3','B4','A15')","SCL, SDA = 'B8', 'B9'","DOUT, SCK = 'A4', 'A5'","SLOTS = "+repr(tuple(ports)),'INPUTS = (']
 for i,(dev,tag) in enumerate(ins+[('E37.4','SKID_RR')]):
  lines.append('    '+repr(tag)+',  # '+dev+' '+mcp(i))
 lines+=[')', 'AUX_ADDR = 0x23','SEATS = (']
 for i,slot in enumerate(ports):
  lines.append('    '+repr((slot,i))+',  # L23: GPA%d left, GPB%d right'%(i,i))
 lines+=[')', 'AUX_INPUT = 0x40  # A6 RUN_OK, B6 BRAKE_HELD',
         'AUX_OUTPUT = 0x80  # A7 BRAKE_REQUEST, B7 WATCHDOG']
 return chr(10).join(lines+[''])
def write():
 data=[]
 def net(name,src,dst,kind,detail='',state='DESIGN'):
  data.append([f'W{len(data)+1:03}',name,src,dst,kind,state,detail])
 for i,(ax,m,d,step,timer,direction,enable) in enumerate(AXES):
  for src,sig in [(step,'STEP'),(direction,'DIR'),(enable,'EN')]:
   name=ax+'_'+sig
   if i==0:
    net(name,'E05.'+src,'E15.IN_'+sig,'3V3',timer if sig=='STEP' else 'Check inactive state')
    for p in '+-':
     n={'STEP':'PUL','DIR':'DIR','EN':'ENA'}[sig]+p
     net(name+p,'E15.OUT_'+n,'D01.'+n,'opto','5 V common anode, NPN sink. Confirm D01 EN polarity on bench.','HOLD')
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
  net(tag,dev+'.OUT',opt(i)+'.IN',wire,'PNP 24 V or switched +24 V, isolated active-low logic')
  net(tag+'_ISO',opt(i)+'.OUT',mcp(i),'3V3','I2C polled')
  if dev.startswith(('E30','E35')):net(tag+'_SUPPLY','SENSOR_24V',dev+'.V+',wire,'Optical','HOLD');net(tag+'_RTN',dev+'.0V','SENSOR_0V',wire,'Optical','HOLD')
  else:net(tag+'_COM','SENSOR_24V',dev+'.COM',wire,'NO switch closes at target')
 for i,k in enumerate(ports):
  net('UNLOCK_'+k,op(i),'E17.IN'+str(i+1),'3V3','Require default off')
  net('LOCK_'+k+'_FEED','Q06.08','L10.'+k+'.V+','T20 / T10','E18.'+k+' suppression per lock','HOLD')
  net('LOCK_'+k+'_SW','L10.'+k+'.RETURN','E17.OUT'+str(i+1),'T20 / T10','Confirm coil and driver current','HOLD')
 for i in range(4):
  for p,q in [('PB8','SCL'),('PB9','SDA')]:net('I2C1_'+q,'E05.'+p,f'E06.{i+1}.'+q,'3V3','Single shared pull-up network')
  for ref in ['VDD','VSS','nRESET','A0','A1','A2']:
   dest=('3V3' if ref=='VDD' or (ref.startswith('A') and i&(1<<int(ref[-1]))) else '3V3 via E42.'+str(i+1)+' 10k' if ref=='nRESET' else 'GND_LOGIC')
   net(f'MCP{i+1}_'+ref,f'E06.{i+1}.'+ref,dest,'logic','Check strap on module')
  for leg,pad in [('1','VDD'),('2','VSS')]:
   net('BYPASS_'+str(i+1)+'_'+leg,'E43.'+str(i+1)+'.'+leg,'E06.'+str(i+1)+'.'+pad,'100nF','Omit if on module')
  for leg in ['INTA','INTB']:
   net('NC_'+str(i+1)+'_'+leg,'E06.'+str(i+1)+'.'+leg,'NC','polling')
 for i,p in enumerate(SKIDS):
  tag='SKID_'+['LF','LR','RF','RR'][i]
  net(tag,'E37.'+str(i+1)+'.OUT',opt(41+i)+'.IN','field','T22.%d PNP 24 V isolated'%(i+1))
  net(tag+'_FB',opt(41+i)+'.OUT',('E05.'+p if i<3 else p),'3V3','Active low after isolation. PB2 reserved for BOOT1.')
 for ch in ['E+','E-','A+','A-']:net('SCALE_'+ch,'E33.'+ch,'E34.'+ch,'T12','Confirm wire colours with cell documentation','HOLD')
 for v in [('SENSOR_SOURCE','Q09','Q06.10','24 VDC'),('HX_DATA','E34.DOUT','E05.PA4','3V3'),('HX_CLK','E05.PA5','E34.PD_SCK','3V3'),('E_STOP_A','E21.NC1','E07.CH1','safety'),('E_STOP_B','E21.NC2','E07.CH2','safety'),('RESET','E22','E07.RESET','safety'),('UPPER_LIMIT','E36a.1 / T11.42','E40.Z_UP','safety'),('LOWER_LIMIT','E36a.2 / T11.43','E40.Z_DOWN','safety'),('BRAKE','E19','MZ.brake','T08'),('BRAKE_FEED','Q06.07','E19','24 VDC'),('Z_ARREST','Z16','E40','protection'),('LOGIC','Q06.09','Q10','aux'),('SENSORS','Q06.10','SENSOR_24V','24 VDC'),('UPS_IT','E04','E27','IT'),('PI','E27','E11','5.1 V'),('ROUTER','E04','E09.adapter','IT'),('LAN','E09.LAN','E11.RJ45','E26'),('WAN','Site','E09.WAN','E25'),('UI','E11.DSI','E20.DSI','E23'),('UI_POWER','E11','E20','E24'),('CONTROL','Q09','Q06.09','aux'),('COIL_CONTROL','E07','Q03.1/2','safety'),('FEEDBACK','Q03.1/2','E07.EDM','safety')]:
  net(*v,'Functional group only. Verify selected hardware, protections and return paths.','HOLD')
 for i in range(1,9):
  src='E02.36V' if i==1 else 'E01.24V'
  net('BRANCH_'+str(i),src,'Q06.%02d'%i,'DC feed','Functional branch only. Check switched supply, contactors and fuse ratings.','HOLD')
 net('FIELD_RETURN','Q09.0V','SENSOR_0V','field','Verify isolation of Q10 and field supply.','HOLD')
 net('AUX_RETURN','Q10.IN-','Q09.0V','field','Check isolation and pinout.','HOLD')
 net('BRAKE_RETURN','E19.0V','E01.0V','DC','Verify brake wiring, independent protection and monitoring.','HOLD')
 for k in ports+['SERVICE']:net('GUARD_'+k,'E39.'+k,'E40.'+k,'safety','Independent from E31, channels pending risk assessment','HOLD')
 for k in ['X','Y']:net('FORCE_'+k,'E38.'+k,'E40.'+k,'limit','Select independent limiter and test fixture','HOLD')
 pinlist=[x for a in AXES for x in (a[3],a[5],a[6])]+['PA4','PA5','PB8','PB9','PA11','PA12','PB3','PB4','PA15']
 assert len(pins())==44 and len(pinlist)==len(set(pinlist)) and len(ins)==41 and len({mcp(i) for i in range(42)}|{op(i) for i in range(6)})==48
 for sig,dst in [('VBUS','5V'),('D-','PA11'),('D+','PA12'),('GND','GND')]:
  net('USB_'+sig,'E11.USB-A.'+sig,'E05.J1.'+dst,'E14','USB-A to USB-C data cable. No second 5 V supply.')
 for i in range(4):
  net('FOOT_SUPPLY_'+str(i+1),'SENSOR_24V','E37.'+str(i+1)+'.V+','T22.'+str(i+1))
  net('FOOT_RETURN_'+str(i+1),'E37.'+str(i+1)+'.0V','SENSOR_0V','T22.'+str(i+1))
 for k in range(1,5):
  for pin,dst in [('COM_FIELD','SENSOR_0V'),('GND','GND_LOGIC'),('VCC','3V3')]:
   net('ISO_BANK_'+str(k)+'_'+pin,'E16.'+str(k)+'.'+pin,dst,'isolated','Separate 24 V input common from logic return')
 for pin,dst in [('3V3','E05.P1.20'),('GND_LOGIC','E05.P1.19'),('E34.GND','E05.P2.02'),('E34.VCC','3V3'),('E15.COM','GND_LOGIC'),('E15.VOPTO','Q10.5V'),('Q10.0V','GND_LOGIC'),('E17.GND','GND_LOGIC'),('E17.COM','LOCK_0V'),('E17.VLOGIC','3V3'),('E01.0V','GND_LOGIC'),('LOCK_0V','E01.0V'),('I2C1_SDA','3V3 via 4k7'),('I2C1_SCL','3V3 via 4k7')]:
  net('LOGIC_'+pin,pin,dst,'reference','Verify logic current budget and carrier pull-ups')
 for i in range(1,6):
  net('EN_BIAS_'+str(i),'D02.'+str(i)+'.nENBL','3V3 via 4k7','default disable')
 for k in ports:
  i=ports.index(k)+1
  net('FLYBACK_'+k,'E18.'+k+'.K','L10.'+k+'.V+','coil','Verify lock has no integrated diode','HOLD')
  net('ANODE_'+k,'E18.'+k+'.A','E17.OUT'+str(i),'coil','Check release time','HOLD')
  net('LOCK_BIAS_'+k,'E17.IN'+str(i),'GND_LOGIC via 10k','default off')
 for pin in ['PUL','DIR','ENA']:
  net('Z_'+pin+'_PLUS','Q10.5V','E15.OUT_'+pin+'+','common anode','Check module manual and current','HOLD')
 net('DRIVER_PERMIT','E40.isolated_permit','RUN_PERMIT_3V3','HOLD LOW on bench','nRESET and nSLEEP. Never use as a safety circuit.','HOLD')
 net('PERMIT_BIAS','RUN_PERMIT_3V3','GND_LOGIC via 4k7','default off')
 # Independent positive confirmation per seat. A7/B7 are outputs.
 for i,slot in enumerate(ports):
  for offset,side,bank in [(0,'L','A'),(6,'R','B')]:
   name=slot+'_TRAY_'+side
   dev='L23.'+slot+'.'+side
   terminal=44+offset+i
   path='T11.%02d / T13.%02d'%(terminal,terminal)
   ch=opt(48+offset+i)
   net(name,dev+'.NO',ch+'.IN',path,'Switched +24 V. NO closes only under seated tray. Pin 3.')
   net(name+'_COM','SENSOR_24V',dev+'.COM',path,'Pin 1. Pin 2 unused on dry contact.')
   net(name+'_ISO',ch+'.OUT','0x23.GP'+bank+str(i),'3V3','Isolated active low. Pull up on E06.4.')
 for i,(sig,dev,bank) in enumerate([('RUN_OK','E40.RUN_OK','A'),('BRAKE_HELD','E19.HELD','B')]):
  ch=opt(60+i)
  net(sig,dev,ch+'.IN','T11.%d / T13.%d'%(56+i,56+i),'Positive 24 V proof. Check field output and common.','HOLD')
  net(sig+'_ISO',ch+'.OUT','0x23.GP'+bank+'6','3V3','Active low, no direct field voltage.')
 for bank,sig,dest in [('A','BRAKE_REQ','E19.REQUEST'),('B','WATCHDOG','E40.WATCHDOG')]:
  net(sig,'0x23.GP'+bank+'7',dest,'3V3 isolated input','Logic request only. Independent interlock required.','HOLD')
  net(sig+'_BIAS','0x23.GP'+bank+'7','GND_LOGIC via 10k','E45.'+('7' if bank=='A' else '8'),'External pulldown at receiver.')
 net('SAFE_Z','E40.Z_PERMIT','E19.INTERLOCK','independent','Enable only with torque and brake monitoring. Inhibit uncontrolled descent.','HOLD')
 net('SAFE_LOCK','E40.ACCESS_PERMIT','E17.INTERLOCK','independent','Hardware inhibit when moving or not safely parked. Bounded coil one-shot.','HOLD')
 net('PROP_STOP','Drone pad proof','E40.ROTOR_STOP','independent','Must prove rotor standstill and idle state, not just foot switches.','HOLD')
 with Path('pins.csv').open('w',encoding='utf-8-sig',newline='') as f:
  out=csv.writer(f);out.writerow(['Header','Pin','Signal','Endpoint']);out.writerows(pins())
 Path('pins.py').write_text(make_header(),encoding='utf8')
 buf=io.StringIO(newline='')
 w=csv.writer(buf);w.writerow(['ID','Signal','From','To','Interface','Status','Notes']);w.writerows(data)
 Path('wiring.csv').write_text(buf.getvalue(),encoding='utf-8-sig',newline='')
 print(len(data),len(ins)+1,len(pinlist),sum(r[5]=='HOLD' for r in data))
if __name__=='__main__':write()


