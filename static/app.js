// Base Lista - lógica de la web (sin frameworks)

const TIPOS = {
  furgoneta: "Furgoneta", todoterreno: "Todoterreno",
  camion_ligero: "Camión ligero", camion_pesado: "Camión pesado",
};
const ESTADOS = { disponible: "Disponible", limitado: "Limitado", taller: "En taller" };

const $ = (sel) => document.querySelector(sel);

// Evita que una nota escrita por alguien se interprete como HTML.
function esc(texto) {
  const div = document.createElement("div");
  div.textContent = texto ?? "";
  // innerHTML no escapa las comillas, y esc también se usa dentro de atributos (title="...").
  return div.innerHTML.replaceAll('"', "&quot;").replaceAll("'", "&#39;");
}

function notificar(mensaje) {
  const n = $("#notificacion");
  n.textContent = mensaje;
  n.classList.add("visible");
  setTimeout(() => n.classList.remove("visible"), 2800);
}

async function api(ruta, opciones = {}) {
  const resp = await fetch(ruta, {
    headers: { "Content-Type": "application/json" },
    ...opciones,
  });
  const datos = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const error = new Error(typeof datos.detail === "string" ? datos.detail : "Error en el servidor");
    error.datos = datos;
    error.status = resp.status;
    throw error;
  }
  return datos;
}

function haceCuanto(iso) {
  const horas = Math.round((Date.now() - new Date(iso)) / 36e5);
  if (horas < 1) return "hace menos de 1 h";
  if (horas < 24) return `hace ${horas} h`;
  const dias = Math.round(horas / 24);
  return dias === 1 ? "hace 1 día" : `hace ${dias} días`;
}

// ---------- Pestañas ----------
document.querySelectorAll(".pestana").forEach((boton) => {
  boton.addEventListener("click", () => {
    document.querySelectorAll(".pestana").forEach((b) => b.classList.remove("activa"));
    document.querySelectorAll(".vista").forEach((v) => v.classList.remove("activa"));
    boton.classList.add("activa");
    $(`#vista-${boton.dataset.vista}`).classList.add("activa");
    if (boton.dataset.vista === "flota") cargarFlota();
    if (boton.dataset.vista === "historial") cargarSalidas();
    if (boton.dataset.vista === "partes") cargarPartes();
  });
});

// ---------- Problema 1: flota ----------
let vehiculoEditando = null;

async function cargarFlota() {
  try {
    const r = await api("/api/resumen");
    $("#n-disponible").textContent = r.disponible;
    $("#n-limitado").textContent = r.limitado;
    $("#n-taller").textContent = r.taller;
    $("#n-dudosos").textContent = r.datos_dudosos;

    const params = new URLSearchParams();
    if ($("#filtro-estado").value) params.set("estado", $("#filtro-estado").value);
    if ($("#filtro-tipo").value) params.set("tipo", $("#filtro-tipo").value);
    const vehiculos = await api(`/api/vehiculos?${params}`);

    $("#tabla-vehiculos").innerHTML = vehiculos.map((v) => `
      <tr>
        <td><strong>${esc(v.matricula)}</strong></td>
        <td>${TIPOS[v.tipo] ?? esc(v.tipo)}</td>
        <td>${v.capacidad_kg.toLocaleString("es-ES")} kg</td>
        <td><span class="estado ${v.estado}">${ESTADOS[v.estado]}</span></td>
        <td>${esc(v.nota_estado)}</td>
        <td>${haceCuanto(v.actualizado_en)}${v.dato_dudoso ? ' <span class="dudoso-marca" title="Dato antiguo: confírmalo">⚠ revisar</span>' : ""}</td>
        <td><button data-id="${v.id}" data-matricula="${esc(v.matricula)}" data-estado="${v.estado}">Cambiar</button></td>
      </tr>`).join("") || '<tr><td colspan="7">No hay vehículos con ese filtro.</td></tr>';
  } catch (e) {
    notificar(`No se pudo cargar la flota: ${e.message}`);
  }
}

$("#filtro-estado").addEventListener("change", cargarFlota);
$("#filtro-tipo").addEventListener("change", cargarFlota);

$("#tabla-vehiculos").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-id]");
  if (!b) return;
  vehiculoEditando = b.dataset.id;
  $("#dlg-matricula").textContent = b.dataset.matricula;
  $("#dlg-estado").value = b.dataset.estado;
  $("#dlg-nota").value = "";
  $("#dialogo-estado").showModal();
});

$("#dlg-cancelar").addEventListener("click", () => $("#dialogo-estado").close());

$("#form-estado").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    await api(`/api/vehiculos/${vehiculoEditando}/estado`, {
      method: "PATCH",
      body: JSON.stringify({
        estado: $("#dlg-estado").value,
        nota: $("#dlg-nota").value,
        actualizado_por: $("#dlg-quien").value,
      }),
    });
    $("#dialogo-estado").close();
    notificar("Estado actualizado");
    cargarFlota();
  } catch (e) {
    notificar(`No se pudo guardar: ${e.message}`);
  }
});

// ---------- Problema 5: partes inteligentes ----------
const SISTEMAS = {
  motor: "Motor", frenos: "Frenos", neumaticos: "Neumáticos", electrico: "Eléctrico",
  transmision: "Transmisión", suspension: "Suspensión", carroceria: "Carrocería",
  climatizacion: "Climatización", otro: "Otro",
};
let origenParte = "manual";

async function prepararFormularioPartes() {
  try {
    const op = await api("/api/partes/opciones");
    const opcionesSistema = op.sistemas.map((s) => `<option value="${s}">${SISTEMAS[s] ?? s}</option>`).join("");
    $("#p-sistema").insertAdjacentHTML("beforeend", opcionesSistema);
    $("#filtro-parte-sistema").insertAdjacentHTML("beforeend", opcionesSistema);
    $("#p-gravedad").insertAdjacentHTML("beforeend", Object.entries(op.gravedades)
      .map(([g, txt]) => `<option value="${g}">${g[0].toUpperCase() + g.slice(1)} · ${esc(txt)}</option>`).join(""));
  } catch (e) {
    notificar(`No se pudieron cargar las opciones: ${e.message}`);
  }
}

// Vista previa del estado. Es la MISMA regla que app/partes.py;
// el servidor la vuelve a aplicar al guardar, así que manda la del servidor.
function estadoPrevisto() {
  const g = $("#p-gravedad").value;
  if (!g) return null;
  if ($("#p-resuelto").checked) return "disponible";
  return { baja: "disponible", media: "limitado", alta: "taller" }[g];
}

function pintarEstadoPrevisto() {
  const est = estadoPrevisto();
  const el = $("#p-estado-resultante");
  el.className = `estado ${est ?? ""}`;
  el.textContent = est ? ESTADOS[est] : "—";
}
["#p-gravedad", "#p-resuelto"].forEach((s) => $(s).addEventListener("change", pintarEstadoPrevisto));
// Si el mecánico corrige algo a mano, el parte deja de contar como "hecho por la IA".
["#p-matricula", "#p-sistema", "#p-gravedad", "#p-sintoma", "#p-accion", "#p-resuelto"]
  .forEach((s) => $(s).addEventListener("input", () => { origenParte = "manual"; }));

function avisoParte(tipo, texto) {
  const a = $("#aviso-parte");
  a.className = `aviso ${tipo}`;
  a.textContent = texto;
}

$("#btn-interpretar-parte").addEventListener("click", async () => {
  const texto = $("#texto-parte").value.trim();
  if (texto.length < 5) return notificar("Escribe primero el parte");
  const boton = $("#btn-interpretar-parte");
  boton.disabled = true;
  boton.textContent = "Ordenando…";
  $("#dudas-parte").innerHTML = "";
  try {
    const d = await api("/api/partes/interpretar", { method: "POST", body: JSON.stringify({ texto }) });
    $("#p-matricula").value = d.matricula ?? "";
    $("#p-sistema").value = d.sistema ?? "";
    $("#p-gravedad").value = d.gravedad ?? "";
    $("#p-sintoma").value = d.sintoma ?? "";
    $("#p-accion").value = d.accion ?? "";
    $("#p-resuelto").checked = d.resuelto === true;
    origenParte = "ia";
    pintarEstadoPrevisto();
    const incompleto = !d.vehiculo_encontrado || !d.sistema || !d.gravedad || !d.sintoma;
    avisoParte(incompleto ? "atencion" : "ok", incompleto
      ? "La IA no ha podido completar todo el parte. Revisa los campos vacíos."
      : "Parte ordenado por la IA. Revísalo y confirma.");
    $("#dudas-parte").innerHTML = (d.dudas || []).map((x) => `<li>${esc(x)}</li>`).join("");
  } catch (e) {
    avisoParte("error", `${e.message}. Puedes rellenar el parte a mano.`);
    origenParte = "manual";
  } finally {
    boton.disabled = false;
    boton.textContent = "Ordenar con IA";
  }
});

$("#form-parte").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    const r = await api("/api/partes", {
      method: "POST",
      body: JSON.stringify({
        matricula: $("#p-matricula").value.trim(),
        sistema: $("#p-sistema").value,
        gravedad: $("#p-gravedad").value,
        resuelto: $("#p-resuelto").checked,
        sintoma: $("#p-sintoma").value.trim(),
        accion: $("#p-accion").value.trim(),
        autor: $("#p-autor").value.trim(),
        texto_original: $("#texto-parte").value.trim(),
        origen: origenParte,
      }),
    });
    notificar(`Parte guardado: ${r.vehiculo.matricula} queda «${ESTADOS[r.vehiculo.estado]}»`);
    const autor = $("#p-autor").value;
    $("#form-parte").reset();
    $("#p-autor").value = autor;
    $("#texto-parte").value = "";
    $("#dudas-parte").innerHTML = "";
    $("#aviso-parte").className = "aviso oculto";
    origenParte = "manual";
    pintarEstadoPrevisto();
    cargarPartes();
  } catch (e) {
    notificar(`No se pudo guardar: ${e.message}`);
  }
});

async function cargarPartes() {
  try {
    const params = new URLSearchParams();
    if ($("#filtro-parte-matricula").value.trim()) params.set("matricula", $("#filtro-parte-matricula").value.trim());
    if ($("#filtro-parte-sistema").value) params.set("sistema", $("#filtro-parte-sistema").value);
    const partes = await api(`/api/partes?${params}`);
    $("#tabla-partes").innerHTML = partes.map((p) => `
      <tr title="${esc(p.texto_original)}">
        <td>${new Date(p.creado_en).toLocaleString("es-ES", { dateStyle: "short", timeStyle: "short" })}</td>
        <td><strong>${esc(p.matricula)}</strong></td>
        <td>${SISTEMAS[p.sistema] ?? esc(p.sistema)}</td>
        <td>${esc(p.sintoma)}${p.accion ? `<br><small>→ ${esc(p.accion)}</small>` : ""}</td>
        <td><span class="gravedad ${p.gravedad}">${esc(p.gravedad)}</span>${p.resuelto ? " · resuelto" : ""}</td>
        <td><span class="estado ${p.estado_resultante}">${ESTADOS[p.estado_resultante]}</span></td>
        <td>${esc(p.autor)}${p.origen === "ia" ? '<span class="etiqueta-ia">IA</span>' : ""}</td>
      </tr>`).join("") || '<tr><td colspan="7">No hay partes con ese filtro.</td></tr>';
  } catch (e) {
    notificar(`No se pudieron cargar los partes: ${e.message}`);
  }
}
$("#filtro-parte-sistema").addEventListener("change", cargarPartes);
$("#filtro-parte-matricula").addEventListener("change", cargarPartes);
prepararFormularioPartes();

// ---------- Problema 4: nueva salida ----------
const NOMBRES_DATO = { personas: "personas", dias: "días", tipo_emergencia: "tipo de emergencia" };

function mostrarAviso(tipo, texto) {
  const a = $("#aviso-ia");
  a.className = `aviso ${tipo}`;
  a.textContent = texto;
}

$("#btn-interpretar").addEventListener("click", async () => {
  const texto = $("#texto-mision").value.trim();
  if (texto.length < 5) return notificar("Escribe primero la misión");
  const boton = $("#btn-interpretar");
  boton.disabled = true;
  boton.textContent = "Interpretando…";
  $("#dudas-ia").innerHTML = "";
  try {
    const d = await api("/api/salidas/interpretar", { method: "POST", body: JSON.stringify({ texto }) });
    $("#personas").value = d.personas ?? "";
    $("#dias").value = d.dias ?? "";
    $("#tipo-emergencia").value = d.tipo_emergencia ?? "";
    const faltan = Object.keys(NOMBRES_DATO).filter((k) => d[k] == null).map((k) => NOMBRES_DATO[k]);
    if (faltan.length) {
      mostrarAviso("atencion", `La IA no ha encontrado: ${faltan.join(", ")}. Complétalo a mano.`);
    } else {
      mostrarAviso("ok", "Datos extraídos por la IA. Revísalos antes de calcular.");
    }
    $("#dudas-ia").innerHTML = (d.dudas || []).map((x) => `<li>${esc(x)}</li>`).join("");
  } catch (e) {
    // Si la IA falla, la app no se rompe: se rellena a mano.
    mostrarAviso("error", `${e.message}. Puedes rellenar los datos a mano.`);
  } finally {
    boton.disabled = false;
    boton.textContent = "Interpretar con IA";
  }
});

function datosMision() {
  return {
    personas: Number($("#personas").value),
    dias: Number($("#dias").value),
    tipo_emergencia: $("#tipo-emergencia").value,
    descripcion: $("#texto-mision").value.trim(),
  };
}

$("#form-mision").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    const plan = await api("/api/salidas/plan", { method: "POST", body: JSON.stringify(datosMision()) });
    pintarPlan(plan);
  } catch (e) {
    notificar(`No se pudo calcular: ${e.message}`);
  }
});

function pintarPlan(plan) {
  $("#paso-plan").classList.remove("oculto");
  $("#avisos-plan").innerHTML = plan.completo
    ? '<div class="aviso ok">Plan completo: hay material y vehículos suficientes.</div>'
    : plan.avisos.map((a) => `<div class="aviso error">${esc(a)}</div>`).join("");

  $("#tabla-plan").innerHTML = plan.lineas.map((l) => `
    <tr>
      <td>${esc(l.nombre)}</td>
      <td>${l.necesario.toLocaleString("es-ES")} ${esc(l.unidad)}</td>
      <td>${l.disponible.toLocaleString("es-ES")}</td>
      <td>${l.a_cargar.toLocaleString("es-ES")}</td>
      <td class="${l.falta > 0 ? "falta" : ""}">${l.falta > 0 ? l.falta.toLocaleString("es-ES") : "—"}</td>
    </tr>`).join("");

  const t = plan.transporte;
  $("#peso-total").textContent =
    `Peso total a cargar: ${plan.peso_total_kg.toLocaleString("es-ES")} kg · ` +
    `Capacidad asignada: ${t.capacidad_kg.toLocaleString("es-ES")} kg`;
  $("#lista-vehiculos-plan").innerHTML = t.vehiculos
    .map((v) => `<li>${esc(v.matricula)} · ${TIPOS[v.tipo] ?? esc(v.tipo)}</li>`).join("")
    || "<li>No hay vehículos disponibles</li>";
  $("#paso-plan").scrollIntoView({ behavior: "smooth" });
}

$("#btn-guardar").addEventListener("click", async () => {
  try {
    const r = await api("/api/salidas", { method: "POST", body: JSON.stringify(datosMision()) });
    notificar(`Salida n.º ${r.id} guardada`);
  } catch (e) {
    notificar(`No se pudo guardar: ${e.message}`);
  }
});

// ---------- Historial ----------
const TIPOS_EMERGENCIA = { inundacion: "Inundación", incendio: "Incendio", terremoto: "Terremoto", otro: "Otro" };

async function cargarSalidas() {
  try {
    const salidas = await api("/api/salidas");
    $("#tabla-salidas").innerHTML = salidas.map((s) => `
      <tr>
        <td>${new Date(s.creada_en).toLocaleString("es-ES")}</td>
        <td>${esc(s.descripcion) || TIPOS_EMERGENCIA[s.tipo_emergencia]}</td>
        <td>${s.personas}</td>
        <td>${s.dias}</td>
        <td>${s.completo ? '<span class="estado disponible">Completo</span>' : '<span class="estado taller">Con faltas</span>'}</td>
      </tr>`).join("") || '<tr><td colspan="5">Todavía no hay salidas guardadas.</td></tr>';
  } catch (e) {
    notificar(`No se pudieron cargar las salidas: ${e.message}`);
  }
}

cargarFlota();
