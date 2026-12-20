"""Plot all noise trials together with the independent holdout checks."""
from fit import out,np,cfg
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter

plt.rcParams.update({'font.family':['Microsoft YaHei','DejaVu Sans'],'font.size':11,'axes.spines.top':False,
                     'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False})
rows=list(csv.DictReader((out/'summary.csv').open()))
s=cfg['sigmas'][1:]
groups=[[r for r in rows if r['job'].startswith(f'D_{v}_')] for v in s]
x=np.arange(len(s))
fig,(a,b)=plt.subplots(1,2,figsize=(12,4.9))
fig.subplots_adjust(top=.75,bottom=.2,left=.062,right=.97,wspace=.21)
fig.text(.045,.91,'火星轨道重建  |  观测噪声与留出预测',fontsize=19,weight='bold',color='#16344c')
fig.text(.045,.83,'每档 10 次模拟，沿用 180 个训练日期和 45 个验证日期。角误差以未加噪声的星历为准。',color='#4b6476')
for ax in (a,b):
    ax.set_xticks(x,[str(v) for v in s])
    ax.set_xlabel('单方向噪声标准差（角分）',labelpad=9)
    ax.grid(axis='y',color='#dfebef')
    ax.set_axisbelow(True)
    ax.tick_params(length=0,pad=6)
a.set_title('火星方向 RMSE（角分，对数轴）',loc='left',fontsize=12)
errors=np.array([[float(r['mars_arcmin']) for r in g] for g in groups])
a.set_yscale('log')
a.set_yticks([1,2,4,8,16,32,64,128,256])
a.yaxis.set_major_formatter(ScalarFormatter())
a.tick_params(axis='y',which='minor',length=0)
a.scatter(np.repeat(x,10)+np.tile(np.linspace(-.12,.12,10),len(s)),errors.ravel(),s=13,color='#7ababa')
a.plot(x,np.median(errors,axis=1),'o-',color='#005a67',label='中位数')
a.axhline(8,color='#be5028',ls='--',label='8′ 评价线')
a.legend(frameon=False,loc='upper left',fontsize=10)
b.set_title('同时通过方向、椭圆和面积检查的次数',loc='left',fontsize=12)
counts=[sum(all(r[k]=='True' for k in ('shape_ok','area_ok','angle_ok')) for r in g) for g in groups]
b.bar(x,counts,color='#167d80',width=.64)
b.set_ylim(0,11.7)
b.set_yticks(range(0,11,2))
for j,n in enumerate(counts):
    b.text(j,n+.25,str(n),ha='center',weight='bold',color='#16344c')
fig.savefig(out/'noise.png',dpi=155)
