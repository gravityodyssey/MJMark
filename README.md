# MJMark Studio HDR

Windows 右键批量水印、HDR JPEG 导出与本地图片比对工具。

MJMark Studio Type HDR   |   Windows
解压整个文件夹并运行 Install.cmd。建议先关闭旧程序，备份 %LOCALAPPDATA%\MJMark 内的 settings.json 与 archive.sqlite。
选中普通 SDR 原图 → 右键 → 显示更多选项 → 发送到
MJMark 保留原来无损 PNG 工作流。
MJMark - HDR 同一次加印输出两份。Watermarked 里是无损 SDR PNG，Watermarked\HDR 里的 _HDR.jpg 用于手机或小红书试发。两份共用一个编号，归档记录含两份 SHA-256。使用原文件传输，避免聊天软件压缩、截图、重新存图或二次编辑。首次可用仅自己可见的笔记比对本地相册和发布后的效果。小红书可能转码，不承诺触发 HDR。
支持 8 位常规 SDR JPEG、WebP、PNG。透明像素无法直接保存到 JPEG，含透明像素时只输出 PNG。非标准 ICC 可能无法转换。不要输入原生 HDR、PQ、HLG、RAW、16 位图或已有水印的图。
HDR 文件采用 JPEG 质量 98、4:4:4、sRGB 底图及半尺寸灰度增益图，含 MPF、ISO 21496-1 和 Ultra HDR XMP 信息。HDR 文件有损，广色域会映射到 sRGB 底图，PNG 保留原 ICC。未标记输入按 sRGB 处理。增益从未加印原图的线性亮度计算，低于 0.26 不增加亮度，以上平滑增强，避免白色文字单独发光。低调画面可能变化很小。已过曝区域无法恢复纹理。
%LOCALAPPDATA%\MJMark\settings.json 的 hdr_stops 为峰值增益档数，默认 1.25，范围 0.25 至 2，建议人像 0.75–1.0、夜景 1.25–1.5。显示效果受屏幕余量和应用支持影响。
 
MJMark Studio Type  •  Windows 版
安装前关闭旧程序，建议备份 %LOCALAPPDATA%\MJMark 下的 archive.sqlite 和 settings.json。解压整个包，双击 Install.cmd。安装与升级均需联网安装 OpenCV 4.x、NumPy、Pillow，沿用 Python 3.12，需含 Tcl/Tk。旧版设置和档案保留。完成后处理在本地进行。
 
1. 右键 → 显示更多选项 → 发送到 → MJMark，批量标记并自动入库。smart 默认 true，围绕原位置水平及垂直各浮动最多 5 个百分点，横图宽 15%–17%、竖图宽 18%–21%、方图 18%、不透明度乘 0.90–1.10，自动选择黑白。正脸检测可能漏检或误检，尤其是动漫、侧脸，候选区域全部重叠时无法完全避让。若需要精确固定位置、宽度和透明度，设置 smart 为 false，恢复原版白字。
2. 发布后双击 Notes.cmd，选中对应编号，填写首发链接、时间、MJ Job ID、过程摘要，点保存。它们由你填写，未接入 MJ 或平台账号。请另存生成历史、首发及账号截图。
3. 选一张待查图片 → 发送到 → MJMark - Verify。逐条扫描，图库大时需等待。程序会校验本地文件与档案中的摘要，原图匹配不足时尝试成品。原图与成品均移动或改变时只能参考已有摘要，恢复到原路径才能绘图。
4. 发送到 → MJMark - Report。选中正确档案后核对首发资料，填对方链接和账号。确认后在待查图片旁生成独立文件夹，包含 compare.png、report.html、申诉草稿和检查清单。保持 PNG 与 HTML 同目录。需单文件时在浏览器打印为 PDF。报告不自动上传，不公开隐藏坐标，仍需自查手填隐私与权利依据。
5. 左图为库内图片，右图为待查图，镜像匹配会在报告注明。最多显示 20 组连线。以 SHA-256 完全一致优先，其次按 SIFT + RANSAC 几何匹配点数、感知距离排序。无论有无关联都列候选。重复纹理、同一模板或相似角色可能误匹配，纯色、低纹理、重绘可能漏检。结果不能证明复制方向、首发时间或权属。只查本地档案，不搜索网络。
 
原有功能
旧小写账号自动改为 @Gravityodyssey。
选中一批图片 → 右键 → 显示更多选项 → 发送到 → MJMark。无损 PNG 输出到各自原图旁的 Watermarked 子目录。原图保留。适用普通 8 位 JPEG、PNG、WebP 静态图，保留 ICC，不复制全部元数据。
每次调用单独洗牌，抽完一轮再洗牌，轮次交界避免重复。单独多次发送可能抽到同款。
Win+R 输入 %LOCALAPPDATA%\MJMark 后用记事本打开 settings.json。保存即生效。
"style": "random" 随机，pool 为参与抽取的编号，例如 ["02","03","06","07"]。指定单款时将 random 改成两位编号。
00 原纯文字模式（仅此模式使用 font 字体编号）
所有主水印仅显示单行署名，无副标题。
01 Jost 宽字距  02 杂志斜体  03 手写签名  04 DM Mono 等宽
05 DM Sans 宽字距  06 Bodoni Moda 纯衬线  07 Barlow Condensed 窄体  08 Lora 斜体
smart 与 aspect_width 都开启时按画幅决定宽度，覆盖 width_percent。关闭 aspect_width 恢复旧版宽度浮动。关闭 smart 时固定使用 width_percent，默认 18。center_x_percent 和 center_y_percent 为整体中心坐标，默认 50、62。opacity_percent 为不透明度，默认 30。

【本地档案版】
升级保留已有 style 设置。新装为随机。默认每次输出分配一个新编号 GO-日期-10位代码，重复处理同一原图会创建不同记录。
每张图除主水印外，尝试增加 3 个含账号和编号尾码的微型署名、2 个 GO 轨道图案。按区域与纹理选点，智能模式避让已检测到的正脸。小图、透明图、空间不足时可能减量。实际位置以档案为准。微标会受缩放、截图、平台压缩影响。
settings.json 中 micro、orbit、metadata 可分别设为 false 关闭微型文字、星轨和 PNG 作者及编号信息。micro_percent、orbit_percent 默认 14。元数据不含本地路径，平台可能清除。
双击解压包中的 Archive.cmd 打开档案，或 Win+R 打开 %LOCALAPPDATA%\MJMark 后双击 Archive.cmd。需要 Python 3.12 的 Tcl/Tk 组件。查询支持编号片段和文件名。青框为主水印，黄框为微标。成品移动后预览失效，记录仍在。marks 的 box 是以成品左上角为原点的像素框，依次为左、上、右、下。
选图查相似会对比库中原图与成品。SHA-256 相同优先，其他按 64 位感知哈希距离由小到大排列，即使没有相关图片也会列出结果。裁切会影响排序，需人工核对。导出 JSON 含本地路径和全部微标位置，公开前请脱敏。
档案仅在本机 %LOCALAPPDATA%\MJMark\archive.sqlite，关闭程序后定期备份。图片另存，数据库不含图片副本。档案可编辑，时间来自电脑，无法独立证明首发或权属。保留原始生成记录和首发凭证。
【可选频域实验】
默认关闭。若要试用，在 CMD 运行以下命令安装额外依赖，再把 frequency 改为 true。
"%LOCALAPPDATA%\MJMark\env\Scripts\python.exe" -m pip install numpy
仅 RGB 图，至少 2048 个完整 8×8 块。会改变水印框外的像素。按编号在随机块加入弱 DCT 信号。在档案选中该条，点频域检测，分别选择原图与同尺寸成品对比相关值。无通用阈值，不可盲提取编号，不保证抗压缩或截图。日常建议保持关闭。

## Liquid-glass text watermark (2026-12-24)

Finalized style: American-comic movie-title lettering, full name
`GRAVITYODYSSEY`, liquid-glass hollow letters with burnt-orange outline,
white specular highlight edge and chromatic dispersion, interior fully
transparent, no background plate.

- Template (user-approved version): `assets/liquid-glass-gravityodyssey.png`
- Hi-res variant: `assets/liquid-glass-gravityodyssey-hires.png`
- Locked size: 20% of image width, at the original main-mark position.
- Interior must stay truly hollow; any fill or stripe residue reads as a
  dirty cutout. Edges clean, counters (R/A/O/D) complete.
- Main watermark randomly alternates between the brackets outline version
  (`assets/gravityodyssey-main.png`) and the plain outline version
  (`assets/gravityodyssey-outline.png`), 20% of image width.
- This is implemented by `main_mode: "template_random"` in `settings.json`.
  Position still follows the original `center_x_percent` /
  `center_y_percent` anchor and smart-position logic. Set
  `main_mode` to `"font"` to return to the numbered font styles.
