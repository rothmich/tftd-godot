from pathlib import Path
import re,json,sys
r=Path("C:/Program Files/OpenXcom/standard/xcom2")
p=Path(__file__).resolve().parents[1]/'project'
def rule(n):return (r/(n+'.rul')).read_text(encoding='utf-8-sig')
def field(t,n,d='0'):
 m=re.search(r'\b'+n+r':\s*([\w.-]+)',t)
 return m[1] if m else d
def table(n,path="geoscape/alien_tables.gd"):
 t=(p/path).read_text(encoding='utf-8-sig').split('const '+n+' := ')[1].split('\nconst')[0]
 return json.loads(re.sub(r',\s*}', '}', t.split('\n#')[0].strip()))
def records(n):
 for t in rule(n).split('  - type: STR_')[1:]:yield t.split()[0],t
levels=[json.loads(x) for x in re.findall(r'  - (\[.*?\])',rule('alienItemLevels'))]
assert levels==table("LEVELS")
print('Equipment progression',len(levels),'rows',levels==table('LEVELS'))
groups=0
deploy=table("DEPLOY")
for name,t in records("alienDeployments"):
 rows=[[int(field(e,n)) for n in ['alienRank','lowQty','highQty','dQty','extraQty','percentageOutsideUfo']] for e in re.split(r'      - (?=alienRank:)',t)[1:]]
 if rows!=[a[:6] for a in deploy.get(name,[])]:raise AssertionError(("Deployment mismatch",name,len(rows),len(deploy.get(name,[]))))
 groups+=len(rows)
print('Deployments',len(deploy),'groups',groups)
waves=table("WAVES","geoscape/ocean_tables.gd")
for name,t in records('alienMissions'):
 name=name.removeprefix("ALIEN_")
 seq=[]
 for e in t.split('      - ufo: ')[1:]:
  seq.extend([[e.split()[0].removeprefix('STR_').replace('_',' ').title(),int(field(e,'timer')),field(e,'trajectory'),field(e,'objective')=='true']]*int(field(e,'count','1')))
 if seq!=waves[name]:raise AssertionError(('Wave mismatch',name,len(seq),len(waves[name]),[(a,b) for a,b in zip(seq,waves[name]) if a!=b][:1]))
print('Mission types',len(waves),'waves',sum(map(len,waves.values())))
stats=table('STATS')
for name,t in records('units'):
 if name not in stats:continue
 row=[int(field(t,n)) for n in ['tu','health','strength','reactions','melee','firing']]
 if row!=stats[name]:raise AssertionError(('stats',name,row,stats[name]))
print('Aliens',len(stats))
craft=(p/'basescape/base_rules.gd').read_text(encoding='utf-8-sig')
for name,t in records('crafts'):
 k={'LEVIATHAN':'LEVIATH','HAMMERHEAD':'HAMMER'}.get(name,name)
 row=next(a for a in craft.splitlines() if '"'+k+'"' in a and '"fuel"' in a)
 for n,m in [('fuelMax','fuel'),('soldiers','soldiers'),('vehicles','vehicles'),('refuelRate','refuel')]:
  v=field(row.replace('"',''),m)
  assert field(t,n)==v,(k,n,field(t,n),v)
print('Craft checked')
