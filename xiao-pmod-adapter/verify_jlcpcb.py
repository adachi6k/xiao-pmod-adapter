"""Check manufactured coordinates independently against the PCB and BOM."""
from pathlib import Path
import csv,json,re,zipfile
import pcbnew as p
root=Path(__file__).resolve().parent; out=root/'output/jlcpcb'
b=p.LoadBoard(str(root/'xiao-pmod-adapter.kicad_pcb'))
fps={f.GetReference():f for f in b.GetFootprints()}
bom=list(csv.DictReader((out/'BOM.csv').open(encoding='utf-8-sig')))
cpl=list(csv.DictReader((out/'CPL.csv').open(encoding='utf-8-sig')))
assert {x['Designator'] for x in bom}=={x['Designator'] for x in cpl}=={'C1','C2'}
paste=(out/'gerber/xiao-pmod-adapter-F_Paste.gtp').read_text()
for row in cpl:
    ref=row['Designator']; f=fps[ref]
    block=paste.split('%TO.C,'+ref+'*%')[1].split('%TD*%')[0]
    pts=[(int(x)/1e6,int(y)/1e6) for x,y in re.findall(r'X(-?\d+)Y(-?\d+)D03',block)]
    assert len(pts)==2
    center=tuple(sum(x[i] for x in pts)/2 for i in range(2))
    assert all(abs(center[i]-float(row[key].removesuffix('mm')))<1e-6 for i,key in enumerate(['Mid X','Mid Y']))
    assert row['Layer']=='Top' and row['Rotation']=='0'
    item=next(x for x in bom if x['Designator']==ref)
    assert item['LCSC Part #']==f.GetField('LCSC').GetText()
    assert item['Comment']==f.GetValue()
drill=(out/'gerber/xiao-pmod-adapter-PTH.drl').read_text()
actual=sorted((round(float(x),6),round(float(y),6)) for x,y in re.findall(r'^X(-?[\d.]+)Y(-?[\d.]+)$',drill,re.M))
expected=[]
for f in fps.values():
    for pad in f.Pads():
        if pad.GetDrillSize().x:
            x,y=p.ToMM(pad.GetPosition()); expected.append((round(x-100,6),round(120.32-y,6)))
for v in b.GetTracks():
    if isinstance(v,p.PCB_VIA):
        x,y=p.ToMM(v.GetPosition()); expected.append((round(x-100,6),round(120.32-y,6)))
assert actual==sorted(expected) and len(actual)==37
edge=(out/'gerber/xiao-pmod-adapter-Edge_Cuts.gm1').read_text()
vertices={(int(x)/1e6,int(y)/1e6) for x,y in re.findall(r'X(-?\d+)Y(-?\d+)D0[12]',edge)}
assert vertices=={(0,0),(35,0),(35,18.12),(0,18.12)}
with zipfile.ZipFile(out/'Gerber.zip') as z:
    assert z.testzip() is None and len(z.namelist())>=11
report={'bom_cpl_only_C1_C2':'PASS','paste_centroids_match_CPL':'PASS','drill_coordinates_match_PCB':'PASS','drill_hits':37,'outline_mm':[35,18.12],'gerber_zip_integrity':'PASS'}
(out/'export-check.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report))
