"""oldest episode without a finished video (or PICK) -> id"""
import glob,json,os,time
R=[json.load(open(f,encoding='utf-8')) for f in glob.glob('ready/*.json')]; done={r['id'] for r in R}; pick=os.environ.get('PICK','').strip(); n=''
A=sorted(os.path.basename(f)[:-5] for f in glob.glob('episodes/*.json'))
if pick: n=next(a for a in A if a.startswith(pick))
elif not(os.environ.get('EVENT')=='schedule' and any(time.time()-r['created']<14*3600 for r in R)): n=next((a for a in A if a not in done),'')
print(f'n={n}',file=open(os.environ.get('GITHUB_OUTPUT','/dev/stdout'),'a'))
