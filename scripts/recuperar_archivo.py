"""Descarga la web antigua (edicionesextaticas.noblogs.org) desde web.archive.org.

Lee scripts/archivo-urls.json y guarda:
  archivo/pages/<ruta>/index.html  -> HTML original de cada página
  archivo/<ruta del recurso>       -> imágenes, PDFs, CSS...
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HOST = "https://edicionesextaticas.noblogs.org"
TIMESTAMPS = ["20260222184013", "2026", "2025"]
OUT = "archivo"


def fetch(path):
    last = None
    for ts in TIMESTAMPS:
        url = f"https://web.archive.org/web/{ts}id_/{HOST}{path}"
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "edext-recuperacion/1.0"})
                with urllib.request.urlopen(req, timeout=180) as r:
                    return r.read()
            except urllib.error.HTTPError as e:
                last = f"{e.code}"
                if e.code == 404:
                    break
            except Exception as e:  # noqa: BLE001
                last = repr(e)
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"{path}: {last}")


def target(path, is_page):
    p = urllib.parse.unquote(path)
    if is_page:
        return os.path.join(OUT, "pages", p.strip("/"), "index.html")
    return os.path.join(OUT, p.lstrip("/"))


def job(item):
    path, is_page = item
    dest = target(path, is_page)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return path, "ya estaba"
    data = fetch(path)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)
    return path, len(data)


def main():
    urls = json.load(open("scripts/archivo-urls.json", encoding="utf-8"))
    items = [(p, True) for p in urls["pages"]] + [(a, False) for a in urls["assets"]]
    fails = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futures = [ex.submit(job, it) for it in items]
        for fut in futures:
            try:
                path, info = fut.result()
                print("OK ", path, info, flush=True)
            except Exception as e:  # noqa: BLE001
                print("ERR", e, flush=True)
                fails.append(str(e))
    with open(os.path.join(OUT, "fallos.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(fails))
    print(f"{len(items) - len(fails)} de {len(items)} descargados")
    sys.exit(0)


if __name__ == "__main__":
    main()
