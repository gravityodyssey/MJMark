import sys,os,threading,queue,tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import ImageTk
from pathlib import Path
import compare as co
mode=sys.argv[1]
win=tk.Tk();win.title('MJMark   /   '+{'case':'申诉材料','check':'图片比对','notes':'首发档案'}[mode])
win.geometry('960x720');win.minsize(700,570)
status=tk.StringVar(value='读取档案中…')
ttk.Label(win,textvariable=status).pack(pady=6)
box=tk.Listbox(win,height=5,exportselection=False);box.pack(fill='x')
bottom=ttk.Frame(win);bottom.pack(side='bottom',fill='x')
form=ttk.Frame(win);form.pack(side='bottom',fill='x');form.columnconfigure(1,weight=1)
fields={}
for i,k in enumerate(['首发链接','首发时间','MJ Job ID','创作过程摘要','疑似搬运链接','对方账号'][:4 if mode=='notes' else 6]):
    ttk.Label(form,text=k).grid(row=i,column=0,padx=8)
    fields[k]=ttk.Entry(form);fields[k].grid(row=i,column=1,sticky='ew',padx=8)
pic=tk.Label(win);pic.pack(fill='both',expand=True)
rows=[];active=None;events=queue.Queue()
def select(*_):
    global active
    if not box.curselection():return
    if active is rows[box.curselection()[0]]:return
    active=rows[box.curselection()[0]]
    r=active['r'];n=co.notes(r['id'])
    for i,(k,f) in enumerate(fields.items()):
        if i<4:f.delete(0,'end');f.insert(0,n.get(k,''))
    try:
        im=co.load(r['output'] if Path(r['output']).exists() else r['source']) if mode=='notes' else co.visual(p,active)
        im.thumbnail((920,315));pic.photo=ImageTk.PhotoImage(im);pic.configure(image=pic.photo,text='')
    except Exception as ex:pic.configure(image='',text=str(ex))
def save(report=False):
    if not active:return
    if report and mode=='check' and not form.winfo_manager():
        showform();messagebox.showinfo('核对资料','请核对链接和首发资料，再次点击生成。');return
    try:
        data={k:f.get().strip() for k,f in fields.items()}
        if report:
            warning='请确认左图与右图确实对应。报告仅供人工核对，不会提交。'
            if not active['exact'] and len(active['pairs'])<12:warning='匹配证据较弱，请先核对！'+warning
            if not messagebox.askyesno('确认所选档案',warning):return
        co.store(active['r']['id'],dict(list(data.items())[:4]))
        if report:
            dest=co.export(p,active,data);os.startfile(str(dest))
        else:messagebox.showinfo('已保存','首发资料已写入本地档案。')
    except Exception as ex:messagebox.showerror('操作失败',str(ex))
def worker():
    try:
        if mode=='notes':result=([dict(r=r) for r in co.entries()],0)
        else:result=co.search(p,events.put)
        events.put(result)
    except Exception as e:events.put(e)
def poll():
    global rows
    while not events.empty():
        v=events.get()
        if isinstance(v,Exception):status.set(str(v));return
        if isinstance(v,str):status.set(v);continue
        rows,missing=v
        if not rows:status.set('暂无档案，请先通过 MJMark 处理原图。');return
        status.set('选择档案，切换前请保存首发信息。' if mode=='notes' else f'左侧档案 / 右侧待核查图    {len(rows)} 条记录，{missing} 条参考文件不可用。排序仅供筛选，请人工核实。')
        for a in rows:
            r=a['r'];box.insert('end',r['id']+'   '+(Path(r['source']).name if mode=='notes' else co.summary(a)))
        box.selection_set(0);select();return
    win.after(100,poll)
box.bind('<<ListboxSelect>>',select)
ttk.Button(bottom,text='保存首发资料',command=save).pack(side='left',padx=10,pady=8)
if mode!='notes':
    if len(sys.argv)>3:messagebox.showwarning('提示','请一次选择一张疑似搬运图。');sys.exit()
    file=sys.argv[2] if len(sys.argv)==3 else filedialog.askopenfilename()
    if not file:sys.exit()
    p=Path(file).resolve()
    ttk.Button(bottom,text='核对并生成申诉材料',command=lambda:save(True)).pack(side='right',padx=10)
    if mode=='check':
        form.pack_forget()
        def showform():
            form.pack(side='bottom',before=pic,fill='x');expand.destroy()
        expand=ttk.Button(bottom,text='填写链接与首发资料',command=showform);expand.pack(side='right')
threading.Thread(target=worker,daemon=True).start();poll();win.mainloop()
