from pathlib import Path
import shutil,sys
d=Path(__file__).resolve().parent
root=Path(sys.argv[1]).resolve()
out=d/"stage"
if out.exists(): raise SystemExit("Use a clean packaging directory.")
pr=out/"game"
p=root/"project"
def copy(a,b):
    b.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(a,b)
for sub in ['scripts','shaders','geoscape','basescape','interception','scenes']:
    for a in (p/sub).rglob('*'):
        if a.suffix in ['.gd','.gdshader','.gdshaderinc','.tscn','.tres']:
            copy(a,pr/a.relative_to(p))
for a in (p/'meshes/creatures').glob('*.bin'):
    if a.name.startswith(('tdxcom_0_', 'tdxcom_0f_', 'aqua_','tank01_')):copy(a,pr/a.relative_to(p))
for a in (p/'loading').glob('*.res'):
    copy(a,pr/a.relative_to(p))
for a in ['bin/tftd.gdextension','sounds/orchestra.bin']:
    copy(p/a,pr/a)
for a in ['windows_release_x86_64.exe']:
    copy(d/a,pr/({'libtftd_godot.dll':'bin/libtftd_godot.dll','windows_release_x86_64.exe':'Triton.exe','starter.tscn':'scenes/starter.tscn'}[a]))
for sub in ['terrain/models','items/models','items/icons']:
    for a in (root/'cache'/sub).glob('*'):
        if a.suffix not in ['.glb','.png']:continue
        if sub.startswith('terrain') and a.name.split('_')[0] not in ['SAND','ROCKS','WEEDS','CORAL','VOLC','TRITON','UEXT2','UEXT3','UINT1','UINT2','UINT3']:continue
        copy(a,out/a.relative_to(root))
(pr/'.godot').mkdir(exist_ok=True)
(pr/'.godot/extension_list.cfg').write_text('res://bin/tftd.gdextension\n')
settings=(p/'project.godot').read_text().replace('geoscape/main_menu.tscn','scenes/starter.tscn').replace('TFTD Godot 3D','Triton - Survey Ship Recovery')
if '[display]' not in settings: settings+='\n[display]\n'
settings=settings.replace('[display]','[display]\nwindow/size/viewport_width=1280\nwindow/size/viewport_height=720\nwindow/size/resizable=true')
(pr/'project.godot').write_text(settings)

copy(p/'bin/libtftd_godot.dll',pr/'bin/libtftd_godot.dll')
copy(p/'.godot/global_script_class_cache.cfg',pr/'.godot/global_script_class_cache.cfg')
for name in ('Godot-LICENSE.txt','Godot-COPYRIGHT.txt','Godot-cpp-LICENSE.md','Readme.txt'):
    copy(d/name,out/name)
