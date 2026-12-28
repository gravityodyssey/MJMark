import archive as ar
import sys,os,json,ctypes,struct,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter,PngImagePlugin
root=Path(__file__).resolve().parent

import random, math

def styles(c):
    mode=str(c.get('style','random')).lower()
    pool=list(dict.fromkeys(str(k).zfill(2) for k in c.get('pool',[]))) if mode=='random' else [mode.zfill(2)]
    if not pool or not set(pool)<=set(f'{i:02}' for i in range(9)):
        raise ValueError('style / pool 请使用 00–08')
    last=None
    while True:
        random.shuffle(pool)
        if len(pool)>1 and pool[0]==last: pool[0],pool[-1]=pool[-1],pool[0]
        for last in pool: yield last

def main_templates(c):
    paths=[]
    for value in c.get('main_templates',[]):
        path=(root/str(value)).resolve()
        if root.resolve() not in path.parents or path.suffix.lower()!='.png' or not path.is_file():
            raise ValueError('main_templates 只能使用仓库内的 PNG 模板')
        if path not in paths: paths.append(path)
    if not paths: raise ValueError('main_templates 为空')
    last=None
    while True:
        random.shuffle(paths)
        if len(paths)>1 and paths[0]==last: paths[0],paths[-1]=paths[-1],paths[0]
        for last in paths: yield last

def template_artwork(path,w):
    with Image.open(path) as src:
        if src.format!='PNG' or 'A' not in src.getbands():
            raise ValueError('主水印模板必须是带透明通道的 PNG')
        im=src.convert('RGBA')
    return im.resize((w,max(1,round(w*im.height/im.width))),Image.Resampling.LANCZOS)

def artwork(t,s,w,font):
    def line(txt,n,width,space=0):
        face=ImageFont.truetype(str(root/'fonts'/n/'font.ttf') if n else font,240)
        parts=list(txt) if space else [txt]
        im=Image.new('L',(int(sum(face.getlength(v)+space for v in parts))+480,720))
        d=ImageDraw.Draw(im)
        x=240
        for v in parts:
            d.text((x,120),v,255,font=face)
            x+=face.getlength(v)+space
        if not im.getbbox(): raise ValueError('文字为空')
        im=im.crop(im.getbbox())
        return im.resize((width,max(1,round(width*im.height/im.width))),Image.Resampling.LANCZOS)
    if s=='00': return line(t,None,w)
    # Font ID and tracking at the 240 px design size. All styles are single-line.
    face,spacing={
        '01':('01',46), '02':('06',0), '03':('08',0), '04':('04',0),
        '05':('02',28), '06':('05',0), '07':('03',10), '08':('07',6),
    }[s]
    return line(t,face,w,spacing)

def mark(p,c,font,style,hdr=False,template=None):
    hdr_error=None
    if hdr and p.parent.name=='HDR' and p.parent.parent.name=='Watermarked':
        raise ValueError('跳过 HDR 输出目录')
    if p.parent.name.lower()=='watermarked': raise ValueError('跳过输出目录')
    with Image.open(p) as src:
        if src.format not in ('PNG','JPEG','WEBP') or getattr(src,'n_frames',1)!=1 or src.mode not in ('RGB','RGBA','P','L','LA'):
            raise ValueError('仅支持普通 8 位 PNG/JPEG/WebP 静态图')
        if hdr and src.format=='JPEG' and any(b'hdrgm:Version' in v or b'urn:iso:std:iso:ts:21496:-1' in v for _,v in src.applist):
            raise ValueError('检测到现有增益图，跳过以避免重复映射')
        if src.format=='PNG':
            with p.open('rb') as f:
                f.seek(24)
                if f.read(1)==b'\x10': raise ValueError('跳过 16 位图，避免降低位深')
        meta=PngImagePlugin.PngInfo()
        if src.format=='PNG' and not src.info.get('icc_profile'):
            for key,tag,fmt in [('gamma',b'gAMA','>I'),('chromaticity',b'cHRM','>8I'),('srgb',b'sRGB','>B')]:
                if key in src.info:
                    vals=src.info[key]
                    if not isinstance(vals,tuple): vals=(vals,)
                    meta.add(tag,struct.pack(fmt,*[round(v*(1 if key=='srgb' else 100000)) for v in vals]))
        im=ImageOps.exif_transpose(src).convert('RGBA' if 'A' in src.mode or 'transparency' in src.info else 'RGB')
        icc=src.info.get('icc_profile')
    if hdr:
        import hdr_export as he
        try:
            gain=he.gainmap(he.srgb(im,icc))
        except Exception as exc:
            hdr_error=str(exc)
    W,H=im.size
    t=c['text'].strip()
    if not t: raise ValueError('水印文字为空')
    r=ar.record(p,im)
    r.update(author=t,style=('template:'+template.stem if template else style),settings=c,frequency=bool(c.get('frequency')))
    if template: r['main_template']=str(template.relative_to(root))
    if r['frequency']: im=ar.frequency(im,r['id'])
    alpha=im.getchannel('A') if im.mode=='RGBA' else None
    if c.get('metadata',True):
        meta.add_itxt('Author',t)
        meta.add_itxt('WorkID',r['id'])
    def pct(k):
        v=float(c[k+'_percent'])/100
        if not 0<v<=1: raise ValueError(k)
        return v
    if template:
        # Approved template mode: exactly 20% of image width by default,
        # while center_x/center_y and smart positioning stay as before.
        w=round(W*float(c.get('main_width_percent',20))/100)
        a=float(c.get('main_opacity_percent',100))/100
        if not 0<w<=W or not 0<a<=1: raise ValueError('main_width_percent / main_opacity_percent')
    else:
        w=round(W*pct('width'))
        a=pct('opacity')
        if c.get('smart',True):
            if c.get('aspect_width',True):
                lo,hi=(15,17) if W>H else ((18,21) if W<H else (18,18))
                w=round(W*random.uniform(lo,hi)/100)
            else:
                w=round(w*random.uniform(.95,1.10))
            a=min(1,a*random.uniform(.90,1.1))
    r.update(design_version=('Template-1' if template else 'Type-2'),width_px=w)
    artwork_im=template_artwork(template,w) if template else artwork(t,style,w,font)
    h=artwork_im.height
    if w<10 or h<2: raise ValueError('图片太小')
    x=round(W*pct('center_x')-w/2)
    y=round(H*pct('center_y')-h/2)
    if min(x,y,W-x-w,H-y-h)<0: raise ValueError('水印超出画面')
    import smart
    x,y,ink=smart.position(im,c,r,x,y,w,h)
    r['ink']=ink
    if template:
        if a<1:
            artwork_im.putalpha(artwork_im.getchannel('A').point(lambda z:z*a))
        im.paste(artwork_im,(x,y),artwork_im)
        main_box=(x,y,x+w,y+h)
    else:
        mask=artwork_im
        pad=max(2,round(w*.017))
        shadow=Image.new('L',(w+2*pad,h+2*pad))
        shadow.paste(mask,(pad,pad+max(1,round(w*.004))))
        shadow=shadow.filter(ImageFilter.GaussianBlur(max(.6,w*.006))).point(lambda z:z*a*.52)
        im.paste('black' if ink=='white' else 'white',(x-pad,y-pad,x+w+pad,y+h+pad),shadow)
        im.paste(ink,(x,y,x+w,y+h),mask.point(lambda z:z*a))
        main_box=(x-pad,y-pad,x+w+pad,y+h+pad)
    r.update(center=[x+w/2,y+h/2],opacity=a)
    ar.stamp(im,c,r,main_box)
    if alpha is not None: im.putalpha(alpha)
    r['output_phash']=ar.ph(im)
    d=p.parent/'Watermarked'
    d.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=d,delete=False) as f: tmp=Path(f.name)
    try:
        im.save(tmp,format='PNG',icc_profile=icc,pnginfo=meta,compress_level=4)
        i=1
        while True:
            out=d/(p.stem[:88]+'_'+r['id']+('' if i==1 else '_'+str(i))+'.png')
            try:
                if os.name=='nt': os.rename(tmp,out)
                else: os.link(tmp,out)
                if hdr and hdr_error is None:
                    try:
                        ev=float(c.get("hdr_stops",1.25))
                        jpg=he.publish(out,he.srgb(im,icc),gain,ev)
                        r.update(hdr_path=str(jpg.absolute()),hdr_sha256=ar.digest(jpg),hdr_stops=ev)
                    except Exception as exc:
                        hdr_error=str(exc)
                try: ar.save(r,out,out)
                except Exception as e:
                    raise RuntimeError('图片已生成但归档失败 '+str(out)+' '+str(e)) from e
                if hdr_error is not None:
                    raise RuntimeError("PNG 已保留，HDR 未完成："+hdr_error)
                return out
            except FileExistsError: i+=1
    finally: tmp.unlink(missing_ok=True)

def main():
    errors=[]
    ok=0
    try:
        c=json.loads((root/'settings.json').read_text('utf-8-sig'))
        fonts=Path(os.environ['WINDIR'])/'Fonts'
        font=next(str(fonts/n) for n in ['segoeui.ttf','arial.ttf','msyh.ttc'] if (fonts/n).exists())
        choice=str(c.get("font","00")).zfill(2)
        if choice!="00": font=str(root/"fonts"/choice/"font.ttf")
        template_mode=str(c.get('main_mode','font')).lower()=='template_random'
        sequence=main_templates(c) if template_mode else styles(c)
        choice=next(sequence)
        hdr=sys.argv[1:2]==['--hdr']
        for s in sys.argv[2 if hdr else 1:]:
            try:
                if template_mode:
                    mark(Path(s),c,font,None,hdr,template=choice)
                else:
                    mark(Path(s),c,font,choice,hdr)
                choice=next(sequence)
                ok+=1
            except Exception as e: errors.append(Path(s).name+' — '+str(e))
    except Exception as e: errors.append(str(e))
    msg=f'完成 {ok} 张。输出在原图旁的 Watermarked 文件夹。' if ok else '请通过右键 → 发送到 → MJMark 选择图片。'
    if ok and hdr: msg+= '\nHDR JPEG 在 Watermarked\\HDR，PNG 为无损 SDR 存档。'
    if errors and not ok: msg='本次没有完整导出。'
    if errors: msg+=f'\n跳过或错误 {len(errors)} 项\n'+'\n'.join(errors[:5])
    ctypes.windll.user32.MessageBoxW(0,msg,'MJMark',48 if errors else 64)
if __name__=='__main__': main()
