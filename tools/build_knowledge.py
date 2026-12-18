#!/usr/bin/env python3
"""Build the Engineering Knowledge Center (/knowledge/) from content files.

Content lives in content/knowledge/:
  site.json            section settings, categories, contact details, CTA text
  articles/<slug>.html one file per article: a JSON front matter block between
                       two lines of '---', then the article body as HTML.

Output (all generated, do not edit by hand):
  knowledge/index.html             Knowledge Center hub page
  knowledge/<slug>/index.html      one page per article
  knowledge/search-index.json      search/listing data for the hub (knowledge + blog)
  sitemap.xml                      knowledge URLs are refreshed between markers

Usage:  python3 tools/build_knowledge.py        (Python 3.8+, standard library only)
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content" / "knowledge"
OUT = ROOT / "knowledge"
THAI_MONTHS = ["มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
               "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม"]
REQUIRED = ["slug", "title", "seo_title", "description", "focus_keyword", "secondary_keywords",
            "category", "date", "excerpt", "cover", "faq", "references"]

esc = lambda s: html.escape(str(s), quote=True)


def thai_date(iso: str) -> str:
    y, m, d = (int(x) for x in iso.split("-"))
    return f"{d} {THAI_MONTHS[m - 1]} {y + 543}"


def strip_tags(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def estimate_words(text: str) -> int:
    """Rough word count for mixed Thai/English text (Thai has no spaces).
    Thai: ~5.5 characters per word on average; Latin/numbers: split on spaces."""
    thai = len(re.findall(r"[\u0E00-\u0E7F]", text))
    latin = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9.\-/%°]*", text))
    return round(thai / 5.5) + latin


def fail(msg: str):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


# ---------------------------------------------------------------- loading
def load_site() -> dict:
    return json.loads((CONTENT / "site.json").read_text(encoding="utf-8"))


def load_articles(site: dict) -> list[dict]:
    arts = []
    for path in sorted((CONTENT / "articles").glob("*.html")):
        raw = path.read_text(encoding="utf-8")
        m = re.match(r"---\s*\n(.*?)\n---\s*\n(.*)\Z", raw, re.S)
        if not m:
            fail(f"{path.name}: missing '---' JSON front matter")
        try:
            meta = json.loads(m.group(1))
        except json.JSONDecodeError as e:
            fail(f"{path.name}: front matter is not valid JSON ({e})")
        missing = [k for k in REQUIRED if k not in meta]
        if missing:
            fail(f"{path.name}: missing fields {missing}")
        if meta["slug"] != path.stem:
            fail(f"{path.name}: slug '{meta['slug']}' must match the file name")
        if meta["category"] not in site["categories"]:
            fail(f"{path.name}: unknown category '{meta['category']}'")
        if len(meta["faq"]) < 5:
            fail(f"{path.name}: needs at least 5 FAQ items")
        meta["body"] = m.group(2).strip()
        meta["url"] = f"{site['section_path']}{meta['slug']}/"
        meta["abs_url"] = site["base_url"] + meta["url"]
        meta.setdefault("updated", meta["date"])
        meta["text"] = strip_tags(meta["body"])
        meta["words"] = estimate_words(meta["text"] + " " + " ".join(q + " " + a for q, a in meta["faq"]))
        meta["minutes"] = max(3, round(meta["words"] / 200))
        arts.append(meta)
    slugs = [a["slug"] for a in arts]
    if len(slugs) != len(set(slugs)):
        fail("duplicate slugs")
    titles = [a["seo_title"] for a in arts]
    if len(titles) != len(set(titles)):
        fail("duplicate SEO titles")
    arts.sort(key=lambda a: (a["date"], a.get("order", 0)), reverse=True)
    return arts


def load_blog(site: dict) -> list[dict]:
    """Read the existing blog index so the hub and related links can include those posts."""
    idx = ROOT / "blog" / "index.html"
    if not idx.exists():
        return []
    s = idx.read_text(encoding="utf-8")
    posts = []
    card = re.compile(
        r'<a class="pc" href="(?P<u>/blog/[^"]+/)" data-cat="(?P<c>\w+)"><img src="(?P<img>[^"]+)" alt="(?P<alt>[^"]*)"'
        r'.*?<b>(?P<t>.*?)</b><span class="d">(?P<d>.*?)</span></a>', re.S)
    for m in card.finditer(s):
        page = ROOT / m.group("u").strip("/") / "index.html"
        pub = "2026-11-30"
        if page.exists():
            dm = re.search(r'"datePublished": "([\d-]+)"', page.read_text(encoding="utf-8"))
            if dm:
                pub = dm.group(1)
        posts.append({
            "url": m.group("u"), "category": "blog-" + m.group("c"),
            "cat_name": site["blog_categories"].get(m.group("c"), "บทความ"),
            "img": m.group("img"), "alt": html.unescape(m.group("alt")),
            "title": html.unescape(m.group("t")), "excerpt": html.unescape(m.group("d")).rstrip("…"),
            "date": pub, "type": "blog",
        })
    return posts


# ---------------------------------------------------------------- pieces
def head_common(site: dict, title: str, desc: str, canonical: str, og_type: str,
                image: str, image_alt: str, extra: str = "") -> str:
    return f"""<!doctype html>
<html lang="th">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<meta name="theme-color" content="#151C25">
<meta property="og:type" content="{og_type}">
<meta property="og:locale" content="th_TH">
<meta property="og:site_name" content="{esc(site['company'])}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(image_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(image)}">
{extra}<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" href="/favicon-32.png" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com" rel="preconnect">
<link crossorigin href="https://fonts.gstatic.com" rel="preconnect">
<link href="https://fonts.googleapis.com/css2?family=Bai+Jamjuree:wght@500;600;700&amp;family=IBM+Plex+Sans+Thai:wght@400;500;600&amp;display=swap" rel="stylesheet">
<link rel="stylesheet" href="/knowledge/knowledge.css">
"""


def business_node(site: dict) -> dict:
    c = site["contact"]
    return {
        "@type": ["GeneralContractor", "Electrician"], "@id": site["base_url"] + "/#business",
        "name": site["company"], "url": site["base_url"] + "/", "telephone": c["phone_intl"],
        "email": c["email"], "logo": site["base_url"] + "/icon-512.png",
        "address": {"@type": "PostalAddress", "streetAddress": "48/402 หมู่ที่ 6 ถนนพุทธมณฑลสาย 4 ตำบลกระทุ่มล้ม",
                    "addressLocality": "อำเภอสามพราน", "addressRegion": "นครปฐม", "postalCode": "73220",
                    "addressCountry": "TH"},
    }


def ld(graph: list) -> str:
    data = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False)
    data = data.replace("</", "<\\/")
    return '<script type="application/ld+json">' + data + "</script>\n"


def header(site: dict, current: str = "") -> str:
    k = ' aria-current="page"' if current == "knowledge" else ""
    return f"""<a class="skip" href="#main">ข้ามไปเนื้อหา</a>
<header class="site"><div class="wrap wide">
<a class="brand" href="/"><img src="/logo.png" alt="โลโก้ เกษรถาวร" width="34" height="39"><span><b>เกษรถาวร</b><small>{esc(site['company_en'])}</small></span></a>
<nav class="hnav" aria-label="เมนูหลัก"><a class="hide-sm" href="/">หน้าแรก</a><a href="{site['section_path']}"{k}>ศูนย์ความรู้</a><a class="hide-sm" href="/blog/">บทความ</a><a class="cta" href="{site['contact']['contact_url']}">ขอใบเสนอราคา</a></nav>
</div></header>
"""


def footer(site: dict) -> str:
    c = site["contact"]
    return f"""<footer class="site"><div class="wrap wide">
<p><strong>{esc(site['company'])}</strong> · ออกแบบ ติดตั้ง ตรวจสอบ และปรับปรุงระบบประกอบอาคาร ระบบแจ้งเหตุเพลิงไหม้ ระบบป้องกันอัคคีภัย งานระบบไฟฟ้า งานก่อสร้างและรีโนเวท</p>
<p>{esc(c['address'])}</p>
<p>โทร <a href="tel:{c['phone_tel']}">{c['phone_display']}</a>, <a href="tel:{c['phone2_tel']}">{c['phone2_display']}</a> · LINE: <a href="{c['line_url']}" rel="noopener">{c['line_id']}</a> · อีเมล: <a href="mailto:{c['email']}">{c['email']}</a></p>
<p><a href="/">หน้าแรก</a> · <a href="{site['section_path']}">ศูนย์ความรู้</a> · <a href="/blog/">บทความทั้งหมด</a> · <a href="/privacy.html">นโยบายความเป็นส่วนตัว</a></p>
</div></footer>
<div class="callbar"><a class="btn btn-o" href="tel:{c['phone_tel']}">โทร</a><a class="btn btn-g" href="{c['line_url']}" rel="noopener">LINE</a><a class="btn btn-y" href="{c['contact_url']}">ขอราคา</a></div>
<script src="/knowledge/knowledge.js" defer></script>
</body>
</html>
"""


def cta_box(site: dict) -> str:
    c, t = site["contact"], site["cta"]
    return f"""<aside class="cta-box" aria-labelledby="cta-h">
<h2 id="cta-h">{esc(t['heading'])}</h2>
<p>{esc(t['text'])}</p>
<p class="small">{esc(t['services'])}</p>
<div class="btns">
<a class="btn btn-y" href="{c['contact_url']}">ขอใบเสนอราคา</a>
<a class="btn btn-g" href="{c['line_url']}" rel="noopener">นัดหมายสำรวจหน้างาน (LINE {c['line_id']})</a>
<a class="btn btn-o" href="tel:{c['phone_tel']}">ติดต่อเรา โทร {c['phone_display']}</a>
</div>
<p class="small">หรือโทร <a href="tel:{c['phone2_tel']}">{c['phone2_display']}</a> · อีเมล <a href="mailto:{c['email']}">{c['email']}</a> · ดู<a href="{c['fire_service_url']}">บริการระบบแจ้งเหตุเพลิงไหม้และดับเพลิง</a></p>
</aside>
"""


def yt_thumb(vid: str, size: str = "hqdefault") -> str:
    return f"https://i.ytimg.com/vi/{vid}/{size}.jpg"


def video_block(v: dict) -> str:
    vid = v["id"]
    chapters = ""
    if v.get("chapters"):
        items = []
        for t, label in v["chapters"]:
            mm, ss = (int(x) for x in t.split(":"))
            sec = mm * 60 + ss
            items.append(f'<li><a href="https://www.youtube.com/watch?v={vid}&amp;t={sec}s" rel="noopener" target="_blank">'
                         f'<span class="ts">{esc(t)}</span> {esc(label)}</a></li>')
        chapters = f'<details class="chapters"><summary>หัวข้อในคลิป ({len(items)} ช่วง)</summary><ol>{"".join(items)}</ol></details>'
    dur = f' · ความยาว {esc(v["duration_label"])}' if v.get("duration_label") else ""
    return f"""<figure class="video" id="video">
<div class="yt" data-id="{vid}" data-title="{esc(v['title'])}">
<a class="yt-link" href="https://www.youtube.com/watch?v={vid}" rel="noopener" target="_blank">
<img src="{yt_thumb(vid)}" alt="ภาพตัวอย่างคลิป: {esc(v['title'])}" width="480" height="360" loading="lazy" decoding="async">
<span class="yt-play" aria-hidden="true"></span><span class="sr-only">เล่นวิดีโอ: {esc(v['title'])}</span>
</a></div>
<figcaption><b>{esc(v.get('caption', 'ดูคลิปอธิบายภาพ 3D'))}</b> {esc(v.get('invite', ''))}<br>
<span class="muted">คลิปโดย ช่างต้น | TON ENGINEER{dur} · <a href="https://www.youtube.com/watch?v={vid}" rel="noopener" target="_blank">เปิดดูบน YouTube</a></span></figcaption>
{chapters}
</figure>
"""


def card(item: dict, site: dict, heading: str = "h3") -> str:
    if item["type"] == "knowledge":
        cat = site["categories"][item["category"]]
        name, color = cat["name"], cat["color"]
        img = f'/images/knowledge/{item["slug"]}.webp'
        alt = item["cover"]["alt"]
        badge = '<span class="vbadge" aria-label="มีคลิปวิดีโอ">▶ คลิป</span>' if item.get("video") else ""
        title, excerpt, url = item["title"], item["excerpt"], item["url"]
    else:
        name, color, img, alt = item["cat_name"], "#56626F", item["img"], item["alt"]
        title, excerpt, url, badge = item["title"], item["excerpt"], item["url"], ""
    return (f'<a class="pc" href="{url}" data-cat="{esc(item["category"])}">'
            f'<span class="pc-img"><img src="{esc(img)}" alt="{esc(alt)}" width="1200" height="630" loading="lazy" decoding="async">{badge}</span>'
            f'<span class="ct" style="color:{color}">{esc(name)}</span>'
            f'<{heading} class="pt">{esc(title)}</{heading}><span class="d">{esc(excerpt)}</span></a>')


def related_for(a: dict, arts: list[dict], blog: list[dict], n: int = 4) -> list[dict]:
    by_url = {x["url"]: x for x in arts}
    by_url.update({x["url"]: x for x in blog})
    picked: list[dict] = []
    for ref in a.get("related", []):
        url = ref if ref.startswith("/") else f"/knowledge/{ref}/"
        if url in by_url and by_url[url] is not a and by_url[url] not in picked:
            picked.append(by_url[url])
    for x in arts:  # automatic fill: same category, newest first
        if len(picked) >= n:
            break
        if x is not a and x["category"] == a["category"] and x not in picked:
            picked.append(x)
    for x in blog:  # then fire-related blog posts
        if len(picked) >= n:
            break
        if x["category"] == "blog-fire" and x not in picked:
            picked.append(x)
    return picked[:n]


def toc_and_ids(body: str) -> tuple[str, list[tuple[str, str]]]:
    toc = []
    used = set()

    def repl(m):
        attrs, inner = m.group(1), m.group(2)
        idm = re.search(r'id="([^"]+)"', attrs)
        if idm:
            hid = idm.group(1)
        else:
            hid = f"s{len(toc) + 1}"
            attrs = f' id="{hid}"' + attrs
        if hid in used:
            fail(f"duplicate heading id {hid}")
        used.add(hid)
        toc.append((hid, strip_tags(inner)))
        return f"<h2{attrs}>{inner}</h2>"

    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", repl, body, flags=re.S)
    return body, toc


# ---------------------------------------------------------------- article page
def render_article(a: dict, site: dict, arts: list[dict], blog: list[dict]) -> str:
    base = site["base_url"]
    cat = site["categories"][a["category"]]
    cover_jpg = f"{base}/images/knowledge/{a['slug']}.jpg"
    body, toc = toc_and_ids(a["body"])
    toc.append(("faq", "คำถามที่พบบ่อย (FAQ)"))
    toc.append(("refs", "แหล่งข้อมูลอ้างอิง"))
    parts = body.split("{{video}}")
    if len(parts) != 2:
        fail(f"{a['slug']}: body must contain exactly one {{{{video}}}} placeholder")
    intro, rest = parts
    toc_html = '<nav class="toc" aria-label="สารบัญ"><b>สารบัญบทความ</b><ol>' + "".join(
        f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in toc) + "</ol></nav>"
    v = a.get("video")
    video_html = video_block(v) if v else ""

    faq_html = '<section class="faq" aria-labelledby="faq"><h2 id="faq">คำถามที่พบบ่อย (FAQ)</h2>' + "".join(
        f"<details><summary>{esc(q)}</summary><p>{esc(ans)}</p></details>" for q, ans in a["faq"]) + "</section>"
    refs_html = '<section class="refs" aria-labelledby="refs"><h2 id="refs">แหล่งข้อมูลอ้างอิง</h2><ol>' + "".join(
        f'<li><a href="{esc(r["url"])}" rel="noopener" target="_blank">{esc(r["title"])}</a>'
        + (f' <span class="muted">— {esc(r["note"])}</span>' if r.get("note") else "") + "</li>"
        for r in a["references"]) + "</ol>"
    if a.get("ref_note"):
        refs_html += f'<p class="muted small">{esc(a["ref_note"])}</p>'
    refs_html += "</section>"
    tags = "".join(f'<li>{esc(k)}</li>' for k in [a["focus_keyword"]] + a["secondary_keywords"])
    rel = related_for(a, arts, blog)
    rel_html = ('<section class="related" aria-labelledby="rel-h"><h2 id="rel-h">บทความที่เกี่ยวข้อง</h2><div class="grid">'
                + "".join(card(x, site) for x in rel) + "</div></section>")

    graph = [
        {"@type": "BlogPosting", "@id": a["abs_url"] + "#article", "headline": a["title"],
         "description": a["description"], "image": [cover_jpg], "datePublished": a["date"],
         "dateModified": a["updated"], "inLanguage": "th", "mainEntityOfPage": a["abs_url"],
         "articleSection": cat["name"], "keywords": ", ".join([a["focus_keyword"]] + a["secondary_keywords"]),
         "wordCount": a["words"],
         "author": {"@type": "Organization", "name": site["author"], "url": base + "/"},
         "publisher": {"@id": base + "/#business"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "หน้าแรก", "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": site["section_name"], "item": base + site["section_path"]},
            {"@type": "ListItem", "position": 3, "name": a["title"], "item": a["abs_url"]}]},
        {"@type": "FAQPage", "@id": a["abs_url"] + "#faq", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ans}} for q, ans in a["faq"]]},
        business_node(site),
    ]
    if v:
        vo = {"@type": "VideoObject", "@id": a["abs_url"] + "#video", "name": v["title"],
              "description": v["description"], "thumbnailUrl": [yt_thumb(v["id"]), yt_thumb(v["id"], "mqdefault")],
              "uploadDate": v["upload_date"], "embedUrl": f"https://www.youtube.com/embed/{v['id']}",
              "url": f"https://www.youtube.com/watch?v={v['id']}", "inLanguage": "th"}
        if v.get("duration"):
            vo["duration"] = v["duration"]
        graph.insert(1, vo)
        graph[0]["video"] = {"@id": vo["@id"]}

    extra = (f'<meta property="article:published_time" content="{a["date"]}">\n'
             f'<meta property="article:modified_time" content="{a["updated"]}">\n'
             f'<meta property="article:section" content="{esc(cat["name"])}">\n'
             f'<link rel="preload" as="image" href="/images/knowledge/{a["slug"]}.webp" fetchpriority="high">\n')
    out = head_common(site, a["seo_title"], a["description"], a["abs_url"], "article", cover_jpg,
                      a["cover"]["alt"], extra)
    out += ld(graph) + "</head>\n<body>\n" + header(site)
    out += f"""<main id="main"><div class="wrap">
<nav class="crumb" aria-label="breadcrumb"><ol><li><a href="/">หน้าแรก</a></li><li><a href="{site['section_path']}">{esc(site['section_name'])}</a></li><li><a href="{site['section_path']}?cat={a['category']}">{esc(cat['name'])}</a></li><li aria-current="page">{esc(a['nav_title'] if a.get('nav_title') else a['focus_keyword'])}</li></ol></nav>
<article>
<span class="chip" style="background:{cat['color']}">{esc(cat['name'])} · {esc(cat['short'])}</span>
<h1>{esc(a['title'])}</h1>
<p class="meta">โดย {esc(site['author'])} · <time datetime="{a['date']}">{thai_date(a['date'])}</time> · อ่านประมาณ {a['minutes']} นาที</p>
<figure class="cover"><picture><source srcset="/images/knowledge/{a['slug']}.webp" type="image/webp"><img src="/images/knowledge/{a['slug']}.jpg" alt="{esc(a['cover']['alt'])}" width="1200" height="630" fetchpriority="high"></picture></figure>
<div class="card post">
{intro.strip()}
{video_html}{toc_html}
{rest.strip()}
{cta_box(site)}
{faq_html}
{refs_html}
<ul class="tags" aria-label="คำค้นที่เกี่ยวข้อง">{tags}</ul>
</div>
</article>
{rel_html}
</div></main>
"""
    out += footer(site)
    return out


# ---------------------------------------------------------------- hub page
def render_hub(site: dict, arts: list[dict], blog: list[dict]) -> str:
    base = site["base_url"]
    url = base + site["section_path"]
    for a in arts:
        a["type"] = "knowledge"
    all_items = arts + sorted(blog, key=lambda x: x["date"], reverse=True)
    featured = [a for a in arts if a.get("featured")][:3] or arts[:3]
    latest = all_items[: site["page_size"]]
    videos = [a for a in arts if a.get("video")]
    fire_blog = [b for b in blog if b["category"] == "blog-fire"][:4]

    cats = [("all", "ทั้งหมด", "#151C25")] + [(k, v["name"], v["color"]) for k, v in site["categories"].items()] + \
           [("blog-" + k, v, "#56626F") for k, v in site["blog_categories"].items()]
    counts = {k: sum(1 for x in all_items if x["category"] == k) for k, _, _ in cats}
    counts["all"] = len(all_items)
    chips = "".join(
        f'<a class="catchip" href="?cat={k}" data-cat="{k}" aria-pressed="{"true" if k == "all" else "false"}">'
        f'<i style="background:{c}"></i>{esc(n)} <span class="n">{counts[k]}</span></a>'
        for k, n, c in cats if counts[k] or k == "all")

    vids = "".join(
        f'<a class="vc" href="{a["url"]}#video"><span class="pc-img"><img src="{yt_thumb(a["video"]["id"], "mqdefault")}" '
        f'alt="ภาพตัวอย่างคลิป: {esc(a["video"]["title"])}" width="320" height="180" loading="lazy" decoding="async">'
        f'<span class="yt-play sm" aria-hidden="true"></span>'
        + (f'<span class="dur">{esc(a["video"]["duration_label"])}</span>' if a["video"].get("duration_label") else "")
        + f'</span><span class="vt">{esc(a["video"]["title"].split(" | ")[0])}</span></a>' for a in videos)

    graph = [
        {"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": f"{site['section_title']} | {site['section_name']}",
         "description": site["section_description"], "inLanguage": "th", "isPartOf": {"@id": base + "/#website"},
         "about": [v["name"] for v in site["categories"].values()]},
        {"@type": "WebSite", "@id": base + "/#website", "url": base + "/", "name": site["company"],
         "publisher": {"@id": base + "/#business"}},
        {"@type": "ItemList", "@id": url + "#articles", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": a["abs_url"], "name": a["title"]} for i, a in enumerate(arts)]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "หน้าแรก", "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": site["section_name"], "item": url}]},
        business_node(site),
    ]
    title = f"{site['section_title']} ศูนย์รวมความรู้ระบบแจ้งเหตุเพลิงไหม้และระบบดับเพลิง | เกษรถาวร"
    out = head_common(site, title, site["section_description"], url, "website",
                      base + "/og-image.jpg", "บริษัท เกษรถาวร จำกัด งานระบบไฟฟ้าและระบบป้องกันอัคคีภัย",
                      f'<link rel="preload" as="fetch" href="/knowledge/search-index.json" crossorigin>\n')
    out += ld(graph) + "</head>\n<body class=\"hub\">\n" + header(site, "knowledge")
    out += f"""<main id="main">
<section class="hub-hero"><div class="wrap wide">
<nav class="crumb on-dark" aria-label="breadcrumb"><ol><li><a href="/">หน้าแรก</a></li><li aria-current="page">{esc(site['section_name'])}</li></ol></nav>
<p class="eyebrow">{esc(site['section_name'])} · {esc(site['company_en'])}</p>
<h1>{esc(site['section_title'])}</h1>
<p class="lede">{esc(site['section_tagline'])}</p>
<form class="search" role="search" action="{site['section_path']}" method="get">
<label class="sr-only" for="q">ค้นหาบทความ</label>
<input id="q" name="q" type="search" placeholder="ค้นหา เช่น สปริงเกอร์, Addressable, VESDA" autocomplete="off" enterkeyhint="search">
<button class="btn btn-y" type="submit">ค้นหา</button>
</form>
<p class="stat">{len(arts)} บทความเชิงลึกพร้อมคลิป · {len(blog)} บทความความรู้งานช่าง</p>
</div></section>

<div class="wrap wide">
<nav class="cats" aria-label="หมวดหมู่บทความ">{chips}</nav>

<section id="featured" aria-labelledby="feat-h"><h2 class="sec-t" id="feat-h">บทความแนะนำ</h2>
<div class="grid feat">{"".join(card(a, site) for a in featured)}</div></section>

<section id="latest" aria-labelledby="latest-h"><h2 class="sec-t" id="latest-h">บทความล่าสุด</h2>
<p class="result-info" id="result-info" aria-live="polite"></p>
<div class="grid" id="list" data-page-size="{site['page_size']}">{"".join(card(x, site) for x in latest)}</div>
<div class="more-wrap"><button class="btn btn-line" id="more" type="button" hidden>ดูบทความเพิ่มเติม</button>
<noscript><p><a href="/blog/">ดูบทความทั้งหมด</a></p></noscript></div>
</section>

<section id="videos" aria-labelledby="vid-h"><h2 class="sec-t" id="vid-h">คลิปความรู้ ภาพ 3D</h2>
<p class="muted">คลิปสั้นอธิบายการทำงานของแต่ละระบบ จากช่อง <a href="https://www.youtube.com/@TonEngineerTH" rel="noopener" target="_blank">ช่างต้น | TON ENGINEER</a> กดเพื่ออ่านบทความพร้อมดูคลิป</p>
<div class="vgrid">{vids}</div></section>

<section id="related" aria-labelledby="relhub-h"><h2 class="sec-t" id="relhub-h">ความรู้ดับเพลิงที่คนอ่านบ่อย</h2>
<div class="grid">{"".join(card(b, site) for b in fire_blog)}</div></section>

{cta_box(site)}
</div>
</main>
"""
    out += footer(site)
    return out


def search_index(site: dict, arts: list[dict], blog: list[dict]) -> list[dict]:
    rows = []
    for a in arts:
        cat = site["categories"][a["category"]]
        rows.append({"u": a["url"], "t": a["title"], "d": a["excerpt"], "c": a["category"], "cn": cat["name"],
                     "cc": cat["color"], "i": f"/images/knowledge/{a['slug']}.webp", "a": a["cover"]["alt"],
                     "dt": a["date"], "v": 1 if a.get("video") else 0,
                     "k": " ".join([a["focus_keyword"]] + a["secondary_keywords"])})
    for b in sorted(blog, key=lambda x: x["date"], reverse=True):
        rows.append({"u": b["url"], "t": b["title"], "d": b["excerpt"], "c": b["category"], "cn": b["cat_name"],
                     "cc": "#56626F", "i": b["img"], "a": b["alt"], "dt": b["date"], "v": 0, "k": ""})
    return rows


def update_sitemap(site: dict, arts: list[dict]):
    path = ROOT / "sitemap.xml"
    s = path.read_text(encoding="utf-8")
    today = max([a["updated"] for a in arts] + [date.today().isoformat()]) if arts else date.today().isoformat()
    newest = max(a["updated"] for a in arts) if arts else today
    entries = [f"  <url>\n    <loc>{site['base_url']}{site['section_path']}</loc>\n    <lastmod>{newest}</lastmod>\n  </url>"]
    for a in sorted(arts, key=lambda x: x["slug"]):
        entries.append(f"  <url>\n    <loc>{a['abs_url']}</loc>\n    <lastmod>{a['updated']}</lastmod>\n  </url>")
    block = "  <!-- knowledge:start (generated by tools/build_knowledge.py) -->\n" + "\n".join(entries) + "\n  <!-- knowledge:end -->\n"
    if "<!-- knowledge:start" in s:
        s = re.sub(r"  <!-- knowledge:start.*?<!-- knowledge:end -->\n", block, s, flags=re.S)
    else:
        s = s.replace("</urlset>", block + "</urlset>")
    path.write_text(s, encoding="utf-8")


def main():
    site = load_site()
    arts = load_articles(site)
    blog = load_blog(site)
    for a in arts:
        a["type"] = "knowledge"
    OUT.mkdir(exist_ok=True)
    for a in arts:
        d = OUT / a["slug"]
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(render_article(a, site, arts, blog), encoding="utf-8")
        cover = ROOT / "images" / "knowledge" / f"{a['slug']}.webp"
        if not cover.exists():
            print(f"WARNING: cover image missing: {cover.relative_to(ROOT)} (run tools/make_covers.py)")
        print(f"  {a['url']:<48} ~{a['words']:>5} words  FAQ {len(a['faq'])}  video {'yes' if a.get('video') else 'no'}")
    (OUT / "index.html").write_text(render_hub(site, arts, blog), encoding="utf-8")
    (OUT / "search-index.json").write_text(
        json.dumps(search_index(site, arts, blog), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    update_sitemap(site, arts)
    print(f"Built {len(arts)} articles + hub ({len(blog)} blog posts indexed).")


if __name__ == "__main__":
    main()
