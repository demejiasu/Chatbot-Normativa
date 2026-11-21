const chat = document.getElementById("chat");
const form = document.getElementById("formulario");
const input = document.getElementById("pregunta");
const enviar = document.getElementById("enviar");
const sugerencias = document.getElementById("sugerencias");

let sessionId = null;

// Markdown mínimo y seguro: se escapa TODO el HTML primero y luego solo se
// interpretan **negritas**, listas con guiones y párrafos.
function escapar(s) {
  return s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

function enLinea(s) {
  return escapar(s)
    .replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")
    .replace(/^#{1,6}\s*/, "");
}

function renderizar(contenedor, texto) {
  const bloques = texto.trim().split(/\n{2,}/);
  bloques.forEach((bloque) => {
    const lineas = bloque.split("\n");
    if (lineas.every((l) => /^\s*([-*•]|\d+\.)\s+/.test(l))) {
      const ordenada = /^\s*\d+\./.test(lineas[0]);
      const lista = document.createElement(ordenada ? "ol" : "ul");
      lineas.forEach((l) => {
        const li = document.createElement("li");
        li.innerHTML = enLinea(l.replace(/^\s*([-*•]|\d+\.)\s+/, ""));
        lista.appendChild(li);
      });
      contenedor.appendChild(lista);
    } else {
      const p = document.createElement("p");
      p.innerHTML = lineas.map(enLinea).join("<br>");
      contenedor.appendChild(p);
    }
  });
}

function burbuja(texto, clase) {
  const div = document.createElement("div");
  div.className = `mensaje ${clase}`;
  if (clase === "asistente") {
    renderizar(div, texto);
  } else {
    const p = document.createElement("p");
    p.textContent = texto;
    div.appendChild(p);
  }
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function indicadorEscribiendo() {
  const div = document.createElement("div");
  div.className = "mensaje asistente escribiendo";
  div.innerHTML = "<span></span><span></span><span></span>";
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function panelFuentes(fuentes) {
  if (!fuentes || fuentes.length === 0) return null;
  const cont = document.createElement("div");
  cont.className = "fuentes";
  const h = document.createElement("h4");
  h.textContent = "Fuentes citadas";
  cont.appendChild(h);
  fuentes.forEach((f) => {
    const linea = document.createElement("div");
    const a = document.createElement("a");
    a.href = f.url;
    a.target = "_blank";
    a.rel = "noopener";
    a.textContent = `${f.norma}, artículo ${f.articulo}`;
    linea.appendChild(a);
    if (f.estado_vigencia && f.estado_vigencia !== "vigente") {
      const badge = document.createElement("span");
      badge.className = `vigencia ${f.estado_vigencia}`;
      badge.textContent = f.estado_vigencia;
      linea.appendChild(badge);
    }
    cont.appendChild(linea);
  });
  return cont;
}

async function preguntar(texto) {
  burbuja(texto, "usuario");
  input.value = "";
  enviar.disabled = true;
  const typing = indicadorEscribiendo();

  try {
    const resp = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ pregunta: texto, session_id: sessionId }),
    });
    const data = await resp.json();
    sessionId = data.session_id;
    typing.remove();
    const b = burbuja(data.respuesta, "asistente");
    const fuentes = panelFuentes(data.fuentes);
    if (fuentes) b.appendChild(fuentes);
  } catch (e) {
    typing.remove();
    burbuja("No pude conectar con el servidor. Intenta de nuevo.", "asistente");
  } finally {
    enviar.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (e) => {
  e.preventDefault();
  const texto = input.value.trim();
  if (texto) preguntar(texto);
});

sugerencias.addEventListener("click", (e) => {
  if (e.target.classList.contains("chip")) preguntar(e.target.textContent);
});
