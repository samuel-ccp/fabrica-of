#!/usr/bin/env bash
# Corre todo el proceso de una OF. Uso: ./correr_of.sh "<carpeta de la OF>" <trabajo> [<carpeta del sitio, ej. $PWD/docs>]
#   <trabajo> es una carpeta de trabajo nueva (ej. of870). config.json se genera solo; si ya existe, se respeta.
set -euo pipefail
OF="$1"; W="$2"; K="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$W"; cd "$W"
[ -f correcciones.json ] || echo '{}' > correcciones.json
cp -n "$K/logo.jpg" . 2>/dev/null || true
python3 "$K/preparar.py" "$OF"                       # 1. planos y renders
python3 "$K/parse.py" src/B.pdf src/G.pdf data.json   # 2. leer listados B y G
python3 "$K/auto_config.py" "$OF"                     # 2b. config.json automático (si no existe)
python3 "$K/ocr_pagina.py"                            # 3a. rótulos: OCR de página completa
python3 "$K/unir_rotulos.py"                          # 3b. rótulos: corchetes uno a uno + búsqueda dirigida + correcciones
python3 "$K/escalas.py"                               # 4. escala de cada plano
NOMBRE="$(python3 -c "import json;c=json.load(open('config.json'));print('OF%s %s - Archivo de fabrica.pdf'%(c['of'],c['obra']))")"
python3 "$K/build.py" data.json "$NOMBRE" app_build   # 5. PDF de fábrica + datos de la app
python3 "$K/exportar_app.py" app_build app "$K/../app"   # 6. app plana
python3 "$K/zonas.py" app/data.json                   # 7. zonas tocables del mueble completo (+ revision/*.jpg)
python3 "$K/verificar.py" app/data.json               # 8. verificación: todos los módulos tocables
python3 "$K/historial.py" app                               # 9. historial (versión local; publicar.py la compara contra lo publicado)
if [ -n "${3:-}" ]; then python3 "$K/publicar.py" . "$3"; fi   # 10. publicar en el sitio único de la fábrica (opcional)
echo "Listo: PDF '$NOMBRE', app en $W/app, revisión visual en $W/revision/"
