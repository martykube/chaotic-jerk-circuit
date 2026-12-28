"""Example-data figure for the README: python3 doc/results/make_example.py <run record .npz> <out.png>"""
import sys, json, numpy as np
import os; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'bench'))
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from jerkproto import codes_to_volts
p=sys.argv[1]; d=np.load(p); meta=json.loads(str(d['meta'])); v=np.asarray(codes_to_volts(d['codes']),float)
fs=meta['fs']; v=v[int(2*fs):]; print(meta.get('sel'), fs, v.shape, d['have'].all())
fig,ax=plt.subplots(1,2,figsize=(13.2,4.6),gridspec_kw={'width_ratios':[1,1.2]})
n=int(10*fs); ax[0].plot(v[:n,0],v[:n,2],lw=0.4); ax[0].set_xlabel('X (V)'); ax[0].set_ylabel('Z (V)'); ax[0].set_title('X vs Z, 10 s')
m=int(0.5*fs); t=np.arange(m)/fs
for k,l in enumerate(['X','YM','Z']): ax[1].plot(t,v[:m,k],lw=0.8,label=l)
ax[1].set_xlabel('s'); ax[1].legend(fontsize=8,loc='lower left'); ax[1].set_title('0.5 s')
fig.suptitle('Jerk board 0006, A = 0.605, %g kS/s, 2026-12-28'%(fs/1000)); fig.tight_layout()
fig.savefig(sys.argv[2],dpi=100)
