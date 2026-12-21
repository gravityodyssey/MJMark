from pathlib import Path
import archive as ar
import cv2 as cv
import numpy as np
from PIL import Image,ImageOps,ImageDraw
import json,html,os,tempfile
from datetime import datetime

def load(p):
    with Image.open(p) as f:
        a=ImageOps.exif_transpose(f)
        a.thumbnail((1280,1280))
        return a.convert('RGB')

def features(im):
    k,d=cv.SIFT_create(nfeatures=1600).detectAndCompute(np.asarray(im.convert('L')),None)
    return np.float32([v.pt for v in k]),d

def match(ref,q):
    x,d=ref;y,e=q
    if min(len(x),len(y))<8:return []
    pairs=cv.BFMatcher(cv.NORM_L2).knnMatch(d,e,k=2)
    pairs=sorted([a for a,b in pairs if a.distance<.73*b.distance],key=lambda a:a.distance)
    keep={m.trainIdx:m.queryIdx for m in reversed(pairs)}
    if len(keep)<8:return []
    a=x[list(keep.values())];b=y[list(keep)]
    matrix,mask=cv.estimateAffinePartial2D(a,b,method=cv.RANSAC,ransacReprojThreshold=4)
    if matrix is None:return []
    valid=mask.ravel().astype(bool)
    if valid.sum()<8 or valid.mean()<.25:return []
    if min(cv.contourArea(cv.convexHull(v[valid])) for v in (a,b))<900:return []
    return list(zip(a[valid],b[valid]))

def entries():
    con=ar.db()
    try:return [json.loads(s) for s, in con.execute('select data from works order by rowid desc')]
    finally:con.close()

def search(p,progress=lambda x:None):
    query=load(p);sha=ar.digest(p)
    with Image.open(p) as f: h=int(ar.ph(ImageOps.exif_transpose(f)),16)
    qs=[features(query),features(ImageOps.mirror(query))]
    results=[]; missing=0
    records=entries()
    for i,r in enumerate(records):
        progress(f'比对 {i+1} / {len(records)}')
        exact=sha in [r['source_sha256'],r['output_sha256'],r.get('hdr_sha256')]
        dist=min((h^int(r[k+'_phash'],16)).bit_count() for k in ('source','output'))
        best=None
        for k in ('source','output'):
            path=Path(r[k])
            try:
                if not path.is_file() or ar.digest(path)!=r[k+'_sha256']:continue
                im=load(path)
                ft=features(im)
                for flip,q in enumerate(qs):
                    pairs=match(ft,q)
                    if best is None or len(pairs)>len(best['pairs']):
                        best=dict(pairs=pairs,flip=flip,kind=k)
                if len(best['pairs'])>=25:break
            except (OSError,cv.error):continue
        if best is None:
            missing+=1
            best=dict(pairs=[],flip=0,kind=None)
        results.append(dict(r=r,exact=exact,dist=dist,sha=sha,**best))
    results.sort(key=lambda a:(not a['exact'],-len(a['pairs']),a['dist']))
    return results,missing

def visual(p,a):
    r=a['r'];k=a['kind']
    if not k:raise ValueError('原图与成品均缺失或已改变，无法绘制比对图')
    if ar.digest(p)!=a['sha'] or ar.digest(r[k])!=r[k+'_sha256']:raise ValueError('文件发生变化，请重新比对')
    left,right=load(r[k]),load(p)
    if a['flip']:right=ImageOps.mirror(right)
    w=left.width+right.width+36
    view=Image.new('RGB',(w,max(left.height,right.height)),(20,23,26))
    view.paste(left);view.paste(right,(left.width+36,0))
    draw=ImageDraw.Draw(view,'RGBA')
    matches=a['pairs']
    for j,(x,y) in enumerate(matches[::max(1,(len(matches)+19)//20)]):
        col=[(255,202,69),(73,239,212),(254,129,143)][j%3]
        b=(y[0]+left.width+36,y[1])
        draw.line([tuple(x),b],fill=col+(155,),width=2)
        for u,v in (x,b):draw.ellipse((u-5,v-5,u+5,v+5),fill=col,outline='black')
    return view

def summary(a):
    return ('文件字节一致' if a['exact'] else '文件字节不同')+f" · 几何匹配点 {len(a['pairs'])} · 感知距离 {a['dist']}/64"+(' · 右图已水平翻转' if a['flip'] else '')

def notes(uid):
    con=ar.db()
    try:
        con.execute('create table if not exists notes(id text primary key,data text)')
        row=con.execute('select data from notes where id=?',(uid,)).fetchone()
        return json.loads(row[0]) if row else {}
    finally:con.close()

def store(uid,data):
    con=ar.db()
    try:
        with con:
            con.execute('create table if not exists notes(id text primary key,data text)')
            con.execute('insert or replace into notes values(?,?)',(uid,json.dumps(data,ensure_ascii=False)))
    finally:con.close()

def export(p,a,data):
    r=a['r'];uid=r['id']
    img=visual(p,a)
    now=datetime.now().astimezone().isoformat(timespec='seconds')
    out=Path(tempfile.mkdtemp(prefix='MJMark-'+uid+'-',dir=p.parent))
    img.save(out/'compare.png')
    origin=data.get('首发链接') or '【补首发链接】'
    when=data.get('首发时间') or '【补首发时间】'
    target=data.get('疑似搬运链接') or '【补对方链接】'
    draft=f"请核查疑似未经许可转载。我在{when}发布了这组 AI 辅助创作图片。我的发布链接为{origin}。待核查内容为{target}。请结合首发记录、账号归属、创作过程和图片对比材料核实来源，按平台规则处理。"
    (out/'申诉草稿.txt').write_text(draft,encoding='utf-8-sig')
    fields={'档案编号':uid,'署名':r['author'],'本地处理时间（非首发证明）':r['time'],'比对时间':now,**data,'左图':'存档原图' if a['kind']=='source' else '存档水印成品','右图':'待核查图片'+('（为比对已水平翻转）' if a['flip'] else ''),'原图 SHA-256':r['source_sha256'],'PNG SHA-256':r['output_sha256'],'HDR SHA-256':r.get('hdr_sha256','未生成'),'待核查 SHA-256':a['sha']}
    rows=''.join('<tr><th>'+html.escape(k)+'</th><td>'+html.escape(v or '未填写')+'</td></tr>' for k,v in fields.items())
    body='<meta charset="utf-8"><title>MJMark 图片比对</title><style>body{max-width:1020px;margin:32px auto;font:16px/1.6 sans-serif;color:#162d36}img{width:100%;max-height:62vh;object-fit:contain}table{width:100%;table-layout:fixed;border-collapse:collapse}td,th{text-align:left;padding:8px;border-bottom:1px solid #ddd;overflow-wrap:anywhere;white-space:pre-wrap}th{width:24%}</style><h1>图片来源比对记录</h1><p>'+summary(a)+'</p><img src="compare.png"><p>左侧为档案参考，右侧为待核查图片。连线展示最多 20 组 SIFT 特征对应点，经 RANSAC 相似变换筛选。距离越低，整体结构越接近。无连线表示未取得足够匹配。相似不能单独证明发布时间、复制方向或权属。</p><table>'+rows+'</table>'
    (out/'report.html').write_text(body,encoding='utf8')
    (out/'提交前检查.txt').write_text('请核实文案、填写缺失项，按平台字数调整。另附本人账号归属、首发页和对方作品页完整截图、创作流程及授权材料。报告不会自动提交。对外发送前检查填写内容。浏览器打开 report.html 可打印为 PDF。',encoding='utf-8-sig')
    return out
