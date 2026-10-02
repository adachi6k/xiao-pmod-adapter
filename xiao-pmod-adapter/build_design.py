"""Rebuild the initial, deliberately unrouted KiCad design. Run with KiCad Python."""
from pathlib import Path
import json, re, uuid, shutil
import pcbnew as pcb

ROOT = Path(__file__).resolve().parent
NAME = 'xiao-pmod-adapter'
if (ROOT/'archive'/'before-routing.kicad_pcb').exists():
    raise SystemExit('Routed design exists; refusing to overwrite it with initial placement.')
LIB = Path('C:/Program Files/KiCad/10.0/share/kicad')
def uid(): return str(uuid.uuid4())
def q(s): return json.dumps(str(s))
def effect(size=1.27, more=''): return f'(effects (font (size {size} {size})) {more})'
def prop(n,v,x,y,hide=False): return f'(property {q(n)} {q(v)} (at {x} {y} 0) {effect(1.27,"(hide yes)" if hide else "")})'
def extract_symbol(lib,name):
    s=(LIB/'symbols'/f'{lib}.kicad_sym').read_text(encoding='utf-8')
    start=s.index(f'(symbol "{name}"')
    depth=0; quoted=False; escaped=False
    for i in range(start,len(s)):
        c=s[i]
        if quoted:
            if escaped: escaped=False
            elif c=='\\': escaped=True
            elif c=='"': quoted=False
        elif c=='"': quoted=True
        elif c=='(': depth+=1
        elif c==')':
            depth-=1
            if depth==0: return s[start:i+1]

socket_pins={
 'XIAO_Left_Socket':['D0_GPIO2','D1_GPIO3','D2_GPIO4','D3_GPIO5','D4_GPIO6','D5_GPIO7','D6_TX_GPIO21'],
 'XIAO_Right_Socket':['5V_NC','GND','3V3','D10_GPIO10','D9_GPIO9','D8_GPIO8','D7_RX_GPIO20'],
 'Pmod_2x06_Host_Names':['GPIO1','HOST_TX','HOST_RX','GPIO4','GND','3V3','GPIO5','GPIO6','GPIO7','GPIO8','GND','3V3'],
}
def connector(name,pins):
    if name=='Pmod_2x06_Host_Names':
        pp=''
        for i,p in enumerate(pins):
            right=i>=6; x=20.32 if right else -20.32; angle=180 if right else 0
            pp+=f'(pin passive line (at {x} {-(i%6)*2.54} {angle}) (length 5.08) (name {q(p)} {effect()}) (number "{i+1}" {effect()}))'
        return f'''(symbol {q(name)} (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
        {prop('Reference','J',0,5.08)} {prop('Value',name,0,2.54)}
        (symbol "{name}_0_1" (rectangle (start -15.24 1.27) (end 15.24 -13.97) (stroke (width 0.254) (type default)) (fill (type background))))
        (symbol "{name}_1_1" {pp}))'''
    h=(len(pins)-1)*2.54
    pp=''.join(f'(pin passive line (at -20.32 {-i*2.54} 0) (length 5.08) (name {q(p)} {effect()}) (number "{i+1}" {effect()}))' for i,p in enumerate(pins))
    return f'''(symbol {q(name)} (pin_names (offset 1.016)) (in_bom yes) (on_board yes)
    {prop('Reference','J',0,5.08)} {prop('Value',name,0,2.54)}
    (symbol "{name}_0_1" (rectangle (start -15.24 1.27) (end 12.7 {-h-1.27}) (stroke (width 0.254) (type default)) (fill (type background))))
    (symbol "{name}_1_1" {pp}))'''

local_symbols={n:connector(n,p) for n,p in socket_pins.items()}
(ROOT/'Adapter.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n'+'\n'.join(local_symbols.values())+'\n)',encoding='utf-8')
(ROOT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Adapter") (type "KiCad") (uri "${KIPRJMOD}/Adapter.kicad_sym") (options "") (descr "XIAO socket and Pmod pin identities")))',encoding='utf-8')

header='Connector_PinHeader_2.54mm:'
socket='Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical'
parts=[
 dict(ref='J1',lib='Adapter:Pmod_2x06_Host_Names',value='Pmod 2x6 / 12-pin male RA',fp='Adapter:Pmod_2x06_P2.54mm_Horizontal',at=(63.5,53.34),pos=(106.35,119.0,180),nets=['PMOD_GPIO1','HOST_TX_XIAO_RX','XIAO_TX_HOST_RX','PMOD_GPIO4','GND','PMOD_3V3','PMOD_GPIO5','PMOD_GPIO6','PMOD_GPIO7','PMOD_GPIO8','GND','PMOD_3V3']),
 dict(ref='J2',lib='Adapter:XIAO_Left_Socket',value='XIAO left / socket 1x7',fp=socket,at=(165.1,53.34),pos=(132.12,103.64,270),nets=[None,'PMOD_GPIO1','PMOD_GPIO4','PMOD_GPIO5','PMOD_GPIO6','PMOD_GPIO7','XIAO_TX_HOST_RX']),
 dict(ref='J3',lib='Adapter:XIAO_Right_Socket',value='XIAO right / socket 1x7',fp=socket,at=(241.3,53.34),pos=(132.12,118.88,270),nets=[None,'GND','XIAO_3V3','PMOD_GPIO8',None,None,'HOST_TX_XIAO_RX']),
 dict(ref='JP1',lib='Jumper:Jumper_2_Open',value='3V3 LINK / default OPEN',fp=header+'PinHeader_1x02_P2.54mm_Vertical',at=(76.2,104.14),pos=(111.3,103.75,0),nets=['PMOD_3V3','XIAO_3V3']),
 dict(ref='C1',lib='Device:C',value='10uF 10V X7R',fp='Capacitor_SMD:C_0805_2012Metric',at=(139.7,109.22),pos=(121.96,114.8,0),nets=['XIAO_3V3','GND']),
 dict(ref='C2',lib='Device:C',value='100nF 16V X7R',fp='Capacitor_SMD:C_0603_1608Metric',at=(190.5,109.22),pos=(127.04,114.8,0),nets=['XIAO_3V3','GND']),
]
sources={'J1':'https://digilent.com/reference/_media/reference/pmod/pmod-interface-specification-1_3_0.pdf','J2':'https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/','J3':'https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/'}
root_id=uid(); contents=[]; embedded={}
def label(net,x,y): return f'(label {q(net)} (at {x} {y} 0) {effect(1.016,"(justify left bottom)")} (uuid {uid()}))'
def wire(x1,y1,x2,y2): return f'(wire (pts (xy {x1} {y1}) (xy {x2} {y2})) (stroke (width 0) (type default)) (uuid {uid()}))'
for p in parts:
    lib,n=p['lib'].split(':'); raw=local_symbols[n] if lib=='Adapter' else extract_symbol(lib,n)
    embedded[p['lib']]=raw.replace(f'(symbol "{n}"',f'(symbol "{p["lib"]}"',1)
    x,y=p['at']; p['uuid']=uid()
    rx,ry=(x+10.16,y-1.27) if lib=='Device' else (x,y-7.62)
    vx,vy=(x+10.16,y+1.27) if lib=='Device' else (x,y-5.08)
    contents.append(f'''(symbol (lib_id {q(p['lib'])}) (at {x} {y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {p['uuid']})
    {prop('Reference',p['ref'],rx,ry)} {prop('Value',p['value'],vx,vy)}
    {prop('Footprint',p['fp'],x,y,True)} {prop('Datasheet',sources.get(p['ref'],''),x,y,True)}
    (instances (project "{NAME}" (path "/{root_id}" (reference "{p['ref']}") (unit 1)))))''')
    if p['ref']=='J1': coords=[(x+20.32 if i>=6 else x-20.32,y+(i%6)*2.54) for i in range(12)]
    elif lib=='Adapter': coords=[(x-20.32,y+i*2.54) for i in range(len(p['nets']))]
    elif lib=='Jumper': coords=[(x-5.08,y),(x+5.08,y)]
    else: coords=[(x,y-3.81),(x,y+3.81)]
    for idx,((px,py),net) in enumerate(zip(coords,p['nets']),1):
        if net is None:
            contents.append(f'(no_connect (at {px} {py}) (uuid {uid()}))'); continue
        if p['ref']=='J1' and idx>=7: ex,ey=px+7.62,py
        elif lib=='Adapter': ex,ey=px-17.78,py
        elif lib=='Jumper': ex,ey=px+(-15.24 if idx==1 else 15.24),py
        else: ex,ey=px,py+(-5.08 if idx==1 else 5.08)
        contents.extend([wire(px,py,ex,ey),label(net,ex,ey)])
notes=[(38.1,30.48,'PMOD HOST -> XIAO ESP32-C3 | UART adapter | placement draft'),
 (38.1,81.28,'Host TX (Pmod 2) -> D7 / GPIO20 RX; D6 / GPIO21 TX -> Host RX (Pmod 3).'),
 (38.1,86.36,'Pmod 1,4 -> D1,D2; Pmod 7,8,9,10 -> D3,D4,D5,D10. No strapping pins used.'),
 (38.1,91.44,'Pmod 5+11 = GND; 6+12 = PMOD_3V3. Both rows populated; all 8 signals assigned.'),
 (38.1,132.08,'JP1: fit shunt only for verified Pmod 3.3 V supply. REMOVE for USB / battery power.'),
 (38.1,137.16,'Direct 3V3 injection requires XIAO revision / regulator reverse-current review; default OPEN.'),
 (38.1,142.24,'J2/J3: two 1x7 female sockets, pitch 2.54 mm, row spacing 15.24 mm. USB faces board exterior.'),
 (38.1,147.32,'Socket pin 1 is nearest USB on BOTH rows. 5V and unused GPIO are intentionally unconnected.'),
 (38.1,152.4,'Pmod pad numbering follows Digilent peripheral top view: left-facing plug, pin 1 at upper rear.'),
 (38.1,157.48,'PMOD2 intended (provisional); Dock revision unknown. v1.1 / 2025-08-28 reference checked.'),
 (38.1,162.56,'No PCB tracks, vias or copper zones. C1/C2 are below XIAO; socket standoff must clear them.'),
 (38.1,167.64,'FPGA pin assignment is user logic, not the on-board debugger UART. Power budget remains TBD.')]
for x,y,s in notes: contents.append(f'(text {q(s)} (at {x} {y} 0) {effect(1.27,"(justify left)")} (uuid {uid()}))')
sch=f'''(kicad_sch (version 20250114) (generator "eeschema") (uuid {root_id}) (paper "A4")
 (title_block (title "XIAO ESP32-C3 / Pmod 2x6") (date "2026-10-02") (rev "A1 - UNROUTED") (company "Tang Primer 25K / Prototype"))
 (lib_symbols {' '.join(embedded.values())}) {' '.join(contents)}
 (sheet_instances (path "/" (page "1"))) (embedded_fonts no))'''
(ROOT/(NAME+'.kicad_sch')).write_text(sch,encoding='utf-8')

b=pcb.BOARD(); b.SetCopperLayerCount(2); b.GetDesignSettings().SetBoardThickness(pcb.FromMM(1.6))
netnames=sorted({n for p in parts for n in p['nets'] if n})
nets={}
for n in netnames:
    item=pcb.NETINFO_ITEM(b,'/'+n); b.Add(item); nets[n]=item
local_fp=ROOT/'Adapter.pretty'; local_fp.mkdir(exist_ok=True)
for p in parts:
    library,foot=p['fp'].split(':')
    original=LIB/'footprints'/(library+'.pretty')/(foot+'.kicad_mod')
    if p['ref']=='J1':
        original=LIB/'footprints'/'Connector_PinHeader_2.54mm.pretty'/'PinHeader_2x06_P2.54mm_Horizontal.kicad_mod'
        f=pcb.FootprintLoad(str(original.parent),original.stem)
        # Standard library numbering is odd/even. Pmod is row-wise, mirrored
        # host/peripheral. At 180 degrees, stock y=12.7 is the TOP end.
        for pad in f.Pads():
            stock=int(pad.GetNumber())
            pmod=6-(stock-1)//2 if stock%2 else 12-(stock-2)//2
            pad.SetNumber(str(pmod))
            pad.SetShape(pcb.PAD_SHAPE_RECT if pmod==1 else pcb.PAD_SHAPE_CIRCLE)
        for g in f.GraphicalItems():
            if hasattr(g,'GetStart'):
                a,c=g.GetStart(),g.GetEnd()
                g.SetStart(pcb.VECTOR2I(a.x,pcb.FromMM(12.7)-a.y)); g.SetEnd(pcb.VECTOR2I(c.x,pcb.FromMM(12.7)-c.y))
            if g.GetLayer()==pcb.F_SilkS: g.SetLayer(pcb.F_Fab)
        # New pin-1 silk bracket at the correct Pmod terminal; stock marker was pin 6.
        for a,c in [((-1.27,11.43),(0,11.43)),((-1.27,11.43),(-1.27,12.7))]:
            g=pcb.PCB_SHAPE(f); g.SetShape(pcb.SHAPE_T_SEGMENT); g.SetLayer(pcb.F_SilkS); g.SetWidth(pcb.FromMM(.12))
            g.SetStart(pcb.VECTOR2I(*[pcb.FromMM(v) for v in a])); g.SetEnd(pcb.VECTOR2I(*[pcb.FromMM(v) for v in c])); f.Add(g)
        f.SetFPID(pcb.LIB_ID(library,foot))
        pcb.FootprintSave(str(local_fp),f)
    else:
        shutil.copy2(original,local_fp/(foot+'.kicad_mod'))
        f=pcb.FootprintLoad(str(original.parent),foot)
    f.SetReference(p['ref']); f.SetValue(p['value']); f.SetFPID(pcb.LIB_ID(library,foot))
    x,y,a=p['pos']; f.SetPosition(pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))); f.SetOrientationDegrees(a)
    f.SetPath(pcb.KIID_PATH('/'+root_id+'/'+p['uuid'])); f.SetSheetname(''); f.SetSheetfile(NAME+'.kicad_sch')
    for pad in f.Pads():
        n=p['nets'][int(pad.GetNumber())-1]
        if n: pad.SetNet(nets[n])
    f.Value().SetVisible(False)
    f.Reference().SetTextSize(pcb.VECTOR2I(pcb.FromMM(0.8),pcb.FromMM(0.8)))
    f.Reference().SetTextThickness(pcb.FromMM(0.12)); f.Reference().SetTextAngle(pcb.EDA_ANGLE(0,pcb.DEGREES_T))
    rp={'J1':(109.8,117.78),'J2':(114.5,103.64),'J3':(114.5,118.88),'JP1':(109,103.75),'C1':(121.96,112.9),'C2':(127.04,112.9)}[p['ref']]
    f.Reference().SetPosition(pcb.VECTOR2I(*[pcb.FromMM(v) for v in rp])); b.Add(f)

# Project-local copies of stock footprints for reproducibility, same library IDs.
tables=[]
for lib in sorted({p['fp'].split(':')[0] for p in parts}):
    tables.append(f'(lib (name "{lib}") (type "KiCad") (uri "${{KIPRJMOD}}/Adapter.pretty") (options "") (descr "KiCad 10 stock footprints copied for this design"))')
(ROOT/'fp-lib-table').write_text('(fp_lib_table (version 7) '+' '.join(tables)+')',encoding='utf-8')
def line(x1,y1,x2,y2,layer,width=.15):
    s=pcb.PCB_SHAPE(); s.SetShape(pcb.SHAPE_T_SEGMENT); s.SetStart(pcb.VECTOR2I(pcb.FromMM(x1),pcb.FromMM(y1))); s.SetEnd(pcb.VECTOR2I(pcb.FromMM(x2),pcb.FromMM(y2))); s.SetLayer(layer); s.SetWidth(pcb.FromMM(width)); b.Add(s)
def rect(x1,y1,x2,y2,layer):
    for a,c in [((x1,y1),(x2,y1)),((x2,y1),(x2,y2)),((x2,y2),(x1,y2)),((x1,y2),(x1,y1))]: line(*a,*c,layer)
def text(s,x,y,size=.8,layer=pcb.F_SilkS):
    t=pcb.PCB_TEXT(b); t.SetText(s); t.SetPosition(pcb.VECTOR2I(pcb.FromMM(x),pcb.FromMM(y))); t.SetTextSize(pcb.VECTOR2I(pcb.FromMM(size),pcb.FromMM(size))); t.SetTextThickness(pcb.FromMM(.12)); t.SetLayer(layer); b.Add(t)
rect(100,102.2,135,120.32,pcb.Edge_Cuts)
rect(114,102.36,135,120.16,pcb.User_1)
rect(130.5,106.76,136.5,115.76,pcb.User_1)
text('XIAO ESP32-C3',124.1,108.6,1)
text('USB ->',130.8,111.1,0.8)
text('3V3 LINK',111.5,108.35,.8)
text('OPEN: USB',111.5,109.75,.8)
text('PMOD 2x6',112,112,.8)
text('1',106.35,104.39,.8)
text('7',103.81,104.39,.8)
text('A1 / UNROUTED',122.2,111.3,.8)
text('XIAO outline; USB faces +X; socket clearance >= 3 mm',118,124,1,pcb.User_1)
text('35.00 x 18.12 mm / 2-layer / 1.6 mm FR4',116,127,1,pcb.User_1)
text('PMOD pins project beyond -X edge. Verify Dock row before mating.',116,130,1,pcb.User_1)
ti=b.GetTitleBlock(); ti.SetTitle('XIAO ESP32-C3 Pmod 2x6 adapter'); ti.SetRevision('A1 - UNROUTED'); ti.SetDate('2026-10-02')
pcb.SaveBoard(str(ROOT/(NAME+'.kicad_pcb')),b)
project=ROOT/(NAME+'.kicad_pro'); cfg=json.loads(project.read_text(encoding='utf-8'))
rules=cfg.setdefault('board',{}).setdefault('design_settings',{}).setdefault('rules',{})
rules.update(min_clearance=.2,min_track_width=.25,min_via_diameter=.6,min_through_hole_diameter=.3,min_copper_edge_clearance=.3,min_annular_width=.2)
cfg.setdefault('net_settings',{})['classes']=[dict(name='Default',clearance=.2,track_width=.25,via_diameter=.6,via_drill=.3,wire_width=6,bus_width=12,schematic_color='rgba(0, 0, 0, 0.000)',pcb_color='rgba(0, 0, 0, 0.000)',diff_pair_width=.25,diff_pair_gap=.2,diff_pair_via_gap=.25)]
project.write_text(json.dumps(cfg,indent=2),encoding='utf-8')
(ROOT/'design-intent.json').write_text(json.dumps(dict(board_mm=[35,18.12],parts=parts,nets=netnames,socket_row_spacing_mm=15.24,status='PLACEMENT ONLY - NO ROUTING'),indent=2),encoding='utf-8')
print(f'Created {len(parts)} components; {len(netnames)} nets; {len(list(b.GetTracks()))} tracks; {b.GetAreaCount()} zones.')
