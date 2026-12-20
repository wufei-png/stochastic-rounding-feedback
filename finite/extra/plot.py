"""Regenerate figures from versioned aggregates only."""
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
from common import read

F=Path("finite/frozen")
R=Path('finite/results')
E=Path('finite/exploratory')
O=Path(sys.argv[1]) if len(sys.argv)>1 else Path('runs/finite-figures')
O.mkdir(exist_ok=True,parents=True)
ink,blue,red,teal,gray,gold='#162D43','#2060AC','#BA4731','#007E77','#537080','#D18A22'
plt.rcParams.update({'font.size':10,'axes.titleweight':'bold','axes.titlesize':12,'text.color':ink,
                     'axes.labelcolor':ink,'axes.edgecolor':'#B6C6CB','xtick.color':gray,
                     'ytick.color':gray,'axes.spines.top':False,'axes.spines.right':False,
                     'axes.axisbelow':True,'axes.grid':True,'axes.grid.axis':'y',
                     'grid.color':'#E1E8ED','grid.linewidth':.8,'legend.frameon':False,
                     'legend.fontsize':9,'legend.handlelength':2.1,'lines.linewidth':2.0})


def grab(path,**query):
    data=read(path)
    def test(row):
        return all((row[k]==v if isinstance(v,str) else float(row[k])==v) for k,v in query.items())
    data=[r for r in data if test(r)]
    assert data,query
    def values(k):
        return np.array([float(r[k]) for r in data])
    return values


def mesh(ax,k,unit=True):
    ax.set_xticks(range(k),['4,096','16,384','65,536'] if k==3 else ['4,096','65,536'])
    ax.set_xlim(-.27,k-.73)
    ax.yaxis.set_major_locator(MaxNLocator(5))
    if unit:
        ax.set_xlabel('Steps per unit time  $1/h$')


def save(fig,name):
    fig.savefig(O/(name+'.png'),dpi=180,bbox_inches='tight',pad_inches=.15,facecolor='white')
    plt.close(fig)


def err(ax,x,v,lo,hi,label='Observed',color=ink):
    ax.errorbar(x,v,yerr=[v-lo,hi-v],fmt='o',color=color,ms=5,capsize=4,
                elinewidth=1.6,markeredgewidth=1.3,label=label,zorder=5)


def transfer():
    fig,axes=plt.subplots(2,2,figsize=(10,6.7))
    fig.subplots_adjust(top=.79,wspace=.27,hspace=.45)
    fig.text(.075,.96,'Can the coefficients transfer to a different duration?',fontsize=16,weight='bold')
    fig.text(.075,.91,'Exact cancellation   /   Fresh steps   /   Source intervals adjusted across meshes and durations',color=gray)
    for j,t in enumerate([.25,2]):
        for i,(target,control) in enumerate([('D23','cal_U'),('Xi','cal_Xi')]):
            ax=axes[i,j]
            z=grab(R/'score.csv',tau=t,eps=0,target=target,control=control,model=['B','Xi'][i])
            p=grab(F/'predictions.csv',tau=t,eps=0)
            x=np.arange(3)
            off=0 if i==0 else p('lead')
            ax.plot(x,z('baseline')-off,'--',color=red,label=['Calibrated U','Calibrated excess'][i])
            ax.plot(x,z('forecast')-off,color=teal,label=['Conditional B','B + finite jump'][i])
            if i==0:
                ax.set_title(r'$\tau = '+str(t)+'$',loc='left',pad=9)
            else:
                ax.plot(x,p('B')+p('L4'),':',color=blue,label='B + local variance')
            err(ax,x,z('value')-off,z('lo')-off,z('hi')-off)
            if j==0:
                ax.set_ylabel([r'Kinks 2 and 3    $D_{23}/h$',r'Excess loss    $(\Xi-p_\tau h^{3/4})/h$'][i])
            mesh(ax,3,i==1)
    for i in range(2):
        handles,labels=axes[i,0].get_legend_handles_labels()
        fig.legend(handles,labels,ncol=len(labels),loc='upper center',
                   bbox_to_anchor=(.55,.905 if i==0 else .45))
    save(fig,'transfer')


def channel():
    fig,axes=plt.subplots(2,2,figsize=(10,6.8),sharex=True)
    fig.subplots_adjust(top=.79,hspace=.34,wspace=.25)
    fig.text(.065,.954,'One extra read changes the fourth kink',fontsize=16,weight='bold')
    fig.text(.065,.91,'Exact cancellation   /   Paired changes in loss divided by h   /   Simultaneous 95% intervals per row',color=gray)
    for j,t in enumerate((.25,2)):
        for i,(target,control) in enumerate([('delta4','L4'),('reuse4','limit_shift4')]):
            ax=axes[i,j]
            z=grab(R/'score.csv',tau=t,eps=0,target=target,control=control)
            x=np.arange(3)
            ax.axhline(0,color='#A1B4C1',lw=.9)
            ax.plot(x,z('baseline'),':',color=red,label='Small-jump prediction')
            ax.plot(x,z('forecast'),color=teal,label='Finite-jump prediction')
            err(ax,x,z('value'),z('lo'),z('hi'))
            if i:
                off=grab(R/'paired.csv',tau=t,eps=0,arm='reuse_off')
                ax.plot(x,off('D4'),'s--',ms=4,color=blue,label='Reuse with exact input 4')
            ax.set_title(('Fresh − exact input 4' if not i else 'Reuse − fresh')+r'     $\tau='+str(t)+'$',loc='left')
            if j==0:
                ax.set_ylabel([r'Effect on $D_4/h$',r'Effect on $D_4/h$'][i])
            mesh(ax,3,i==1)
    handles,labels=axes[1,0].get_legend_handles_labels()
    fig.legend(handles,labels,ncol=4,loc='upper center',bbox_to_anchor=(.51,.9))
    save(fig,'channel')


def rms():
    fig,ax=plt.subplots(1,2,figsize=(10,4.25))
    fig.subplots_adjust(top=.72,wspace=.15,bottom=.16)
    fig.text(.06,.954,'Why a small RMS error can hide large corrections',fontsize=16,weight='bold')
    fig.text(.06,.89,'Contribution to squared synchronous RMS, in percent of the leading prediction',color=gray)
    for a,name in zip(ax,('diabetes','yacht_mesh')):
        z=grab(E/'regression.csv',task=name)
        x=np.arange(5)
        p=np.zeros(5)
        q=p.copy()
        for key,label,c in [('mesh','Euler grid',blue),('covariance','State variance',teal),
                            ('shape','Shape',gold),('curvature','Negative square',red)]:
            y=z(key+'_pct')
            a.bar(x,y,.52,bottom=np.where(y>0,p,q),color=c,label=label)
            p+=y.clip(min=0)
            q+=y.clip(max=0)
        a.axhline(0,lw=.85,color=ink)
        a.plot(x,p+q,'o-',c=ink,ms=5,label='Net correction')
        a.set_title('Diabetes' if name=='diabetes' else 'Yacht',loc='left')
        a.set_xticks(x,z('m').astype(int))
        a.set_xlabel('Fresh steps over duration 2')
        a.set_ylim(-12,22)
    ax[0].set_ylabel('Change relative to leading term (%)')
    fig.legend(*ax[0].get_legend_handles_labels(),ncol=5,loc='upper center',bbox_to_anchor=(.52,.868))
    save(fig,'rms')


def sparse():
    fig,ax=plt.subplots(1,3,figsize=(12.6,4.25))
    fig.subplots_adjust(top=.695,wspace=.36,bottom=.16)
    fig.text(.068,.958,'Sparse transmission leaves an atom at zero',fontsize=16,weight='bold')
    fig.text(.068,.887,'Post hoc   /   Duration 0.25   /   Exact fourth gradient input   /   Pointwise 95% intervals',color=gray)
    q=grab(E/'counts.csv',tau=.25)
    t=grab(E/'transmission.csv',tau=.25)
    x=np.arange(3)
    for i,(key,model,title) in enumerate([('observed_atom','atom','Probability of zero'),
                         ('obs_minus_lead','penalty','Fourth kink minus lead, / h'),
                         ('observed_reuse','reuse','Reuse effect on fourth kink, / h')]):
        a=ax[i]
        a.plot(x,q(model),'--',color=teal,label='Poisson jumps')
        err(a,x,q(key),q(key+'_lo'),q(key+'_hi'))
        if i==0:
            for j,number in enumerate(t('transmissions')):
                a.annotate(f'{number:.2f} jumps',(j,q(key)[j]),xytext=(0,17),ha='center',textcoords='offset points',color=blue)
            a.set_ylim(-.01,.52)
        if i==1:
            a.plot(x,q('scale_term'),':',color=gold,label='Change of scale alone')
            a.axhline(0,color=gray,lw=.8)
        if i==2:
            a.plot(x,t('reread'),':',color=red,label='Reread term in replay')
        a.set_title(title,loc='left',fontsize=11,pad=10)
        mesh(a,3)
    h,l=[],[]
    for a in ax:
        for obj,s in zip(*a.get_legend_handles_labels()):
            if s not in l:
                h.append(obj)
                l.append(s)
    fig.legend(h,l,ncol=4,loc='upper center',bbox_to_anchor=(.5,.855))
    save(fig,'sparse')


def weak():
    fig,axes=plt.subplots(1,2,figsize=(10,4.6))
    fig.subplots_adjust(top=.728,wspace=.30,bottom=.15)
    fig.text(.065,.944,'When does reuse reverse its effect on the fourth kink?',fontsize=15,weight='bold')
    fig.text(.065,.884,'Post hoc   /   Original duration 1   /   Solid lines show observations, dashed lines show the jump model',color=gray)
    for c,color in zip([0,.125,.5,1],[ink,red,teal,blue]):
        z=grab(E/'weak.csv',c=c)
        for a,key,pred in zip(axes,['measured_repeat','observed'],['repeat','forecast']):
            x=np.arange(5)
            off=0 if key=='measured_repeat' else z('lead')
            a.plot(x,z(key)-off,'o-',ms=4,color=color,label=f'c = {c}')
            a.plot(x,z(pred)-off,ls='--',color=color,lw=1.45)
            a.set_xticks(x,['256','1,024','4,096','16,384','65,536'])
            a.set_xlabel('Steps per unit time  $1/h$')
    axes[0].axhline(0,lw=1.2,color=gray)
    axes[0].set_title(r'Reuse − fresh, $D_4/h$',loc='left',pad=7)
    axes[1].set_title(r'Fresh excess over the leading loss, / h',loc='left',pad=7)
    fig.legend(*axes[0].get_legend_handles_labels(),ncol=4,loc='upper center',bbox_to_anchor=(.52,.861))
    save(fig,'weak')


if __name__=='__main__':
    transfer()
    channel()
    rms()
    sparse()
    weak()
