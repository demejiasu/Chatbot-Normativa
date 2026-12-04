# Mascota Berraquito e interfaz (registro retroactivo) · 2026-12-03 · Sneyder

**Objetivo:** crear una mascota basada en el barranquero, ave símbolo de Manizales, y una interfaz con la imagen de la universidad.

**Prompt (textual):**

Gemini, imagen de la mascota (con una fotografía de un barranquero tomada de internet):
> 1. Te he compartido la imagen de un Barranquero, un ave emblema de Manizales. Quiero usarlo como la mascota de mi aplicación, ayúdame creando la imagen de la mascota, para que yo pueda usarla en mi aplicación.
> 2. Me gusta mucho, ahora dámela sin otros elementos, solo el ave.
> 3. Esta esta perfecta. Esta será mi mascota. Ahora dame una imagen de ella pero esta vez con las alas abiertas.
> 4. Que se vean completas las alas abiertas.

Google Flow, video (8 s):
> 1. 3D stylized animation of a cute motmot bird character. The bird smoothly turns its head forward, blinks happily, and spreads its colorful wings wide open while staying standing on its feet. Its long racket-shaped tail feathers sway gently. Static camera, soft studio lighting, solid light gray background, Pixar style.
> 2. 3D stylized animation of a cute motmot bird character hovering gently in mid-air. The bird flaps its wings smoothly and continuously in a relaxed rhythm, bobbing slightly up and down while looking forward with a friendly expression and blinking occasionally. Its long racket-shaped tail feathers sway softly with the air movement. Seamless animation loop, static camera, soft studio lighting, solid light gray background, Pixar style.

Interfaz, prompt de Aura:
> # Rol
Actúa como diseñador de interfaces y desarrollador front-end senior, con
experiencia en portales universitarios accesibles y en español de Colombia.
# Objetivo
Crea la interfaz web de una aplicación para estudiantes de la Universidad
Nacional de Colombia, Sede Manizales, donde puedan buscar información
normativa y de procesos académicos y administrativos (matrícula,
evaluaciones, reintegro, cancelación, trabajo de grado, bienestar, derechos y
deberes). La aplicación incluye un chatbot llamado Berraquito. Es el apodo
con el que la comunidad llama al barranquero, ave emblemática de Manizales, y
es la mascota insignia de la aplicación.
# Referencia de estructura (no de identidad)
Toma como guía la estructura de https://www.unisabana.edu.co/. No copies su
marca, colores ni textos.
- Barra superior con selector de audiencia: "Soy: Estudiante, Aspirante,
Docente, Administrativo, Egresado".
- Cabecera con firma institucional a la izquierda y navegación corta a la
derecha.
- Sección principal con título grande, frase de apoyo y un buscador
protagonista.
- Tarjetas de temas frecuentes: etiqueta de categoría en mayúsculas, título y acción.
- Pie de página sobrio y widget de asistencia flotante abajo a la derecha.
# Identidad visual (Universidad Nacional de Colombia)
Sigue la Guía de identidad visual: https://identidad.unal.edu.co/guiaidentidad-visual/b-directrices-y-especificaciones/b1-elementos-de-identidadvisual/
- Color institucional: verde. Alterno: rojo, solo para acentos puntuales
(alertas, indicador de notificación). Complementarios: grises y tonos oscuros
de verde y rojo. Usa los valores exactos del PDF
"PALETA_DE_COLOR_INSTITUCIONAL-2016"; no inventes tonos.
- Tipografía: Ancízar (Ancízar Sans para la interfaz), con Source Sans 3 de
respaldo. La firma institucional va en Ancízar Sans Regular Itálica, con la
palabra "Nacional" destacada.
- Escudo: usa el archivo oficial adjunto, en su versión en color y sobre un
fondo blanco. Respeta un área de protección de 1/4 de su altura y no lo
muestres por debajo de 44 px de alto. No le apliques sombras, texturas,
reflejos, distorsiones ni cambios de proporción, y no lo redibujes.
- Superficies claras, mucho aire, esquinas redondeadas moderadas, botones
verdes con texto blanco. Incluye modo claro y modo oscuro con contraste AA
como mínimo.
# Mascota: Berraquito
- En la sección principal usa la imagen adjunta de Berraquito (cuerpo
completo, alas abiertas) en un marco rectangular de esquinas redondeadas, con
una etiqueta "Berraquito" en la base.
- En la burbuja del chat y en el avatar de la ventana usa el video o GIF
corto adjunto, en bucle y silenciado.
- Usa siempre el nombre "Berraquito". Menciona "el barranquero" solo una vez,
en el saludo del chat, para explicar el apodo.
# Chatbot Berraquito (elemento central)
1. Burbuja flotante fija abajo a la derecha, circular, de 80 a 90 px, con
Berraquito en movimiento. Lleva borde blanco, sombra suave, flotación
vertical lenta (unos 4 s), onda pulsante verde y un punto rojo de
notificación.
2. Globo de saludo junto a la burbuja: "¡Hola! Soy Berraquito. Pregúntame por
la normativa de la sede."
3. Al seleccionar la burbuja se abre la ventana de conversación, con
animación de escala desde la esquina:
- Encabezado verde oscuro con avatar animado, nombre "Berraquito", estado
"Asistente de normativa · UNAL Manizales" y botón de cerrar.
- Mensaje de bienvenida del bot, de 3 a 4 botones de preguntas rápidas,
campo de texto y botón de enviar.
- Indicador de "escribiendo…". Cada respuesta incluye una línea de Fuente
(nombre del acuerdo, resolución o circular, con su enlace oficial).
- Aviso permanente: "Berraquito orienta y no reemplaza el documento
oficial."
- En móvil ocupa toda la pantalla. Se cierra con Esc.
4. Las preguntas del buscador y de las tarjetas de temas abren el chat con
esa pregunta ya enviada.
# Contenido
Mensaje de bienvenida (sección principal)
- Etiqueta: "Normativa estudiantil · Sede Manizales"
- Título: "Bienvenidos. Aquí encuentran la norma que necesitan."
- Texto: "Pregunta por matrícula, evaluaciones, reintegros, trabajos de grado
o cualquier proceso de la Universidad Nacional de Colombia Sede Manizales.
Berraquito te responde y te lleva al documento oficial."
- Buscador con botón "Preguntar" y estos atajos: Cancelar asignatura,
P.A.P.A., Reintegro, Trabajo de grado.
Texto "Qué es la aplicación"
"Esta aplicación reúne la normativa y los procedimientos académicos y
administrativos de la Universidad Nacional de Colombia Sede Manizales, y la
pone al alcance de los estudiantes con lenguaje claro. Puedes buscar por tema
o conversar con Berraquito, el asistente de la sede. Él entiende tu pregunta,
te explica la regla aplicable y te indica la fuente: acuerdo, resolución o
circular, con su enlace oficial."
- Aviso: "Berraquito orienta, no reemplaza la norma. Para decisiones que te
afecten, confirma siempre en el documento oficial o con tu Secretaría de
Facultad."
- Tres pasos: Busca o pregunta, Recibe una respuesta clara, Consulta la
fuente oficial.
Temas frecuentes (6 tarjetas)
Matrícula y reserva de cupo · Calificaciones, revisión y P.A.P.A. ·
Reintegro, cancelación y retiro · Trabajo de grado y titulación · Apoyos y
bienestar universitario · Derechos, deberes y régimen disciplinario.
Saludo del chat
"¡Hola! Soy Berraquito, el barranquero, ave símbolo de Manizales, y te
acompaño con la normativa de la Universidad Nacional de Colombia Sede
Manizales. Pregúntame por un proceso o una norma, por ejemplo cancelar una
asignatura o pedir un reintegro."
# Requisitos técnicos y de calidad
- Una sola página responsive (probar a 390 px y a 1280 px), sin scroll
horizontal.
- Accesible: foco visible, etiquetas en los campos, aria-label en la burbuja
y el diálogo, aria-live en los mensajes. Con prefers-reduced-motion se
desactivan la flotación, la onda y las animaciones.
- Respuestas del chat simuladas por ahora y marcadas como "Respuestas de
ejemplo". Deja un único punto de integración, responder(pregunta), para
conectar después el servicio real de búsqueda normativa, que debe devolver
texto, fuente y URL.
- Todo el texto en español de Colombia, con tono cercano y respetuoso y
frases cortas.
- No inventes números de acuerdos ni artículos: cita solo normas verificadas
o deja el marcador "[fuente por verificar]".
# Entregables
El código completo de la interfaz y una lista breve de lo que debo reemplazar
o verificar (paleta, tipografía, normas reales).


Primera parte del proyecto, de Daniel: el prompt no se conservó.

**Qué hizo la IA:**
- Gemini generó la mascota a partir de la foto y luego la versión con alas abiertas.
- Google Flow generó los clips de video a partir de esas imágenes.
- [Herramienta usada] generó la carpeta `web/` a partir del prompt de la compañera.

**Qué revisamos o corregimos nosotros:**
- La primera versión de Gemini traía insignias y una tablet con el logo "Manizales guía turístico". Pedimos dejar solo el ave.
- En la versión con alas abiertas, las alas salían recortadas. Pedimos que se vieran completas.
- En Flow escribimos el prompt en inglés y con detalles concretos: cámara fija, fondo gris liso, cola de raqueta. El segundo clip se pidió como bucle continuo para usarlo de animación.
- La compañera exigió en el prompt no inventar acuerdos ni artículos, accesibilidad y un único punto de integración, `responder(pregunta)`.
- Lección: no guardamos todos los prompts de las primeras etapas. Desde ahora cada prompt va a esta bitácora.
- Pendiente: escudo oficial, paleta y tipografía oficiales, y aval de Unimedios.

**Archivos modificados:** `web/app.js`, `web/index.html`, `web/styles.css`, `web/assets/`, `README_INTERFAZ.md` (commit `b900b71`).

**Resultado:** funcionó. La interfaz se ve en modo demo. Falta probarla con respuestas reales.