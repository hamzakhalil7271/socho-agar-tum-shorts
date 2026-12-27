"""art.py ep.json outdir [k n] : paints the pictures with FLUX.2 klein 4B (open model, CPU); k n = only every n-th picture, for parallel machines"""
import hashlib,json,os,subprocess,sys
E=json.load(open(sys.argv[1],encoding='utf-8')); O=sys.argv[2]; os.makedirs(O,exist_ok=True); M=os.environ.get('MODELS','models'); SD=os.environ.get('SD','./sd-cli'); W,H=os.environ.get('SIZE','576x1024').split('x'); k,n=map(int,sys.argv[3:5]) if len(sys.argv)>4 else (0,1)
STY='Photorealistic cinematic film still from a big budget disaster movie, set in Pakistan, dramatic sky, volumetric light, rich detail, realistic textures, natural skin, sharp focus. '
seed=int(hashlib.sha256(E['id'].encode()).hexdigest()[:6],16)
for i,s in enumerate(E['scenes']):
    out=f'{O}/{i:02d}.png'
    if i%n!=k or os.path.exists(out): continue
    for t in range(2):
        c=[SD,'--diffusion-model',f'{M}/k.gguf','--llm',f'{M}/q.gguf','--vae',f'{M}/vae.safetensors','-p',STY+s['prompt']+'. Vertical composition, no text, no letters, no signs.','--cfg-scale','1','--steps','4','-W',W,'-H',H,'-s',str(seed+i+t*500),'-o',out+'.part.png','--attn-type','off,diffusion=flash','-t',str(os.cpu_count())]
        if subprocess.run(c,stdout=open(O+'/err.txt','w'),stderr=subprocess.STDOUT).returncode==0 and os.path.getsize(out+'.part.png')>50000: os.replace(out+'.part.png',out); break
    else: raise SystemExit('picture failed: '+open(O+'/err.txt').read()[-800:])
    print(i,flush=True)
