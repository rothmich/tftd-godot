"""Compile the installed OpenXcom standard TFTD rules into the standalone game tables."""
from pathlib import Path
import re, json,sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'C:/Program Files/OpenXcom/standard/xcom2')
def read(k):return re.sub('#.*','',(root/(k+'.rul')).read_text(encoding='utf-8-sig'))
def sections(k):return re.findall(r'^  - (?:type|id): STR_(\w+)(.*?)(?=^  - |\Z)',read(k),re.S|re.M)
def table(k,d):
 return 'const '+k+' := {\n'+''.join('\t'+json.dumps(key)+': '+json.dumps(v,separators=(',',':'))+',\n' for key,v in d.items())+'}\n'
weapons="SONIC_CANNON CANNON_POWER_CLIP SONIC_BLASTA_RIFLE BLASTA_POWER_CLIP SONIC_PISTOL PISTOL_POWER_CLIP DISRUPTOR_PULSE_LAUNCHER DISRUPTOR_AMMO THERMAL_SHOK_LAUNCHER THERMAL_SHOK_BOMB SONIC_PULSER ZRBITE MC_READER".split()
ids={name:34+i for i,name in enumerate(weapons)}
ids.update(VIBRO_BLADE=28,THERMIC_LANCE=29,HEAVY_THERMIC_LANCE=30)
out='extends RefCounted\n# Generated from OpenXcom standard/xcom2 by tools/alien_tables.py.\n'
levels=[json.loads(v) for v in re.findall(r'\[.*?\]',read('alienItemLevels'))]
out+='const LEVELS := '+json.dumps(levels)+'\n'
races={k:re.findall(' - STR_(\\w+)',v) for k,v in sections('alienRaces')}
assert all(len(v)==8 for v in races.values())
out+=table('MEMBERS',races)
weights={}
for k,v in sections('alienMissions'):
 a=v.split('raceWeights:')[1].split('waves:')[0]
 weights[k[6:]]=[[int(t),dict((n,int(w)) for n,w in re.findall(r'STR_(\w+): (\d+)',row))] for t,row in re.findall(r'^      (\d+):(.*?)(?=^      \d+:|\Z)',a,re.S|re.M)]
out+=table('RACES',weights)
deploy={};overrides={};kits=[]
for k,v in sections('alienDeployments'):
 fixed=re.search(r'^    race: STR_(\w+)',v,re.M)
 if fixed:overrides[k]=fixed[1]
 deploy[k]=[]
 for part in v.split('      - alienRank:')[1:]:
  def value(field):
   match=re.search(field+r': *(\d+)',part)
   return int(match[1]) if match else 0
  sets=[]
  for group in re.split(r'^          - *$',part,flags=re.M)[1:]:
   eq=[ids[n] for n in re.findall('^            - STR_(\\w+)',group,re.M)]
   if eq not in kits:kits.append(eq)
   sets.append(kits.index(eq))
  deploy[k].append([int(part.split()[0]),value('lowQty'),value('highQty'),value('dQty'),value('extraQty'),value('percentageOutsideUfo'),sets])
assert len(deploy)==22 and len(levels)==10 and len(races)==12 and len(weights)==10
out+=table('FIXED',overrides)+'const KITS := '+json.dumps(kits)+'\n# Per rank: role, low, high, random quantity, extra quantity, outside percent, equipment indices.\n'+table('DEPLOY',deploy)
stats={}
traits={}
for k,v in sections("units"):
 if k in {n for crew in races.values() for n in crew}:
  traits[k]=[int(re.search(r"    "+key+r": (\d+)",v)[1]) for key in ("intelligence","aggression")]
  stats[k]=[int(re.search(r"      "+key+r": (\d+)",v)[1]) for key in ("tu","health","strength","reactions","melee","firing")]
out+="# TU, health, strength, reactions, melee and firing before difficulty adjustment.\n"+table('STATS',stats)
out+="# Turns of target memory and aggression by role.\n"+table("TRAITS",traits)
assert set(stats)=={n for crew in races.values() for n in crew}
Path('project/geoscape/alien_tables.gd').write_text(out,encoding='utf8',newline='\n')
