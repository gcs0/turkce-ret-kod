"""Ritual/genuine bias: 31 model icin test (paired bootstrap, Holm) ve grafik.
Kullanim: python analysis/bias_plot.py [boot*.pkl klasoru]   (klasor yoksa results/statistics/bias_test.csv okunur)"""
import sys,glob,pickle,os
import numpy as np,pandas as pd,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','results','statistics'); C=os.path.join(H,'bias_test.csv')
if len(sys.argv)>1:
    r={}
    for f in sorted(glob.glob(sys.argv[1]+'/boot*.pkl')): r.update(pickle.load(open(f,'rb')))
    rows=[]
    for m in sorted({k[0] for k in r}):
        (R,Rb),(G,Gb)=r[m,'Ritüel doğruluk'],r[m,'Gerçek doğruluk']; d=Gb-Rb
        rows.append((m,r[m,'Çift doğruluğu'][0],R,G,G-R,*np.percentile(d,[2.5,97.5]),min(1,2*(min((d<=0).sum(),(d>=0).sum())+1)/(len(d)+1))))
    D=pd.DataFrame(rows,columns=['model','pair_acc','ritual','genuine','genuine_minus_ritual','ci_low','ci_high','p']).sort_values('p',kind='stable')
    n=len(D); D['p_holm31']=np.maximum.accumulate(D.p.values*(n-np.arange(n))).clip(max=1)
    D.sort_values('pair_acc',ascending=False).round(4).to_csv(C,index=False,encoding='utf-8-sig')
D=pd.read_csv(C,encoding='utf-8-sig'); print(D.round(3).to_string())
plt.rcParams.update({'font.family':'serif','font.serif':['Times New Roman','Times'],'font.size':8,'pdf.fonttype':42,'axes.linewidth':.6})
f,a=plt.subplots(figsize=(3.03,2.95)); ink,mut='#0b0b0b','#52514e'
a.plot([0,100],[0,100],color='#898781',lw=.8,ls=(0,(4,3)),zorder=1)
o,t=D.iloc[4:],D.iloc[:4]
a.scatter(o.genuine,o.ritual,s=22,c='#a3a19a',edgecolors='white',lw=.7,zorder=2,label='Other models')
a.scatter(t.genuine,t.ritual,s=30,c='#2a78d6',marker='D',edgecolors='white',lw=.7,zorder=3,label='Top-4 models')
P={'Qwen3.5-27B':('Qwen3.5 27B',(-5,3),'right'),'gemma-4-31B-it':('gemma-4 31B',(5,3),'left'),'gemma-4-12B-it':('gemma-4 12B',(-5,-1),'right'),'magibu-melez':('magibu-melez',(5,-6),'left'),'gemma-3-27b-it':('gemma-3 27B',(5,5),'right'),'gemma-3-4b-it':('gemma-3 4B',(0,-9),'center'),'Olmo-3-7B-Instruct':('Olmo-3 7B',(-5,-2),'right')}
k=o[o.model.isin(P)]; a.scatter(k.genuine,k.ritual,s=24,c='#3a3936',edgecolors='white',lw=.7,zorder=3)
for m,(l,xy,ha) in P.items():
    q=D[D.model==m].iloc[0]; a.annotate(l,(q.genuine,q.ritual),xytext=xy,textcoords='offset points',ha=ha,fontsize=7,color=ink)
a.text(3,62,'ritual bias',style='italic',color=mut,fontsize=8); a.text(98,53,'genuine bias',style='italic',color=mut,ha='right',fontsize=8)
a.set(xlim=(0,100),ylim=(-8,100),xlabel='Genuine accuracy (%)',ylabel='Ritual accuracy (%)',xticks=range(0,101,20),yticks=range(0,101,20)); a.set_aspect('equal')
a.grid(color='#e1e0d9',lw=.4); a.set_axisbelow(True); a.spines[['top','right']].set_visible(False); a.tick_params(length=2,width=.5,labelsize=7)
a.legend(loc='upper left',fontsize=7,frameon=False,handletextpad=.2,borderaxespad=.2)
f.tight_layout(pad=.3)
for e in ('pdf','png'): f.savefig(os.path.join(H,'bias_plot.'+e),dpi=300)
