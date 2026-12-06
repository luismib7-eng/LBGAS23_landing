# LB GAS 23 · Monitor de Precios — sitio comercial

Sitio estático (HTML + CSS + JavaScript sin dependencias). Es un proyecto **separado** del
repositorio `LB-GAS-23_Dashboard`: no comparte archivos con él y no enlaza al tablero.

## Contenido

```
index.html            página completa (SEO, Open Graph, JSON-LD, aviso de privacidad)
404.html              página de error
css/styles.css        estilos
js/config.js          interruptores de capacidades «En incorporación»  ← lo único que se edita seguido
js/main.js            menú, pestañas, aviso de privacidad, estados de capacidad
js/simulador.js       módulo «La asimetría del centavo» (datos ficticios, etiquetado en pantalla)
assets/fonts/         Archivo, IBM Plex Sans e IBM Plex Mono en local (licencia OFL 1.1)
assets/og-image.png   imagen para vista previa en WhatsApp, Facebook, LinkedIn y X
assets/apple-touch-icon.png
favicon.svg
_headers              encabezados de seguridad y caché para Cloudflare Pages
.nojekyll             para GitHub Pages
robots.txt · sitemap.xml
```

## Antes de publicar: dominio (una sola sustitución)

El dominio aún no está definido. Las URL absolutas (canonical, Open Graph, sitemap, robots)
usan el marcador `https://www.TU-DOMINIO.mx`. Al elegir el dominio, reemplázalo en todos los
archivos:

```bash
grep -rl "TU-DOMINIO.mx" . | xargs sed -i 's#https://www.TU-DOMINIO.mx#https://www.tudominio.mx#g'
```

Sin este paso, la vista previa del enlace en WhatsApp no muestra la imagen.

## Publicación

**Cloudflare Pages (recomendado).** Crea un repositorio nuevo con el **contenido** de esta
carpeta en la raíz (no la carpeta misma), conéctalo en Pages con «Framework preset: None»,
comando de compilación vacío y directorio de salida `/`. El archivo `_headers` se aplica solo.

**GitHub Pages.** Mismo repositorio, Settings → Pages → «Deploy from a branch», rama `main`,
carpeta `/ (root)`. `_headers` se ignora ahí; el sitio funciona igual.

## Cuando una capacidad sale a producción

Edita `js/config.js` y cambia a `true` solo la capacidad que ya exista **y se haya verificado
en el index.html del tablero**. La etiqueta «En incorporación» desaparece en todo el sitio.

| Llave | Capacidad |
|---|---|
| `mapaCentavos` | Mapa de centavos del radio |
| `exposicionComparada` | Lectura estricta contra laxa y holgura de la plaza (M1) |
| `modoDueno` | Modo Dueño · resumen de 60 segundos |
| `briefingPdf` | Hoja «Imprimir / Guardar como PDF» |
| `reaccionRadio` | Quién mueve primero y quién reacciona en el radio |

## Datos que viven en el texto

- Teléfono de WhatsApp `523311776490` y correo `lbgas23@gmail.com`: si cambian, busca y
  reemplaza en `index.html` y `404.html`.
- Las dos cifras del bloque «El mercado se amontona» (41.3% en $23.99 y 44.0% en $27.00)
  vienen del corte del 29 de noviembre de 2026 y llevan su fecha en pantalla. Si se
  actualizan, recalcúlalas contra el padrón y cambia también la fecha y los denominadores.
- Precios: `10-LISTA-DE-PRECIOS.md` (16 oct 2026) y esquema de comercializadora vigente.

## Verificado antes de entregar

- Cero errores de consola y sin desbordamiento horizontal a 390 px y 1440 px.
- Sin enlaces al tablero, sin nombres de archivos internos y sin datos fiscales o bancarios.
- Funciona sin JavaScript (salvo los dos módulos interactivos); el estado por omisión de las
  capacidades es «En incorporación».
