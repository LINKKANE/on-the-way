"""Generate the static pages for 《途中 / ON THE WAY》.

Usage:
    python tools/build_site.py
"""
from __future__ import annotations

import html
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
ORDINALS = ["ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX"]


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def main() -> int:
    curation = json.loads((TOOLS / "curation.json").read_text(encoding="utf-8"))
    manifest = json.loads((TOOLS / "image_manifest.json").read_text(encoding="utf-8"))
    meta = curation["meta"]
    chapters = curation["chapters"]
    city_meta = curation["city_meta"]
    image_by_id = {int(p["id"]): p for p in manifest["photos"]}

    # ----- Build the canonical, chapter-ordered photo list -----------------
    photos = []
    chapter_map = {}
    for ch_index, ch in enumerate(chapters, 1):
        chapter_map[ch_index] = {**ch, "index": ch_index, "photos": []}
    for index, raw_photo in enumerate(curation["photos"], 1):
        pid = f"{index:03d}"
        img = image_by_id[index]
        ch = chapter_map[int(raw_photo["chapter"])]
        city = raw_photo["city"]
        photo = {
            "id": pid,
            "title": raw_photo["title"],
            "city": city,
            "city_en": city_meta[city]["en"],
            "country": city_meta[city]["country"],
            "chapter": ch["index"],
            "chapter_no": ch["number"],
            "chapter_title": ch["title"],
            "chapter_title_en": ch["title_en"],
            "chapter_color": ch["color"],
            "thumb": f"assets/images/thumb/{pid}.webp",
            "full": f"assets/images/full/{pid}.webp",
            "w": img["thumb"]["w"],
            "h": img["thumb"]["h"],
            "full_w": img["full"]["w"],
            "full_h": img["full"]["h"],
            "color": img["color"],
            "alt": f"{city}，{raw_photo['title']}",
            "ratio": round(img["thumb"]["w"] / img["thumb"]["h"], 6),
        }
        photos.append(photo)
        ch["photos"].append(photo)

    if len(photos) != 127:
        raise SystemExit(f"Expected 127 photos, found {len(photos)}")
    for ch in chapter_map.values():
        if not ch["photos"]:
            raise SystemExit(f"Empty chapter: {ch['title']}")

    chapter_counts = {ch["index"]: len(ch["photos"]) for ch in chapter_map.values()}
    city_counts = Counter(p["city"] for p in photos)
    city_order = []
    for ch in chapters:
        for city in ch["cities"]:
            if city not in city_order:
                city_order.append(city)
    extra_cities = [c for c in city_counts if c not in city_order]
    city_order.extend(extra_cities)

    total_photos = len(photos)
    total_cities = sum(1 for c in city_order if c != "花")
    total_chapters = len(chapter_map)
    year = meta["year"]
    author = meta["author"]
    site_url = meta["site_url"]
    hero = manifest["hero"]

    # ----- Shared fragments -------------------------------------------------
    def chapter_card(photo: dict, eager: bool = False) -> str:
        loading = 'loading="eager"' if eager else 'loading="lazy"'
        label = f"查看第 {photo['id']} 帧：{photo['title']}，{photo['city']}"
        return f'''<a class="photo-card" href="{photo['full']}" data-photo="{photo['id']}" data-ratio="{photo['ratio']}" aria-label="{esc(label)}">
  <figure>
    <div class="media" style="--ph:{photo['color']}">
      <img src="{photo['thumb']}" width="{photo['w']}" height="{photo['h']}" alt="{esc(photo['alt'])}" {loading} decoding="async">
      <span class="media-hint" aria-hidden="true">VIEW <i>↗</i></span>
    </div>
    <figcaption class="photo-caption">
      <span class="cap-main"><span class="cap-id">{photo['id']}</span><span class="cap-title">{esc(photo['title'])}</span></span>
      <span class="cap-city">{esc(photo['city'])}<small>{esc(photo['city_en'])}</small></span>
    </figcaption>
  </figure>
</a>'''

    def index_tile(photo: dict) -> str:
        return f'''<a class="index-tile" href="{photo['full']}" data-photo="{photo['id']}" data-city="{esc(photo['city'])}" aria-label="查看第 {photo['id']} 帧：{esc(photo['title'])}，{esc(photo['city'])}">
  <img src="{photo['thumb']}" alt="" loading="lazy" decoding="async">
  <span class="index-tile-num">{photo['id']}</span>
  <span class="index-tile-info"><strong>{esc(photo['title'])}</strong><small>{esc(photo['city'])}</small></span>
</a>'''

    def chapter_section(ch: dict) -> str:
        count = len(ch["photos"])
        city_line = " · ".join(ch["cities"])
        return f'''<section class="chapter" id="chapter-{ch['number']}" data-chapter="{ch['number']}" style="--chapter-color:{ch['color']}">
  <header class="chapter-head">
    <div class="chapter-number" aria-hidden="true">{ch['number']}</div>
    <div class="chapter-heading">
      <p class="eyebrow"><span>{ch['label']}</span><span class="eyebrow-slash">/</span><span class="eyebrow-en">CHAPTER {ORDINALS[ch['index'] - 1]}</span></p>
      <h2 class="chapter-title">{esc(ch['title'])}</h2>
      <p class="chapter-title-en">{esc(ch['title_en'])}</p>
      <p class="chapter-intro">{esc(ch['intro'])}</p>
      <p class="chapter-cities">{esc(city_line)}</p>
    </div>
    <div class="chapter-count" aria-label="{count} 帧"><strong>{count:02d}</strong><span>FRAMES</span></div>
  </header>
  <div class="gallery" data-gallery="{ch['index']}" role="group" aria-label="{esc(ch['title'])}影像">
{chr(10).join(chapter_card(p) for p in ch['photos'])}
  </div>
  <div class="chapter-foot">
    <span class="chapter-foot-label">END OF CHAPTER {ch['number']}</span>
    {f'<a class="next-chapter" href="#chapter-{chapters[ch["index"]]["number"]}"><span>下一章</span><strong>{esc(chapters[ch["index"]]["title"])}</strong><i aria-hidden="true">→</i></a>' if ch['index'] < total_chapters else '<a class="next-chapter" href="#index"><span>继续翻阅</span><strong>影像索引</strong><i aria-hidden="true">→</i></a>'}
  </div>
</section>'''

    # ----- Header, menu, hero ----------------------------------------------
    chapter_links = "\n".join(
        f'<li><a href="#chapter-{ch["number"]}" data-menu-link><span>{ch["number"]}</span><strong>{esc(ch["title"])}</strong><small>{esc(ch["title_en"])}</small></a></li>'
        for ch in chapters
    )
    contents_cards = "\n".join(
        f'<a class="content-card" href="#chapter-{ch["number"]}" style="--chapter-color:{ch["color"]}"><span class="content-num">{ch["number"]}</span><span class="content-title">{esc(ch["title"])}</span><span class="content-en">{esc(ch["title_en"])}</span><span class="content-count">{len(chapter_map[int(ch["number"])]["photos"]):02d} 帧</span></a>'
        for ch in chapters
    )
    nav_dots = "\n".join(
        f'<a class="rail-dot" href="#chapter-{ch["number"]}" data-rail="{ch["number"]}" aria-label="前往{esc(ch["title"])}" style="--dot-color:{ch["color"]}"><span>{ch["number"]}</span><i>{esc(ch["title"])}</i></a>'
        for ch in chapters
    )
    route_items = []
    for city in city_order:
        count = city_counts[city]
        en = city_meta[city]["en"]
        route_items.append(f'<span class="route-city" title="{esc(en)}">{esc(city)}<sup>{count:02d}</sup></span>')
    route_line = '<i aria-hidden="true">·</i>'.join(route_items)

    city_filters = [f'<button class="filter-chip is-active" type="button" data-filter="all" aria-pressed="true">全部 <sup>{total_photos}</sup></button>']
    for city in city_order:
        city_filters.append(
            f'<button class="filter-chip" type="button" data-filter="{esc(city)}" aria-pressed="false">{esc(city)} <sup>{city_counts[city]}</sup></button>'
        )

    image_by_chapter_html = []
    for idx, ch in enumerate(chapters, 1):
        image_by_chapter_html.append(chapter_section(chapter_map[idx]))
        if idx == 2:
            image_by_chapter_html.append('''<section class="interlude" aria-label="题记">
  <div class="interlude-inner">
    <p class="interlude-eyebrow">ON THE WAY — 2026</p>
    <blockquote>“我们以为自己在赶路，<br>后来才明白，是在收集光。”</blockquote>
    <p class="interlude-sign">途中</p>
  </div>
  <div class="interlude-mark" aria-hidden="true">途</div>
</section>''')
    chapters_html = "\n".join(image_by_chapter_html)

    meta_js = {
        "title": meta["title"],
        "title_en": meta["title_en"],
        "year": year,
        "author": author,
        "total": total_photos,
        "chapters": [
            {
                "number": ch["number"],
                "id": ch["id"],
                "title": ch["title"],
                "title_en": ch["title_en"],
                "color": ch["color"],
                "count": chapter_counts[int(ch["number"])],
            }
            for ch in chapters
        ],
        "photos": photos,
    }
    data_js = "/* Generated by tools/build_site.py — edit tools/curation.json instead. */\nwindow.PHOTOBOOK = " + json.dumps(meta_js, ensure_ascii=False, separators=(",", ":")) + ";\n"
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "photos.js").write_text(data_js, encoding="utf-8")

    hero_w = hero["2600"]["w"]
    hero_h = hero["2600"]["h"]

    header = f'''<div class="page-progress" aria-hidden="true"><span id="progress-bar"></span></div>
<header class="site-header" id="site-header">
  <a class="brand" href="#hero" aria-label="途中，回到封面">
    <span class="brand-mark" aria-hidden="true">途</span>
    <span class="brand-text"><strong>途中</strong><small>ON THE WAY</small></span>
  </a>
  <nav class="desktop-nav" aria-label="主导航">
    <a href="#preface">序</a>
    <a href="#chapters">章节</a>
    <a href="#index">索引</a>
    <a href="#about">关于</a>
  </nav>
  <p class="header-note"><span>{year}</span><i>摄影集</i></p>
  <button class="audio-toggle" id="audio-toggle" type="button" aria-pressed="false" aria-label="配乐《微光》" title="播放配乐《微光》">
    <span class="eq audio-bars" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
    <span class="audio-toggle-label">配乐</span>
  </button>
  <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="menu-overlay" aria-label="打开目录"><span>目录</span><i aria-hidden="true"></i></button>
</header>

<aside class="audio-prompt" id="audio-prompt" aria-label="配乐《微光》" hidden>
  <button class="audio-prompt-play" id="audio-prompt-play" type="button" aria-label="播放配乐《微光》">
    <span class="eq" aria-hidden="true"><i></i><i></i><i></i><i></i></span>
    <span class="audio-prompt-copy"><small>ORIGINAL SCORE / 点击播放</small><strong>微光 <i>A LITTLE LIGHT</i></strong></span>
  </button>
  <button class="audio-prompt-close" id="audio-prompt-close" type="button" aria-label="关闭配乐提示">×</button>
</aside>

<div class="menu-overlay" id="menu-overlay" aria-hidden="true">
  <div class="menu-panel" role="dialog" aria-modal="true" aria-label="目录">
    <div class="menu-top">
      <span class="menu-kicker">CONTENTS / 目录</span>
      <button class="menu-close" type="button" aria-label="关闭目录"><span>关闭</span><i aria-hidden="true"></i></button>
    </div>
    <nav class="menu-nav" aria-label="章节目录">
      <ul>
        <li><a href="#preface" data-menu-link><span>00</span><strong>序</strong><small>Preface</small></a></li>
        {chapter_links}
        <li><a href="#index" data-menu-link><span>07</span><strong>影像索引</strong><small>Index</small></a></li>
        <li><a href="#about" data-menu-link><span>08</span><strong>关于</strong><small>About</small></a></li>
      </ul>
    </nav>
    <div class="menu-bottom"><span>摄影 / {author}</span><span>{year} · {total_cities} 座城市 · {total_photos} 帧</span></div>
  </div>
</div>

<aside class="chapter-rail" aria-label="章节快速导航">
  {nav_dots}
</aside>'''

    hero_html = f'''<section class="hero" id="hero" aria-label="出发">
  <div class="hero-media" aria-hidden="true">
    <picture>
      <source media="(max-width: 640px)" srcset="assets/images/hero/cover-900.webp">
      <source media="(max-width: 1400px)" srcset="assets/images/hero/cover-1400.webp">
      <img src="assets/images/hero/cover-2600.webp" width="{hero_w}" height="{hero_h}" alt="" fetchpriority="high" decoding="async">
    </picture>
  </div>
  <div class="hero-topline">
    <span>PHOTOGRAPHS BY {author}</span>
    <span>VOL. 01 — {year}</span>
  </div>
  <div class="hero-content">
    <p class="hero-eyebrow"><span class="eyebrow-rule" aria-hidden="true"></span>{year} 私人影像集</p>
    <div class="hero-lockup">
      <h1 class="hero-title" aria-label="途中"><span class="hero-char">途</span><span class="hero-char">中</span></h1>
      <div class="hero-aside">
        <p class="hero-en">ON<br>THE<br>WAY</p>
        <p class="hero-tagline">城市 · 山海 · 四季</p>
      </div>
    </div>
    <p class="hero-desc">十八座城，一百二十七帧。<br>关于城市、山海与四季的私人影像志。</p>
    <p class="hero-meta"><span>{year}</span><span>摄影集</span><span>VOL. 01</span></p>
  </div>
  <p class="hero-side" aria-hidden="true">ON THE WAY — 127 FRAMES — {year}</p>
  <a class="hero-scroll" href="#preface"><span class="scroll-line" aria-hidden="true"></span><span>向下翻阅 <small>SCROLL</small></span></a>
</section>'''

    preface_html = f'''<section class="preface" id="preface">
  <div class="container">
    <header class="section-marker">
      <span class="section-marker-num">00</span>
      <span class="section-marker-label">PREFACE / 序</span>
      <span class="section-marker-line" aria-hidden="true"></span>
    </header>
    <div class="preface-lead">
      <h2 class="preface-statement">路没有终点，<br>只有一帧一帧的<span class="accent-word">光</span>。</h2>
      <p class="preface-en">There is no destination — only light, frame by frame.</p>
    </div>
    <div class="preface-grid">
      <div class="preface-copy">
        <p>2026 年，我把镜头对准了十八座城市，也对准了那些不期而遇的瞬间：上海天际线上的云，东京红灯框住的一座塔，京都鸟居深处的一线天光，南京从春樱到秋叶的漫长转身，以及青岛海风里反复涌来的浪。</p>
        <p>它们原本只是路上的一些停留。当一百二十七张照片被放在一起，一条看不见的路线慢慢浮现出来——关于城市，关于山海，也关于四季如何从我们身上经过。</p>
        <p>于是有了这本《途中》。不是抵达的记录，而是看见的证据。</p>
        <div class="signature">
          <span class="seal" aria-hidden="true">途中</span>
          <span class="signature-text"><strong>{author}</strong><small>{year} 年冬 · 于上海</small></span>
        </div>
      </div>
      <aside class="preface-side">
        <dl class="stats">
          <div><dt>{total_cities:02d}</dt><dd>座城市<small>Cities</small></dd></div>
          <div><dt>{total_photos:03d}</dt><dd>帧影像<small>Frames</small></dd></div>
          <div><dt>12</dt><dd>个月的行走<small>Months</small></dd></div>
          <div><dt>{total_chapters:02d}</dt><dd>个篇章<small>Chapters</small></dd></div>
        </dl>
        <p class="preface-side-note">“照片不是证据，<br>而是我曾在场的理由。”</p>
      </aside>
    </div>
    <div class="route">
      <p class="route-label"><span>ROUTE</span><span>{year}</span></p>
      <p class="route-line">{route_line}</p>
    </div>
    <nav class="contents" aria-label="章节目录">
      {contents_cards}
    </nav>
  </div>
</section>'''

    index_html = f'''<section class="index-section" id="index">
  <div class="container">
    <header class="section-marker">
      <span class="section-marker-num">07</span>
      <span class="section-marker-label">INDEX / 影像索引</span>
      <span class="section-marker-line" aria-hidden="true"></span>
    </header>
    <div class="index-heading">
      <div>
        <h2 class="index-title">一百二十七帧，<br>一条完整的路。</h2>
        <p class="index-en">The complete index, in the order of the journey.</p>
      </div>
      <p class="index-note">点击任一格查看大图。<br>下方可按地点筛选。</p>
    </div>
    <div class="index-filters" role="group" aria-label="按地点筛选">
      {chr(10).join(city_filters)}
    </div>
    <div class="index-status">
      <span id="index-count" aria-live="polite">显示全部 {total_photos} 帧</span>
      <span>{total_cities} 座城市 · {total_chapters} 个篇章</span>
    </div>
    <div class="index-grid" id="index-grid" role="group" aria-label="全部影像">
      {chr(10).join(index_tile(p) for p in photos)}
    </div>
  </div>
</section>'''

    about_html = f'''<section class="about" id="about">
  <div class="about-watermark" aria-hidden="true">途中</div>
  <div class="container">
    <header class="section-marker section-marker-light">
      <span class="section-marker-num">08</span>
      <span class="section-marker-label">ABOUT / 关于</span>
      <span class="section-marker-line" aria-hidden="true"></span>
    </header>
    <div class="about-grid">
      <div class="about-lead">
        <p class="about-kicker">ABOUT THE COLLECTION</p>
        <h2 class="about-title">把走过的路，<br>重新排成一本<span class="accent-word">书</span>。</h2>
        <p class="about-copy">《途中》收录了 {author} 在 {year} 年拍摄的 {total_photos} 张照片，地点跨越上海、东京、京都、南京、青岛等 {total_cities} 座城市。网站以 {total_chapters} 个篇章重新编排这些影像，让它们从地名之外，获得另一种阅读的顺序。</p>
        <p class="about-copy">照片保留各自原本的比例，网页端使用轻量版本；所有地点标注来自拍摄时的记录。愿你在某一帧前停下来，想起自己的某一段路。</p>
        <p class="about-copy">原创配乐《微光》为这本摄影集而作，是一段首尾相接、循环播放的氛围乐；可在页首随时开启或暂停。</p>
      </div>
      <div class="about-side">
        <dl class="colophon">
          <div><dt>题名</dt><dd>途中 <i>ON THE WAY</i></dd></div>
          <div><dt>摄影</dt><dd>{author}</dd></div>
          <div><dt>年份</dt><dd>{year}</dd></div>
          <div><dt>影像</dt><dd>{total_photos} 帧</dd></div>
          <div><dt>城市</dt><dd>{total_cities} 座 · {total_chapters} 个篇章</dd></div>
          <div><dt>形式</dt><dd>静态摄影网站</dd></div>
          <div><dt>配乐</dt><dd>《微光》 <i>A LITTLE LIGHT</i></dd></div>
          <div><dt>首版</dt><dd>{year}.12</dd></div>
        </dl>
        <div class="about-links">
          <a href="https://github.com/{author}" target="_blank" rel="noopener">GitHub <span aria-hidden="true">↗</span></a>
          <a href="#hero">回到封面 <span aria-hidden="true">↑</span></a>
        </div>
      </div>
    </div>
    <p class="about-colophon-line">Set in Noto Serif SC, Cormorant Garamond &amp; Manrope. Built as a quiet place on the internet.</p>
  </div>
</section>'''

    lightbox_html = '''<div class="lightbox" id="lightbox" role="dialog" aria-modal="true" aria-label="照片查看器" aria-hidden="true">
  <header class="lightbox-bar">
    <span class="lightbox-brand">途中 <i>ON THE WAY</i></span>
    <span class="lightbox-counter"><strong id="lightbox-current">001</strong><span> / 127</span></span>
    <button class="lightbox-close" type="button" aria-label="关闭照片查看器"><span>关闭</span><i aria-hidden="true"></i></button>
  </header>
  <div class="lightbox-stage">
    <button class="lightbox-nav lightbox-prev" type="button" aria-label="上一张"><span aria-hidden="true">←</span><i>PREV</i></button>
    <figure class="lightbox-figure">
      <div class="lightbox-loader" id="lightbox-loader" aria-hidden="true"><span></span><small>LOADING</small></div>
      <img id="lightbox-img" alt="" decoding="async">
    </figure>
    <button class="lightbox-nav lightbox-next" type="button" aria-label="下一张"><i>NEXT</i><span aria-hidden="true">→</span></button>
  </div>
  <footer class="lightbox-caption">
    <div class="lightbox-caption-main">
      <p class="lightbox-chapter" id="lightbox-chapter">CHAPTER 01 — 城市切片</p>
      <h2 class="lightbox-title" id="lightbox-title">天际线</h2>
    </div>
    <div class="lightbox-caption-side">
      <p class="lightbox-city"><span id="lightbox-city">上海</span><small id="lightbox-city-en">SHANGHAI</small></p>
      <a class="lightbox-original" id="lightbox-original" href="#" target="_blank" rel="noopener">打开图片 <span aria-hidden="true">↗</span></a>
    </div>
  </footer>
</div>'''

    footer_html = f'''<footer class="footer">
  <div class="container footer-inner">
    <div class="footer-brand"><span class="footer-brand-cn">途中</span><span class="footer-brand-en">ON THE WAY</span></div>
    <p class="footer-line">城市、山海、四季，都在路上。</p>
    <div class="footer-meta">
      <span>© {year} {author}. ALL RIGHTS RESERVED.</span>
      <span>{total_cities} 座城市 · {total_photos} 帧 · {total_chapters} 个篇章</span>
      <a href="#hero">回到顶部 <span aria-hidden="true">↑</span></a>
    </div>
  </div>
</footer>'''

    html_doc = f'''<!DOCTYPE html>
<html lang="zh-CN" class="no-js">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <title>途中 ON THE WAY — {year} 摄影集 | {author}</title>
  <meta name="description" content="{esc(meta['description'])}">
  <meta name="author" content="{author}">
  <meta name="theme-color" content="#171513">
  <meta name="color-scheme" content="light">
  <link rel="canonical" href="{site_url}">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="zh_CN">
  <meta property="og:site_name" content="途中 ON THE WAY">
  <meta property="og:title" content="途中 ON THE WAY — {year} 摄影集">
  <meta property="og:description" content="{esc(meta['description'])}">
  <meta property="og:url" content="{site_url}">
  <meta property="og:image" content="{site_url}assets/images/og-cover.jpg">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="途中 ON THE WAY — {year} 摄影集">
  <meta name="twitter:description" content="{esc(meta['description'])}">
  <meta name="twitter:image" content="{site_url}assets/images/og-cover.jpg">
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="assets/apple-touch-icon.png">
  <link rel="preload" as="image" href="assets/images/hero/cover-2600.webp" media="(min-width: 1401px)">
  <link rel="preload" as="image" href="assets/images/hero/cover-1400.webp" media="(min-width: 641px) and (max-width: 1400px)">
  <link rel="preload" as="image" href="assets/images/hero/cover-900.webp" media="(max-width: 640px)">
  <link rel="stylesheet" href="assets/css/style.css">
  <script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "ImageGallery", "name": "途中 ON THE WAY", "description": meta["description"], "url": site_url, "author": {"@type": "Person", "name": author}}, ensure_ascii=False)}</script>
</head>
<body>
  <a class="skip-link" href="#main">跳到主要内容</a>
  {header}

  <main id="main">
    {hero_html}
    {preface_html}
    <div class="chapters" id="chapters">
      {chapters_html}
    </div>
    {index_html}
    {about_html}
  </main>

  {footer_html}
  {lightbox_html}
  <noscript><div class="noscript-note">这是《途中》的静态影像集。启用 JavaScript 后可使用灯箱、筛选与原创配乐；直接点击照片也可查看大图。</div></noscript>
  <script src="data/photos.js" defer></script>
  <script src="assets/js/audio.js" defer></script>
  <script src="assets/js/app.js" defer></script>
</body>
</html>
'''
    (ROOT / "index.html").write_text(html_doc, encoding="utf-8")
    (ROOT / ".nojekyll").write_text("", encoding="utf-8")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {site_url}sitemap.xml\n", encoding="utf-8")
    sitemap = f'''<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>{site_url}</loc><changefreq>monthly</changefreq><priority>1.0</priority></url>
</urlset>
'''
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    print(f"Built index.html: {len(photos)} photos, {total_cities} cities, {total_chapters} chapters")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
