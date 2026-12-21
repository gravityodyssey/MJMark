from pathlib import Path
import json,sys
dst=Path(sys.argv[1])/'settings.json'
src=dst if dst.exists() else Path(__file__).with_name('settings.json')
cfg=json.loads(src.read_text(encoding='utf-8-sig'))
cfg.setdefault('hdr_stops',1.25)
cfg.setdefault('smart',True)
cfg.setdefault('aspect_width',True)
cfg.setdefault('style','random')
for key in ('micro','orbit','metadata'): cfg.setdefault(key,True)
cfg.setdefault('micro_percent',14)
cfg.setdefault('orbit_percent',14)
cfg.setdefault('frequency',False)
cfg.setdefault('pool',[f'{i:02}' for i in range(1,9)])
if cfg.get("text")=="@gravityodyssey": cfg["text"]="@Gravityodyssey"
tmp=dst.with_suffix('.62.tmp')
tmp.write_text(json.dumps(cfg,ensure_ascii=False,indent=2),encoding='utf-8')
tmp.replace(dst)
