"""check.py s.json artdir video : stops a broken video from being released"""
import json,subprocess,sys
from PIL import Image,ImageStat
S=json.load(open(sys.argv[1],encoding='utf-8'))['scenes']
for i in range(len(S)):
    s=ImageStat.Stat(Image.open(f'{sys.argv[2]}/{i:02d}.png').convert('L'))
    if s.stddev[0]<6 or s.mean[0]>215: raise SystemExit(f'picture {i} looks empty: mean {s.mean[0]:.0f} spread {s.stddev[0]:.0f}')
p=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',sys.argv[3]])); d=float(p['format']['duration']); want=sum(s['dur'] for s in S)+2.6; v=[x for x in p['streams'] if x['codec_type']=='video'][0]
if abs(d-want)>1.5 or len(p['streams'])!=2 or (v['width'],v['height'])!=(1080,1920) or not 40<d<175: raise SystemExit(f'bad video {d} {want}')
print('ok',round(d,1),'s')
