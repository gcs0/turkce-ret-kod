import pandas as pd,numpy as np,json,os,sys
S=''
R={'ritual_refusal','ritual_insistence','modesty'};L={'genuine_refusal','genuine_insistence','sincere_disagreement'}
kd=lambda s:s.map(lambda x:'rit' if x in R else 'gen' if x in L else 'diger')
rd=lambda p:pd.read_csv(p,encoding='utf-8-sig',keep_default_na=False)
def go(m,ps):
    f=f'results/no_context/{m}__no_context.csv'
    B=rd(f) if os.path.exists(f) else pd.DataFrame(json.load(open(S+'/ck31.json',encoding='utf-8'))['rows'])
    B=B[B.prompt_id.isin(ps)]; assert B.groupby('prompt_id').size().eq(980).all()
    G=pd.concat([rd(f'results/grid/{m}/{p}_T0.1_p1.0_s11.csv') for p in ps]); B=B.assign(b=kd(B.pred_label)); G=G.assign(k=kd(G.pred_label))
    x=G.merge(B[['pair_id','prompt_id','perm','b']],on=['pair_id','prompt_id','perm'],validate='many_to_one'); x['rit']=x.target_label.isin(R); x['ok']=x.pred_label==x.target_label; x['same']=x.k==x.b
    x=x[x.b!='diger'].assign(al=lambda d:d.rit==(d.b=='rit')) ; pid=np.array(sorted(G.pair_id.unique()))
    c=lambda q:q.groupby('pair_id').ok.agg(['sum','size']).reindex(pid).fillna(0).values
    a,o=c(x[x.al]),c(x[~x.al]); s=x.groupby('pair_id').same.agg(['sum','size']).reindex(pid).fillna(0).values
    W=np.random.default_rng(0).multinomial(len(pid),np.ones(len(pid))/len(pid),10000); r=lambda z,w:(w@z[:,0])/(w@z[:,1])
    one=np.ones(len(pid)); d=r(a,W)-r(o,W); q=lambda v:np.percentile(v*100,[2.5,97.5]).round(1)
    print(m,ps,'| ayni',round(r(s,one)*100,1),q(r(s,W)),'| uyumlu',round(r(a,one)*100,1),'ters',round(r(o,one)*100,1),'fark',round((r(a,one)-r(o,one))*100,1),q(d))
for ps in (['P1','P2'],['P1','P2','P3']):
    for m in ('google__gemma-4-12B-it','Qwen__Qwen3.5-27B','google__gemma-4-31B-it'):
        if m.endswith('31B-it') and 'P3' in ps and not os.path.exists(f'results/no_context/{m}__no_context.csv'): continue
        go(m,ps)
