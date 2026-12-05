"""Convierte la copia de la web antigua (WordPress, tema Twenty Twenty) en el sitio Eleventy.

Uso:  python scripts/importar_wordpress.py <carpeta con las páginas descargadas>

La carpeta debe contener <ruta>/index.html por cada página (como archivo/pages/ en la rama
recuperar-archivo). Genera:
  src/paginas/*.md            páginas (catálogo, fichas de libros, autores, etc.)
  src/entradas/*.md           entradas del blog
  src/_includes/layouts/base.njk   cabecera y pie del tema
  src/_includes/partials/enlaces.html   columna de enlaces del pie
  src/assets/css/*.css        estilos que WordPress incrustaba en cada página
Se ejecutó una sola vez para la migración; se guarda como referencia.
"""
import os
import re
import sys
from datetime import datetime

import yaml
from bs4 import BeautifulSoup

ORIGEN = sys.argv[1] if len(sys.argv) > 1 else "archivo/pages"
SRC = "src"
HOSTS = [
    "https://edicionesextaticas.noblogs.org",
    "http://edicionesextaticas.noblogs.org",
    "//edicionesextaticas.noblogs.org",
]
# Direcciones antiguas que WordPress redirigía a otra
REDIRECCIONES = {
    "/post/libros/introduccion-a-la-critica-de-la-economia-politica/": "/introduccion-a-la-critica-de-la-economia-politica/",
    "/post/general/revista-marxengels/": "/revista-marxengels/",
    "/%20endnotes%20/": "/endnotes/",
}


def arreglar_urls(html):
    for h in HOSTS:
        html = html.replace(h + "/", "/").replace(h + '"', '/"').replace(h + "'", "/'")
    html = html.replace('href="/ endnotes /"', 'href="/endnotes/"')
    for viejo, nuevo in REDIRECCIONES.items():
        html = html.replace(f'href="{viejo}"', f'href="{nuevo}"')
    return html


def leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


def escribir(ruta, texto):
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(texto)


def front_matter(datos, cuerpo):
    fm = yaml.safe_dump(datos, allow_unicode=True, sort_keys=False, width=1000)
    return f"---\n{fm}---\n{cuerpo.strip()}\n"


def contenido(html_pagina):
    """Texto exacto entre <div class="entry-content"> y su comentario de cierre.

    Se corta sobre el HTML original (no sobre el árbol) porque algunas páginas tienen
    etiquetas sin cerrar y un analizador HTML arrastraría el pie dentro del contenido.
    """
    i = html_pagina.find('<div class="entry-content">', html_pagina.find("<main"))
    if i < 0:
        return ""
    i += len('<div class="entry-content">')
    j = html_pagina.find("</div><!-- .entry-content -->", i)
    html = html_pagina[i:j]
    html = re.sub(r"<!-- Social Sharing.*?<!-- / Social Sharing By Danny -->", "", html, flags=re.S)
    html = re.sub(r'<p class="dvk-social-sharing.*?</p>', "", html, flags=re.S)
    # iframes ocultos de las incrustaciones de WordPress (queda el enlace del blockquote)
    html = re.sub(r'<p>\s*<iframe[^>]*class="wp-embedded-content"[^>]*>\s*</iframe>\s*</p>', "", html)
    return arreglar_urls(html).strip()


def ruta_canonica(soup, ruta):
    link = soup.head.find("link", rel="canonical") if soup.head else None
    if link and link.get("href"):
        r = arreglar_urls(link["href"])
        return r if r.endswith("/") else r + "/"
    return ruta


def slug_archivo(permalink):
    s = permalink.strip("/").replace("/", "-")
    return s or "inicio"


def main():
    paginas, entradas, vistos = [], [], set()
    for raiz, _dirs, ficheros in os.walk(ORIGEN):
        if "index.html" not in ficheros:
            continue
        rel = "/" + os.path.relpath(raiz, ORIGEN).replace(os.sep, "/").strip(".") + "/"
        rel = re.sub(r"/+", "/", rel)
        html_pagina = leer(os.path.join(raiz, "index.html"))
        soup = BeautifulSoup(html_pagina, "lxml")
        clases = soup.body.get("class", [])
        if any(c in clases for c in ("archive", "blog", "search", "error404")):
            continue  # listados: los genera Eleventy
        url = ruta_canonica(soup, rel)
        if url in vistos:
            continue
        vistos.add(url)
        art = soup.select_one("main article")
        wp_id = art.get("id", "") if art else ""
        titulo_el = soup.select_one("main .entry-title")
        titulo = titulo_el.get_text(" ", strip=True) if titulo_el else ""
        cuerpo = contenido(html_pagina)
        if "single-post" in clases:
            cats = [(a["href"].rstrip("/").split("/")[-1], a.get_text(strip=True))
                    for a in soup.select("main .entry-categories-inner a")]
            tags = [a.get_text(strip=True) for a in soup.select("main .post-tags a")]
            fecha = soup.select_one("main .post-date a").get_text(strip=True)
            fecha = datetime.strptime(fecha, "%d/%m/%Y").strftime("%Y-%m-%d")
            slug = url.rstrip("/").split("/")[-1]
            datos = {"title": titulo, "date": fecha, "categorias": [c[0] for c in cats] or ["general"]}
            if tags:
                datos["etiquetas"] = tags
            datos["wp_id"] = wp_id
            entradas.append((slug, datos, cuerpo, cats))
        else:
            datos = {
                "title": titulo,
                "permalink": url,
                "plantilla": "ancho-completo" if "template-full-width" in clases else "normal",
                "wp_id": wp_id,
                "clases_body": " ".join(c for c in clases if c not in ("home",)),
            }
            if url == "/":
                datos["clases_body"] = "home " + datos["clases_body"]
            paginas.append((slug_archivo(url), datos, cuerpo))

    # Orden de entradas el mismo día: el de WordPress (por id)
    for slug, datos, cuerpo, _cats in entradas:
        escribir(os.path.join(SRC, "entradas", slug + ".md"), front_matter(datos, cuerpo))
    for nombre, datos, cuerpo in paginas:
        escribir(os.path.join(SRC, "paginas", nombre + ".md"), front_matter(datos, cuerpo))
    print(f"{len(paginas)} páginas y {len(entradas)} entradas")

    plantillas(os.path.join(ORIGEN, "index.html"))


ICONO = re.compile(r"<svg.*?</svg>", re.S)


def plantillas(portada):
    h = leer(portada)
    soup = BeautifulSoup(h, "lxml")

    # --- estilos incrustados (en el orden en que WordPress los ponía) ---
    antes, despues = [], []
    destino = antes
    for el in soup.head.find_all(["style", "link"]):
        if el.name == "link" and "stylesheet" in (el.get("rel") or []):
            if "twentytwenty/style.css" in el.get("href", ""):
                destino = despues
            continue
        if el.name == "style":
            ident = el.get("id") or ""
            if ident == "wp-custom-css":
                escribir(os.path.join(SRC, "assets/css/personalizado.css"), el.text.strip() + "\n")
            else:
                destino.append(f"/* {ident or 'sin id'} */\n{el.text.strip()}\n")
    escribir(os.path.join(SRC, "assets/css/wp-bloques.css"), "\n".join(antes))
    escribir(os.path.join(SRC, "assets/css/tema-colores.css"), "\n".join(despues))

    # --- cabecera: desde el enlace "Saltar al contenido" hasta <main> ---
    cab = h[h.index('<a class="skip-link'):h.index('<main id="site-content">')]
    cab = arreglar_urls(cab)
    cab = re.sub(r"\s*current-menu-item|\s*current_page_item", "", cab)
    cab = cab.replace(' aria-current="page"', "")
    cab = cab.replace('href="http://edicionesextaticas.noblogs.org"', 'href="/"')
    cab = re.sub(r'<form role="search"(.*?)action="/"', r'<form role="search"\1action="/buscar/"', cab, flags=re.S)
    cab = cab.replace('name="s"', 'name="q"')

    # --- pie: desde el final de <main> hasta los scripts ---
    ini = h.index("</main><!-- #site-content -->") + len("</main><!-- #site-content -->")
    pie = arreglar_urls(h[ini:h.index('<script type="speculationrules">')])

    def reemplazar_widget(texto, clase, sustituto):
        i = texto.index(f'<div class="widget {clase}">')
        prof, j = 0, i
        for m in re.finditer(r"<div\b|</div>", texto[i:]):
            prof += 1 if m.group(0) == "<div" else -1
            if prof == 0:
                j = i + m.end()
                break
        return texto[:i] + sustituto + texto[j:]

    pie = reemplazar_widget(pie, "widget_recent_entries", "{% include 'partials/widget-recientes.njk' %}")
    pie = reemplazar_widget(pie, "widget_tag_cloud", "{% include 'partials/widget-etiquetas.njk' %}")
    pie = reemplazar_widget(pie, "widget_recent_comments", "")
    pie = reemplazar_widget(pie, "widget_archive", "{% include 'partials/widget-archivos.njk' %}")
    pie = reemplazar_widget(pie, "widget_categories", "{% include 'partials/widget-categorias.njk' %}")
    pie = reemplazar_widget(pie, "widget_meta", "")
    # columna de enlaces -> archivo propio, editable
    i = pie.index('<div class="footer-widgets column-two grid-item">')
    i = pie.index(">", i) + 1
    j = pie.index("</div>\n\n\t\t\t\t\t\t\n\t\t\t\t\t</div><!-- .footer-widgets-wrapper -->", i) if "</div>\n\n\t\t\t\t\t\t\n\t\t\t\t\t</div><!-- .footer-widgets-wrapper -->" in pie else None
    if j is None:
        j = pie.rindex("</div>", i, pie.index("<!-- .footer-widgets-wrapper -->"))
        j = pie.rindex("</div>", i, j)
    escribir(os.path.join(SRC, "_includes/partials/enlaces.html"), pie[i:j].strip() + "\n")
    pie = pie[:i] + "\n{% include 'partials/enlaces.html' %}\n" + pie[j:]
    pie = re.sub(r"&copy;\s*\d{4}", "&copy;\n\t\t\t\t\t\t\t{{ 'now' | anio }}", pie)
    pie = re.sub(r'<p class="powered-by-wordpress">.*?</p><!-- .powered-by -->', "", pie, flags=re.S)

    # iconos SVG que usan las plantillas de entradas
    art = BeautifulSoup(leer(os.path.join(ORIGEN, "post/textos-y-traducciones/conspiracionismo-en-general-y-la-pandemia-en-particular/index.html")), "lxml")
    iconos = {
        "autor": str(art.select_one(".post-author .meta-icon svg")),
        "fecha": str(art.select_one(".post-date .meta-icon svg")),
        "etiquetas": str(art.select_one(".post-tags .meta-icon svg")),
    }
    for k, v in iconos.items():
        escribir(os.path.join(SRC, f"_includes/iconos/{k}.svg"), v + "\n")

    base = (
        "<!DOCTYPE html>\n\n<html class=\"no-js\" lang=\"es\">\n\n\t<head>\n\n"
        "\t\t<meta charset=\"UTF-8\">\n"
        "\t\t<meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\">\n"
        "\t\t<title>{% if title and page.url != '/' %}{{ title }} &#8211; {% endif %}{{ site.title }}</title>\n"
        "\t\t<link rel=\"alternate\" type=\"application/rss+xml\" title=\"{{ site.title }} &raquo; Feed\" href=\"/feed.xml\" />\n"
        "\t\t<link rel=\"icon\" href=\"/files/2024/08/cropped-Picsart_24-08-07_03-39-56-325-32x32.png\" sizes=\"32x32\" />\n"
        "\t\t<link rel=\"icon\" href=\"/files/2024/08/cropped-Picsart_24-08-07_03-39-56-325-192x192.png\" sizes=\"192x192\" />\n"
        "\t\t<link rel=\"apple-touch-icon\" href=\"/files/2024/08/cropped-Picsart_24-08-07_03-39-56-325-180x180.png\" />\n"
        "\t\t<link rel=\"stylesheet\" href=\"/assets/wp/block-library.css\" />\n"
        "\t\t<link rel=\"stylesheet\" href=\"/assets/css/wp-bloques.css\" />\n"
        "\t\t<link rel=\"stylesheet\" href=\"/assets/tema/style.css\" />\n"
        "\t\t<link rel=\"stylesheet\" href=\"/assets/tema/hijo.css\" />\n"
        "\t\t<link rel=\"stylesheet\" href=\"/assets/tema/font-inter.css\" />\n"
        "\t\t<link rel=\"stylesheet\" href=\"/assets/tema/print.css\" media=\"print\" />\n"
        "\t\t<link rel=\"stylesheet\" href=\"/assets/css/tema-colores.css\" />\n"
        "\t\t<link rel=\"stylesheet\" href=\"/assets/css/personalizado.css\" />\n"
        "\t\t<script>document.documentElement.className = document.documentElement.className.replace( 'no-js', 'js' );</script>\n"
        "\t\t<script src=\"/assets/tema/index.js\" defer></script>\n"
        "\t</head>\n\n"
        "\t<body class=\"{{ clases_body or clases_defecto }}\">\n\n\t\t"
        + cab
        + "<main id=\"site-content\"{% if indexar %} data-pagefind-body{% endif %}>\n\n{{ content | safe }}\n\n</main><!-- #site-content -->"
        + pie
        + "\n\t</body>\n</html>\n"
    )
    escribir(os.path.join(SRC, "_includes/layouts/base.njk"), base)
    print("plantillas generadas")


if __name__ == "__main__":
    main()
