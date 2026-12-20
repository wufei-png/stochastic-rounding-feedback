"""Only aggregate tables are needed to rebuild the figures."""
from pathlib import Path
import sys
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter
import numpy as np
from common import read

INK="#172d42"
BLUE="#1766a6"
TEAL="#008775"
RED="#c94d2f"
GOLD="#b4790e"
MUTED="#627486"
LIGHT="#e2e9ee"
PURPLE="#765093"
plt.rcParams.update({
    "font.size":10,"axes.labelsize":10,"axes.titleweight":"bold","axes.titlelocation":"left",
    "axes.titlesize":12,"axes.titlepad":10,"axes.labelcolor":INK,"text.color":INK,
    "axes.spines.top":False,"axes.spines.right":False,"axes.edgecolor":"#b1bfc9",
    "xtick.color":MUTED,"ytick.color":MUTED,"xtick.labelsize":9,"ytick.labelsize":9,
    "axes.axisbelow":True,"legend.frameon":False,"legend.fontsize":9,
    "grid.color":LIGHT,"grid.linewidth":.7,"lines.linewidth":1.8,"lines.markersize":5,
    "figure.facecolor":"white","savefig.facecolor":"white","mathtext.fontset":"dejavusans",
})


def heading(fig,title,subtitle):
    fig.text(.068,.958,title,weight="bold",fontsize=17,va="top")
    fig.text(.068,.907,subtitle,color=MUTED,fontsize=10.4,va="top")


def pick(table,**kwargs):
    return [r for r in table if all(r[k]==str(v) for k,v in kwargs.items())]


def col(table,key):
    return np.array([float(r[key]) for r in table])


def bars(ax,t,key,color,marker="o",label=None,factor=1.,offset=1.,x="N",**kw):
    y=col(t,key)
    err=np.array([y-col(t,key+"_lo"),col(t,key+"_hi")-y])
    ax.errorbar(col(t,x)*offset,y*factor,yerr=np.maximum(0,err)*abs(factor),color=color,
                marker=marker,label=label,elinewidth=1.1,capsize=2,**kw)


def steps(ax,levels):
    ax.set_xscale("log",base=2)
    ax.set_xticks(levels,[f"{int(s):,}" for s in levels])
    ax.set_xlim(min(levels)/1.45,max(levels)*1.45)
    ax.set_xlabel("Fresh draws N   ·   finer →")
    ax.grid(axis="y")


def save(fig,path):
    fig.savefig(path,dpi=175,metadata={"Software":"Matplotlib"})
    plt.close(fig)


def mesh_plot(t,out):
    fig,((a,b),(d,e))=plt.subplots(2,2,figsize=(12,8.1))
    fig.subplots_adjust(left=.085,right=.97,bottom=.107,top=.80,hspace=.56,wspace=.24)
    heading(fig,"How far apart are the paired endpoints?",
            "Fixed duration 2   /   h = 2/N   /   16,384 threshold streams per cell   /   shaded band marks ±5%")
    for ax in [a,b,d,e]:
        steps(ax,[32,128,512,2048,8192])
    a.set_title("A    Can the three forecasts be distinguished?")
    a.set_yscale("log",base=2)
    a.set_yticks([.25,.5,1,2,4],["0.25","0.5","1","2","4"])
    a.set_ylabel("Forecast / observed RMS")
    a.axhline(1,color=MUTED,lw=1)
    b.set_title("B    Error of the three-quarter power forecast")
    b.set_ylabel("Forecast / observed RMS − 1   (%)")
    b.axhspan(-5,5,color="#e2f4ef")
    b.axhline(0,color=MUTED,lw=1)
    d.set_title("C    Size relative to the training fluctuation")
    d.set_ylabel("RMS(X − Y) / RMS(X − m)   (%)")
    e.set_title("D    What survives in the signed loss gap?")
    e.set_ylabel(r"$\Xi / h^{3/4}$")
    e.axhline(0,color=MUTED,lw=1)
    for name,color,marker,legend in [('diabetes',BLUE,'o','Diabetes'),('yacht_mesh',RED,'s','Yacht')]:
        sub=pick(t,task=name)
        levels=col(sub,"N")
        q=levels/32
        if name=='diabetes':
            base=col(sub,'prediction')/col(sub,'large')
            for power,clr,mk,tag in [(.5,GOLD,'^','√h'),(.75,BLUE,'o','h³ᐟ⁴'),(1.,PURPLE,'v','h')]:
                a.plot(levels,base*q**(.75-power),marker=mk,color=clr,label=tag)
        bars(b,sub,'bias',color,marker,legend,100)
        bars(d,sub,'large_rel',color,marker,legend,100)
        for prefix,style in [('large','-'),('block','--')]:
            bars(e,sub,prefix+'_Xi',color,marker,None,col(sub,'h')**(-.75),ls=style,
                 mfc=color if prefix=='large' else 'white')
    a.legend(title="Diabetes",loc="upper left",ncol=3,handlelength=1.4,columnspacing=1)
    b.legend(loc="best",ncol=2)
    d.legend()
    e.legend(handles=[Line2D([0],[0],ls=ls,color=INK,label=lab) for ls,lab in
                      [('-','Fresh h'),('--','Four shared steps h/4')]],loc="best")
    fig.text(.068,.024,"Intervals use threshold streams. Panel B adjusts over five levels. Panels C and D are pointwise. Bars can be smaller than the symbols.",color=MUTED,fontsize=9)
    save(fig,out/"scales.png")


def geometry_plot(g,axes,hist,out):
    fig,panels=plt.subplots(2,3,figsize=(13.2,8.5))
    fig.subplots_adjust(left=.073,right=.976,bottom=.115,top=.81,hspace=.58,wspace=.34)
    heading(fig,"A missing direction can hide in two visible coordinates",
            "Top row   ·   3D construction at N = 4,096, identical bin edges.     Bottom row   ·   divide distances and risk differences by h³ᐟ⁴.")
    (a,b,c),(d,e,f)=panels
    bounds=np.unique(col(hist,"left2"))
    size=len(bounds)
    step=bounds[1]-bounds[0]
    x=bounds+step/2
    lim=max(abs(bounds.min()),bounds.max()+step)
    for ax,arm,color,title in [(a,'X',BLUE,"A    X  ·  state feedback"),(b,'Y',RED,"B    Y  ·  reference residuals")]:
        values=col(hist,arm).reshape(size,size)
        cmap=LinearSegmentedColormap.from_list("density",["#f4f7fa",color,INK])
        ax.imshow(np.log1p(values).T,extent=(-lim,lim,-lim,lim),origin='lower',cmap=cmap,
                  interpolation='nearest',vmin=0,vmax=np.log1p(max(col(hist,'X').max(),col(hist,'Y').max())))
        ax.set_aspect("auto")
        ax.set_title(title)
        ax.set_xlabel(r"Coordinate 2 / $\sqrt{h}$")
        ax.set_ylabel(r"Coordinate 3 / $\sqrt{h}$")
        for j,ls in [(2,'-'),(3,'--')]:
            c.plot(x,np.cumsum(values.sum(axis=3-j))/values.sum(),ls=ls,color=color,
                   label=arm+str(j),lw=2)
    c.set_title("C    Marginal CDFs")
    c.legend(ncol=2,handlelength=1.4,loc="lower right")
    c.set_xlabel(r"Coordinate / $\sqrt{h}$")
    c.grid(axis="y")
    levels=[256,1024,4096,16384,65536]
    for ax in (d,e,f):
        steps(ax,levels)
        ax.tick_params(axis='x',labelsize=8)
    d.set_title("D    Joint transport bounds in 3D")
    t=pick(g,task='three')
    bars(d,t,'sync',MUTED,'s','Shared-draw upper')
    bars(d,t,'normal',BLUE,'o','Projection lower')
    d.axhline(float(t[0]['pred_normal']),ls=':',color=BLUE,lw=1.4,label="Limit for joint W₂")
    d.set_ylim(0,.45)
    d.legend(loc="center",fontsize=8)
    e.set_title("E    Coordinate 2 in 3D")
    u=pick(axes,task='three',axis=2)
    n=col(u,'N')
    for key,color,mk,tag in [('paired_half',BLUE,'o','X vs Y, paired'),('null_X',TEAL,'^','X vs X, iid'),
                            ('null_Y',GOLD,'v','Y vs Y, iid')]:
        e.plot(n,col(u,key)*n**.75,marker=mk,color=color,label=tag)
    e.set_ylim(0,.059)
    e.legend(fontsize=8,loc="upper right",bbox_to_anchor=(.98,1.015))
    e.set_ylabel("Empirical W₂, equal halves")
    f.set_title("F    Independent final read")
    for tag,color,mk,label in [('one',MUTED,'s','1D'),('three',BLUE,'o','3D'),('family',RED,'^','4D')]:
        v=pick(g,task=tag)
        bars(f,v,'risk',color,mk,label)
        f.axhline(float(v[0]['pred_risk']),ls=':',color=color,lw=1.3)
    f.legend(ncol=3,handlelength=1.,columnspacing=1,loc="best",fontsize=8)
    f.set_ylabel("Scaled X − Y risk")
    fig.text(.068,.023,"Shading uses log(1 + count).  Axis limits pool tails into edge bins.  Dotted lines show limiting coefficients.  Intervals are pointwise.",fontsize=9,color=MUTED)
    save(fig,out/"geometry.png")


def transition(t,pred,constants,out):
    fig,((a,b),(d,e))=plt.subplots(2,2,figsize=(12.2,8.6))
    fig.subplots_adjust(left=.092,right=.97,bottom=.148,top=.819,hspace=.53,wspace=.26)
    heading(fig,"Does a weak direct link erase the risk signal?",
            "4D construction   /   fixed reference   /   c = |ε| / h¹ᐟ⁴   /   R = 2   /   gaps in panels A–C divided by h³ᐟ⁴")
    levels=[256,1024,4096,16384,65536]
    palette=[GOLD,RED,PURPLE,BLUE,TEAL]
    markers=['v','s','D','^','o']
    for ax,key,title in [(a,'adj_block','A    Block risk gap  Ξ'),(b,'adj_gamma','B    Missed reuse cost  Γ'),
                         (d,'kink_large','C    Fourth kink alone, fresh h')]:
        ax.set_title(title)
        cp=[z for z in pred if float(z['c'])<=4 and (key!='adj_gamma' or z['gamma'])]
        xx=col(cp,"c")
        yy=col(cp,'gamma') if key=='adj_gamma' else col(cp,'psi')/2
        ax.plot(np.arcsinh(xx/.125),yy*1000,color=INK,lw=2.,ls='--',zorder=5)
        for j,(level,color,marker) in enumerate(zip(levels,palette,markers)):
            rows=pick(t,N=level)
            y=col(rows,key)*1000
            err=np.array([y-1000*col(rows,key+'_lo'),1000*col(rows,key+'_hi')-y])
            ax.errorbar(np.arcsinh(col(rows,'c')/.125)+(j-2)*.05,y,yerr=err,
                        fmt=marker,color=color,ms=4.8,capsize=1.8,elinewidth=1)
        cs=np.array([0,.125,.5,1,2,4])
        ax.set_xticks(np.arcsinh(cs/.125),["0",".125",".5","1","2","4"])
        ax.set_xlabel("c   ·   offset within each group")
        ax.set_ylabel("Scaled difference × 1,000")
        ax.axhline(0,color=MUTED,lw=.9)
        ax.grid(axis='y')
    e.set_title("D    Continuous model only")
    e.set_xscale("log",base=2)
    p=pred[1:]
    cc=col(p,'c')
    e.errorbar(cc,1000*col(p,'cpsi'),yerr=1960*cc*col(p,'se'),marker="o",
               ms=3.4,color=BLUE,capsize=1.6,label=r"$c\Psi(c)$")
    for key,clr,ls,lab in [('K_out',TEAL,'--','Conditional limit'),('independent',RED,':','Independence shortcut')]:
        e.axhline(1000*constants["65536"][key],color=clr,ls=ls,label=lab)
    e.set_xticks([.0625,.25,1,4,16,64],[".0625",".25","1","4","16","64"])
    e.set_xlabel("c   ·   log scale")
    e.set_ylabel("Coefficient × 1,000")
    e.set_ylim(1.,2.34)
    e.grid(axis='y')
    e.legend(fontsize=8,ncol=2,loc="upper center",columnspacing=1.25,bbox_to_anchor=(.5,.83))
    handles=[Line2D([0],[0],marker=m,color=color,lw=0,label=f"N = {n:,}")
             for m,color,n in zip(markers,palette,levels)]
    handles.append(Line2D([0],[0],ls="--",color=INK,label="Leading prediction"))
    fig.legend(handles=handles,ncol=6,loc="lower center",bbox_to_anchor=(.5,.044),fontsize=9)
    fig.text(.068,.022,"Bars show pointwise 95% Monte Carlo uncertainty. Missing groups exceed the allowed link magnitude. No discrete experiment extends beyond c = 4.",fontsize=9,color=MUTED)
    save(fig,out/"transition.png")


if __name__=='__main__':
    src,out=map(Path,sys.argv[1:])
    out.mkdir(exist_ok=True,parents=True)
    mesh_plot(read(src/'mesh.csv'),out)
    geometry_plot(read(src/'geometry.csv'),read(src/'axes.csv'),read(src/'histogram.csv'),out)
    transition(read(src/'family.csv'),read('frozen/curve.csv'),json.loads(Path('frozen/constants.json').read_text()),out)
