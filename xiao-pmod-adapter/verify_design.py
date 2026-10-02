"""Check exported schematic connectivity against PCB pad nets and XIAO geometry."""
from pathlib import Path
import json, re
import pcbnew as pcb
root=Path(__file__).resolve().parent
def parse(s):
    stack=[]
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+',s):
        if token=='(':
            a=[]
            if stack: stack[-1].append(a)
            stack.append(a)
        elif token==')':
            result=stack.pop()
        else: stack[-1].append(json.loads(token) if token.startswith('"') else token)
    return result
def children(a,key): return [v for v in a if isinstance(v,list) and v and v[0]==key]
def field(a,key): return children(a,key)[0][1]
netlist=parse((root/'output/design.net').read_text(encoding='utf-8'))
expected={}
for n in children(children(netlist,'nets')[0],'net'):
    name=field(n,'name')
    if name.startswith('unconnected-'): continue
    expected[name]=sorted((field(v,'ref'),field(v,'pin')) for v in children(n,'node'))
b=pcb.LoadBoard(str(root/'xiao-pmod-adapter.kicad_pcb'))
actual={}; fps={f.GetReference():f for f in b.GetFootprints()}
for f in fps.values():
    for pad in f.Pads():
        if pad.GetNetname(): actual.setdefault(pad.GetNetname(),[]).append((f.GetReference(),pad.GetNumber()))
actual={k:sorted(v) for k,v in actual.items()}
assert actual==expected, (actual,expected)
assert b.GetCopperLayerCount()==2
assert list(b.GetTracks()) and b.GetAreaCount()==2
assert all(t.GetWidth()>=pcb.FromMM(.25) for t in b.GetTracks() if not isinstance(t,pcb.PCB_VIA))
def pos(ref,num):
    p=next(p for p in fps[ref].Pads() if p.GetNumber()==str(num))
    return tuple(round(v,5) for v in pcb.ToMM(p.GetPosition()))
assert pos('J2',1)==(132.12,103.64)
assert pos('J3',1)==(132.12,118.88)
assert len(list(fps['J1'].Pads()))==12
assert {p.GetNumber() for p in fps['J1'].Pads()}=={str(n) for n in range(1,13)}
# Digilent peripheral top view, connector facing LEFT: rear column 1..6,
# front column 7..12, top to bottom, 2.54 mm pitch in both axes.
for n in range(1,7):
    assert pos('J1',n)==(106.35,round(106.30+(n-1)*2.54,5))
    assert pos('J1',n+6)==(103.81,round(106.30+(n-1)*2.54,5))
pins={p.GetNumber():p for p in fps['J1'].Pads()}
assert pins['1'].GetShape()==pcb.PAD_SHAPE_RECT
assert all(p.GetShape()==pcb.PAD_SHAPE_CIRCLE for n,p in pins.items() if n!='1')
for n in ['5','11']: assert pins[n].GetNetname()=='/GND'
for n in ['6','12']: assert pins[n].GetNetname()=='/PMOD_3V3'
mapping={1:('J2','2'),2:('J3','7'),3:('J2','7'),4:('J2','3'),7:('J2','4'),8:('J2','5'),9:('J2','6'),10:('J3','4')}
for n,target in mapping.items(): assert actual[pins[str(n)].GetNetname()]==sorted([('J1',str(n)),target])
assert round(pos('J3',1)[1]-pos('J2',1)[1],2)==15.24
for ref in ['J2','J3']:
    for n in range(1,7): assert round(pos(ref,n)[0]-pos(ref,n+1)[0],2)==2.54
bounds={}
for ref in ['J2','J3']:
    points=[]
    for g in fps[ref].GraphicalItems():
        if g.GetLayer()==pcb.F_CrtYd:
            points.extend([tuple(pcb.ToMM(g.GetStart())),tuple(pcb.ToMM(g.GetEnd()))])
    xs,ys=zip(*points)
    bounds[ref]=[min(xs),min(ys),max(xs),max(ys)]
    assert min(xs)>100 and max(xs)<135 and min(ys)>100
assert bounds['J2'][3]<bounds['J3'][1]
report={'netlist_pad_parity':'PASS','pmod_12_pin_geometry_and_numbering':'PASS','pmod_eight_signal_mapping':'PASS','socket_pitch_and_row_spacing':'PASS','courtyards_may_cross_lower_edge':True,'socket_courtyard_bounds_mm':bounds,'copper_layers':2,'tracks_and_vias':len(list(b.GetTracks())),'zones':b.GetAreaCount(),'connected_nets':actual}
(root/'output/connectivity-check.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
