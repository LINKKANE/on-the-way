# 途中 · ON THE WAY

**2026 私人摄影集** — 十八座城市，一百二十七帧，六个篇章。

![《途中》分享封面](assets/images/og-cover.jpg)

> 路没有终点，只有一帧一帧的光。

## 在线访问

**https://linkkane.github.io/on-the-way/**

这是一个纯静态摄影网站：无需构建工具，打开即读。每张照片都保留原始画幅比例，章节内采用自适应「整行」排版；移动端、键盘与读屏均可完整浏览。

## 六个篇章

| 章节 | 标题 | 英文 | 影像 | 城市 |
| --- | --- | --- | --- | --- |
| 01 | 城市切片 | City Fragments | 22 | 上海 · 广州 · 柳州 · 武汉 · 济南 |
| 02 | 东瀛纪行 | Japan Notes | 28 | 东京 · 京都 · 大阪 · 奈良 · 镰仓 |
| 03 | 金陵四季 | Four Seasons in Nanjing | 29 | 南京 |
| 04 | 江南庭园 | Gardens South of the Yangtze | 13 | 扬州 · 无锡 · 苏州 · 杭州 |
| 05 | 向海而行 | To the Sea | 24 | 青岛 · 福州 · 海陵岛 |
| 06 | 花与季 | In Bloom | 11 | 花 |

整本摄影集共 127 帧，覆盖 18 座城市与 11 帧花木影像，按篇章与旅途顺序重新编排，而非按城市归档。照片中的拍摄地为原始标注。

## 站点内容

- **封面** — 东京红色建筑框出的晴空塔，原片《东京 (9).jpg》
- **序** — 关于这趟 2026 年的行走、为什么是 127 帧，以及书名的由来
- **六个章节** — 每章一篇短文、一条城市路径、完整的原始画幅影像
- **朱红间奏** — “我们以为自己在赶路，后来才明白，是在收集光。”
- **影像索引** — 127 格总览，可按 18 座城市与“花”筛选，也可逐格进入大图
- **关于与版本记录** — 书名、摄影、年份、形式、配乐、制作说明

### 交互

- 整行自适应画廊（保留原始比例，不裁切章节照片）
- 首页封面缓慢推近
- 桌面端右侧章节导航，滚动位置自动高亮
- 移动端全屏目录
- 索引按地点筛选
- 灯箱：上一张 / 下一张、键盘方向键、Esc 关闭、触屏左右滑动、相邻图片预加载、焦点管理
- 尊重 `prefers-reduced-motion` 设置
- 页面进度条与回到顶部
- 分享卡片（Open Graph / Twitter Card）、站点地图、robots.txt
- 原创配乐《微光 / A LITTLE LIGHT》循环播放；页首按钮与左下角提示均可开启、暂停，选择会记住

## 配乐

《微光 / A LITTLE LIGHT》是为这本摄影集制作的原创氛围配乐：96 秒、80 BPM、D 大调，钢琴、柔和铺底与稀疏钟音。全曲按循环长度作曲，四段和声循环，尾音回到开头时不会出现静音或淡出。它由 `tools/generate_music.py` 合成，以约 1.6 MB 的 MP3 随站点发布，不依赖外链或第三方音乐服务。

播放使用 Web Audio API：浏览器先把 MP3 解码成精确的 96 秒缓冲区，再由循环缓冲区无缝衔接，因此 MP3 的帧填充不会进入重复段。暂停时会先淡出再挂起音频上下文，继续时从原位置恢复。

浏览器的声音自动播放策略要求站点在无交互时保持安静。因此页面加载后会先尝试播放；若被拦截，左下角会出现一张小提示卡，第一次点击、触摸或按键也会开始播放。页首的「配乐」按钮可随时暂停/继续，暂停后浏览器会记住这个选择，下次访问不会自动播放。页首图标与提示卡只在播放时显示律动状态。

这套机制在桌面与移动端都适用；配乐信息也写入 Media Session 元数据，在支持的浏览器中，系统媒体面板可以显示曲名与摄影集名称。

## 本地预览

在这个目录运行任意静态服务器即可：

```powershell
python -m http.server 8080
```

然后打开 `http://127.0.0.1:8080/`。

> 直接双击 `index.html` 通常也能工作，但浏览器对 `file://` 的字体加载和路径解析更严格；本地预览建议使用上面的静态服务器。

## 目录结构

```text
.
├─ index.html                  # 完整预渲染页面（无运行时框架）
├─ data/
│  └─ photos.js                # 灯箱与筛选使用的 127 条影像元数据
├─ assets/
│  ├─ css/style.css            # 版式、封面、画廊、灯箱、配乐控件、响应式
│  ├─ js/app.js                # 整行排版、筛选、灯箱、目录、滚动导航
│  ├─ js/audio.js              # 配乐：自动播放尝试、回落提示、首次交互启动、记忆偏好
│  ├─ audio/
│  │  └─ a-little-light.mp3    # 原创配乐《微光》（96 秒循环）
│  ├─ fonts/                   # 自托管字体子集（OFL）与许可文本
│  └─ images/
│     ├─ thumb/001.webp …      # 长边 ≤ 1200，书籍画廊使用
│     ├─ full/001.webp …       # 长边 ≤ 2200，灯箱使用
│     ├─ hero/                 # 封面三档响应式尺寸
│     ├─ og-cover.jpg          # 1200×630 分享卡片
│     ├─ grain.png             # 纸面颗粒
│     └─ apple-touch-icon.png
├─ tools/
│  ├─ curation.json            # 标题、城市、章节、影像顺序
│  ├─ photos_raw.json          # 原始文件清单（文件名 / 尺寸 / EXIF 日期）
│  ├─ image_manifest.json      # 影像是如何生成的
│  ├─ build_images.py          # 生成 WebP 轻量版、封面与分享卡片
│  ├─ build_site.py            # 生成 index.html、data/photos.js、sitemap 等
│  ├─ generate_music.py        # 合成并编码原创配乐《微光》
│  ├─ download_fonts.py        # 按页面用字收集中文子集并下载 OFL 字体
│  └─ make_brand_assets.py     # 生成颗粒、favicon、Apple 图标
├─ .nojekyll
├─ robots.txt
└─ sitemap.xml
```

原始高分辨率照片不随仓库提交；仓库只包含用于网页展示的压缩版本（共约 85 MB）。这也让公开站点不必分发原片。

## 重新生成（维护用）

依赖 Python 3.11+ 与 Pillow：

```powershell
pip install pillow
python tools/build_images.py   # 可选：重新生成全部影像轻量版
python tools/build_site.py     # 重新生成 HTML / 数据 / sitemap
```

`build_images.py` 默认从 `~/Desktop/画册 1` 读取原片，也可以指定：

```powershell
$env:PHOTOBOOK_SOURCE = "D:\photos\画册 1"
python tools/build_images.py
```

`build_images.py` 生成完整的 `image_manifest.json`，`build_site.py` 随后会输出预渲染页面。若只改文案、章节或标题，修改 `tools/curation.json` 后运行 `build_site.py` 即可，无需重做图片。

字体子集可以在站点文案稳定后重新生成：

```powershell
python tools/download_fonts.py
```

配乐重新生成需要 `numpy` 与 `soundfile`：

```powershell
pip install numpy soundfile
python tools/generate_music.py
python tools/build_site.py
```

配乐脚本使用固定随机种子，因此可以逐样本复现；输出是 44.1 kHz 立体声 MP3，时长 96 秒。

## 部署到 GitHub Pages

站点位于仓库根目录，直接发布 `main` 分支即可：

1. 将本目录推送到 GitHub 仓库 `LINKKANE/on-the-way`
2. 打开 **Settings → Pages**
3. Source 选择 **Deploy from a branch**，分支 `main`，目录 `/ (root)`
4. 保存并等待 Actions 完成
5. 访问 `https://linkkane.github.io/on-the-way/`

仓库中的 `.nojekyll` 会让 Pages 原样提供下划线开头的文件，避免 Jekyll 预处理。

## 字体与许可

- **Noto Serif SC** — 中文标题与正文，SIL Open Font License 1.1
- **Cormorant Garamond** — 西文标题与引文，SIL Open Font License 1.1
- **Manrope** — 数字与界面标签，SIL Open Font License 1.1
- 字体文件均为按本站用字生成的轻量静态子集，自托管于 `assets/fonts/`；许可文本位于 `assets/fonts/licenses/`。

## 版权

摄影作品 © 2026 LINKKANE. All rights reserved.

本仓库中的图片、版式、文字与原创配乐《微光》用于展示作者本人 2026 年摄影作品。图片、摄影集文案与配乐全部权利归作者所有，转载、复制、二次发布或商业使用前请先取得作者许可。字体遵循各自的 OFL 许可；代码可自由用于个人学习与参考。
