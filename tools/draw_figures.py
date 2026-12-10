"""Regenerate technical illustrations from native data; requires matplotlib.
Run from repository root: python tools/draw_figures.py
"""
from pathlib import Path
import sys, math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyBboxPatch, Rectangle
from tempest.geometry import Well,NEAR,FAR,beam,rgb,Segment
from tempest.death import PlayerDeath,SPLAT_STAGES,SPLAT_SCALES,SPLAT,scale,bullet_palette
from tempest.enemy_explosion import Burst
from tempest.combat import FirstWave
from tempest.attract import Logo,PALETTE,ArcadeSession
from tempest.game import Game
from tempest.skill import SkillSelection,LEVELS,BONUSES
from tempest.sound import Sequencer
OUT=Path(__file__).resolve().parents[1]/'docs'/'images';OUT.mkdir(parents=True,exist_ok=True)
BG='#10141d'; PANEL='#080b11'; TXT='#e4eaf5'; MUT='#9eaec7'; ACC='#73b5ff'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':TXT,'axes.labelcolor':MUT,'xtick.color':MUT,'ytick.color':MUT,'axes.edgecolor':'#374456','figure.facecolor':BG,'axes.facecolor':PANEL,'savefig.facecolor':BG,'axes.titlecolor':TXT})
def save(fig,name,title,sub):
    h=fig.get_figheight();fig.text(.04,1-.12/h,title,fontsize=20,weight='bold',va='top');fig.text(.04,1-.47/h,sub,fontsize=10.5,color=MUT,va='top')
    fig.savefig(OUT/(name+'.png'),dpi=145,facecolor=BG);plt.close(fig)
def paint(ax,segs,lim=None,bright=False):
    segs=list(segs)
    colors=[tuple(v/255 for v in rgb(s.color,15 if bright else s.intensity)) for s in segs]
    lines=[(s.a,s.b) for s in segs if s.a!=s.b];cols=[c for s,c in zip(segs,colors) if s.a!=s.b]
    if lines:ax.add_collection(LineCollection(lines,colors=cols,linewidths=1.15))
    dots=[s.a for s in segs if s.a==s.b];dc=[c for s,c in zip(segs,colors) if s.a==s.b]
    if dots:ax.scatter(*zip(*dots),c=dc,s=5,linewidths=0)
    if lim:ax.set_xlim(lim[0],lim[1]);ax.set_ylim(lim[3],lim[2])
    else:ax.autoscale();ax.margins(.1);ax.invert_yaxis()
    ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
    for s in ax.spines.values():s.set_visible(False)
def center(segs):
    segs=list(segs);x=[p[0] for s in segs for p in (s.a,s.b)];y=[p[1] for s in segs for p in (s.a,s.b)];cx=(min(x)+max(x))/2;cy=(min(y)+max(y))/2
    return [Segment((s.a[0]-cx,s.a[1]-cy),(s.b[0]-cx,s.b[1]-cy),s.color,s.intensity) for s in segs]
# 01: native well atlas, common coordinate frame
fig,axs=plt.subplots(4,4,figsize=(12,10));fig.subplots_adjust(top=.855,bottom=.045,left=.045,right=.955,hspace=.35,wspace=.15)
for n,ax in enumerate(axs.flat,1):
    w=Well(n);paint(ax,w.segments(),(-235,235,-235,235),True);ax.set_title(f'{n:02d}  {w.name}'+('  · open' if w.open else ''),fontsize=10,pad=5)
save(fig,'01_well_atlas','Sixteen wells, one geometry engine','Original coordinate tables, projected by the native renderer. Common beam scale; no MAME screenshots.')
# 02: projection depth and cursor winding
fig,axs=plt.subplots(1,2,figsize=(12,5));fig.subplots_adjust(top=.82,bottom=.12,left=.06,right=.96,wspace=.2)
w=Well(1);segs=w.segments();paint(axs[0],segs,(-240,240,-230,230),True)
for d,c in [(16,4),(64,7),(128,3),(240,0)]:
    a,b=map(beam,w.edge(2,d));axs[0].plot([a[0],b[0]],[a[1],b[1]],color=tuple(v/255 for v in rgb(c,15)),lw=2);axs[0].text(b[0]+8,b[1],f'${d:02X}',color=TXT,fontsize=10)
axs[0].set_title('One lane at four depth values')
w=Well(16);paint(axs[1],w.segments(),(-240,240,-200,200),True)
pts=[beam(p) for p in w.points(NEAR)]
for i,(x,y) in enumerate(pts):
    axs[1].text(x,y-10 if i not in (0,8) else y+14,str(i),fontsize=9,ha='center',color=TXT)
for i in (1,3,5,9,11,13):
    a=pts[i];b=pts[(i+1)%16];axs[1].annotate('',xy=(a[0]*.25+b[0]*.75,a[1]*.25+b[1]*.75),xytext=(a[0]*.75+b[0]*.25,a[1]*.75+b[1]*.25),arrowprops={'arrowstyle':'->','color':'#ffdc36','lw':1.8})
axs[1].set_title('Level 16 · increasing vertex index')
save(fig,'02_projection_and_winding','Depth and direction are properties of the well','Left: actual projected edges at four depth values. Right: the original figure-eight order; opposite winding, one movement routine.')
# 03: difficulty from runtime
fig,axs=plt.subplots(3,1,figsize=(12,8),sharex=True);fig.subplots_adjust(top=.84,bottom=.10,left=.09,right=.96,hspace=.18)
levels=list(range(1,99));wave=[FirstWave(level=i) for i in levels]
for ax in axs:
    for a,b,c in [(1,16,'#244dff'),(17,32,'#e53141'),(33,48,'#ffdb38'),(49,64,'#22b9de'),(65,80,'#797e8c'),(81,98,'#38cd6b')]:ax.axvspan(a-.5,b+.5,color=c,alpha=.10)
    ax.grid(axis='y',color='#374456',alpha=.6);ax.set_xlim(1,98)
axs[0].plot(levels,[-w.speed/256 for w in wave],color='#73b5ff',lw=2);axs[0].set_ylabel('Depth / update');axs[0].set_title('Normal invader climb speed',loc='left',fontsize=11)
axs[1].plot(levels,[len(w.nymphs) for w in wave],color='#ffd66b',lw=2);axs[1].set_ylabel('Queued nymphs');axs[1].set_title('Initial enemy population',loc='left',fontsize=11)
axs[2].step(levels,[w.fire_delay for w in wave],where='mid',color='#f28d8d',lw=2);axs[2].set_ylabel('Logic ticks');axs[2].set_title('Enemy firing interval',loc='left',fontsize=11);axs[2].set_xlabel('Numbered level (99 independently samples contour 65–96)')
axs[2].set_xticks([1,17,33,49,65,81,98]);save(fig,'03_difficulty','Difficulty is a data set, not 99 game engines','Medium1, values read from the actual FirstWave objects. Shaded regions correspond to palette groups.')
# 04: actual enemy and player artwork
fig,axs=plt.subplots(2,4,figsize=(12,6.6));fig.subplots_adjust(top=.82,bottom=.09,left=.045,right=.955,hspace=.36,wspace=.18)
w=Well(1);d=NEAR;lane=3;a,b=w.edge(lane,d)
art=[('Claw',w.claw(lane*16+4)),('Flipper',w.flipper(a,b)),('Tanker',w.tanker(lane,d)),('Spiker',w.spiker(lane,d,0)),('Fuseball',w.fuseball(lane,d,None,0,0)),('Pulsar',Well(17).pulsar(*Well(17).edge(lane,d),-16)),('Enemy charge',w.enemy_shot(lane,d,0)),('Enemy charge · pose 3',w.enemy_shot(lane,d,2))]
for ax,(title,segments) in zip(axs.flat,art):paint(ax,center(segments),None,True);ax.set_title(title,fontsize=12)
save(fig,'04_vector_catalog','A small vocabulary of vector pictures','Native artwork routines at the near rim, centered and individually enlarged for inspection; sizes are not directly comparable.')
# 05: single outline versus fall-through, plus complete animation
fig=plt.figure(figsize=(13,7));gs=fig.add_gridspec(2,9,left=.04,right=.96,top=.84,bottom=.09,hspace=.35,height_ratios=[1.5,1]);w=Well(1)
origin=beam(w.mid(3,NEAR));age=10;full=center(PlayerDeath('bullet',3,NEAR,age).segments(w));single=full[:24]
for ax,lines,title in [(fig.add_subplot(gs[0,:4]),single,'Incorrect: one call, 24 strokes'),(fig.add_subplot(gs[0,5:]),full,'Correct: fall-through, 144 strokes')]:paint(ax,lines,(-130,130,-120,120),True);ax.set_title(title,fontsize=13)
start=0
for i,(n,b,l) in enumerate(SPLAT_STAGES):
    ax=fig.add_subplot(gs[1,i]);p=PlayerDeath('bullet',3,NEAR,start);paint(ax,center(p.segments(w)),(-125,125,-125,125),True);idx=SPLAT_SCALES.index((b,l))+1;ax.set_title(f'SPLAT{idx}\n{n} ticks',fontsize=9);start+=n
save(fig,'05_player_explosion','The art of vector subroutine fall-through','Actual SPLAT vectors and native palette sequence. Nine stages, 20 visible logic updates; final outline is white.')
# 06: enemy bursts: all four, true asymmetric second pose
fig,axs=plt.subplots(1,4,figsize=(12,4));fig.subplots_adjust(top=.76,bottom=.15,left=.05,right=.95,wspace=.15)
for i,ax in enumerate(axs):
    p=Burst(3,NEAR,age=i*4);paint(ax,center(p.segments(w)),(-40,40,-40,40),True);ax.set_title(f'EXPL{i+1} · {2**i}× nominal',fontsize=11)
save(fig,'06_enemy_explosion','One burst, four original vector pictures','Near-rim size, common scale. EXPL2 retains the source short-vector encoding asymmetry.')
# 07: rainbow stages using actual native Logo class
fig,axs=plt.subplots(1,4,figsize=(13,4.2));fig.subplots_adjust(top=.76,bottom=.12,left=.04,right=.96,wspace=.15)
logo=Logo();samples=[3,10,65,160]
for ax,n in zip(axs,samples):
    while logo.age<n:logo.advance()
    paint(ax,logo.segments(),(-290,290,-290,290),True);ax.set_title(f'Update {n:03d} · {logo.kind}',fontsize=10)
save(fig,'07_attract_logo','Two depth counters create the rainbow','Actual BOXPRO / LOGPRO native output, sampled at four logic updates. Each outline has its own palette slot.')
# 08: skill and score display
fig,axs=plt.subplots(1,2,figsize=(11,7));fig.subplots_adjust(top=.84,bottom=.06,left=.05,right=.95,wspace=.12)
s=ArcadeSession(Game(),seed=3);s.coin();s.start();paint(axs[0],s.segments()+s.hud(),(-290,290,-380,380),True);axs[0].set_title('RATE YOURSELF · fresh machine')
s.show_ladder();paint(axs[1],s.segments()+s.hud(),(-290,290,-380,380),True);axs[1].set_title('High-score ladder · default entries')
save(fig,'08_arcade_screens','Original vector text and presentation','Both screens generated from the native game executive; original glyphs, thumbnails and credit text.')
# 09: sound register snapshots, overlapping effects
seq=Sequencer();snap=[]
for t in range(100):
    if t==0:seq.start('LA')
    if t==12:seq.start('EX')
    snap.append(seq.step())
fig,axs=plt.subplots(2,1,figsize=(12,5.8),sharex=True);fig.subplots_adjust(top=.80,bottom=.12,left=.085,right=.96,hspace=.23)
for ch,co,label in [(4,'#73b5ff','LA fire'),(2,'#ffd66b','EX enemy explosion')]:
    axs[0].step(range(100),[r[ch] for r in snap],where='post',color=co,label=label);axs[1].step(range(100),[r[ch+1]&15 for r in snap],where='post',color=co,label=label)
for ax in axs:ax.grid(color='#374456',alpha=.5);ax.legend(loc='upper right',facecolor=BG,labelcolor=TXT,frameon=False)
axs[0].set_ylabel('AUDF byte');axs[1].set_ylabel('AUDC volume nibble');axs[1].set_xlabel('IRQ index (246.09 Hz)');save(fig,'09_pokey_envelopes','Sound effects coexist on separate channels','Native SNDON/MODSND register values; EX is triggered 12 IRQs after LA. Register trace, not a recorded waveform.')
# 10: storage breakdown actual source
sizes={p.name:p.stat().st_size for p in (OUT.parent.parent/'tempest').glob('*.py')};tables=sum(sizes[n] for n in sizes if n.endswith('_tables.py') or n=='tables.py');total=sum(sizes.values())
fig,ax=plt.subplots(figsize=(12,3.2));fig.subplots_adjust(top=.69,bottom=.18,left=.06,right=.94);ax.barh([0],[tables/1024],color='#477ad7',height=.42);ax.barh([0],[(total-tables)/1024],left=tables/1024,color='#f2bd60',height=.42);ax.text(tables/2048,0,f'Named data tables\n{tables/1024:,.0f} KiB · {tables/total:.1%}',ha='center',va='center',color='white',weight='bold');ax.set_yticks([]);ax.set_xlabel('Uncompressed Python source (KiB)');ax.set_xlim(0,total/1024*1.08);ax.text(total/1024,0.35,f'Other modules: {(total-tables)/1024:,.0f} KiB',ha='right',color='#f2bd60',fontsize=10);[sp.set_visible(False) for sp in ax.spines.values()];save(fig,'10_source_size','Most of the bytes are data','Python package only; excludes artwork, tests, verification tools and dependencies.')

# 11: rendering transform, same line data
from tempest.bezel import viewport_transform
fig,axs=plt.subplots(1,2,figsize=(10,6.3));fig.subplots_adjust(top=.84,bottom=.08,left=.08,right=.92,wspace=.18)
w=Well(2);data=w.segments()+w.claw(0xf0)
for ax,stretch in zip(axs,(False,True)):
    sx,sy=viewport_transform(480,640,stretch)
    p=[Segment((s.a[0]*sx,s.a[1]*sy),(s.b[0]*sx,s.b[1]*sy),s.color,s.intensity) for s in data]
    paint(ax,p,(-240,240,-320,320),True);ax.set_title(('Optional stretch' if stretch else 'Default equal-axis')+f' · Y/X = {sy/sx:.3f}',fontsize=12)
save(fig,'11_display_transform','Identical vectors, different viewport mapping','Actual native viewport_transform at 480×640. No changes to game state, artwork or collision geometry.')
