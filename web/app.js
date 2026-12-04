/* Normativa estudiantil UNAL Manizales · Berraquito
 *
 * Único punto de integración con el servicio de búsqueda normativa:
 *     responder(pregunta)  ->  { texto, fuentes: [{ nombre, detalle, url, estado }], ejemplo? }
 * Conecta con POST /chat (FastAPI). Con ?demo=1 usa respuestas de ejemplo, útil
 * para revisar el diseño sin backend ni corpus.
 */
(function () {
  "use strict";

  var DEMO = new URLSearchParams(location.search).has("demo");
  var API_CHAT = (window.BERRAQUITO_API || "") + "/chat";
  var reducirMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var esMovil = function () { return window.matchMedia("(max-width: 640px)").matches; };

  var SALUDO =
    "¡Hola! Soy Berraquito, el barranquero, ave símbolo de Manizales, y te acompaño con la normativa de la " +
    "Universidad Nacional de Colombia Sede Manizales. Pregúntame por un proceso o una norma, por ejemplo " +
    "cancelar una asignatura o pedir un reintegro.";

  var RAPIDAS = [
    { etiqueta: "Cancelar una asignatura", pregunta: "¿Cómo cancelo una asignatura?" },
    { etiqueta: "¿Qué es el P.A.P.A.?", pregunta: "¿Qué es el P.A.P.A. y cómo se calcula?" },
    { etiqueta: "Pedir un reintegro", pregunta: "¿Cómo solicito el reintegro?" },
    { etiqueta: "Trabajo de grado", pregunta: "¿Cómo funciona el trabajo de grado?" }
  ];

  var $ = function (id) { return document.getElementById(id); };
  var lanzador = $("lanzador"), ventana = $("ventana"), widget = $("widget");
  var globo = $("globo"), mensajes = $("mensajes"), rapidas = $("rapidas");
  var formChat = $("entrada"), campoChat = $("entrada-campo"), btnEnviar = $("enviar");

  var sessionId = null;
  var ocupado = false;
  var iniciado = false;

  function guardar(k, v) { try { sessionStorage.setItem(k, v); } catch (e) {} }
  function leer(k) { try { return sessionStorage.getItem(k); } catch (e) { return null; } }

  /* ---------------------------------------------------------------------
   * Integración con el servicio de búsqueda normativa
   * ------------------------------------------------------------------- */
  function responderDemo(pregunta) {
    return new Promise(function (ok) {
      setTimeout(function () {
        ok({
          ejemplo: true,
          texto:
            "Esta es una respuesta de ejemplo a tu pregunta: «" + pregunta + "». " +
            "Aquí Berraquito te explicaría la regla aplicable con frases cortas y te indicaría la fuente. " +
            "[fuente por verificar]",
          fuentes: [{
            nombre: "Estatuto Estudiantil (Acuerdo 008 de 2008, Consejo Superior Universitario)",
            detalle: "",
            url: "https://legal.unal.edu.co/rlunal/home/doc.jsp?d_i=34983",
            estado: "vigente"
          }]
        });
      }, 900);
    });
  }

  function responder(pregunta) {
    if (DEMO) return responderDemo(pregunta);
    return fetch(API_CHAT, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pregunta: pregunta, session_id: sessionId })
    }).then(function (resp) {
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      return resp.json();
    }).then(function (data) {
      sessionId = data.session_id || sessionId;
      return {
        texto: data.respuesta,
        fuentes: (data.fuentes || []).map(function (f) {
          return {
            nombre: f.norma,
            detalle: f.articulo ? "artículo " + f.articulo : "",
            url: f.url,
            estado: f.estado_vigencia
          };
        })
      };
    });
  }

  /* ---------------------------------------------------------------------
   * Render seguro de texto (se escapa TODO el HTML; solo negritas, listas, párrafos)
   * ------------------------------------------------------------------- */
  function escapar(s) {
    return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function enLinea(s) {
    return escapar(s).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>").replace(/^#{1,6}\s*/, "");
  }
  function renderizar(cont, texto) {
    texto.trim().split(/\n{2,}/).forEach(function (bloque) {
      var lineas = bloque.split("\n");
      var esLista = lineas.every(function (l) { return /^\s*([-*•]|\d+\.)\s+/.test(l); });
      if (esLista) {
        var lista = document.createElement(/^\s*\d+\./.test(lineas[0]) ? "ol" : "ul");
        lineas.forEach(function (l) {
          var li = document.createElement("li");
          li.innerHTML = enLinea(l.replace(/^\s*([-*•]|\d+\.)\s+/, ""));
          lista.appendChild(li);
        });
        cont.appendChild(lista);
      } else {
        var p = document.createElement("p");
        p.innerHTML = lineas.map(enLinea).join("<br>");
        cont.appendChild(p);
      }
    });
  }

  function bajar() { mensajes.scrollTop = mensajes.scrollHeight; }

  function mensajeUsuario(texto) {
    var d = document.createElement("div");
    d.className = "msg msg--user";
    var p = document.createElement("p");
    p.textContent = texto;
    d.appendChild(p);
    mensajes.appendChild(d);
    bajar();
  }

  function mensajeBot(res) {
    var d = document.createElement("div");
    d.className = "msg msg--bot";
    renderizar(d, res.texto);

    if (res.fuentes && res.fuentes.length) {
      var f = document.createElement("div");
      f.className = "msg__fuente";
      res.fuentes.forEach(function (fu, i) {
        var item = document.createElement("div");
        item.className = "item";
        item.appendChild(document.createTextNode("Fuente: "));
        var a = document.createElement("a");
        a.href = fu.url;
        a.target = "_blank";
        a.rel = "noopener";
        a.textContent = fu.nombre + (fu.detalle ? ", " + fu.detalle : "");
        item.appendChild(a);
        var sr = document.createElement("span");
        sr.className = "sr-only";
        sr.textContent = " (se abre en una pestaña nueva)";
        item.appendChild(sr);
        if (fu.estado && fu.estado !== "vigente") {
          var b = document.createElement("span");
          b.className = "vigencia";
          b.textContent = fu.estado;
          item.appendChild(b);
        }
        f.appendChild(item);
      });
      d.appendChild(f);
    }
    if (res.ejemplo) {
      var e = document.createElement("span");
      e.className = "msg__ejemplo";
      e.textContent = "Respuesta de ejemplo";
      d.appendChild(e);
    }
    mensajes.appendChild(d);
    bajar();
  }

  function indicador() {
    var d = document.createElement("div");
    d.className = "msg msg--bot escribiendo";
    d.innerHTML = "<span>Berraquito está escribiendo</span><i></i><i></i><i></i>";
    mensajes.appendChild(d);
    bajar();
    return d;
  }

  /* ---------------------------------------------------------------------
   * Conversación
   * ------------------------------------------------------------------- */
  function iniciarConversacion() {
    if (iniciado) return;
    iniciado = true;
    mensajeBot({ texto: SALUDO, fuentes: [] });
    RAPIDAS.forEach(function (r) {
      var b = document.createElement("button");
      b.type = "button";
      b.className = "rapida";
      b.textContent = r.etiqueta;
      b.addEventListener("click", function () { preguntar(r.pregunta); });
      rapidas.appendChild(b);
    });
    if (DEMO) $("demo-aviso").hidden = false;
  }

  function preguntar(texto) {
    texto = (texto || "").trim();
    if (!texto || ocupado) return;
    abrirChat();
    rapidas.textContent = "";
    mensajeUsuario(texto);
    ocupado = true;
    campoChat.disabled = true;
    btnEnviar.disabled = true;
    var typing = indicador();

    responder(texto).then(function (res) {
      typing.remove();
      mensajeBot(res);
    }).catch(function () {
      typing.remove();
      mensajeBot({
        texto: "No pude consultar la normativa en este momento. Intenta de nuevo en unos segundos. " +
               "Si el problema sigue, confirma en el documento oficial o con tu Secretaría de Facultad.",
        fuentes: []
      });
    }).then(function () {
      ocupado = false;
      campoChat.disabled = false;
      btnEnviar.disabled = false;
      campoChat.focus();
    });
  }

  formChat.addEventListener("submit", function (e) {
    e.preventDefault();
    var t = campoChat.value;
    campoChat.value = "";
    preguntar(t);
  });

  /* ---------------------------------------------------------------------
   * Apertura y cierre de la ventana
   * ------------------------------------------------------------------- */
  function abrirChat() {
    if (!ventana.hidden) return;
    iniciarConversacion();
    globo.hidden = true;
    guardar("berraquito-globo", "1");
    $("lanzador-punto").classList.add("oculto");
    ventana.hidden = false;
    widget.classList.add("abierto");
    lanzador.setAttribute("aria-expanded", "true");
    void ventana.offsetWidth; // fuerza el reflujo para animar la escala
    ventana.classList.add("visible");
    if (esMovil()) document.body.style.overflow = "hidden";
    reproducirVideos();
    setTimeout(function () { campoChat.focus(); }, reducirMovimiento ? 0 : 200);
  }

  function cerrarChat() {
    if (ventana.hidden) return;
    ventana.classList.remove("visible");
    widget.classList.remove("abierto");
    lanzador.setAttribute("aria-expanded", "false");
    document.body.style.overflow = "";
    setTimeout(function () { ventana.hidden = true; }, reducirMovimiento ? 0 : 200);
    lanzador.focus();
  }

  lanzador.addEventListener("click", function () {
    if (ventana.hidden) abrirChat(); else cerrarChat();
  });
  $("ventana-cerrar").addEventListener("click", cerrarChat);
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && !ventana.hidden) cerrarChat();
  });

  // Globo de saludo
  $("globo-cerrar").addEventListener("click", function () {
    globo.hidden = true;
    guardar("berraquito-globo", "1");
  });
  if (!leer("berraquito-globo")) {
    setTimeout(function () { if (ventana.hidden) globo.hidden = false; }, 1200);
    // El saludo se retira solo para no tapar el contenido.
    setTimeout(function () { globo.hidden = true; }, 11000);
  }

  /* ---------------------------------------------------------------------
   * Buscador, atajos y tarjetas: abren el chat con la pregunta ya enviada
   * ------------------------------------------------------------------- */
  $("buscador").addEventListener("submit", function (e) {
    e.preventDefault();
    var campo = $("buscador-campo");
    var t = campo.value;
    campo.value = "";
    preguntar(t);
  });
  document.querySelectorAll("[data-pregunta]").forEach(function (el) {
    el.addEventListener("click", function () { preguntar(el.getAttribute("data-pregunta")); });
  });

  /* ---------------------------------------------------------------------
   * Selector de audiencia
   * ------------------------------------------------------------------- */
  var nota = $("nota-audiencia");
  document.querySelectorAll(".audiencia__op").forEach(function (btn) {
    btn.addEventListener("click", function () {
      document.querySelectorAll(".audiencia__op").forEach(function (b) {
        b.setAttribute("aria-pressed", b === btn ? "true" : "false");
      });
      nota.hidden = btn.getAttribute("data-audiencia") === "Estudiante";
    });
  });

  /* ---------------------------------------------------------------------
   * Tema claro / oscuro
   * ------------------------------------------------------------------- */
  var temaBtn = $("tema-btn");
  function temaActual() {
    var t = document.documentElement.dataset.tema;
    if (t) return t;
    return window.matchMedia("(prefers-color-scheme: dark)").matches ? "oscuro" : "claro";
  }
  function pintarTema() {
    var oscuro = temaActual() === "oscuro";
    temaBtn.setAttribute("aria-pressed", oscuro ? "true" : "false");
    temaBtn.setAttribute("aria-label", oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro");
    $("tema-icono").textContent = oscuro ? "☀" : "☾";
  }
  temaBtn.addEventListener("click", function () {
    var nuevo = temaActual() === "oscuro" ? "claro" : "oscuro";
    document.documentElement.dataset.tema = nuevo;
    try { localStorage.setItem("berraquito-tema", nuevo); } catch (e) {}
    pintarTema();
  });
  pintarTema();

  /* ---------------------------------------------------------------------
   * Video de Berraquito: en bucle y silenciado; quieto con movimiento reducido
   * ------------------------------------------------------------------- */
  function reproducirVideos() {
    document.querySelectorAll(".video-berraquito").forEach(function (v) {
      v.muted = true;
      if (reducirMovimiento) { v.pause(); return; }
      var p = v.play();
      if (p && p.catch) p.catch(function () { /* se queda el póster */ });
    });
  }
  reproducirVideos();
})();
