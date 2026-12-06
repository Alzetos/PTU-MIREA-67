"""Воспроизводимый расчёт и иллюстрации для отчёта."""
import csv
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from model import study

OUT = Path(__file__).parent / 'results'
OUT.mkdir(exist_ok=True)
data = study()
(OUT/'results.json').write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
with (OUT/'data.csv').open('w', encoding='utf-8-sig', newline='') as stream:
    writer=csv.writer(stream, delimiter=';')
    writer.writerow(['regime','t_s','current_relative','speed_relative','a'])
    for name,r in [('baseline',data['baseline']),('limited',data['limited'])]+[(f"load_{m['load']}",m['run']) for m in data['modes']]:
        writer.writerows((name,*values) for values in zip(r['t'],r['current'],r['speed'],r['a']))
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False})
b,c=data['baseline'],data['limited']
def finish(fig,name):
    fig.tight_layout()
    fig.savefig(OUT/(name+'.png'), dpi=180)
    plt.close(fig)
fig,axes=plt.subplots(2,1,figsize=(8,5.1),sharex=True)
for ax,key,label in zip(axes,['current','speed'],['Ток, отн. ед.','Скорость, отн. ед.']):
    ax.plot(b['t'],b[key],label='Без реостата',color='#215b94')
    ax.plot(c['t'],c[key],label='С реостатом',color='#d16e25',ls='--')
    ax.set_ylabel(label);ax.grid(alpha=.25);ax.legend(loc='best',fontsize=9)
axes[0].axhline(.81,color='#a13039',lw=.8,ls=':')
axes[1].set_xlabel('Время, с')
finish(fig,'transients')
fig,axes=plt.subplots(2,1,figsize=(8,5),sharex=True)
for r,label,color in [(b,'Без реостата','#215b94'),(c,'С реостатом','#d16e25')]:
    axes[0].plot(r['t'],r['current'],label=label,color=color)
axes[0].axhline(.81,color='#a13039',ls='--',label='Номинальный ток 0,81')
axes[0].set_ylabel('Ток, отн. ед.');axes[0].legend(fontsize=9)
axes[1].step(c['t'],np.array(c['a'])-1,where='post',color='#d16e25')
axes[1].set_ylabel('Rдоп / Rя');axes[1].set_xlabel('Время, с');axes[1].set_xlim(1.98,2.4)
for ax in axes:ax.grid(alpha=.25)
finish(fig,'startup')
fig,axes=plt.subplots(2,1,figsize=(8,5.3),sharex=True)
for m in data['modes']:
    r=m['run']
    for ax,key in zip(axes,['current','speed']):
        ax.plot(r['t'],r[key],label=f"Мн = {m['load']:.2f}")
axes[0].set_ylabel('Ток, отн. ед.');axes[1].set_ylabel('Скорость, отн. ед.')
axes[1].set_xlabel('Время, с');axes[0].legend(ncol=2,fontsize=9)
for ax in axes:ax.grid(alpha=.25)
finish(fig,'loads')
fig,ax=plt.subplots(figsize=(8,4))
ax.plot([0,1],[1,0],color='#215b94',label='M = 1 − ω')
for m in data['modes']:
    w=m['run']['metrics']['final_speed'];i=m['run']['metrics']['final_current']
    ax.scatter(w,i,color='#d16e25',s=35,zorder=3)
    ax.annotate(f'({w:.2f}; {i:.2f})',(w,i),xytext=(7,5),textcoords='offset points',fontsize=9)
ax.set_xlabel('Угловая скорость, отн. ед.');ax.set_ylabel('Электромагнитный момент, отн. ед.')
ax.grid(alpha=.25);ax.legend()
finish(fig,'mechanical')
print(json.dumps({'baseline':b['metrics'],'limited':c['metrics'],'switches':c['switches']},ensure_ascii=False,indent=2))
