"""Select C1/C2 and export a reviewable, single-board JLCPCB package.
Run with KiCad Python. Does not upload or place an order.
"""
from pathlib import Path
import csv, hashlib, json, re, shutil, subprocess, zipfile
import pcbnew as p

ROOT=Path(__file__).resolve().parent
NAME='xiao-pmod-adapter'
OUT=ROOT/'output'/'jlcpcb'
GERBER=OUT/'gerber'
GERBER.mkdir(parents=True,exist_ok=True)
CLI=Path('C:/Program Files/KiCad/10.0/bin/kicad-cli.exe')
PARTS={
 'C1':dict(value='10uF 16V X7R',package='0805',Manufacturer='CCTC',MPN='TCC0805X7R106K160FT',LCSC='C380347',category='Extended',source='https://jlcpcb.com/partdetail/CCTC-TCC0805X7R106K160FT/C380347'),
 'C2':dict(value='100nF 50V X7R',package='0603',Manufacturer='YAGEO',MPN='CC0603KRX7R9BB104',LCSC='C14663',category='Basic',source='https://jlcpcb.com/partdetail/YAGEO-CC0603KRX7R9BB104/C14663'),
}
PCB=ROOT/(NAME+'.kicad_pcb'); SCH=ROOT/(NAME+'.kicad_sch')
backup=ROOT/'archive'/'before-pcba'
backup.mkdir(exist_ok=True)
for src in [PCB,SCH,ROOT/(NAME+'.kicad_pro')]:
    if not (backup/src.name).exists(): shutil.copy2(src,backup/src.name)

# Update only the placed schematic symbols, preserving UUIDs, wires and layout.
text=SCH.read_text(encoding='utf-8')
starts=list(re.finditer(r'\(symbol \(lib_id ',text))
for match in reversed(starts):
    start=match.start(); depth=0; quoted=False; escaped=False
    for end in range(start,len(text)):
        c=text[end]
        if quoted:
            if escaped: escaped=False
            elif c=='\\': escaped=True
            elif c=='"': quoted=False
        elif c=='"': quoted=True
        elif c=='(': depth+=1
        elif c==')':
            depth-=1
            if depth==0: break
    block=text[start:end+1]
    ref=re.search(r'\(property "Reference" "([^"]+)"',block).group(1)
    if ref not in PARTS: continue
    part=PARTS[ref]
    block=re.sub(r'(\(property "Value" )"[^"]*"',lambda m:m[1]+json.dumps(part['value']),block,count=1)
    for key in ['Manufacturer','MPN','LCSC']:
        if f'(property "{key}" ' in block:
            block=re.sub(r'(\(property "'+key+r'" )"[^"]*"',lambda m:m[1]+json.dumps(part[key]),block,count=1)
        else:
            block=block[:-1]+f' (property "{key}" "{part[key]}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))))'
    text=text[:start]+block+text[end+1:]
text=text.replace('A1 - UNROUTED','A2 - PCBA').replace('UART adapter | placement draft','UART adapter | C1/C2 factory assembly')
text=text.replace('No PCB tracks, vias or copper zones. C1/C2 are below XIAO; socket standoff must clear them.','C1/C2: factory SMT on Top. Headers: hand solder. Socket standoff must clear capacitors.')
SCH.write_text(text,encoding='utf-8')

b=p.LoadBoard(str(PCB)); fps={f.GetReference():f for f in b.GetFootprints()}
for ref,part in PARTS.items():
    f=fps[ref]; f.SetValue(part['value'])
    for key in ['Manufacturer','MPN','LCSC']:
        f.SetField(key,part[key]); f.GetField(key).SetVisible(False)
# Consistent origin for Gerber, drill and CPL: lower-left, X right / Y up.
b.GetDesignSettings().SetAuxOrigin(p.VECTOR2I(p.FromMM(100),p.FromMM(120.32)))
b.GetTitleBlock().SetRevision('A2 - PCBA')
p.SaveBoard(str(PCB),b)

with (OUT/'BOM.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
    for ref,part in PARTS.items(): w.writerow([part['value'],ref,part['package'],part['LCSC']])
with (OUT/'CPL.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for ref in PARTS:
        fp=fps[ref]; x,y=p.ToMM(fp.GetPosition())
        assert fp.GetLayer()==p.F_Cu and fp.GetOrientationDegrees()==0
        w.writerow([ref,f'{x-100:.4f}mm',f'{120.32-y:.4f}mm','Top','0'])

def run(*args): subprocess.run([str(CLI),*map(str,args)],check=True)
run('sch','export','netlist','-o',ROOT/'output/design.net',SCH)
run('sch','export','pdf','-o',ROOT/'output/schematic.pdf',SCH)
run('pcb','export','gerbers','--layers','F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,F.Paste,B.Paste,Edge.Cuts','--use-drill-file-origin','--subtract-soldermask','--exclude-value','-o',str(GERBER)+'/',PCB)
run('pcb','export','drill','--drill-origin','plot','--excellon-units','mm','--excellon-separate-th','-o',str(GERBER)+'/',PCB)
run('pcb','export','pdf','--layers','F.Fab,F.Silkscreen,Edge.Cuts','--exclude-value','--mode-single','-o',OUT/'assembly-top.pdf',PCB)
with zipfile.ZipFile(OUT/'Gerber.zip','w',zipfile.ZIP_DEFLATED) as z:
    for file in sorted(GERBER.iterdir()):
        if file.suffix.lower() in {'.gtl','.gbl','.gts','.gbs','.gto','.gbo','.gtp','.gbp','.gm1','.gbr','.gbrjob','.drl'}: z.write(file,file.name)
intent=json.loads((ROOT/'design-intent.json').read_text(encoding='utf-8'))
for part in intent['parts']:
    if part['ref'] in PARTS: part.update(value=PARTS[part['ref']]['value'],procurement=PARTS[part['ref']])
intent['assembly']={'factory':['C1','C2'],'manual':['J1','J2','J3','JP1'],'side':'Top','service':'Economic PCBA','stock_verified':False}
(ROOT/'design-intent.json').write_text(json.dumps(intent,ensure_ascii=False,indent=2),encoding='utf-8')
manifest={'selected_parts':PARTS,'stock_status':'Not exposed in public page; reconfirm at quotation','origin_mm':[100,120.32],'cpl_axes':'X right, Y up','files_sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [PCB,SCH,OUT/'BOM.csv',OUT/'CPL.csv',OUT/'Gerber.zip']}}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print('Prepared:',OUT)
