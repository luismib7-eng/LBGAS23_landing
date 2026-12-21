# LB GAS 23 · sitio comercial — un solo archivo

Repositorio: **`luismib7-eng/LBGAS23_landing`**. **No es el repositorio del tablero:** este
sitio lee los CSV públicos del tablero y nunca le escribe.

Todo el sitio vive en **`index.html`**: estilos, código, fuentes, logotipo, favicon y las
cifras del último corte. Lo demás es lo mínimo que GitHub o WhatsApp exigen por separado.

```
index.html               todo el sitio
og-image.png             imagen de vista previa para WhatsApp/LinkedIn (no se puede incrustar)
contexto.json            textos y precios que usted edita
construir_metricas.py    calcula las cifras y las escribe dentro de index.html
LEEME.md · LICENSE
.github/workflows/cifras-semanales.yml   única carpeta; GitHub la exige en esa ruta
```

---

## Instalación (una sola vez)

1. **Borre lo de la landing anterior:**
   - las carpetas `assets`, `css` y `js` (entre a cada una → menú «…» → «Delete directory»);
   - los archivos `404.html`, `_headers`, `favicon.svg`, `robots.txt` y `sitemap.xml`.
2. **Arrastre a la raíz:** `index.html`, `LEEME.md`, `og-image.png`, `contexto.json` y
   `construir_metricas.py`. Reemplazan a `index.html` y `LEEME.md`. `LICENSE` se queda.
3. **Cree el flujo.** Los archivos que empiezan con punto no se pueden arrastrar (error 2):
   *Add file → Create new file*, escriba `.github/workflows/cifras-semanales.yml` como nombre
   y pegue el contenido del archivo del mismo nombre que viene en el ZIP.
4. **Solo si el tablero es privado:** cree un token de grano fino limitado a
   `LB-GAS-23_Dashboard` con **Contents: Read-only**. Guárdelo como secreto `TABLERO_LECTURA`
   en *Settings → Secrets and variables → Actions*.
5. **Revise Pages:** *Settings → Pages → Deploy from a branch → `main` / `(root)`*.
6. **Corra el flujo una vez:** *Actions → «Cifras semanales del sitio» → «Run workflow»*. Si
   termina en verde con el commit «Cifras del corte AAAA-MM-DD», el sitio ya lee del tablero.

---

## El día a día

| Qué quiere hacer | Qué hace usted | Qué hace el robot |
|---|---|---|
| Nada: que las cifras se mantengan al día | Nada | Cada lunes 16:17 UTC recalcula y reescribe `index.html` |
| Cambiar el diseño | Arrastra **solo** `index.html` | Al detectar la subida, le escribe encima el corte más reciente |
| Cambiar un texto, el pacto o un precio | Edita `contexto.json` en la web de GitHub (lápiz → *Commit*) | Al detectar el cambio, reescribe `index.html` con ese texto |

**No hay riesgo de pisar al robot.** Si sube un `index.html` viejo, el flujo corre solo en
cuanto lo detecta y lo pone al día en un minuto. No necesita Python en su computadora.

**Si algo falla, no se publica nada.** El script valida el contenido: HTML en lugar de CSV,
encabezado distinto, BOM, corte truncado, cifras fuera de rango y marcas del HTML sin cifra
que las respalde. Si cualquiera falla, no toca `index.html` y el sitio sigue con su último
corte bueno, que muestra su fecha. Para enterarse, active en GitHub los avisos de flujos
fallidos (*Settings → Notifications → Actions*).

`contexto.json` **se publica con el sitio**: nunca ponga ahí datos fiscales, bancarios ni
nombres de clientes.

---

## Preguntas abiertas

1. **Dirección pública.** `contexto.json → sitio_url` está en
   `https://luismib7-eng.github.io/LBGAS23_landing/`. Cuando exista el dominio, cámbiela ahí;
   el robot actualiza la página sola.
2. **¿Nombrar a un cliente como referencia?** El sitio no nombra a ninguno. Hacerlo requiere
   su permiso.
3. **Cifras de la ONEXPO.** El artículo de Expansión del 9 de diciembre dice hoy $2.10/L en
   Magna y $1.58/L en diésel; una copia indexada decía $2.51 y $2.78. Vuelva a abrir el
   artículo antes de citarlas en una llamada.
4. **Alta en 24 a 48 horas.** Ese plazo viene de la propuesta de la Licencia Comercializadora.
   Confirme que también aplica a los planes por estación.

---

## Mediciones (Chromium headless, servidor local, sin caché)

| | LCP | Carga completa |
|---|---|---|
| Escritorio 1440 px, sin límite | 124–216 ms | 71–165 ms |
| **Escritorio, red a 25 Mbps + 40 ms** | **184–192 ms** | 169–193 ms |
| Celular 390 px, 25 Mbps + CPU 4× más lenta | 328–412 ms | 371–511 ms |

El LCP es el `h1` del héroe. **Una sola descarga de 272 KB** sin comprimir; GitHub Pages la
sirve con gzip. Es una medición de laboratorio: no incluye la latencia real de GitHub Pages ni
un teléfono físico. **El sitio no promete velocidad en ningún texto.**

**También verificado:**
- Sin errores de consola ni violaciones de la política de seguridad.
- Sin desbordamiento horizontal a 390 px.
- Contraste AA en los 16 pares de color usados (mínimo 5.35:1).
- Teclado con foco visible.
- `prefers-reduced-motion` respetado.
- Sin JavaScript se leen las cifras, las gráficas, la tarjeta de Jalisco y la lista de
  precios.
- Logotipo real (`#brandLogo`) en cabecera y pie, favicon incrustado, imagen OG en la raíz.
- Las cuatro fuentes cargan desde el propio archivo.

**Seguridad.** La política (CSP) solo permite el `<style>` y el `<script>` exactos de la
página, identificados por su huella sha256. El script las recalcula en cada corrida, así que
editar el diseño no rompe nada.

---

## Trazabilidad de cada cifra

De los 202 números que el navegador pinta, todos están en el bloque
`<script id="metricas">` de la página o en `contexto.json`. Solo nueve no aparecen tal cual,
y son aritmética de la lista de precios: anual ÷ 12, por estación al día y litros para empatar
con un centavo. Coinciden con `10-LISTA-DE-PRECIOS.md`: $1,200 · $1,750 · $2,292 · $2,875 ·
$3,417 · $4,000 · 2,917 L.

**Contra la referencia del 20 de diciembre** el método reproduce las cifras de la auditoría,
con dos diferencias a propósito:
- **Razones sociales 8,253 y grupos con 3+ 634** (no 8,254 / 635): un nombre vacío —los 14
  registros sin catálogo— no es un grupo operador.
- **Diésel sin vecino: 11.6%**, con redondeo hacia arriba como el tablero.

**La serie de diésel excluye el 19 de agosto y lo dice en pantalla.** Ese corte reporta 15,034
estaciones con Regular, el catálogo entero, contra una mediana de 13,782.

## Inventario de capacidades (verificado contra el `index.html` del tablero, corte del 21)

**Existe y el sitio la menciona:**
- Postura comercial del último corte.
- Competidores directos, con CSV.
- Mapa de centavos.
- Estado «sin competencia en 5 km».
- Cumplimiento del tope en lectura estricta.
- Competencia por grupo operador.
- Simulador táctico, con «Diferencial por litro» y bloqueo cuando hay pérdida.
- Reporte estilo Quién es Quién.
- Tendencia y patrón semanal.
- Hoja de impresión/PDF.
- Insignia «Riesgo de exhibición».
- Instalable, con copia sin conexión.

**En incorporación (el sitio no las menciona):**
- Modo Dueño.
- Panel M1 de exposición al tope.
- Rezago de respuesta del radio.
- Partición de `fallback.csv`.

**No existe y el sitio lo dice:**
- Tiempo real.
- Margen sin costo capturado.
- Litros o volumen de terceros.
- Marca o bandera.
- Mayoreo o terminal.
- Predicción.
- Cuentas y pagos: no hay ningún botón de compra ni «Entrar».

**El logotipo vectorial no se dibujó a mano.** La placa es el degradado ajustado a los píxeles
del PNG original de `#brandLogo`; las formas blancas son el trazo vectorial del propio PNG.
Contra el original, la diferencia media es de 3.3/255.

---

## Licencias de las fuentes incrustadas

Archivo — Copyright 2020 The Archivo Project Authors (https://github.com/Omnibus-Type/Archivo).
IBM Plex Sans e IBM Plex Mono — Copyright 2019 IBM Corp. All rights reserved.
Ambas se distribuyen bajo la SIL Open Font License, versión 1.1, cuyo texto sigue.

```
-----------------------------------------------------------
SIL OPEN FONT LICENSE Version 1.1 - 26 February 2007
-----------------------------------------------------------

PREAMBLE
The goals of the Open Font License (OFL) are to stimulate worldwide
development of collaborative font projects, to support the font creation
efforts of academic and linguistic communities, and to provide a free and
open framework in which fonts may be shared and improved in partnership
with others.

The OFL allows the licensed fonts to be used, studied, modified and
redistributed freely as long as they are not sold by themselves. The
fonts, including any derivative works, can be bundled, embedded,
redistributed and/or sold with any software provided that any reserved
names are not used by derivative works. The fonts and derivatives,
however, cannot be released under any other type of license. The
requirement for fonts to remain under this license does not apply
to any document created using the fonts or their derivatives.

DEFINITIONS
"Font Software" refers to the set of files released by the Copyright
Holder(s) under this license and clearly marked as such. This may
include source files, build scripts and documentation.

"Reserved Font Name" refers to any names specified as such after the
copyright statement(s).

"Original Version" refers to the collection of Font Software components as
distributed by the Copyright Holder(s).

"Modified Version" refers to any derivative made by adding to, deleting,
or substituting -- in part or in whole -- any of the components of the
Original Version, by changing formats or by porting the Font Software to a
new environment.

"Author" refers to any designer, engineer, programmer, technical
writer or other person who contributed to the Font Software.

PERMISSION & CONDITIONS
Permission is hereby granted, free of charge, to any person obtaining
a copy of the Font Software, to use, study, copy, merge, embed, modify,
redistribute, and sell modified and unmodified copies of the Font
Software, subject to the following conditions:

1) Neither the Font Software nor any of its individual components,
in Original or Modified Versions, may be sold by itself.

2) Original or Modified Versions of the Font Software may be bundled,
redistributed and/or sold with any software, provided that each copy
contains the above copyright notice and this license. These can be
included either as stand-alone text files, human-readable headers or
in the appropriate machine-readable metadata fields within text or
binary files as long as those fields can be easily viewed by the user.

3) No Modified Version of the Font Software may use the Reserved Font
Name(s) unless explicit written permission is granted by the corresponding
Copyright Holder. This restriction only applies to the primary font name as
presented to the users.

4) The name(s) of the Copyright Holder(s) or the Author(s) of the Font
Software shall not be used to promote, endorse or advertise any
Modified Version, except to acknowledge the contribution(s) of the
Copyright Holder(s) and the Author(s) or with their explicit written
permission.

5) The Font Software, modified or unmodified, in part or in whole,
must be distributed entirely under this license, and must not be
distributed under any other license. The requirement for fonts to
remain under this license does not apply to any document created
using the Font Software.

TERMINATION
This license becomes null and void if any of the above conditions are
not met.

DISCLAIMER
THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT
OF COPYRIGHT, PATENT, TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL THE
COPYRIGHT HOLDER BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
INCLUDING ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL
DAMAGES, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM
OTHER DEALINGS IN THE FONT SOFTWARE.
```
