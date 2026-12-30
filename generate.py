#!/usr/bin/env python3
"""Generate the static site from apps.json. Re-run after editing apps.json or adding an app."""
import json
import html
import re
import os
import glob
import urllib.parse
from io import BytesIO

from PIL import Image

import island_hub

ROOT = os.path.dirname(os.path.abspath(__file__))

with open(os.path.join(ROOT, "apps.json"), encoding="utf-8") as f:
    data = json.load(f)

SITE = data["site"]
LOCALES = SITE["locales"]
APPS = data["apps"]
SITE_URL = island_hub.SITE_URL
OG_LOCALE = {"en": "en_US", "zh-hant": "zh_TW", "zh-hans": "zh_CN"}


def e(s):
    return html.escape(s, quote=True)


def lang_switch(locale, app_id=None):
    links = []
    for loc in LOCALES:
        cls = ' class="current"' if loc == locale else ""
        current = ' aria-current="page"' if loc == locale else ""
        href = f"/{loc}/{app_id}/" if app_id else f"/{loc}/"
        label = SITE["localeLabels"][loc]
        if locale == "zh-hant" and loc == "zh-hans":
            label = "簡體中文"
        links.append(f'<a href="{href}"{cls}{current} lang="{loc}">{e(label)}</a>')
    return '<nav class="lang-switch" aria-label="Language">' + "".join(links) + "</nav>"


def app_favicon_path(path):
    return f"{os.path.splitext(path)[0]}-64.png"


def seo_meta(title, locale, path, description=None, image=None, app_store_url=None, icon=None,
               theme_light="#f6f7f9", theme_dark="#0b0d12", json_ld=None):
    """SEO / share-card / Smart App Banner tags. `path` is the page's site-relative URL."""
    url = SITE_URL + path
    tags = [
        f'<meta name="theme-color" content="{theme_light}" media="(prefers-color-scheme: light)">',
        f'<meta name="theme-color" content="{theme_dark}" media="(prefers-color-scheme: dark)">',
        f'<link rel="canonical" href="{e(url)}">',
    ]
    if json_ld:
        tags.append(f'<script type="application/ld+json">{json_ld}</script>')
    alt_path = path.split("/", 2)[2] if path.count("/") >= 2 else ""
    for loc in LOCALES:
        tags.append(f'<link rel="alternate" hreflang="{loc}" href="{e(SITE_URL)}/{loc}/{e(alt_path)}">')
    tags.append(f'<link rel="alternate" hreflang="x-default" href="{e(SITE_URL)}/{SITE["defaultLocale"]}/{e(alt_path)}">')
    if icon:
        fav_png = asset_url(app_favicon_path(icon))
        touch_icon = asset_url(icon)
        tags.append(f'<link rel="icon" type="image/png" href="{e(fav_png)}">')
        tags.append(f'<link rel="apple-touch-icon" href="{e(touch_icon)}">')
    else:
        tags.append(f'<link rel="icon" type="image/png" href="{e(asset_url("favicon.png"))}">')
        tags.append(f'<link rel="apple-touch-icon" href="{e(asset_url("favicon.png"))}">')
    if description:
        tags.append(f'<meta name="description" content="{e(description)}">')
    tags += [
        '<meta property="og:type" content="website">',
        f'<meta property="og:title" content="{e(title)}">',
        f'<meta property="og:url" content="{e(url)}">',
        f'<meta property="og:locale" content="{OG_LOCALE.get(locale, "en_US")}">',
    ]
    if description:
        tags.append(f'<meta property="og:description" content="{e(description)}">')
    if image:
        tags.append(f'<meta property="og:image" content="{e(SITE_URL + "/" + image.lstrip("/"))}">')
        tags.append('<meta property="og:image:width" content="1200">')
        tags.append('<meta property="og:image:height" content="630">')
        tags.append('<meta property="og:image:alt" content="Daniel Lu — App Archipelago">')
        tags.append('<meta name="twitter:card" content="summary_large_image">')
    else:
        tags.append('<meta name="twitter:card" content="summary">')
    # Safari Smart App Banner: only for pages of an app that is actually live on the Store.
    m = re.search(r"/id(\d+)", app_store_url or "")
    if m:
        tags.append(f'<meta name="apple-itunes-app" content="app-id={m.group(1)}">')
    return "\n".join(tags) + "\n"


def page(title, body, locale, head_extra="", body_class="", base_css=True):
    # The archipelago hub has its own stylesheet; loading style.css there as well
    # shipped ~24 KB of unused rules (old app-grid / hub-page styles) on every visit.
    body_attr = f' class="{e(body_class)}"' if body_class else ""
    base = '<link rel="stylesheet" href="/style.css">\n' if base_css else ""
    return f"""<!doctype html>
<html lang="{locale}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
{head_extra}{base}</head>
<body{body_attr}>
{body}
</body>
</html>
"""


COMING_SOON_LABEL = {"en": "Coming Soon", "zh-hant": "即將推出", "zh-hans": "即将推出"}


def asset_url(path):
    full_path = os.path.join(ROOT, path.lstrip("/"))
    if os.path.exists(full_path):
        mtime = int(os.path.getmtime(full_path))
        return f"/{path.lstrip('/')}?v={mtime}"
    return f"/{path.lstrip('/')}"


def icon_path(path, size):
    return f"{os.path.splitext(path)[0]}-{size}.webp"


def build_og_image():
    """1200x630 share card for the hub: sea gradient + compass, no text baked in
    (the title/description come from the og:* meta tags, so it stays correct in
    every locale). Regenerated from the same compass art as the favicon."""
    compass_path = os.path.join(ROOT, "assets/island-hub/hero-compass.png")
    if not os.path.exists(compass_path):
        # The repo currently ships only the WebP compass; the PNG the README
        # mentions is not in the clone. WebP opens fine in Pillow.
        compass_path = os.path.join(ROOT, "assets/island-hub/hero-compass.webp")
    out_path = os.path.join(ROOT, "assets/island-hub/og-archipelago.png")
    if not os.path.exists(compass_path):
        return
    top = (211, 237, 227)   # #d3ede3
    bottom = (183, 222, 215)  # #b7ded7
    img = Image.new("RGB", (1200, 630))
    px = img.load()
    for y in range(630):
        t = y / 629
        c = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(1200):
            px[x, y] = c
    # Soft paper disc behind the compass, echoing the hero's compass badge.
    from PIL import ImageDraw
    draw = ImageDraw.Draw(img, "RGBA")
    draw.ellipse([120, 75, 1080, 555], fill=(255, 254, 243, 255))
    draw.ellipse([120, 75, 1080, 555], outline=(53, 112, 99, 45), width=2)
    with Image.open(compass_path) as c_img:
        rgba = c_img.convert("RGBA")
        rgba.thumbnail((400, 400), Image.Resampling.LANCZOS)
        img.paste(rgba, ((1200 - rgba.width) // 2, (630 - rgba.height) // 2), rgba)
    img.save(out_path, format="PNG", optimize=True)


def optimize_icons():
    """Keep source icons and generate Retina-sized copies and favicons for the static pages."""
    build_og_image()
    compass_path = os.path.join(ROOT, "assets/island-hub/hero-compass.png")
    if os.path.exists(compass_path):
        with Image.open(compass_path) as c_img:
            rgba = c_img.convert("RGBA")
            rgba_thumb = rgba.copy()
            rgba_thumb.thumbnail((64, 64), Image.Resampling.LANCZOS)
            rgba_thumb.save(os.path.join(ROOT, "favicon.png"), format="PNG")
            rgba.thumbnail((48, 48), Image.Resampling.LANCZOS)
            rgba.save(os.path.join(ROOT, "favicon.ico"), format="ICO", sizes=[(48, 48), (32, 32), (16, 16)])

    for app in APPS:
        sizes = [112]
        if app.get("flagship") and not app.get("siteUrl"):
            sizes.append(192)
        with Image.open(os.path.join(ROOT, app["icon"])) as source:
            fav_image = source.convert("RGBA")
            fav_image.thumbnail((64, 64), Image.Resampling.LANCZOS)
            fav_path = os.path.join(ROOT, app_favicon_path(app["icon"]))
            # Skip the write when the bytes are identical: re-saving every
            # run only changed the file mtime, which churned the ?v= cache
            # key on every generated page for no reason.
            fav_output = BytesIO()
            fav_image.save(fav_output, format="PNG")
            fav_content = fav_output.getvalue()
            if not (os.path.exists(fav_path) and open(fav_path, "rb").read() == fav_content):
                with open(fav_path, "wb") as target:
                    target.write(fav_content)

            for size in sizes:
                image = source.convert("RGBA")
                image.thumbnail((size, size), Image.Resampling.LANCZOS)
                output = BytesIO()
                image.save(output, format="WEBP", quality=85, method=6)
                path = os.path.join(ROOT, icon_path(app["icon"], size))
                content = output.getvalue()
                # Preserve the URL's timestamp when the image hasn't changed.
                if os.path.exists(path):
                    with open(path, "rb") as existing:
                        if existing.read() == content:
                            continue
                with open(path, "wb") as target:
                    target.write(content)


def hub_html(locale):
    return island_hub.render_hub(
        locale, SITE, APPS, asset_url, icon_path, lang_switch,
        seo_meta, page, COMING_SOON_LABEL,
    )


PRIVACY_LABEL = {
    "en": "Privacy Policy", "zh-hant": "隱私權政策", "zh-hans": "隐私政策",
}
SUPPORT_PAGE_LABEL = {
    "en": "Support & FAQ", "zh-hant": "支援與常見問題", "zh-hans": "支持与常见问题",
}
TERMS_LABEL = {
    "en": "Terms of Service", "zh-hant": "服務條款", "zh-hans": "服务条款",
}
PLAY_STORE_LABEL = {
    "en": "Get it on Google Play", "zh-hant": "在 Google Play 下載", "zh-hans": "在 Google Play 下载",
}

# For an app whose Mac and iPhone versions are separate App Store records: `appStoreUrl`
# is the main one, `iosAppStoreUrl` adds a second button.
IOS_STORE_LABEL = {
    "en": "Get it for iPhone and iPad", "zh-hant": "iPhone／iPad 版", "zh-hans": "iPhone／iPad 版",
}

# Apple rejects a Support URL that is only a marketing page (Guideline 1.5 — TrailPop
# 1.1 was rejected for exactly this). Every app page carries a real support block with
# a working contact address, so any page can be used as the Support URL.
SUPPORT = {
    "en": {
        "heading": "Support",
        "body": "Questions, bug reports, or feature requests — email us and we will get back to you. Please mention your device model and OS version so we can reproduce the problem.",
        "cta": "Email support",
    },
    "zh-hant": {
        "heading": "支援與聯絡",
        "body": "使用問題、錯誤回報或功能建議，都歡迎寄信給我們，我們會回覆你。請一併說明你的裝置型號與系統版本，方便我們重現問題。",
        "cta": "寄信給支援",
    },
    "zh-hans": {
        "heading": "支持与联系",
        "body": "使用问题、错误报告或功能建议，都欢迎发邮件给我们，我们会回复你。请一并说明你的设备型号与系统版本，方便我们重现问题。",
        "cta": "发邮件给支持",
    },
}


def support_html(app, locale):
    email = SITE.get("supportEmail")
    if not email:
        return ""
    s = SUPPORT.get(locale, SUPPORT["en"])
    subject = urllib.parse.quote(f"{app['locales'][locale]['name']} support")
    return f"""<section class="support" id="support">
    <h2>{e(s['heading'])}</h2>
    <p>{e(s['body'])}</p>
    <p><a class="support-link" href="mailto:{e(email)}?subject={subject}">{e(s['cta'])}: {e(email)}</a></p>
  </section>"""


LIGHTBOX_LABELS = {
    "en": {
        "enlarge": "Enlarge screenshot {n} of {total}",
        "dialog": "Screenshot viewer",
        "close": "Close",
        "prev": "Previous screenshot",
        "next": "Next screenshot",
        "counter": "Screenshot {n} of {total}",
        "alt": "{name} screenshot {n}",
    },
    "zh-hant": {
        "enlarge": "放大第 {n} 張截圖，共 {total} 張",
        "dialog": "截圖放大檢視",
        "close": "關閉",
        "prev": "上一張截圖",
        "next": "下一張截圖",
        "counter": "第 {n} / {total} 張",
        "alt": "{name} 截圖 {n}",
    },
    "zh-hans": {
        "enlarge": "放大第 {n} 张截图，共 {total} 张",
        "dialog": "截图放大查看",
        "close": "关闭",
        "prev": "上一张截图",
        "next": "下一张截图",
        "counter": "第 {n} / {total} 张",
        "alt": "{name} 截图 {n}",
    },
}


def app_html(app, locale):
    loc = app["locales"][locale]
    hub = SITE["hub"][locale]
    labels = LIGHTBOX_LABELS.get(locale, LIGHTBOX_LABELS["en"])
    shot_files = sorted(glob.glob(os.path.join(ROOT, "assets", app["id"], locale, "*.png")))
    # Screenshots sit below the hero, so they lazy-load; width/height from the
    # file itself prevents layout shift while they load (they used to be
    # 1 MB+ PNGs with no dimensions and no lazy loading).
    # Each shot is a <button> so it is keyboard-focusable and opens the
    # lightbox; the <img> keeps width:auto in CSS so its aspect ratio is
    # preserved (see style.css note about the 2026-12-10 distortion bug).
    shot_tags = []
    total_shots = len(shot_files)
    for i, f in enumerate(shot_files):
        with Image.open(f) as shot_img:
            w, h = shot_img.size
        src = asset_url(f"assets/{app['id']}/{locale}/{os.path.basename(f)}")
        aria = labels["enlarge"].replace("{n}", str(i + 1)).replace("{total}", str(total_shots))
        # Alt text in the page's own language, numbered so each shot is distinct
        # (it used to be the English "<name> screenshot" on every shot of every locale).
        alt = labels["alt"].replace("{name}", loc["name"]).replace("{n}", str(i + 1))
        shot_tags.append(
            f'<button type="button" class="shot" data-full="{e(src)}" aria-label="{e(aria)}">'
            f'<img src="{e(src)}" '
            f'alt="{e(alt)}" width="{w}" height="{h}" loading="lazy" decoding="async">'
            f"</button>"
        )
    shots = "".join(shot_tags)
    lightbox = ""
    script = ""
    if shot_files:
        counter = labels["counter"]
        lightbox = (
            f'<dialog class="lightbox" id="shot-lightbox" aria-label="{e(labels["dialog"])}">'
            f'<div class="lightbox-inner">'
            f'<img class="lightbox-img" src="" alt="">'
            f'<p class="lightbox-counter" data-template="{e(counter)}"></p>'
            f'<button type="button" class="lightbox-close" aria-label="{e(labels["close"])}">×</button>'
            f'<button type="button" class="lightbox-prev" aria-label="{e(labels["prev"])}">‹</button>'
            f'<button type="button" class="lightbox-next" aria-label="{e(labels["next"])}">›</button>'
            f"</div></dialog>"
        )
        script = f'<script src="{e(asset_url("app-lightbox.js"))}" defer></script>'
    features = "".join(f"<li>{e(feat)}</li>" for feat in loc["features"])
    qa_items = loc.get("qa") or []
    qa_html = (
        '<div class="qa" id="faq">' + "".join(
            f'<div class="qa-item"><h3>{e(item["q"])}</h3><p>{e(item["a"])}</p></div>'
            for item in qa_items
        ) + "</div>"
        if qa_items else ""
    )
    # Privacy page discovered by convention (like screenshots) rather than listed in
    # apps.json, so the link can never drift out of sync with what's actually on disk.
    privacy_href = f"/{locale}/{app['id']}/privacy/"
    has_privacy = os.path.isfile(os.path.join(ROOT, locale, app["id"], "privacy", "index.html"))
    privacy_link = (
        f'<a class="legal-link" href="{e(privacy_href)}">{e(PRIVACY_LABEL.get(locale, "Privacy Policy"))}</a>'
        if has_privacy else ""
    )
    support_href = f"/{locale}/{app['id']}/support/"
    has_support = os.path.isfile(os.path.join(ROOT, locale, app["id"], "support", "index.html"))
    support_link = (
        f'<a class="legal-link" href="{e(support_href)}">{e(SUPPORT_PAGE_LABEL.get(locale, "Support & FAQ"))}</a>'
        if has_support else ""
    )
    terms_href = f"/{locale}/{app['id']}/terms/"
    has_terms = os.path.isfile(os.path.join(ROOT, locale, app["id"], "terms", "index.html"))
    terms_link = (
        f'<a class="legal-link" href="{e(terms_href)}">{e(TERMS_LABEL.get(locale, "Terms of Service"))}</a>'
        if has_terms else ""
    )
    has_live_demo = os.path.isfile(os.path.join(ROOT, app["id"], "live", "index.html")) or app.get("liveDemoUrl")
    live_demo_link = ""
    if has_live_demo:
        demo_url = app.get("liveDemoUrl") or f"/{app['id']}/live/"
        demo_labels = {
            "en": "Try Web Demo",
            "zh-hant": "在線試玩魚缸",
            "zh-hans": "在线试玩鱼缸"
        }
        demo_label = demo_labels.get(locale, demo_labels["en"])
        live_demo_link = f'\n      <a class="cta cta--secondary" href="{e(demo_url)}">{e(demo_label)} ↗</a>'

    # 玩法攻略手冊：產生頁原本完全連不到它，使用者只能從官網首頁繞過去。
    guide_link = ""
    if app.get("guideUrl"):
        guide_labels = {
            "en": "Player Guide",
            "zh-hant": "玩法攻略",
            "zh-hans": "玩法攻略",
        }
        guide_link = f'\n      <a class="cta cta--secondary" href="{e(app["guideUrl"])}">{e(guide_labels.get(locale, guide_labels["en"]))} ↗</a>'

    # Android closed-test guide, discovered by convention like privacy/support:
    # drop {locale}/{id}/android-test/index.html and the hero gets a button to it.
    android_test_link = ""
    # Once the app is on Google Play the closed-test guide is obsolete; the old
    # android-test/ pages stay only as redirects, so no button for them.
    if not app.get("playStoreUrl") and os.path.isfile(os.path.join(ROOT, locale, app["id"], "android-test", "index.html")):
        android_test_labels = {
            "en": "Join the Android test",
            "zh-hant": "加入 Android 版測試",
            "zh-hans": "加入 Android 版测试",
        }
        android_test_link = f'\n      <a class="cta cta--secondary" href="/{locale}/{app["id"]}/android-test/">{e(android_test_labels.get(locale, android_test_labels["en"]))}</a>'

    cta = (
        f'<a class="cta" href="{e(app["appStoreUrl"])}">{e(loc["cta"])}</a>'
        if app.get("appStoreUrl") and not app.get("comingSoon") else
        (f'<span class="cta cta--disabled">{e(loc["cta"])}</span>'
         if not app.get("playStoreUrl") else "")
    )
    ios_cta = ""
    if app.get("iosAppStoreUrl") and not app.get("comingSoon"):
        ios_cta = f'\n      <a class="cta" href="{e(app["iosAppStoreUrl"])}">{e(IOS_STORE_LABEL.get(locale, IOS_STORE_LABEL["en"]))}</a>'
    play_cta = ""
    if app.get("playStoreUrl") and not app.get("comingSoon"):
        play_label = loc.get("playCta") or PLAY_STORE_LABEL.get(locale, PLAY_STORE_LABEL["en"])
        play_cta = f'\n      <a class="cta" href="{e(app["playStoreUrl"])}">{e(play_label)}</a>'

    icon_src = asset_url(icon_path(app['icon'], 192))
    legal_links = "".join([f"\n    {l}" for l in [privacy_link, terms_link, support_link] if l])

    # Cross-promotion: link sibling islands in the same group so a visitor
    # landing from search/Threads can discover related apps, not just the hub.
    RELATED_LABEL = {"en": "More islands nearby", "zh-hant": "附近的島", "zh-hans": "附近的岛"}
    group = app.get("island", {}).get("group")
    siblings = sorted(
        (a for a in APPS if a["id"] != app["id"]
         and a.get("island", {}).get("group") == group),
        key=lambda a: a.get("island", {}).get("order", 999))
    related_links = "".join(
        f'<a class="related-link" href="/{locale}/{a["id"]}/">'
        f'<img src="{e(asset_url(icon_path(a["icon"], 112)))}" alt="" width="40" height="40" loading="lazy" decoding="async">'
        f'<span><strong>{e(a["locales"][locale]["name"])}</strong>'
        f'<small>{e(a["locales"][locale]["tagline"])}</small></span></a>'
        for a in siblings)
    related_html = (
        f'<nav class="related" aria-label="{e(RELATED_LABEL.get(locale, RELATED_LABEL["en"]))}">'
        f'<h2>{e(RELATED_LABEL.get(locale, RELATED_LABEL["en"]))}</h2>{related_links}</nav>\n  '
        if related_links else "")

    # Pages with no screenshots (e.g. coming-soon apps) get no dialog and no
    # script at all, so regenerating them leaves their HTML byte-identical.
    lightbox_block = f"\n  {lightbox}" if lightbox else ""
    script_block = f"\n{script}" if script else ""
    # Interactive demo, discovered by convention: assets/{id}/demo/demo.js + demo.css.
    demo_block = ""
    if os.path.isfile(os.path.join(ROOT, "assets", app["id"], "demo", "demo.js")):
        demo_dir = f"assets/{app['id']}/demo"
        demo_block = f'\n  <section class="tpd" id="tp-demo"></section>\n  <link rel="stylesheet" href="{e(asset_url(demo_dir + "/demo.css"))}">'
        script_block += f'\n<script src="{e(asset_url(demo_dir + "/demo.js"))}" defer></script>'
    body = f"""<div class="wrap">
  {lang_switch(locale, app_id=app['id'])}
  <section class="hero">
    <img class="icon" src="{e(icon_src)}" alt="" width="96" height="96" decoding="async">
    <h1>{e(loc['name'])}</h1>
    <p class="tagline">{e(loc['tagline'])}</p>
    <p class="promo">{e(loc['promo'])}</p>
    <div class="hero-actions">
      {cta}{ios_cta}{play_cta}{android_test_link}{live_demo_link}{guide_link}
    </div>{legal_links}
  </section>{demo_block}
  <div class="screenshots">{shots}</div>{lightbox_block}
  <ul class="features">{features}</ul>
  {qa_html}
  {support_html(app, locale)}
  {related_html}<a class="back-link" href="/{locale}/">← {e(hub['title'])}</a>
</div>{script_block}"""
    # Square icon, not a 9:16 screenshot: share cards center-crop portrait images badly.
    # Optional per-app `ogImage` (ideally 1200x630) overrides it.
    og_image = app.get("ogImage") or app["icon"]
    title = f"{loc['name']} — {loc['tagline']}"
    head = seo_meta(
        title, locale, f"/{locale}/{app['id']}/",
        description=loc.get("metaDescription") or loc.get("promo") or loc["tagline"],
        image=og_image,
        app_store_url=None if app.get("comingSoon") else app.get("appStoreUrl"),
        icon=app.get("icon"),
    )
    return page(title, body, locale, head)


SITE_LANG_QUERY = {"en": "en", "zh-hant": "zh-hant", "zh-hans": "zh-hans"}


def site_redirect_page(app, locale):
    """把 /{locale}/{app}/ 直接送到該 App 自己的官網，語系照傳。

    旗艦 App 有完整的官網之後，產生頁就只剩「薄薄一頁再點一次」的作用 ——
    使用者從作品集點進來，看到的是一個像官網但不是官網的頁面，然後還要再點。
    有 siteUrl 的就別讓他多繞這一跳。隱私權政策頁不走這條（政策本文在那）。
    """
    url = app["siteUrl"]
    sep = "&" if "?" in url else "?"
    target = f"{url}{sep}lang={SITE_LANG_QUERY.get(locale, 'en')}"
    loc = app["locales"][locale]
    return f"""<!doctype html>
<html lang="{locale}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(loc['name'])}</title>
<link rel="canonical" href="{e(target)}">
<meta name="robots" content="noindex,follow">
<script>location.replace({json.dumps(target)});</script>
<meta http-equiv="refresh" content="0; url={e(target)}">
<link rel="stylesheet" href="/style.css">
</head>
<body>
<div class="wrap"><p><a href="{e(target)}">{e(loc['name'])} →</a></p></div>
</body>
</html>
"""


def write(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


optimize_icons()

for locale in LOCALES:
    hub_content = hub_html(locale)
    write(f"{locale}/index.html", hub_content)
    if locale == SITE["defaultLocale"]:
        write("index.html", hub_content)
    for app in APPS:
        if app.get("flagship"):
            if app.get("siteUrl"):
                write(f"{locale}/{app['id']}/index.html", site_redirect_page(app, locale))
            else:
                write(f"{locale}/{app['id']}/index.html", app_html(app, locale))

# Sitemap for the pages this generator owns (hubs + flagship app pages + root).
# An app with `siteUrl` gets only a noindex redirect at /{locale}/{id}/, and
# listing a noindex page makes Search Console report "Submitted URL marked
# 'noindex'"; list the app's own site instead when it lives on this domain.
# The root "/" is a copy of /en/ whose canonical points to /en/, so it stays
# out of the sitemap: listing a non-canonical URL is a mixed signal to Google.
_sitemap_urls = ["/en/", "/zh-hant/", "/zh-hans/"]
for locale in LOCALES:
    for app in APPS:
        if app.get("flagship") and not app.get("siteUrl"):
            _sitemap_urls.append(f"/{locale}/{app['id']}/")
for app in APPS:
    site_url = app.get("siteUrl") or ""
    if app.get("flagship") and site_url.startswith("/") and not site_url.startswith("//"):
        _sitemap_urls.append(site_url)
_sitemap = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
            "".join(f'  <url><loc>{SITE_URL}{u}</loc></url>\n' for u in sorted(set(_sitemap_urls))) +
            '</urlset>\n')
write("sitemap.xml", _sitemap)

print(f"Generated {len(LOCALES)} hub(s) + {sum(1 for a in APPS if a.get('flagship')) * len(LOCALES)} app page(s) + sitemap.")
