// Configuración de Eleventy para la web de Ediciones Extáticas.
// Reproduce la estructura de la antigua web en WordPress (tema Twenty Twenty):
// mismas direcciones, mismos listados por categoría, etiqueta, mes y autor.

const MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
  "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
const POR_PAGINA = 10;

import { readFileSync } from "node:fs";
import { HtmlBasePlugin } from "@11ty/eleventy";

// Etiquetas cuyo nombre en la dirección no sale automáticamente del nombre
const SLUGS_ETIQUETAS = JSON.parse(readFileSync("src/_data/slugs_etiquetas.json", "utf-8"));

function slug(texto) {
  if (SLUGS_ETIQUETAS[texto]) return SLUGS_ETIQUETAS[texto];
  return String(texto)
    .normalize("NFD").replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

function fecha(d) {
  return d instanceof Date ? d : new Date(d);
}

function extracto(html, palabras = 55) {
  const texto = String(html || "")
    .replace(/<(script|style)[^>]*>[\s\S]*?<\/\1>/gi, " ")
    .replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ")
    .replace(/\s+/g, " ")
    .trim();
  const lista = texto.split(" ");
  if (lista.length <= palabras) return texto;
  return lista.slice(0, palabras).join(" ") + " [&hellip;]";
}

// Divide una lista de entradas en páginas de 10, como hacía WordPress.
function paginar(entradas, base, info) {
  const total = Math.max(1, Math.ceil(entradas.length / POR_PAGINA));
  const paginas = [];
  for (let n = 0; n < total; n++) {
    paginas.push({
      ...info,
      base,
      url: n === 0 ? base : `${base}page/${n + 1}/`,
      numero: n + 1,
      total,
      entradas: entradas.slice(n * POR_PAGINA, (n + 1) * POR_PAGINA),
    });
  }
  return paginas;
}

export default function (eleventyConfig) {
  // Mientras no haya dominio propio, la web vive en https://dmichelpino.github.io/edext/
  // y todas las direcciones internas llevan delante /edext/ (lo hace este plugin).
  eleventyConfig.addPlugin(HtmlBasePlugin);
  // El cuerpo de páginas y entradas es HTML (como en WordPress): no se procesa como Markdown.
  const soloHtml = { render: (str) => str, set() { return this; }, disable() { return this; }, enable() { return this; }, use() { return this; } };
  eleventyConfig.setLibrary("md", soloHtml);

  eleventyConfig.addPassthroughCopy({ "src/assets": "assets" });
  eleventyConfig.addPassthroughCopy({ "src/files": "files" });
  eleventyConfig.addPassthroughCopy({ "src/CNAME": "CNAME" });
  eleventyConfig.addPassthroughCopy({ "src/.nojekyll": ".nojekyll" });

  eleventyConfig.addFilter("slug", slug);
  eleventyConfig.addFilter("extracto", extracto);
  eleventyConfig.addFilter("fecha_corta", (d) => {
    const x = fecha(d);
    const dd = String(x.getUTCDate()).padStart(2, "0");
    const mm = String(x.getUTCMonth() + 1).padStart(2, "0");
    return `${dd}/${mm}/${x.getUTCFullYear()}`;
  });
  eleventyConfig.addFilter("fecha_rss", (d) => fecha(d).toUTCString());
  eleventyConfig.addFilter("head", (arr, n) => (arr || []).slice(0, n));
  eleventyConfig.addFilter("cuenta_min", (ets) => Math.min(...ets.map((t) => t.entradas.length)));
  eleventyConfig.addFilter("cuenta_max", (ets) => Math.max(...ets.map((t) => t.entradas.length)));
  eleventyConfig.addFilter("anio", () => new Date().getFullYear());
  eleventyConfig.addFilter("tamano_etiqueta", (n, min, max) => {
    // Igual que la nube de etiquetas de WordPress: de 8pt a 22pt
    const paso = max - min > 0 ? 14 / (max - min) : 14;
    return +(8 + (n - min) * paso).toFixed(4);
  });

  const entradas = (api) =>
    api.getFilteredByGlob("src/entradas/*.md")
      .filter((e) => !e.data.borrador)
      .sort((a, b) => b.date - a.date || String(b.data.wp_id).localeCompare(String(a.data.wp_id)));

  eleventyConfig.addCollection("entradas", entradas);

  eleventyConfig.addCollection("etiquetas", (api) => {
    const mapa = new Map();
    for (const e of entradas(api)) {
      for (const nombre of e.data.etiquetas || []) {
        const s = slug(nombre);
        if (!mapa.has(s)) mapa.set(s, { nombre, slug: s, entradas: [] });
        mapa.get(s).entradas.push(e);
      }
    }
    return [...mapa.values()].sort((a, b) => a.nombre.localeCompare(b.nombre, "es"));
  });

  eleventyConfig.addCollection("meses", (api) => {
    const mapa = new Map();
    for (const e of entradas(api)) {
      const d = e.date;
      const clave = `${d.getUTCFullYear()}/${String(d.getUTCMonth() + 1).padStart(2, "0")}`;
      if (!mapa.has(clave)) {
        mapa.set(clave, { clave, nombre: `${MESES[d.getUTCMonth()]} ${d.getUTCFullYear()}`, entradas: [] });
      }
      mapa.get(clave).entradas.push(e);
    }
    return [...mapa.values()];
  });

  // Todas las páginas de listados (categorías, etiquetas, meses, autor y "Entradas")
  eleventyConfig.addCollection("listados", (api) => {
    const todas = entradas(api);
    const categorias = api.getAll()[0]?.data.nombres_categorias || {};
    const out = [];
    out.push(...paginar(todas, "/entradas/", { tipo: "blog", titulo: "Entradas" }));
    for (const [s, nombre] of Object.entries(categorias)) {
      const lista = todas.filter((e) => (e.data.categorias || []).includes(s));
      if (lista.length) out.push(...paginar(lista, `/post/category/${s}/`, { tipo: "category", etiqueta: "Categoría:", titulo: nombre, slug: s }));
    }
    const etiquetas = new Map();
    for (const e of todas) for (const n of e.data.etiquetas || []) {
      const s = slug(n);
      if (!etiquetas.has(s)) etiquetas.set(s, { nombre: n, lista: [] });
      etiquetas.get(s).lista.push(e);
    }
    for (const [s, t] of etiquetas) out.push(...paginar(t.lista, `/post/tag/${s}/`, { tipo: "tag", etiqueta: "Etiqueta:", titulo: t.nombre, slug: s }));
    const meses = new Map();
    for (const e of todas) {
      const d = e.date;
      const clave = `${d.getUTCFullYear()}/${String(d.getUTCMonth() + 1).padStart(2, "0")}`;
      if (!meses.has(clave)) meses.set(clave, { nombre: `${MESES[d.getUTCMonth()]} ${d.getUTCFullYear()}`, lista: [] });
      meses.get(clave).lista.push(e);
    }
    for (const [clave, m] of meses) out.push(...paginar(m.lista, `/post/${clave}/`, { tipo: "date", etiqueta: "Mes:", titulo: m.nombre }));
    out.push(...paginar(todas, "/post/author/edextaticas/", { tipo: "author", etiqueta: "Autor:", titulo: "Ediciones Extáticas" }));
    return out;
  });

  return {
    pathPrefix: process.env.PATH_PREFIX || "/",
    dir: { input: "src", includes: "_includes", data: "_data", output: "_site" },
    markdownTemplateEngine: false,
    htmlTemplateEngine: "njk",
    templateFormats: ["md", "njk", "html"],
  };
}
