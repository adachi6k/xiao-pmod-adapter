"""Route the saved placement with clearance-aware two-layer grid search.

KiCad Python required. KiCad DRC remains the authority after zone filling.
The input is archived once; reruns always start from that exact placement.
"""
from pathlib import Path
import heapq, itertools, json, math, shutil, time
import numpy as np
import pcbnew as p

ROOT=Path(__file__).resolve().parent
PATH=ROOT/'xiao-pmod-adapter.kicad_pcb'
BASE=ROOT/'archive'/'before-routing.kicad_pcb'
if not BASE.exists():
    check=p.LoadBoard(str(PATH))
    assert not list(check.GetTracks()), 'Refusing to archive a routed input'
    shutil.copy2(PATH,BASE)
b=p.LoadBoard(str(BASE))
# An archived board has no project settings; preserve the intended constraints.
settings=b.GetDesignSettings()
for key,value in dict(m_MinClearance=.2,m_CopperEdgeClearance=.3,m_TrackMinWidth=.25,m_ViasMinSize=.6,m_MinThroughDrill=.3,m_ViasMinAnnularWidth=.2).items():
    setattr(settings,key,p.FromMM(value))
L=[p.F_Cu,p.B_Cu]; STEP=.1; X0=100.; Y0=102.2; XMAX=135.; YMAX=120.32
NX=int(round((XMAX-X0)/STEP))+1; NY=int((YMAX-Y0)/STEP)+1; N=NX*NY
GRID_X=X0+np.arange(NX)*STEP; GRID_Y=Y0+np.arange(NY)*STEP
fps={f.GetReference():f for f in b.GetFootprints()}
pads={}; pad_geometry=[]; copper=[]
for f in fps.values():
    for pad in f.Pads():
        xy=tuple(p.ToMM(pad.GetPosition())); bb=pad.GetBoundingBox()
        layers=[i for i,layer in enumerate(L) if pad.IsOnLayer(layer)]
        entry=dict(ref=f.GetReference(),number=pad.GetNumber(),net=pad.GetNetname(),xy=xy,layers=layers,
                   circle=pad.GetShape()==p.PAD_SHAPE_CIRCLE,
                   bounds=(p.ToMM(bb.GetLeft()),p.ToMM(bb.GetTop()),p.ToMM(bb.GetRight()),p.ToMM(bb.GetBottom())),
                   radius=p.ToMM(pad.GetSize().x)/2)
        pad_geometry.append(entry); pads[(f.GetReference(),pad.GetNumber())]=entry

def pad(ref,num): return pads[(ref,str(num))]
def vec(xy): return p.VECTOR2I(p.FromMM(xy[0]),p.FromMM(xy[1]))
def track(a,c,net,width,layer):
    if math.dist(a,c)<1e-6: return
    t=p.PCB_TRACK(b); t.SetStart(vec(a)); t.SetEnd(vec(c)); t.SetWidth(p.FromMM(width)); t.SetLayer(L[layer]); t.SetNetCode(b.FindNet(net).GetNetCode()); b.Add(t)
    copper.append(dict(a=a,c=c,width=width,net=net,layers=[layer]))
def via(xy,net):
    v=p.PCB_VIA(b); v.SetPosition(vec(xy)); v.SetWidth(p.FromMM(.7)); v.SetDrill(p.FromMM(.3)); v.SetViaType(p.VIATYPE_THROUGH); v.SetLayerPair(p.F_Cu,p.B_Cu); v.SetNetCode(b.FindNet(net).GetNetCode()); b.Add(v)
    copper.append(dict(a=xy,c=xy,width=.7,net=net,layers=[0,1]))

def region(x1,y1,x2,y2):
    ix1=max(0,int(math.floor((x1-X0)/STEP))); ix2=min(NX,int(math.ceil((x2-X0)/STEP))+1)
    iy1=max(0,int(math.floor((y1-Y0)/STEP))); iy2=min(NY,int(math.ceil((y2-Y0)/STEP))+1)
    return ix1,ix2,iy1,iy2
def circle(mask,xy,r,layers):
    x,y=xy; x1,x2,y1,y2=region(x-r,y-r,x+r,y+r)
    xx=GRID_X[x1:x2][None,:]; yy=GRID_Y[y1:y2][:,None]
    covered=(xx-x)**2+(yy-y)**2<=r*r
    for layer in layers: mask[layer,y1:y2,x1:x2]|=covered
def capsule(mask,a,c,r,layers):
    ax,ay=a; cx,cy=c
    if math.dist(a,c)<1e-8: circle(mask,a,r,layers); return
    x1,x2,y1,y2=region(min(ax,cx)-r,min(ay,cy)-r,max(ax,cx)+r,max(ay,cy)+r)
    xx=GRID_X[x1:x2][None,:]; yy=GRID_Y[y1:y2][:,None]
    dx=cx-ax; dy=cy-ay; t=np.clip(((xx-ax)*dx+(yy-ay)*dy)/(dx*dx+dy*dy),0,1)
    covered=(xx-(ax+t*dx))**2+(yy-(ay+t*dy))**2<=r*r
    for layer in layers: mask[layer,y1:y2,x1:x2]|=covered
def obstacles(net,width,for_via=False):
    mask=np.zeros((2,NY,NX),dtype=bool); extra=width/2+.2+.05
    for g in pad_geometry:
        if g['net']==net: continue
        if g['circle']: circle(mask,g['xy'],g['radius']+extra,g['layers'])
        else:
            x1,y1,x2,y2=g['bounds']; a,c,d,e=region(x1-extra,y1-extra,x2+extra,y2+extra)
            for layer in g['layers']: mask[layer,d:e,a:c]=True
    for c in copper:
        if c['net']!=net: capsule(mask,c['a'],c['c'],c['width']/2+extra,c['layers'])
    margin=.3+width/2+.05
    edge=(GRID_X[None,:]<X0+margin)|(GRID_X[None,:]>XMAX-margin)|(GRID_Y[:,None]<Y0+margin)|(GRID_Y[:,None]>YMAX-margin)
    mask|=edge[None,:,:]
    if for_via:
        # No via-in-pad, including same-net pads, and no drill/annular overlaps.
        for g in pad_geometry:
            x1,y1,x2,y2=g['bounds']; a,c,d,e=region(x1-.55,y1-.55,x2+.55,y2+.55)
            mask[:,d:e,a:c]=True
    return mask
def grid(xy): return (int(round((xy[0]-X0)/STEP)),int(round((xy[1]-Y0)/STEP)))
def xy(x,y): return (round(X0+x*STEP,5),round(Y0+y*STEP,5))
def encode(x,y,l): return l*N+y*NX+x
def decode(i): l,rem=divmod(i,N); y,x=divmod(rem,NX); return x,y,l

def search(start,end,net,width,preferred=0):
    blocked=obstacles(net,width); vblocked=obstacles(net,.7,True).any(axis=0)
    sx,sy=grid(start['xy']); gx,gy=grid(end['xy'])
    goals={encode(gx,gy,l) for l in end['layers']}
    dist=np.full(2*N,np.inf); prev=np.full(2*N,-1,dtype=np.int32)
    heap=[]; seq=itertools.count()
    for l in start['layers']:
        sid=encode(sx,sy,l); dist[sid]=0
        heapq.heappush(heap,(math.hypot(sx-gx,sy-gy),next(seq),sid,0.))
    neighbors=[(1,0,1.),(-1,0,1.),(0,1,1.),(0,-1,1.),(1,1,2**.5),(-1,1,2**.5),(1,-1,2**.5),(-1,-1,2**.5)]
    found=None
    while heap:
        _,_,cur,g=heapq.heappop(heap)
        if g>dist[cur]+1e-7: continue
        if cur in goals: found=cur; break
        x,y,l=decode(cur)
        for dx,dy,cost in neighbors:
            xx=x+dx; yy=y+dy
            if not (0<=xx<NX and 0<=yy<NY) or blocked[l,yy,xx]: continue
            if dx and dy and (blocked[l,y,xx] or blocked[l,yy,x]): continue
            target=encode(xx,yy,l)
            extra=0
            if prev[cur]>=0:
                px,py,pl=decode(int(prev[cur]))
                if pl==l and (x-px,y-py)!=(dx,dy): extra=.15
            ng=g+cost*(1 if l==preferred else 1.22)+extra
            if ng<dist[target]:
                dist[target]=ng; prev[target]=cur
                heapq.heappush(heap,(ng+math.hypot(xx-gx,yy-gy),next(seq),target,ng))
        if not vblocked[y,x]:
            target=encode(x,y,1-l); ng=g+75 # 7.5 mm-equivalent via penalty
            if ng<dist[target]:
                dist[target]=ng; prev[target]=cur
                heapq.heappush(heap,(ng+math.hypot(x-gx,y-gy),next(seq),target,ng))
    if found is None: raise RuntimeError(f'No route for {net}')
    points=[]
    while found>=0:
        points.append(decode(found)); found=int(prev[found])
    points.reverse()
    track(start['xy'],xy(*points[0][:2]),net,width,points[0][2])
    # Combine collinear grid steps; transitions become through vias.
    anchor=points[0]; previous=points[0]; direction=None
    for current in points[1:]:
        if current[2]!=previous[2]:
            track(xy(*anchor[:2]),xy(*previous[:2]),net,width,previous[2]); via(xy(*previous[:2]),net)
            anchor=current; direction=None
        else:
            newdir=(current[0]-previous[0],current[1]-previous[1])
            if direction is not None and newdir!=direction:
                track(xy(*anchor[:2]),xy(*previous[:2]),net,width,previous[2]); anchor=previous
            direction=newdir
        previous=current
    track(xy(*anchor[:2]),xy(*previous[:2]),net,width,previous[2])
    track(xy(*previous[:2]),end['xy'],net,width,previous[2])
    print(f'{net}: {start["xy"]} -> {end["xy"]}, {len(points)} grid steps',flush=True)

# Ground capacitor returns are short and have their own vias beside the pads.
for ref in ['C1','C2']:
    g=pad(ref,2); v=(g['xy'][0],116.05)
    track(g['xy'],v,'/GND',.3,0); via(v,'/GND')

# Keep the Pmod supply on the connector's outer side, so it does not fence
# off the eight signal escape lanes between the connector and the XIAO.
power_path=[pad('J1',6)['xy'],pad('J1',12)['xy'],(101.4,116.59),(101.4,104.7),(102.5,103.6),(111.15,103.6),pad('JP1',1)['xy']]
for a,c in zip(power_path,power_path[1:]): track(a,c,'/PMOD_3V3',.5,1)
escapes={}
for n in [1,2,3,4,7,8,9,10]:
    source=pad('J1',n); x,y=source['xy']; layer=0 if n<=4 else 1
    points=[(x,y),(109.0,y)] if n<=4 else [(x,y),(105.08,y-1.27),(107.73,y-1.27),(109.0,y)]
    for a,c in zip(points,points[1:]): track(a,c,source['net'],.25,layer)
    escapes[n]=dict(xy=points[-1],layers=[layer])

jobs=[
 ('/HOST_TX_XIAO_RX',pad('J1',2),pad('J3',7),.25,0),
 ('/XIAO_TX_HOST_RX',pad('J1',3),pad('J2',7),.25,0),
 ('/PMOD_GPIO1',pad('J1',1),pad('J2',2),.25,0),
 ('/PMOD_GPIO4',pad('J1',4),pad('J2',3),.25,0),
 ('/PMOD_GPIO7',pad('J1',9),pad('J2',6),.25,1),
 ('/PMOD_GPIO6',pad('J1',8),pad('J2',5),.25,1),
 ('/PMOD_GPIO5',pad('J1',7),pad('J2',4),.25,1),
 ('/PMOD_GPIO8',pad('J1',10),pad('J3',4),.25,1),
 ('/XIAO_3V3',pad('JP1',2),pad('C1',1),.5,0),
 ('/XIAO_3V3',pad('C1',1),pad('C2',1),.5,0),
 ('/XIAO_3V3',pad('C2',1),pad('J3',3),.5,0),
]
for net,a,c,w,l in jobs:
    if a.get('ref')=='J1' and int(a['number']) in escapes: a=escapes[int(a['number'])]
    try: search(a,c,net,w,l)
    except RuntimeError:
        p.SaveBoard(str(ROOT/'output/route-attempt.kicad_pcb'),b)
        raise

for layer in L:
    z=p.ZONE(b); z.SetLayer(layer); z.SetNetCode(b.FindNet('/GND').GetNetCode()); z.SetLocalClearance(p.FromMM(.25)); z.SetMinThickness(p.FromMM(.25))
    z.SetPadConnection(p.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(p.FromMM(.25)); z.SetThermalReliefSpokeWidth(p.FromMM(.3))
    poly=z.Outline(); poly.NewOutline()
    for pt in [(X0,Y0),(XMAX,Y0),(XMAX,YMAX),(X0,YMAX)]: poly.Append(int(p.FromMM(pt[0])),int(p.FromMM(pt[1])))
    b.Add(z)
for g in b.GetDrawings():
    if isinstance(g,p.PCB_TEXT) and g.GetText()=='A1 / UNROUTED': g.SetText('A2 / UART')
b.GetTitleBlock().SetRevision('A2 - ROUTED')
b.BuildConnectivity()
filler=p.ZONE_FILLER(b); filler.Fill(b.Zones())
p.SaveBoard(str(PATH),b)
counts=dict(tracks=sum(not isinstance(t,p.PCB_VIA) for t in b.GetTracks()),vias=sum(isinstance(t,p.PCB_VIA) for t in b.GetTracks()),zones=len(list(b.Zones())))
(ROOT/'output/routing-summary.json').write_text(json.dumps(counts,indent=2),encoding='utf-8')
print(counts,flush=True)
