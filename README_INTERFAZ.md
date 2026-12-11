# Interfaz de Berraquito · UNAL Sede Manizales

Reemplaza la carpeta `web/` del repositorio `Chatbot-Normativa` por la de este paquete.
No requiere Node ni paso de compilación: FastAPI ya sirve `web/` (`app/main.py` no cambia).

    python -m uvicorn app.main:app --reload --port 8077
    http://127.0.0.1:8077            -> usa el chatbot real (POST /chat)
    http://127.0.0.1:8077/?demo=1    -> respuestas de ejemplo, para revisar el diseño sin corpus ni API key

## Qué hace
- Portada según el prompt: barra de audiencia, cabecera con firma institucional, buscador, 6 temas, "Qué es la aplicación", pie.
- Chat flotante de Berraquito (video en bucle y silenciado, onda verde, punto rojo, globo de saludo, escala desde la esquina,
  pantalla completa en móvil, Esc cierra). El buscador, los atajos y las tarjetas abren el chat con la pregunta ya enviada.
- Conectado al backend: el único punto de integración es `responder(pregunta)` en `app.js`.
  Convierte la respuesta de `/chat` (`respuesta`, `fuentes[{norma, articulo, url, estado_vigencia}]`) en texto + línea "Fuente".
  Si el backend falla, muestra un mensaje amable (no inventa normas).
- Modo claro y oscuro (botón en la cabecera; recuerda la elección), foco visible, `aria-live`, y sin animaciones con `prefers-reduced-motion`.
- Recursos livianos: el video de Berraquito pesa ~90 KB (los GIF originales pesaban ~7,8 MB cada uno).

## Por verificar antes de publicar
1. **Escudo oficial**: copia el archivo oficial a `web/assets/escudo-unal.png` (o cambia la ruta en `index.html`). Hoy no está y el
   encabezado simplemente no lo muestra. No lo redibujes: versión en color, fondo blanco, área de protección de 1/4 de su altura, mínimo 44 px.
2. **Paleta**: los verdes y rojos de `styles.css` (bloque `:root`) son aproximados. Cámbialos por los valores del PDF
   "PALETA_DE_COLOR_INSTITUCIONAL-2016". Todo usa esas variables.
3. **Tipografía**: la fuente oficial es Ancízar Sans. Hoy se usa Source Sans 3 (Google Fonts) como respaldo. Si publican Ancízar,
   añadan su `@font-face` en `styles.css`. Si no quieren depender de Google Fonts, descarguen Source Sans 3 y sírvanla desde `web/`.
4. **Aval de Unimedios**: toda pieza gráfica o digital con identidad institucional debe aprobarse antes de publicarse
   (el aval vence el 31 de diciembre del año de expedición).
5. **Normas citadas**: las fuentes salen del corpus real que ingesten. En `?demo=1` la única referencia es el Acuerdo 008 de 2008 (CSU),
   marcada como "Respuesta de ejemplo" y con "[fuente por verificar]".
6. **Selector de audiencia**: por ahora es visual; el contenido es solo para estudiantes.
7. **Mascota**: el nombre "Berraquito" se usa siempre; "el barranquero" aparece solo una vez, en el saludo del chat.
