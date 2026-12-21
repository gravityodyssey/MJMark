import tkinter as tk
from tkinter import filedialog,messagebox
from PIL import ImageTk
from archive import *
win=tk.Tk()
win.title('MJMark   /   本地作品档案')
win.geometry('1020x760')
bar=tk.Frame(win);bar.pack(fill='x')
q=tk.Entry(bar,width=32);q.pack(side='left')
listing=tk.Listbox(win,height=7,exportselection=False);listing.pack(fill='x')
canvas=tk.Label(win);canvas.pack()
info=tk.Text(win,height=13,wrap='char');info.pack(fill='both',expand=True)
def show(*_):
    if not listing.curselection(): return
    r=rows[listing.curselection()[0]]
    info.delete('1.0','end')
    info.insert('end',json.dumps(r,ensure_ascii=False,indent=2))
    canvas.configure(image='',text='成品已移动或无法读取，坐标见下方 marks')
    try:
        with Image.open(r['output']) as src:
            src.thumbnail((930,365))
            im=src.convert('RGB')
        pen=ImageDraw.Draw(im)
        for i,m in enumerate(r['marks']):
            x,y,u,v=[round(z*im.size[j%2]/r['size'][j%2]) for j,z in enumerate(m['box'])]
            pen.rectangle((x-2,y-2,u+2,v+2),outline='yellow' if i else 'cyan',width=2)
            pen.text((x,y-16),str(i),fill='yellow')
        canvas.photo=ImageTk.PhotoImage(im)
        canvas.configure(image=canvas.photo,text='')
    except OSError: pass
def load(*_,match=None):
    global rows
    con=db()
    try: rows=[json.loads(v) for v, in con.execute('SELECT data FROM works ORDER BY rowid DESC')]
    finally: con.close()
    if match:
        try:
            with Image.open(match) as img: h=int(ph(ImageOps.exif_transpose(img)),16)
            sha=digest(match)
        except Exception as e: return messagebox.showerror('读取失败',str(e))
        def distance(r): return min((h^int(r[k],16)).bit_count() for k in ['source_phash','output_phash'])
        for r in rows:
            r['distance']=distance(r)
            r['exact']=sha in (r['output_sha256'],r['source_sha256'],r.get('hdr_sha256'))
        rows.sort(key=lambda r:(not r['exact'],r['distance']))
    else: rows=[r for r in rows if q.get().lower() in (r['id']+r['source']+r['output']).lower()]
    listing.delete(0,'end');canvas.configure(image='',text='暂无记录');info.delete('1.0','end')
    for r in rows:
        label=('文件完全一致  ' if r['exact'] else '距离 %02d  '%r['distance']) if match else ''
        listing.insert('end',label+r['id']+'   '+r['time']+'   '+r['style']+'   '+Path(r['source']).name)
    if rows: listing.selection_set(0);show()
def current():
    if listing.curselection(): return rows[listing.curselection()[0]]
def export():
    r=current()
    if r:
        p=filedialog.asksaveasfilename(initialfile=r['id']+'.json',defaultextension='.json')
        if p: Path(p).write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
def check():
    r=current()
    if not r or not r['frequency']: return messagebox.showinfo('提示','此记录未开启频域实验')
    f=filedialog.askopenfilename()
    if not f:return
    try:
        with Image.open(f) as src:
            im=ImageOps.exif_transpose(src).convert('RGB')
            if list(im.size)!=r['size']: raise ValueError('需保持原尺寸与对齐')
            messagebox.showinfo('实验相关性','%.3f，数值仅供对比，不能独立证明来源'%frequency(im,r['id'],True))
    except Exception as e: messagebox.showerror('错误',str(e))
for title,cmd in [('编号或文件名查询',load),('选图查相似',lambda:load(match=filedialog.askopenfilename())),('导出记录',export),('频域检测',check)]:
    tk.Button(bar,text=title,command=cmd).pack(side='left')
listing.bind('<<ListboxSelect>>',show);q.bind('<Return>',load)
load();win.mainloop()
