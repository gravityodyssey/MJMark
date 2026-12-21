import sqlite3,json,hashlib,secrets,math,random
from datetime import datetime
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageStat,ImageOps
root=Path(__file__).resolve().parent
def digest(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def ph(im):
    a=list(im.convert('L').resize((32,32),Image.Resampling.LANCZOS).getdata())
    c=[[math.cos((2*x+1)*u*math.pi/64)*(1 if u else 2**-.5) for x in range(32)] for u in range(8)]
    b=[[sum(a[y*32+x]*row[x] for x in range(32)) for row in c] for y in range(32)]
    z=[sum(b[y][x]*row[y] for y in range(32)) for row in c for x in range(8)]
    med=sorted(z)[32]
    return '%016x'%int(''.join('1' if v>med else '0' for v in z),2)
def db():
    con=sqlite3.connect(root/'archive.sqlite',timeout=30)
    con.execute('CREATE TABLE IF NOT EXISTS works(id TEXT PRIMARY KEY, data TEXT NOT NULL)')
    return con
def record(p,im):
    now=datetime.now().astimezone()
    return dict(id='GO-'+now.strftime('%Y%m%d-')+secrets.token_hex(5).upper(),time=now.isoformat(timespec='seconds'),source=str(p.absolute()),size=im.size,source_sha256=digest(p),source_phash=ph(im))
def save(r,tmp,out):
    r.update(output=str(out.absolute()),output_sha256=digest(tmp))
    con=db()
    try:
        with con: con.execute('INSERT INTO works VALUES (?,?)',(r['id'],json.dumps(r,ensure_ascii=False)))
    finally: con.close()
def stamp(im,c,r,main):
    W,H=im.size
    boxes=[main]+r.get('faces',[]); r['marks']=[dict(kind='main',box=main)]
    rng=random.SystemRandom()
    zones=[(.05,.31,.09,.36),(.69,.95,.09,.36),(.06,.32,.69,.92),(.68,.94,.69,.92),(.05,.26,.39,.65),(.74,.95,.39,.65)]
    rng.shuffle(zones)
    for i in range(5):
        key='micro' if i<3 else 'orbit'
        if not c.get(key,True): continue
        if min(W,H)<320: break
        if i<3:
            txt=r['author']+' / '+r['id'][-10:]
            face=ImageFont.truetype(str(root/'fonts/04/font.ttf'),96)
            l,t,b,d=face.getbbox(txt)
            mask=Image.new('L',(b-l,d-t))
            ImageDraw.Draw(mask).text((-l,-t),txt,font=face,fill=255)
            h=max(8,round(max(W,H)*[.0036,.004,.0044][i]))
            w=min(round(mask.width*h/mask.height),int(W*.32))
            h=round(w*mask.height/mask.width)
            if h<6: continue
        else:
            txt='GO'
            mask=Image.new('L',(500,300))
            pen=ImageDraw.Draw(mask)
            pen.ellipse((5,68,494,232),outline=255,width=13)
            mask=mask.rotate(18,resample=Image.Resampling.BICUBIC)
            pen=ImageDraw.Draw(mask)
            pen.text((250,150),'GO',anchor='mm',font=ImageFont.truetype(str(root/'fonts/05/font.ttf'),166),fill=255)
            pen.polygon([(415,23),(424,59),(462,68),(424,77),(415,113),(406,77),(368,68),(406,59)],255)
            w=max(30,round(max(W,H)*.018));h=round(w*.6)
        mask=mask.resize((w,h),Image.Resampling.LANCZOS)
        candidates=[]
        for j in range(36):
            x1,x2,y1,y2=zones[i if j<24 else rng.randrange(6)]
            x=round((W-w)*rng.uniform(x1,x2)); y=round((H-h)*rng.uniform(y1,y2))
            box=(x,y,x+w,y+h)
            if any(x<b+5 and x+w>l-5 and y<d+5 and y+h>t-5 for l,t,b,d in boxes): continue
            patch=im.crop(box)
            if im.mode=='RGBA' and patch.getchannel('A').getextrema()[0]<240: continue
            stat=ImageStat.Stat(patch.convert('L'))
            candidates.append((abs(stat.stddev[0]-19)+rng.random()*10+(j>=24)*100,box,stat.mean[0]))
        if not candidates: continue
        _,box,mean=min(candidates)
        color='white' if mean<128 else 'black'
        opacity=float(c.get(key+'_percent',14))
        if not 0<opacity<=100: raise ValueError(key+'_percent')
        im.paste(color,box,mask.point(lambda v:v*opacity/100))
        boxes.append(box)
        r['marks'].append(dict(kind=key,box=box,text=txt,color=color,opacity=opacity))
def frequency(im,uid,read=False):
    import numpy as np
    if im.mode!='RGB': raise ValueError('频域实验仅支持 RGB')
    a=np.asarray(im).copy()
    h,w=im.height//8,im.width//8
    if h*w<2048: raise ValueError('频域实验需要更大画幅')
    rng=np.random.default_rng(int(uid[-10:],16))
    y,x=np.divmod(rng.choice(h*w,min(h*w,32768),replace=False),w)
    signs=rng.choice([-1,1],len(y))
    v=np.arange(8)+.5
    basis=np.outer(np.cos(v*np.pi/8),np.cos(v*np.pi/4))*.25
    blocks=a[:h*8,:w*8].reshape(h,8,w,8,3).transpose(0,2,1,3,4)
    for k in range(0,len(y),2048):
        s=slice(k,k+2048)
        b=blocks[y[s],x[s]].astype(float)
        if read:
            if k==0: scores=[]
            scores.extend(((b.mean(axis=3)*basis).sum(axis=(1,2))*signs[s]).tolist())
        else:
            blocks[y[s],x[s]]=np.clip(b+np.rint(6*signs[s,None,None]*basis)[...,None],0,255)
    if read: return float(np.mean(scores))
    return Image.fromarray(a)
