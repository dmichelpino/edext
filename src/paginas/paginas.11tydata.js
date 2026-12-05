// Valores por defecto de las páginas (catálogo, fichas, autores...).
const ANCHO = "wp-singular page-template page-template-templates page-template-template-full-width page-template-templatestemplate-full-width-php page custom-background wp-custom-logo wp-embed-responsive wp-theme-twentytwenty wp-child-theme-twentytwenty-child es-ES singular has-full-width-content enable-search-modal missing-post-thumbnail has-no-pagination not-showing-comments show-avatars template-full-width footer-top-visible";
const NORMAL = "wp-singular page-template-default page custom-background wp-custom-logo wp-embed-responsive wp-theme-twentytwenty wp-child-theme-twentytwenty-child es-ES singular enable-search-modal missing-post-thumbnail has-no-pagination not-showing-comments show-avatars footer-top-visible";

export default {
  layout: "layouts/pagina.njk",
  indexar: true,
  eleventyComputed: {
    permalink: (data) => data.permalink || `/${data.page.fileSlug}/`,
    clases_defecto: (data) => (data.plantilla === "normal" ? NORMAL : ANCHO),
  },
};
