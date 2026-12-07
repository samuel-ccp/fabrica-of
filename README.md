# Kit «Archivo de fábrica + app de fábrica» por OF

Convierte la carpeta de una OF (planos PDF de Teowin + listados B y G) en dos entregables:

1. **PDF de fábrica unificado**: planos, despiece (B) y ensamble (G) cruzados, sin perder datos. Trae alertas de lo que no cuadra.
2. **App para tablets** (GitHub Pages, funciona sin internet): planta y elevaciones donde se toca el mueble y se abre su ficha (dibujo 3D, piezas, frentes, herrajes). También tiene Módulos, Revisar, Materiales e Imprimir/Compartir.

Probado con OF873 (1 área) y OF869 (11 áreas, 30 planos, 112 módulos). Al correr el kit desde cero sobre la OF869, el resultado fue igual al publicado: 95 de 102 módulos tocables. Los 7 que faltan son fillers que el plano no numera, y salen como botones debajo del plano.

---

## 1. Arquitectura

```
Carpeta de la OF (Drive)                         Salidas
├─ 20-xxxxx AREA - PLANTA.pdf         ┐
├─ 20-xxxxx AREA - ELEVACION1.pdf     │  pipeline/       ┌─ OFxxx ... - Archivo de fabrica.pdf
├─ ...                                ├──────────────────┤
└─ LISTADOS/                          │  correr_of.sh    └─ app/ (index.html + data.json + imágenes)
   ├─ ... LISTADO B DESPIECE.pdf      │                        → GitHub Pages (una carpeta por OF)
   └─ ... LISTADO G ENSAMBLE.pdf      ┘
```

| Paso | Script | Qué hace |
|---|---|---|
| 1 | `preparar.py` | Planos a JPG de 200 ppp. Saca el render 3D de cada página del ensamble. |
| 2 | `parse.py` | Lee B y G por columnas (posición x de cada palabra con pdfplumber). Separa módulos, frentes, piezas y herrajes. Sigue la continuación de páginas por presupuesto. |
| 2b | `auto_config.py` | Crea `config.json`: número de OF y obra (del nombre de la carpeta), y el `refmap`, que empareja la «Referencia» de G con el área del plano. En la OF869 acertó las 11 áreas. |
| 3a | `ocr_pagina.py` | Rótulos `[nn]` en los planos, método A: OCR de la página completa con Tesseract. |
| 3b | `unir_rotulos.py` + `rotulos.py` | Método B: detecta cada par de corchetes y lo lee 9 veces con escalas y umbrales distintos. Si hay duda, gana el número que existe en el listado del área. Después hace una búsqueda dirigida de los números que faltan y aplica `correcciones.json`. |
| 4 | `escalas.py` | Lee la escala de cada plano (1:20, 1:25…) en el cajetín. |
| 5 | `build.py` | Cruza B con G y genera el PDF y los datos de la app. |
| 6 | `exportar_app.py` | Arma la app en una carpeta plana lista para Pages. Pone el título de la OF y una versión nueva, para que las tablets bajen los datos frescos. |
| 7 | `zonas.py` | Zona tocable del mueble completo, calculada con las medidas del listado × la escala del plano. La altura se ajusta a lo dibujado. Deja imágenes de revisión en `revision/`. |
| 8 | `verificar.py` | Comprueba que cada módulo del listado se pueda tocar en algún plano y lista los que no. |

Dependencias: Python 3, `tesseract-ocr`, `poppler-utils` (pdftoppm, pdfimages), fuentes DejaVu y `pip install -r requirements.txt`.

## 2. Proceso por OF (manual)

```bash
./pipeline/correr_of.sh "/ruta/OF870 CLIENTE - OBRA" trabajo/of870
```

1. Revisa la salida de `verificar.py`. Si un módulo no es tocable, mira su plano en `trabajo/of870/revision/`.
2. Si un rótulo no se leyó (por ejemplo, dos rótulos encimados como `[18][14]`), agrégalo a `correcciones.json` del trabajo con su posición en píxeles del JPG y vuelve a correr. La corrección queda guardada para esa OF.
3. Revisa las alertas del PDF (pestaña Revisar en la app). Son hallazgos reales, como números en el plano que no están en el listado o gemelos con contenido distinto.
4. Publica `trabajo/of870/app/` en GitHub Pages: un repo por OF, o un repo con una carpeta `docs/ofNNN/` por OF.

## 3. Estándares que aprendimos (no romperlos)

- **Nunca perder datos:** cada fila de B y cada ítem de G tienen que aparecer en el PDF. Verificar con conteos contra el PDF original.
- **La zona que se toca es el mueble completo**, no el número. Las piezas pequeñas quedan encima de las grandes.
- **Rótulos en dos métodos + verificación:** con un solo OCR se pierden números (pasó con el 9 de Armarios Típicos y el 10 y 12 de Biblioteca).
- **Al cambiar de área se queda la misma pestaña** (Módulos, Revisar, Materiales o el mismo tipo de plano).
- **Tablet:** el plano entra centrado sin scroll. Se acerca con pellizco, doble toque o los botones +/−. Los muebles van en orden ascendente.
- **Datos siempre frescos:** cada publicación cambia la versión (`data.json?v=`), porque GitHub Pages guarda caché hasta 10 minutos.
- **Sin internet:** el service worker guarda todo la primera vez que se abre con Wi-Fi. Solo funciona en el dominio de Pages.
- **Alertas:** 🔴 Acción (números en el plano que no están en el listado), 🟡 Revisar (gemelos distintos, códigos distintos entre B y G), ℹ️ Info.

## 4. Qué tienes que adaptar a tu forma de trabajar

- **Nombres de archivos:** el kit espera `20-xxxxx AREA - PLANTA/ELEVACIONn/ALZADOn.pdf` y `LISTADOS/` con «DESPIECE» y «ENSAMBLE» en el nombre. Si tu convención es otra, cambia `preparar.py` y la expresión regular de áreas en `build.py`.
- **Columnas de B y G:** `parse.py` usa rangos x fijos del formato actual de Teowin. Si cambias la plantilla del listado, hay que recalibrarlos.
- **Logo y cajetín del PDF:** `logo.jpg` y el estilo en `build.py`.
- **Publicación:** cuenta y repo de GitHub tuyos, y nombre por OF.
- **Destino de los avisos:** Issue de GitHub, correo, HubSpot o n8n.

## 5. Automatización: cada carpeta nueva de OF genera su trabajo (propuesta, sin probar)

```
Drive "Archivos Fabrica"  --(Apps Script cada 15 min: carpeta OF nueva con B y G)-->  GitHub repository_dispatch
GitHub Actions: descarga la carpeta (cuenta de servicio) → correr_of.sh → publica docs/ofNNN/ en Pages → abre un Issue con la verificación
```

- `automatizacion/Code.gs`: vigilante en el Google de Caribbean. Va en las propiedades del script: `GH_TOKEN`, `GH_REPO` y `DRIVE_ID`.
- `.github/workflows/nueva-of.yml`: el trabajo en GitHub Actions. Va en los secretos: `GDRIVE_SA_JSON`, una cuenta de servicio con acceso de lector a la unidad compartida.
- `automatizacion/descargar_drive.py`: baja la carpeta con sus subcarpetas.
- **Control humano:** nada sale a la fábrica sin que alguien revise el Issue de verificación. La publicación en Pages puede quedar en una rama de revisión hasta aprobarla.

## 6. Siguiente etapa: lista de materiales y más

Los datos ya están estructurados en `data.json` (por módulo: piezas con medidas, tablero y color, frentes, herrajes con códigos B/G). Con eso se puede seguir así:

1. **Lista de materiales por OF:** m² por tablero y color, metros de canto, herrajes por código. La pestaña Materiales ya la resume.
2. **Lista de compra:** cruzar con inventario y existencias y generar faltantes por suplidor.
3. **Costeo:** precio por m² y por herraje, con el cuadro de costos de Teowin.
4. **Integración:** exportar a n8n/HubSpot (JSON o CSV), y conectar etapas de producción con la pantalla de fábrica.
5. **Trazabilidad:** escanear la etiqueta de una pieza y abrir su módulo en la app.

---

## Cambios de Caribbean (dic-2026)

- **Un solo sitio para la fábrica:** ya no hay un repositorio por OF. `docs/index.html` es la página principal con todas las órdenes (búsqueda, versión, fecha de actualización y puntos de acción). Cada OF vive en `docs/ofNNN/` y su app tiene el botón «← Órdenes» para volver.
- **Publicar:** `./pipeline/correr_of.sh "<carpeta OF>" trabajo/ofNNN "$PWD/docs"` (el tercer argumento publica). También se puede publicar aparte con `python3 pipeline/publicar.py trabajo/ofNNN docs`.
- **Versiones:** cada vez que diseño sube una versión nueva de una OF, se vuelve a correr y se publica directo (no hay paso de aprobación). `pipeline/historial.py` compara contra lo publicado y guarda en la app la versión, la fecha y qué cambió (módulos agregados/quitados, medidas, color, piezas, frentes y herrajes). La app muestra «Actualizada … (versión N)» arriba y la pestaña **Historial**. Si no cambió nada, no se crea versión nueva.
- **Encabezado del PDF:** el rango de presupuestos y las páginas de B y G se calculan por OF (antes estaban fijos de la OF869).
- **Planos con nombre corto:** algunas carpetas traen `PLANTA.pdf` / `ELEVACIONn.pdf` sin el prefijo `20-xxxxx AREA - `. Pendiente: que `preparar.py` tome el presupuesto y la referencia del listado G cuando falte el prefijo.
- **Rótulos falsos (OF873):** entre dos rótulos pegados como `[119] ▮ [125]`, el método B tomaba el «]» de uno y el «[» del otro como un par y leía el trazo del medio como «1». `unir_rotulos.py` (paso E) descarta todo rótulo que no está en el listado y se monta sobre uno que sí está. Las correcciones a mano no se tocan.
- **Muebles en el plano que no están en los listados = NO FABRICAR:** la app los marca en rojo («NO FABRICAR · falta en listados»), la página principal pone la tarjeta de la OF en rojo con los números, y `publicar.py` deja `aviso_diseno.json` en el trabajo para que la automatización avise a diseño. Ningún operario tiene que darse cuenta: el sistema lo dice.
- **Rótulos pegados (OF869 Armario Zapatero):** «[18][14]» se leía como «194» y el 18 se perdía. `unir_rotulos.py` (paso C2) parte el rótulo en varios puntos y lee solo dígitos a cada lado; y `build.py` ya no junta dos números distintos que existen en el listado aunque estén a menos de 35 px. Resultado sin corrección a mano: 95 de 102, igual que la versión que se revisó a mano.
- **OF sin planos (867, 868):** si el despiece trae un solo presupuesto y no hay planos, el área se crea igual y la app abre en Módulos.
