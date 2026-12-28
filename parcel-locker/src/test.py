from layout import *
from itertools import combinations
expected={tuple(sorted(p.split())) for p in ['Z07 Z10','Z07 Z08','Z07 Z09','MZs Z12','Z13 MZs','Z13 Z07','XP MS','MS X05','X09 XP','R01 R15','R18 R17','R18 R19','Z13 Z14','R10 R11']}
def check(z=740,x=0,opened=0,clamp=0):
 P=[]
 level=min(Z,key=lambda h:abs(h-z))
 active=('A' if x<=0 else 'B')+str(Z.index(level)+1)
 for item in G:
  g=item['g'];p=list(item['p']);s=item['d'];id=item['id']
  if g in ['V','B','C']:p[2]+=z-740
  if g=='C':p[0]+=x
  if item.get('slot')==active or item.get('owner')==active or g=='K':
   # When the fork is lower than a shelf, the plate stays on its ledges.
   on_shelf=z<level and abs(z-level)<=8
   rel=item.get('rel',(-s[0]/2,0,parts['L17']['th'] if g=='K' else 0))
   p[0]=X+((-450 if x<=0 else 450) if on_shelf else x)+rel[0]
   p[2]=(level if on_shelf else z)+rel[2]
   g='K'
  if g=='B':p[0]+=x/2
  if g in ['TL','TR']:p[0]+=(-1 if g=='TL' else 1)*220*opened
  if g in ['XL','XR']:p[0]+=(1 if g=='XL' else -1)*115*clamp
  if g in ['YF','YB']:p[1]+=(1 if g=='YF' else -1)*105*clamp
  P.append((id,g,p,[v+u for v,u in zip(p,s)]))
 c=Counter()
 for (a,g,p,m),(b,h,q,n) in combinations(P,2):
  if not(g in ['C','K','B','V','TL','TR','XL','XR','YF','YB'] or h in ['C','K','B','V','TL','TR','XL','XR','YF','YB']) and z!=740:continue
  if p[0]>=n[0] or q[0]>=m[0] or p[1]>=n[1] or q[1]>=m[1] or p[2]>=n[2] or q[2]>=m[2]:continue
  if tuple(sorted([a,b])) in expected:continue
  if 'L17' in (a,b) and ('L21' in (a,b) or 'X14' in (a,b)):
   plate,pin=(p,q) if a=='L17' else (q,p)
   assert (pin[0]+3-plate[0],pin[1]+3-plate[1]) in [(u,v) for u in (55,255) for v in (8,130)]
   assert pin[2]+2.5<=plate[2]+3
   continue
  if 'R01' in (a,b) and (g in ['K','C'] or h in ['K','C']):
   r,t=(p,m) if a!='R01' else (q,n)
   if r[0]>=525 and t[0]<=925 and r[1]>=130 and t[1]<=470:continue
  c[(a,b)]+=1
 return c
if __name__=='__main__':
 trays=[m for m in G if m['id']=='L17']
 assert len(trays)==len({m['slot'] for m in trays})==6
 for m in trays:
  L,W,d=m['d']
  assert min(L,BOX[0])*min(W,BOX[1])>=.75*BOX[0]*BOX[1]
  assert L>=BOX[0]+10 and W>=BOX[1]+10
 tests=[(z,0,int(z>=1240),int(z>=1240)) for z in [312,320,328,520,732,740,748,910,1152,1160,1168,1240,1320,1370,1410,1450,1490,1510,1540,HANDOFF-3]]+[(z+d,x,0,0) for z in Z for d in (-8,8) for x in [-450,-375,-225,-115,115,225,375,450]]+[(z,x,0,0) for z in Z for x in [-450,450]]+[(740,0,k/4,k/4) for k in range(5)]
 out={}
 for v in tests:
  err=str(check(*v));out.setdefault(err,[]).append(v)
 for s,l in out.items():print(l[0],len(l),s)
 assert list(out)==['Counter()'], out

