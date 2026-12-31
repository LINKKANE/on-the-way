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
- **关于与版本记录** — 书名、摄影、年份、形式、制作说明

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
│  ├─ css/style.css            # 版式、封面、画廊、灯箱、响应式
│  ├─ js/app.js                # 整行排版、筛选、灯箱、目录、滚动导航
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

本仓库中的图片、版式与文字用于展示作者本人 2026 年摄影作品。图片与摄影集文案全部权利归作者所有，转载、复制、二次发布或商业使用前请先取得作者许可。字体遵循各自的 OFL 许可；代码可自由用于个人学习与参考。
