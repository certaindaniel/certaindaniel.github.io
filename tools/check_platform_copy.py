#!/usr/bin/env python3
"""Fail when an app that is on Google Play still reads as iOS-only on this site.

When an app gains `playStoreUrl` in apps.json, its copy was usually written for iOS. Nothing breaks:
the page renders, the i18n check is green, and Android visitors read "iOS developer tool".

Rules, for every app with `playStoreUrl`, in every locale:
  - A copy unit that names an Apple-only thing (iPhone, iOS, HealthKit, App Store, iCloud, ...) must
    also name the Android side (Android, Health Connect, Google Play). Units: tagline, promo, the
    features list as a whole, each qa item (question + answer together).
  - A {locale}/{id}/android-test/ page may only be a redirect: the closed test is over.

What it cannot see
  - Hand-authored sub-sites (apps with `siteUrl`, e.g. tinyaquarium/) and privacy/support pages.
  - Copy that is iOS-only without naming an Apple term ("tap Share, then Add to Home Screen").
  - Whether the Android claims are true. Check them against the Android build / Play listing.

Usage: python3 tools/check_platform_copy.py [--root DIR]    exit 1 on any FAIL
"""
import argparse, json, os, re, sys

APPLE = re.compile(r"iPhone|iPad|iOS|HealthKit|App Store|iCloud|Apple Watch|macOS|「健康」App|Health app", re.I)
ANDROID = re.compile(r"Android|Health Connect|Google Play|安卓", re.I)


def units(loc):
    for k in ("tagline", "promo"):
        if loc.get(k): yield k, loc[k]
    if loc.get("features"): yield "features", " ".join(loc["features"])
    for n, item in enumerate(loc.get("qa") or []):
        yield f"qa[{n}]", item.get("q", "") + " " + item.get("a", "")


def check(root):
    fails = []
    d = json.load(open(os.path.join(root, "apps.json"), encoding="utf-8"))
    for app in d["apps"]:
        if not app.get("playStoreUrl") or app.get("siteUrl"): continue
        for l, loc in app.get("locales", {}).items():
            for k, text in units(loc):
                if APPLE.search(text) and not ANDROID.search(text):
                    fails.append(f"FAIL apps.json {app['id']} {l}.{k}: names {APPLE.search(text).group(0)!r} "
                                 f"but not Android/Health Connect — {text[:70]}…")
            p = os.path.join(root, l, app["id"], "android-test", "index.html")
            if os.path.isfile(p) and "location.replace" not in open(p, encoding="utf-8").read():
                fails.append(f"FAIL {l}/{app['id']}/android-test/: app is on Google Play; make this page a redirect")
    return fails


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    fails = check(ap.parse_args().root)
    print("\n".join(fails))
    print(f"platform copy check: {len(fails)} FAIL")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
