"""Journal figure: paired validation and predictions fixed before sampling."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator
from common import read
plt.rcParams.update({'font.family':'serif','font.serif':['DejaVu Serif'],'font.size':8.6,
 'mathtext.fontset':'dejavuserif','pdf.fonttype':42,'axes.linewidth':.6})
data=read('validation/v2/results/score.csv')
def series(target,model):
    sel=[x for x in data if x['target']==target and x['model']==model]
    assert [int(x['id']) for x in sel]==list(range(27))
    return {k:np.array([float(x[k]) for x in sel]) for k in ['value','lo','hi','pred','N','g','R']}
a=series('rms','lead');b=series('rms','y')
c=series('Gamma','local');d=series('Gamma','hybrid')
fig,axes=plt.subplots(1,2,figsize=(5.58,6.05),gridspec_kw={'width_ratios':[1,1.38]})
fig.subplots_adjust(left=.19,right=.983,bottom=.091,top=.902,wspace=.12)
grey='#20252E';blue='#005A84';red='#AB411E'
y=np.arange(27)+np.repeat([0,1.4,2.8],9)
for i,ax in enumerate(axes):
    ax.set_ylim(y[-1]+.66,-1.75)
    ax.set_yticks(y)
    ax.tick_params(axis='y',length=0,pad=6)
    for side in ['left','right','top']:ax.spines[side].set_visible(False)
    ax.axvline(0,ls='-',lw=.55,c='0.62',zorder=1)
    for k in range(27):
        ax.axhline(y[k],c='.87',lw=.4,zorder=0)
    for k in [0,9,18]:ax.axhline(y[k]-1.52,lw=.52,c='0.47')
    ax.tick_params(axis='x',length=2,pad=3,labelsize=7.8)
def errors(ax,x,lo,hi,row,color,fmt):
    ax.errorbar(x,row,xerr=[x-lo,hi-x],fmt=fmt,ms=3.0,mew=.7,c=color,ecolor=color,lw=.84,
                capsize=1.25,elinewidth=.84,clip_on=False)
left,right=axes
left.set_yticklabels([f"{g:.2f}  {int(n):3d}  {int(r)}" for g,n,r in zip(a['g'],a['N'],a['R'])],
                     fontfamily='DejaVu Sans Mono',fontsize=7.1)
left.text(-.06,1.006,'   g    N  R',fontfamily='DejaVu Sans Mono',fontsize=7.1,
          ha='right',va='bottom',transform=left.transAxes)
right.set_yticklabels([])
for j,name in enumerate(['Abalone','Auto MPG','Energy Efficiency']):
    left.text(-.50,y[j*9]-.85,name,transform=left.get_yaxis_transform(),va='center',fontsize=8.0,weight='bold')
for var,color,sym,offset in [(a,grey,'o',-.13),(b,blue,'D',.14)]:
    def rel(k):return (var['pred']/var[k]-1)*100
    errors(left,rel('value'),rel('hi'),rel('lo'),y+offset,color,sym)
left.set_xlim(-11.2,5.9)
left.set_xticks([-10,-5,0,5])
left.axvspan(-5,5,fc='#e8f1f4',zorder=-1)
left.set_xlabel('RMS forecast error (%)')
right.set_xlabel(r'Missed cost $10^6\,\Gamma$')
right.axvspan(-100,100,fc='#e8f1f4',zorder=-1)
right.set_xlim(-2080,1630)
right.set_xticks([-1800,-900,0,900])
errors(right,c['value']*1e6,c['lo']*1e6,c['hi']*1e6,y,grey,'o')
right.scatter(c['pred']*1e6,y-.20,s=12,c=blue,marker='D',lw=.3,zorder=4)
right.scatter(d['pred']*1e6,y+.21,s=15,c=red,marker='x',lw=1.,zorder=4)
def key(color,mark,title):return Line2D([],[],color=color,marker=mark,ms=4,ls='none',label=title)
for ax,keys in [(left,[key(grey,'o','Leading'),key(blue,'D','Discrete Y')]),
                (right,[key(grey,'o','Estimate'),key(blue,'D','Local'),key(red,'x','Hybrid')])]:
    ax.legend(handles=keys,ncol=len(keys),frameon=False,bbox_to_anchor=(.5,1.105),loc='upper center',
              handletextpad=.12,columnspacing=.5,handlelength=1.,fontsize=7.8)
out=Path('runs/validation2/figure.pdf')
out.parent.mkdir(parents=True,exist_ok=True)
fig.savefig(out,metadata={'CreationDate':None,'ModDate':None})
