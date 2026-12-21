"""JPEG gain-map export. SDR rendering remains independent of the HDR path."""
from io import BytesIO
from struct import pack
from PIL import Image,ImageCms
import numpy as np
import os,tempfile
from pathlib import Path

def segment(marker,payload):
    return bytes((255,marker))+pack('>H',len(payload)+2)+payload

def iso(metadata=b''):
    return segment(226,b'urn:iso:std:iso:ts:21496:-1\0'+bytes(4)+metadata)

def xmp(attributes='',content=''):
    xml=('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
         '<rdf:Description rdf:about="" xmlns:hdrgm="http://ns.adobe.com/hdr-gain-map/1.0/" hdrgm:Version="1.0" '
         +attributes+'>'+content+'</rdf:Description></rdf:RDF></x:xmpmeta>')
    return segment(225,b'http://ns.adobe.com/xap/1.0/\0'+xml.encode())

def mpf(size,aux,offset):
    data=b'MPF\0MM\0*'+pack('>IH',8,3)+pack('>HHI4s',0xb000,7,4,b'0100')
    data+=pack('>HHIIHHIII',0xb001,4,1,2,0xb002,7,32,50,0)
    data+=pack('>IIIHHIIIHH',0x30000,size,0,0,0,0,aux,offset,0,0)
    return segment(226,data)

def jpeg(im,**kw):
    buf=BytesIO()
    im.save(buf,'JPEG',**kw)
    return buf.getvalue()

def srgb(im,icc):
    if im.mode=='RGBA' and im.getchannel('A').getextrema()[0]!=255:
        raise ValueError('透明图仅保留 PNG，请先合成底色')
    im=im.convert('RGB')
    if icc:
        im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(BytesIO(icc)),ImageCms.createProfile('sRGB'),outputMode='RGB')
    return im

def gainmap(im):
    # Derive the light field before adding the signature. No extra boost for white letters.
    lut=np.arange(256,dtype=np.float32)/255
    lut=np.where(lut<=.04045,lut/12.92,((lut+.055)/1.055)**2.4)
    g=Image.new('L',im.size)
    for y in range(0,im.height,256):
        rgb=lut[np.asarray(im.crop((0,y,im.width,min(im.height,y+256))))]
        lum=rgb[:,:,0]*.2126+rgb[:,:,1]*.7152+rgb[:,:,2]*.0722
        v=np.clip((lum-.26)/.74,0,1)
        v=v*v*(3-2*v)
        g.paste(Image.fromarray(np.rint(255*v).astype('uint8')),(0,y))
    return g.resize(((im.width+1)//2,(im.height+1)//2),Image.Resampling.BOX)

def encode(rgb,g,ev):
    n=round(float(ev)*1000)
    if not 250<=n<=2000:raise ValueError('hdr_stops 范围 0.25–2')
    v=n/1000
    attr=(f'hdrgm:GainMapMin="0" hdrgm:GainMapMax="{v}" hdrgm:Gamma="1" hdrgm:OffsetSDR="0" hdrgm:OffsetHDR="0" '
          f'hdrgm:HDRCapacityMin="0" hdrgm:HDRCapacityMax="{v}" hdrgm:BaseRenditionIsHDR="False"')
    aux=b'\xff\xd8'+xmp(attr)+iso(pack('>B14I',64,0,1,n,1000,0,1,n,1000,1,1,0,1,0,1))+jpeg(g,quality=96)[2:]
    directory=('<Container:Directory><rdf:Seq>'
               '<rdf:li rdf:parseType="Resource"><Container:Item Item:Semantic="Primary" Item:Mime="image/jpeg"/></rdf:li>'
               f'<rdf:li rdf:parseType="Resource"><Container:Item Item:Semantic="GainMap" Item:Mime="image/jpeg" Item:Length="{len(aux)}"/></rdf:li>'
               '</rdf:Seq></Container:Directory>')
    head=b'\xff\xd8'+xmp('xmlns:Container="http://ns.google.com/photos/1.0/container/" xmlns:Item="http://ns.google.com/photos/1.0/container/item/"',directory)+iso()
    body=jpeg(rgb,quality=98,subsampling=0,icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())[2:]
    size=len(head)+90+len(body)
    result=head+mpf(size,len(aux),size-len(head)-8)+body+aux
    with Image.open(BytesIO(result)) as check:
        if check.size!=rgb.size or check._getmp()[45057]!=2:raise ValueError('JPEG 主图校验失败')
        check.load()
    with Image.open(BytesIO(result[size:])) as check:
        check.load()
        if check.size!=g.size:raise ValueError('增益图校验失败')
    return result

def publish(out,rgb,g,ev):
    path=out.parent/'HDR'
    path.mkdir(exist_ok=True)
    target=path/(out.stem+'_HDR.jpg')
    blob=encode(rgb,g,ev)
    with tempfile.NamedTemporaryFile(dir=path,delete=False) as f:tmp=Path(f.name)
    try:
        tmp.write_bytes(blob)
        if os.name=='nt':os.rename(tmp,target)
        else:os.link(tmp,target)
    finally:tmp.unlink(missing_ok=True)
    return target
