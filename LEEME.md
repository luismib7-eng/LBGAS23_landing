# LB GAS 23 · sitio comercial

Sitio de presentación de **LB GAS 23 · Monitor de Precios de Combustibles**. Todo el sitio vive
en `index.html`: estilos, código, fuentes, logotipo, favicon y las cifras del último corte.

```
index.html               todo el sitio
og-image.png             imagen de vista previa para WhatsApp y LinkedIn
demo.mp4                 recorrido grabado del tablero (74 s, corte del 21 dic 2026); no se actualiza solo
contexto.json            textos y precios que se editan a mano (se publica: nada confidencial)
construir_metricas.py    calcula las cifras y las escribe dentro de index.html
LEEME.md · LICENSE
.github/workflows/cifras-semanales.yml
```

## Configuración (una sola vez)

1. **Secreto `TABLERO_REPO`.** En *Settings → Secrets and variables → Actions → New
   repository secret*, cree un secreto con ese nombre. Su valor es el repositorio de donde
   salen los datos, en formato `dueño/nombre`. Sin él, el flujo se detiene con un aviso y no
   publica nada.
2. **Solo si ese repositorio es privado:** cree un token de grano fino limitado a él, con
   permiso **Contents: Read-only**, y guárdelo como secreto `TABLERO_LECTURA`.
3. **GitHub Pages:** *Settings → Pages → Deploy from a branch → `main` / `(root)`*.
4. **Primera corrida:** *Actions → «Cifras semanales del sitio» → «Run workflow»*.

## Mantenimiento

| Qué quiere hacer | Qué hace usted | Qué hace el flujo |
|---|---|---|
| Mantener las cifras al día | Nada | Cada lunes 16:17 UTC recalcula y reescribe `index.html` |
| Cambiar el diseño | Sube **solo** `index.html` | Al detectar la subida, le escribe encima el corte más reciente |
| Cambiar un texto o un precio | Edita `contexto.json` en la web de GitHub | Al detectar el cambio, reescribe `index.html` |

- **Si algo falla, no se publica nada.** El script valida el contenido de los datos antes de
  escribir, y el sitio conserva su último corte, que muestra su fecha. Active los avisos de
  flujos fallidos en *Settings → Notifications → Actions*.
- **`contexto.json` es público:** nunca ponga ahí datos fiscales, bancarios ni nombres de
  clientes.
- **El video es una grabación fija.** Sus cifras son las del corte del 21 de diciembre de
  2026 y así lo dice la página. Para renovarlo, reemplace `demo.mp4` por uno nuevo con el
  mismo nombre; si cambia su duración, actualice los tiempos de los capítulos en `index.html`.
- **Dirección pública:** `sitio_url` en `contexto.json`. Cámbiela cuando exista un dominio
  propio.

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
