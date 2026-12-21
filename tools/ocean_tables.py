"""Build the ocean data tables from the user's standard OpenXcom TFTD rules."""
from pathlib import Path
import re,json,sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'C:/Program Files/OpenXcom/standard/xcom2')
def entries(key):
 s=re.sub(r'#.*','',(root/(key+'.rul')).read_text(encoding='utf-8-sig'))
 return re.findall(r'^  - (?:type|id): (\w+)(.*?)(?=^  - |\Z)',s,re.M|re.S)
def field(txt,key):
 m=re.search(r'\b'+key+r':\s*(\d+)',txt)
 return int(m[1]) if m else 0
def name(k):
 return k.removeprefix("STR_").replace("_"," ").title()
regions={}
for key,s in entries('regions'):
 if not field(s,'regionWeight') and key.startswith('STR_'): continue
 n={'STR_THE_EAST_SEA':'Sea of Japan','STR_CARRIBEAN':'Caribbean'}.get(key,name(key))
 zones=[]
 for group in re.split(r'^      -\s*$',s.split('missionZones:')[1],flags=re.M)[1:]:
  points=[]
  for row in re.findall(r'\[([^\]]+)\]',group):
   a=[float(i.strip()) for i in row.split(',')[:5]]
   if len(a)>=4:points.append(a)
  zones.append(points)
 regions[n]=dict(weight=field(s,'regionWeight'),missions={k:int(v) for k,v in re.findall(r'STR_ALIEN_(\w+): (\d+)',s)},zones=zones)
waves={}
for k,s in entries('alienMissions'):
 w=[]
 for block in s.split('- ufo: ')[1:]:
  ship=name(block.split()[0])
  w.extend([[ship,field(block,'timer'),re.search(r'trajectory: (\w+)',block)[1],"objective: true" in block]]*field(block,'count'))
 waves[k.removeprefix('STR_ALIEN_')]=w
paths={k:[json.loads(line) for line in re.findall(r'\[.+?\]',s)] for k,s in entries('ufoTrajectories')}
speeds={name(k):field(s,'speedMax') for k,s in entries('ufos')}
assert len(regions)>=12 and len(waves)==10 and len(paths['P0'])==5
out='extends RefCounted\n# Generated from standard/xcom2 by tools/ocean_tables.py.\n'
for key,obj in [('REGIONS',regions),('WAVES',waves),('PATHS',paths),('SPEED',speeds)]:
 out+='const '+key+' := {\n'+''.join('\t'+json.dumps(k)+':'+json.dumps(v,separators=(',',':'))+',\n' for k,v in obj.items())+'}\n'
Path('project/geoscape/ocean_tables.gd').write_text(out,encoding='utf8',newline='\n')
