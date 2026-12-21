import numpy as np
import cv2 as cv
import random
from PIL import ImageStat
def faces(im):
    scale=min(1,850/max(im.size))
    gray=np.asarray(im.convert('L').resize(tuple(max(1,round(i*scale)) for i in im.size)))
    detector=cv.CascadeClassifier(cv.data.haarcascades+'haarcascade_frontalface_default.xml')
    return [[int(i/scale) for i in (x,y,x+w,y+h)] for x,y,w,h in detector.detectMultiScale(gray,1.12,6,minSize=(36,36))]
def position(im,c,r,x,y,w,h):
    if not c.get('smart',True):return x,y,'white'
    r['faces']=faces(im)
    W,H=im.size
    candidates=[]
    for a,b in [(0,0)]+[(random.uniform(-.05,.05),random.uniform(-.05,.05)) for _ in range(16)]:
        X,Y=round(x+a*W),round(y+b*H)
        if min(X,Y,W-X-w,H-Y-h)<0:continue
        overlap=sum(max(0,min(X+w,u)-max(X,l))*max(0,min(Y+h,v)-max(Y,t)) for l,t,u,v in r['faces'])
        stat=ImageStat.Stat(im.crop((X,Y,X+w,Y+h)).convert('L'))
        score=overlap/(w*h)*1000+abs(stat.stddev[0]-24)+abs(a)*100+abs(b)*100+random.random()*4
        candidates.append((score,X,Y,'black' if stat.mean[0]>157 else 'white'))
    if not candidates:raise ValueError('位置超出画面')
    return min(candidates)[1:]
