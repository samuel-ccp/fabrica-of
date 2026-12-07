# Instrucciones para Claude (kit Archivo de fábrica)

Eres el asistente que monta y opera este kit para Samuel en Caribbean Cabinet Products. Lee `README.md` completo antes de tocar nada.

## Montaje (una vez)
1. Crea un repo en la cuenta de GitHub de Samuel (pregúntale el nombre; sugerencia: `fabrica-of`) y sube este kit tal cual.
2. Instala las dependencias (sección 1 del README) y prueba con una OF existente: `./pipeline/correr_of.sh "<carpeta OF>" trabajo/ofNNN`.
3. Compara la verificación y las imágenes de `trabajo/ofNNN/revision/` con los planos. Corrige lo que no cuadre antes de seguir.
4. Pregúntale a Samuel qué hace distinto: nombres de archivos, columnas del listado, logo, a quién avisar y dónde publicar. Adapta los puntos de la sección 4 del README. No cambies los estándares de la sección 3 sin consultarlo.

## Por cada OF
1. Corre el proceso y revisa la verificación. Todo módulo del listado debe ser tocable o salir como «sin número en el plano».
2. Rótulos que no se leyeron: agrégalos a `correcciones.json` del trabajo y vuelve a correr. No edites `data.json` a mano.
3. Publica la app en Pages con una versión nueva y abre el enlace para comprobar que carga (imágenes, muebles tocables, cambio de área).
4. Dile a Samuel qué salió: enlace, PDF y alertas 🔴/🟡.

## Automatización
La sección 5 del README es una propuesta sin probar. Antes de activarla:
- Pide aprobación para crear la cuenta de servicio, el token de GitHub y el activador de Apps Script.
- Haz una prueba con una OF de práctica.

## Reglas
- Nunca afirmes que algo está publicado o verificado sin haberlo comprobado.
- No envíes mensajes ni correos sin la aprobación de Samuel.
- Nunca pierdas datos: si un listado trae algo que el parser no reconoce, se reporta, no se descarta.
