// Valores por defecto de las entradas del blog.
export default {
  layout: "layouts/entrada.njk",
  indexar: true,
  clases_defecto: "wp-singular post-template-default single single-post single-format-standard custom-background wp-custom-logo wp-embed-responsive wp-theme-twentytwenty wp-child-theme-twentytwenty-child es-ES singular enable-search-modal missing-post-thumbnail has-single-pagination showing-comments show-avatars footer-top-visible",
  eleventyComputed: {
    // Misma dirección que en WordPress: /post/<categoría>/<nombre>/
    // La primera categoría es la que aparece en la dirección
    categoria: (data) => (data.categorias && data.categorias[0]) || "general",
    permalink: (data) => data.permalink || `/post/${(data.categorias && data.categorias[0]) || "general"}/${data.page.fileSlug}/`,
  },
};
