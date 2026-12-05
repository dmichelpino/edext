# Ediciones Extáticas — web

Web de Ediciones Extáticas, reconstruida a partir de la antigua
`edicionesextaticas.noblogs.org` (WordPress). Mantiene el mismo aspecto (tema Twenty Twenty
con los estilos propios de la editorial) y las mismas direcciones, para que los enlaces
antiguos sigan funcionando.

- Se genera con [Eleventy](https://www.11ty.dev/) y se publica gratis en GitHub Pages.
- Cada vez que se guarda un cambio en la rama `main`, GitHub reconstruye y publica la web
  sola en uno o dos minutos (pestaña **Actions**).
- El buscador funciona sin servidor ([Pagefind](https://pagefind.app/)).

## Editar la web sin tocar código: Pages CMS

1. Entra en <https://app.pagescms.org> e inicia sesión con tu cuenta de GitHub.
2. Elige el repositorio `edext`. Verás estas secciones:
   - **Entradas**: los artículos del blog. *Añadir* crea uno nuevo; rellena título, fecha,
     categorías (la primera es la que aparece en la dirección) y etiquetas.
   - **Páginas**: catálogo, fichas de libros, autores, prologuistas, «Sobre nosotros», etc.
     El contenido se edita en HTML, igual que la pestaña «Texto» del editor de WordPress.
   - **Enlaces de interés**: la columna de enlaces del pie de página.
   - **CSS personalizado**: el antiguo «CSS adicional» de WordPress.
3. Las imágenes y los PDF se suben desde el botón de medios; quedan en `src/files/` y se
   enlazan como `/files/...`.
4. Al guardar, el cambio queda registrado y la web se actualiza sola en un par de minutos.

Para dar acceso a otra persona: en Pages CMS, *Settings → Collaborators*, o añadiéndola como
colaboradora del repositorio en GitHub.

### Añadir un libro al catálogo

1. En **Páginas**, crea la ficha del libro (copia el contenido de una ficha existente, por
   ejemplo *Homo*, y cambia los datos). En *Dirección* pon algo como `/titulo-del-libro/`.
2. Sube la portada y los PDF.
3. Abre la página **Catálogo actual** y copia uno de los bloques:

   ```html
   <div class="port"><a href="/titulo-del-libro/"><img decoding="async" class="alignnone wp-image-190 size-full" src="/files/AAAA/MM/portada.png" alt="" width="1761" height="2481" /></a></div>
   ```

   Para pasar un libro a **Descatalogados**, mueve su bloque a esa página.

### Entradas antiguas

Las entradas importadas de WordPress tienen alineaciones y estilos escritos a mano. Para
editarlas, usa el modo **Source** del editor: el modo visual elimina los estilos en línea.

## Trabajar en local (opcional)

```bash
npm install
npm run dev      # vista previa en http://localhost:8080
npm run build    # genera la web en _site/
```

## Estructura

| Carpeta / archivo | Qué contiene |
| --- | --- |
| `src/entradas/` | Entradas del blog (`/post/<categoría>/<nombre>/`) |
| `src/paginas/` | Páginas fijas, fichas de libros y autores |
| `src/files/` | Imágenes y PDF (las antiguas `files/AAAA/MM/` de WordPress) |
| `src/_includes/` | Cabecera, pie y plantillas del tema |
| `src/assets/` | Tema Twenty Twenty, fuentes y CSS |
| `src/listados.njk` | Listados de Entradas, categorías, etiquetas, meses y autor |
| `.pages.yml` | Configuración del editor Pages CMS |
| `scripts/` | Herramientas usadas una vez para migrar desde WordPress |

## Dominio propio

1. Escribe el dominio (por ejemplo `edicionesextaticas.org`) en el archivo `src/CNAME` y en
   `src/_data/site.json` (`url`).
2. En el proveedor del dominio, crea estos registros DNS:
   - Cuatro registros **A** para `@`: `185.199.108.153`, `185.199.109.153`,
     `185.199.110.153`, `185.199.111.153`.
   - Un registro **CNAME** para `www` que apunte a `dmichelpino.github.io`.
3. En GitHub: *Settings → Pages → Custom domain*, escribe el dominio y, cuando se valide,
   marca **Enforce HTTPS**.

## Créditos

Tema [Twenty Twenty](https://wordpress.org/themes/twentytwenty/) (GPL), del equipo de WordPress.
