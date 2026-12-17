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

// Animación 3D al guardar: tipo = estado | carga | reponer | parte. Es solo decoración:
// el texto lo anuncia notificar(). Con movimiento reducido no se muestra.
const SELLOS = { estado: "Actualizado", carga: "Cargada", reponer: "Repuesto", parte: "Archivado", taller: "Revisado" };
let relojCelebracion;
function celebrar(tipo, texto, sello = SELLOS[tipo]) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const cont = $("#celebracion");
  cont.replaceChildren($("#tpl-celebracion").content.cloneNode(true));  // copia nueva: la animación empieza de cero
  cont.className = `celebracion celebra-${tipo}`;
  cont.querySelector(".cel-sello").textContent = sello;
  cont.querySelector(".cel-texto").textContent = texto;
  clearTimeout(relojCelebracion);
  relojCelebracion = setTimeout(() => cont.replaceChildren(), tipo === "taller" ? 3700 : 2900);
}

function notificar(mensaje) {
  const n = $("#notificacion");
  n.textContent = mensaje;
  n.classList.add("visible");
  setTimeout(() => n.classList.remove("visible"), 2800);
}

// Nombres legibles de los campos que el servidor puede rechazar (error 422)
const NOMBRES_CAMPO = {
  personas: "personas", dias: "días", tipo_emergencia: "tipo de emergencia", texto: "texto",
  matricula: "matrícula", sistema: "sistema", gravedad: "gravedad", sintoma: "síntoma",
  autor: "firmado por", actualizado_por: "quién lo actualiza", cantidad: "cantidad", nota: "nota",
};

function mensajeDeError(status, datos) {
  if (typeof datos.detail === "string") return datos.detail;
  if (status === 422) {
    // FastAPI devuelve una lista de errores: nombramos el primer campo con problemas
    const campo = datos.detail?.[0]?.loc?.at(-1);
    return `Revisa el campo «${NOMBRES_CAMPO[campo] ?? "del formulario"}»: el valor no es válido o falta`;
  }
  return `Error en el servidor (código ${status})`;
}

// Cargas de datos (GET) que llevan más de 3 s: mientras haya alguna, se ve «Arrancando la base…».
// Las llamadas a la IA (POST) no cuentan: pueden tardar más y ya avisan en su propio botón.
let peticionesLentas = 0;

async function api(ruta, opciones = {}) {
  let resp;
  let lenta = false;
  const reloj = opciones.method ? null : setTimeout(() => {
    lenta = true;
    peticionesLentas++;
    $("#aviso-arranque").classList.remove("oculto");
  }, 3000);
  try {
    resp = await fetch(ruta, { headers: { "Content-Type": "application/json" }, ...opciones });
  } catch {
    throw new Error("No hay conexión con el servidor. Comprueba la red y vuelve a intentarlo");
  } finally {
    clearTimeout(reloj);
    if (lenta && --peticionesLentas === 0) $("#aviso-arranque").classList.add("oculto");
  }
  const datos = await resp.json().catch(() => ({}));
  // Sesión caducada o cerrada: se vuelve a pedir el usuario (salvo en las propias llamadas de sesión)
  if (resp.status === 401 && !["/api/login", "/api/sesion"].includes(ruta)) {
    usuario = null;
    pintarSesion();
    pedirLogin(vistaActual === "inicio" ? null : vistaActual);
  }
  if (!resp.ok) {
    const error = new Error(mensajeDeError(resp.status, datos));
    error.datos = datos;
    error.status = resp.status;
    throw error;
  }
  return datos;
}

// Endpoint que el servidor aún no tiene: GET da 404 y POST da 405 (responde la web estática),
// con estos textos genéricos; un 404 propio de la API trae otro mensaje.
const noDisponible = (e) => ["Not Found", "Method Not Allowed"].includes(e.message);

function haceCuanto(iso) {
  const horas = Math.round((Date.now() - new Date(iso)) / 36e5);
  if (horas < 1) return "hace menos de 1 h";
  if (horas < 24) return `hace ${horas} h`;
  const dias = Math.round(horas / 24);
  return dias === 1 ? "hace 1 día" : `hace ${dias} días`;
}

// ---------- Pestañas ----------
const ORDEN_VISTAS = [...document.querySelectorAll(".pestana")].map((b) => b.dataset.vista);
let vistaActual = "inicio";

function mostrarVista(vista) {
  // Todo menos Inicio pide sesión: se abre el login y, al entrar, se sigue a donde ibas
  if (vista !== "inicio" && !usuario) return pedirLogin(vista);
  const cambiar = () => {
    document.querySelectorAll(".pestana").forEach((b) => {
      const activa = b.dataset.vista === vista;
      b.classList.toggle("activa", activa);
      // aria-current dice a los lectores de pantalla en qué sección estás
      if (activa) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
    });
    document.querySelectorAll(".vista").forEach((v) => v.classList.toggle("activa", v.id === `vista-${vista}`));
    window.scrollTo({ top: 0 });
  };
  // Transición de vista: la nueva entra por el lado hacia el que vas en el menú.
  // Sin soporte en el navegador, o con movimiento reducido, cambia directamente.
  if (vista !== vistaActual && document.startViewTransition && !pocoMovimiento) {
    document.documentElement.dataset.direccion =
      ORDEN_VISTAS.indexOf(vista) > ORDEN_VISTAS.indexOf(vistaActual) ? "adelante" : "atras";
    document.startViewTransition(cambiar);
  } else {
    cambiar();
  }
  vistaActual = vista;
  if (vista === "inicio") cargarInicio();
  if (vista === "flota") cargarFlota();
  if (vista === "historial") cargarSalidas();
  if (vista === "partes") cargarPartes();
  if (vista === "inventario") cargarInventario();
}

document.querySelectorAll(".pestana").forEach((boton) => {
  boton.addEventListener("click", () => mostrarVista(boton.dataset.vista));
});
// Botones de la portada que llevan a otra sección
document.querySelectorAll("[data-ir]").forEach((boton) => {
  boton.addEventListener("click", () => mostrarVista(boton.dataset.ir));
});

// ---------- Sesión ----------
const NOMBRES_USUARIO = { jefatura: "Jefatura", taller: "Taller", almacen: "Almacén" };
let usuario = null;          // puesto con sesión iniciada, o null
let vistaTrasLogin = null;   // a dónde ir después de entrar

function pintarSesion() {
  // El nombre del puesto va aparte para poder ocultarlo en pantallas estrechas
  $("#btn-sesion").innerHTML = usuario
    ? `<span class="sesion-puesto">${esc(NOMBRES_USUARIO[usuario])} · </span>Salir` : "Entrar";
  if (!usuario) $("#contador-alertas").classList.add("oculto");
}

const CLAVE_PUESTO = "base-lista-puesto";   // recuerda el último puesto (no la contraseña)

function mostrarClave(ver) {
  $("#login-clave").type = ver ? "text" : "password";
  $("#ver-clave-texto").textContent = ver ? "Ocultar" : "Mostrar";
  $("#ojo-uso").setAttribute("href", ver ? "#i-ojo-no" : "#i-ojo");
  $("#ver-clave").setAttribute("aria-pressed", ver);
}
$("#ver-clave").addEventListener("click", () => {
  mostrarClave($("#login-clave").type === "password");
  $("#login-clave").focus();
});
// Un fallo típico al teclear la contraseña: avisar si Bloq Mayús está activado
$("#login-clave").addEventListener("keyup", (ev) => {
  const mayus = !!ev.getModifierState?.("CapsLock");
  const estabaAviso = !$("#aviso-mayus").classList.contains("oculto");
  $("#aviso-mayus").classList.toggle("oculto", !mayus);
  if (mayus && !estabaAviso) hormigaDice("¡Ojo! Tienes Bloq Mayús activado.", "preocupada");
  if (!mayus && estabaAviso) hormigaDice("Mucho mejor. Sigue cuando quieras.", "reposo");
});

// ---------- Mascota del login: Sargento Carga reacciona a lo que haces ----------
const DURACION_ANIM = { saludo: 1200, contenta: 1000 };   // animaciones que se hacen una vez y vuelven a reposo
const DICHO_PUESTO = {
  jefatura: "Jefatura: desde aquí se ve toda la base de un vistazo.",
  taller: "Taller: ¿qué vehículo toca revisar hoy?",
  almacen: "Almacén: aquí se cuenta cada caja.",
};
let hormigaTemporizador = null;
function hormigaDice(texto, animacion, vuelveA = "reposo") {
  const hormiga = $("#login-hormiga"), boc = $("#login-dicho").parentElement;
  clearTimeout(hormigaTemporizador);
  if (texto) {
    $("#login-dicho").textContent = texto;   // textContent: nunca HTML
    boc.classList.remove("cambia"); void boc.offsetWidth; boc.classList.add("cambia");
  }
  hormiga.dataset.anim = animacion;
  if (DURACION_ANIM[animacion]) {
    hormigaTemporizador = setTimeout(() => { hormiga.dataset.anim = vuelveA; }, DURACION_ANIM[animacion]);
  }
}
const puestoLogin = () => document.querySelector('input[name="login-puesto"]:checked').value;
function ponerPuesto(valor) {
  const radio = document.querySelector(`input[name="login-puesto"][value="${valor}"]`)
    || document.querySelector('input[name="login-puesto"][value="jefatura"]');
  radio.checked = true;
}
document.querySelectorAll('input[name="login-puesto"]').forEach((r) =>
  r.addEventListener("change", () => hormigaDice(DICHO_PUESTO[r.value], "contenta")));
$("#login-clave").addEventListener("input", () => {
  // Escribir de nuevo borra el aviso de error anterior y la mascota se tranquiliza
  if (!$("#aviso-login").classList.contains("oculto")) {
    $("#aviso-login").classList.add("oculto");
    hormigaDice("Sigue, sigue. Te estoy mirando.", "reposo");
  }
});
$("#dialogo-login").addEventListener("close", () => clearTimeout(hormigaTemporizador));

function pedirLogin(vista) {
  vistaTrasLogin = vista;
  if ($("#dialogo-login").open) return;
  $("#aviso-login").classList.add("oculto");
  $("#login-clave").value = "";
  ponerPuesto(localStorage.getItem(CLAVE_PUESTO) || "jefatura");
  mostrarClave(false);
  $("#aviso-mayus").classList.add("oculto");
  $("#login-entrar").disabled = false;
  $("#dialogo-login").showModal();
  hormigaDice("¡A sus órdenes! Identifícate para entrar a la base.", "saludo");
  $("#login-clave").focus();
}

// Lo que necesita sesión se carga al entrar (y no antes, para no recibir 401)
function alEntrar() {
  pintarSesion();
  cargarAlertas();
  prepararFormularioPartes();
}

async function comprobarSesion() {
  try {
    usuario = (await api("/api/sesion")).usuario;
    alEntrar();
  } catch {
    usuario = null;
    pintarSesion();
  }
}

$("#form-login").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  const puesto = puestoLogin();
  $("#login-entrar").disabled = true;
  hormigaDice("Comprobando tus credenciales…", "pensando");
  try {
    const r = await api("/api/login", {
      method: "POST",
      body: JSON.stringify({ usuario: puesto, clave: $("#login-clave").value }),
    });
    usuario = r.usuario;
    localStorage.setItem(CLAVE_PUESTO, puesto);
    hormigaDice(`¡Adelante, ${NOMBRES_USUARIO[usuario]}! La base está lista.`, "contenta");
    // Un instante para ver a la mascota celebrar (sin movimiento reducido, entra directamente)
    if (!pocoMovimiento) await new Promise((fin) => setTimeout(fin, 900));
    $("#dialogo-login").close();
    alEntrar();
    notificar(`Sesión iniciada: ${NOMBRES_USUARIO[usuario]}`);
    if (vistaTrasLogin) mostrarVista(vistaTrasLogin);
  } catch (e) {
    avisoEn($("#aviso-login"), "error", e.message);
    hormigaDice("Esa clave no es. Revísala e inténtalo otra vez.", "preocupada");
    const cuerpo = document.querySelector(".login-cuerpo");
    cuerpo.classList.remove("sacude"); void cuerpo.offsetWidth; cuerpo.classList.add("sacude");
    $("#login-clave").select();
  } finally {
    $("#login-entrar").disabled = false;
  }
});
$("#login-cancelar").addEventListener("click", () => $("#dialogo-login").close());

$("#btn-sesion").addEventListener("click", async () => {
  if (!usuario) return pedirLogin(null);
  await api("/api/logout", { method: "POST" }).catch(() => {});
  usuario = null;
  pintarSesion();
  mostrarVista("inicio");
  notificar("Sesión cerrada");
});

// ---------- Inicio: cifras en vivo ----------
const pocoMovimiento = matchMedia("(prefers-reduced-motion: reduce)").matches;

// Cuenta de 0 al valor en menos de un segundo (o lo pone directamente si se pide menos movimiento)
function contar(el, valor, sufijo = "") {
  if (pocoMovimiento) { el.textContent = valor + sufijo; return; }
  const inicio = performance.now();
  const paso = (t) => {
    const avance = Math.min(1, (t - inicio) / 900);
    el.textContent = Math.round(valor * (1 - (1 - avance) ** 3)) + sufijo;  // frena al final
    if (avance < 1) requestAnimationFrame(paso);
  };
  requestAnimationFrame(paso);
}

// Tarjetas «Para quién»: se inclinan hacia el ratón (solo con ratón y sin preferencia de menos movimiento)
if (!pocoMovimiento && matchMedia("(pointer: fine)").matches) {
  document.querySelectorAll(".inclinable").forEach((tarjeta) => {
    tarjeta.addEventListener("pointermove", (ev) => {
      const r = tarjeta.getBoundingClientRect();
      const x = (ev.clientX - r.left) / r.width - 0.5;   // de -0,5 a 0,5
      const y = (ev.clientY - r.top) / r.height - 0.5;
      tarjeta.style.setProperty("--ry", `${x * 14}deg`);
      tarjeta.style.setProperty("--rx", `${-y * 14}deg`);
    });
    tarjeta.addEventListener("pointerleave", () => {
      tarjeta.style.removeProperty("--rx");
      tarjeta.style.removeProperty("--ry");
    });
  });
}
async function cargarInicio() {
  try {
    const r = await api("/api/resumen");
    if (r.total) contar($("#c-lista"), Math.round((r.disponible / r.total) * 100), " %");
    contar($("#c-disponibles"), r.disponible);
    contar($("#c-taller"), r.taller);
    contar($("#c-total"), r.total);
    $("#aviso-cifras").classList.add("oculto");
  } catch (e) {
    // Sin cifras la portada sigue sirviendo: guiones y un aviso discreto.
    $("#aviso-cifras").classList.remove("oculto");
  }
}

// ---------- Problema 1: flota ----------
let vehiculoEditando = null;
let vehiculosCargados = [];  // última lista del servidor; la búsqueda filtra sobre ella sin volver a pedirla
let soloDudosos = false;

async function cargarFlota() {
  cargarAlertas();
  try {
    const r = await api("/api/resumen");
    contar($("#n-disponible"), r.disponible);
    contar($("#n-limitado"), r.limitado);
    contar($("#n-taller"), r.taller);
    contar($("#n-dudosos"), r.datos_dudosos);
    // Barra de reparto: cada tramo mide lo que su estado pesa en la flota
    const barra = $("#barra-flota");
    ["disponible", "limitado", "taller"].forEach((e) => barra.style.setProperty(`--${e}`, r[e] || 0));

    const params = new URLSearchParams();
    if ($("#filtro-estado").value) params.set("estado", $("#filtro-estado").value);
    if ($("#filtro-tipo").value) params.set("tipo", $("#filtro-tipo").value);
    vehiculosCargados = await api(`/api/vehiculos?${params}`);
    pintarVehiculos();
  } catch (e) {
    notificar(`No se pudo cargar la flota: ${e.message}`);
  }
}

function pintarVehiculos() {
  const buscado = $("#buscar-matricula").value.trim().toUpperCase();
  const vehiculos = vehiculosCargados.filter((v) =>
    v.matricula.includes(buscado) && (!soloDudosos || v.dato_dudoso));
  // Las tarjetas marcan qué filtro está activo
  document.querySelectorAll(".tarjeta[data-filtro]").forEach((t) => {
    const activa = t.dataset.filtro === "dudoso" ? soloDudosos : t.dataset.filtro === $("#filtro-estado").value;
    t.setAttribute("aria-pressed", activa);
  });
  $("#n-filas").textContent = `${vehiculos.length} de ${vehiculosCargados.length}`;
  $("#tabla-vehiculos").innerHTML = vehiculos.map((v) => `
      <tr>
        <td><strong>${esc(v.matricula)}</strong></td>
        <td>${TIPOS[v.tipo] ?? esc(v.tipo)}</td>
        <td>${v.capacidad_kg.toLocaleString("es-ES")} kg</td>
        <td><span class="estado ${v.estado}">${ESTADOS[v.estado]}</span></td>
        <td>${esc(v.nota_estado)}</td>
        <td>${haceCuanto(v.actualizado_en)}${v.dato_dudoso ? ' <span class="dudoso-marca" title="Dato antiguo: confírmalo">⚠ revisar</span>' : ""}</td>
        <td><button data-id="${v.id}" data-matricula="${esc(v.matricula)}" data-estado="${v.estado}">Cambiar</button></td>
      </tr>`).join("") || '<tr><td colspan="7" class="vacio">Ningún vehículo con este filtro. Prueba con otro: los camiones no suelen esconderse.</td></tr>';
}

$("#filtro-estado").addEventListener("change", cargarFlota);
$("#filtro-tipo").addEventListener("change", cargarFlota);
$("#buscar-matricula").addEventListener("input", pintarVehiculos);

// Pulsar una tarjeta filtra por ese estado; pulsarla otra vez quita el filtro
document.querySelectorAll(".tarjeta[data-filtro]").forEach((t) => {
  t.addEventListener("click", () => {
    if (t.dataset.filtro === "dudoso") {
      soloDudosos = !soloDudosos;
      pintarVehiculos();
      return;
    }
    const select = $("#filtro-estado");
    select.value = select.value === t.dataset.filtro ? "" : t.dataset.filtro;
    cargarFlota();
  });
});

// ---------- Problema 2: alertas (mantenimiento y stock) ----------
async function cargarAlertas() {
  const contador = $("#contador-alertas");
  try {
    const a = await api("/api/alertas");
    const mantenimiento = a.mantenimiento ?? [];
    const stock = a.stock ?? [];
    const total = mantenimiento.length + stock.length;
    contador.textContent = `⚠ ${total} ${total === 1 ? "alerta" : "alertas"}`;
    contador.classList.toggle("oculto", total === 0);
    $("#lista-alertas").innerHTML = total === 0
      ? '<p class="ayuda">Sin alertas. Todo en orden en la base (que no se entere nadie).</p>'
      : '<ul class="lista-alertas">' +
        mantenimiento.map((m) => `<li><button type="button" class="alerta mantenimiento" data-matricula="${esc(m.matricula)}"><strong>${esc(m.matricula)}</strong> · ${esc(m.mensaje)}<span class="alerta-ir">Ver vehículo →</span></button></li>`).join("") +
        stock.map((m) => `<li><button type="button" class="alerta stock" data-ir-a="inventario"><strong>${esc(m.nombre)}</strong> · quedan ${Number(m.stock).toLocaleString("es-ES")} (mínimo ${Number(m.stock_minimo).toLocaleString("es-ES")})${m.dias_restantes == null ? "" : ` · unos ${Number(m.dias_restantes)} días`}<span class="alerta-ir">Ver inventario →</span></button></li>`).join("") +
        "</ul>";
  } catch (e) {
    contador.classList.add("oculto");
    $("#lista-alertas").innerHTML = `<p class="ayuda">${noDisponible(e)
      ? "Las alertas todavía no están disponibles en el servidor."
      : `No se pudieron cargar las alertas: ${esc(e.message)}`}</p>`;
  }
}

// Pulsar una alerta lleva a lo que hay que mirar: el vehículo en la tabla o el inventario
$("#lista-alertas").addEventListener("click", async (ev) => {
  const b = ev.target.closest("button.alerta");
  if (!b) return;
  if (b.dataset.irA) return mostrarVista(b.dataset.irA);
  $("#filtro-estado").value = "";
  $("#filtro-tipo").value = "";
  soloDudosos = false;
  $("#buscar-matricula").value = b.dataset.matricula;
  await cargarFlota();
  $("#panel-vehiculos").scrollIntoView({ behavior: pocoMovimiento ? "auto" : "smooth" });
});

$("#tabla-vehiculos").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-id]");
  if (!b) return;
  vehiculoEditando = b.dataset.id;
  $("#dlg-matricula").textContent = b.dataset.matricula;
  $(`input[name="dlg-estado"][value="${b.dataset.estado}"]`).checked = true;
  $("#dlg-actual").textContent = ESTADOS[b.dataset.estado] ?? b.dataset.estado;
  $("#dlg-nota").value = "";
  $("#dlg-quien").value = localStorage.getItem(CLAVE_FIRMA) ?? "";
  $("#dialogo-estado").showModal();
  // «¿Quién lo actualiza?» es obligatorio: si está vacío, el cursor va directo ahí
  if (!$("#dlg-quien").value) $("#dlg-quien").focus();
});

$("#dlg-cancelar").addEventListener("click", () => $("#dialogo-estado").close());

// Quien firma se recuerda en este navegador para no escribirlo cada vez (cambio de estado, partes y reponer)
const CLAVE_FIRMA = "base-lista-firma";
const recordarFirma = (valor) => { if (valor.trim()) localStorage.setItem(CLAVE_FIRMA, valor.trim()); };
["#p-autor", "#rep-autor"].forEach((s) => { $(s).value = localStorage.getItem(CLAVE_FIRMA) ?? ""; });

$("#form-estado").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    recordarFirma($("#dlg-quien").value);
    const v = await api(`/api/vehiculos/${vehiculoEditando}/estado`, {
      method: "PATCH",
      body: JSON.stringify({
        estado: document.querySelector('input[name="dlg-estado"]:checked').value,
        nota: $("#dlg-nota").value,
        actualizado_por: $("#dlg-quien").value,
      }),
    });
    $("#dialogo-estado").close();
    await cargarFlota();
    // Si el filtro activo ya no muestra el vehículo, se dice: si no, parece que no se ha guardado
    const fila = $(`#tabla-vehiculos button[data-id="${Number(v.id)}"]`)?.closest("tr");
    notificar(`Guardado: ${v.matricula} ahora está «${ESTADOS[v.estado]}»${fila ? "" : ". No aparece con el filtro actual"}`);
    fila?.classList.add("recien-guardada");
    celebrar("estado", `${v.matricula} → ${ESTADOS[v.estado]}`);
  } catch (e) {
    notificar(`No se pudo guardar: ${e.message}`);
  }
});

// ---------- Problema 5: partes inteligentes ----------
const SISTEMAS = {
  motor: "Motor", frenos: "Frenos", neumaticos: "Neumáticos", electrico: "Eléctrico",
  transmision: "Transmisión", suspension: "Suspensión", carroceria: "Carrocería",
  climatizacion: "Climatización", direccion: "Dirección", otro: "Otro",
};
let origenParte = "manual";

let opcionesCargadas = false;  // se rellenan una sola vez, al iniciar sesión

async function prepararFormularioPartes() {
  if (opcionesCargadas) return;
  try {
    const op = await api("/api/partes/opciones");
    const opcionesSistema = op.sistemas.map((s) => `<option value="${esc(s)}">${SISTEMAS[s] ?? esc(s)}</option>`).join("");
    $("#p-sistema").insertAdjacentHTML("beforeend", opcionesSistema);
    $("#filtro-parte-sistema").insertAdjacentHTML("beforeend", opcionesSistema);
    $("#p-gravedad").insertAdjacentHTML("beforeend", Object.entries(op.gravedades)
      .map(([g, txt]) => `<option value="${esc(g)}">${esc(g[0].toUpperCase() + g.slice(1))} · ${esc(txt)}</option>`).join(""));
    opcionesCargadas = true;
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
// Marca el campo que ha rellenado la IA (destello + etiqueta «IA»); la marca se quita al corregirlo.
const CAMPOS_PARTE = ["#p-matricula", "#p-sistema", "#p-gravedad", "#p-sintoma", "#p-accion"];
function marcarIA(sel, rellenado) { $(sel).closest("label").classList.toggle("rellenado-ia", rellenado); }
const quitarMarcasIA = () => CAMPOS_PARTE.forEach((s) => marcarIA(s, false));

// Si el mecánico corrige algo a mano, el parte deja de contar como "hecho por la IA".
["#p-matricula", "#p-sistema", "#p-gravedad", "#p-sintoma", "#p-accion", "#p-resuelto"]
  .forEach((s) => $(s).addEventListener("input", () => {
    origenParte = "manual";
    if (s !== "#p-resuelto") marcarIA(s, false);
  }));

// Texto para cuando falla la IA: el servidor responde 503 y la app sigue en modo manual
function textoFalloIA(e) {
  if (e.status !== 503) return `${e.message}. Puedes rellenarlo a mano.`;
  const causa = e.message.startsWith("No se ha podido contactar")
    ? "La IA no responde ahora mismo (puede estar saturada)" : e.message;
  return `${causa}. Rellena los campos a mano: todo lo demás funciona igual. También puedes volver a probar en un minuto.`;
}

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
  boton.textContent = "Descifrando la letra del mecánico…";
  $("#dudas-parte").innerHTML = "";
  try {
    const d = await api("/api/partes/interpretar", { method: "POST", body: JSON.stringify({ texto }) });
    $("#p-matricula").value = d.matricula ?? "";
    $("#p-sistema").value = d.sistema ?? "";
    $("#p-gravedad").value = d.gravedad ?? "";
    $("#p-sintoma").value = d.sintoma ?? "";
    $("#p-accion").value = d.accion ?? "";
    $("#p-resuelto").checked = d.resuelto === true;
    CAMPOS_PARTE.forEach((s) => marcarIA(s, Boolean($(s).value)));
    origenParte = "ia";
    pintarEstadoPrevisto();
    const incompleto = !d.vehiculo_encontrado || !d.sistema || !d.gravedad || !d.sintoma;
    avisoParte(incompleto ? "atencion" : "ok", incompleto
      ? "La IA no ha podido completar todo el parte. Revisa los campos vacíos."
      : "Parte ordenado por la IA. Revísalo y confirma.");
    $("#dudas-parte").innerHTML = (d.dudas || []).map((x) => `<li>${esc(x)}</li>`).join("");
  } catch (e) {
    avisoParte("error", textoFalloIA(e));
    quitarMarcasIA();
    origenParte = "manual";
    $("#p-matricula").focus();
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
    recordarFirma($("#p-autor").value);
    celebrar("taller", `${r.vehiculo.matricula} queda «${ESTADOS[r.vehiculo.estado]}»`,
      r.vehiculo.estado === "taller" ? "En taller" : "Revisado");
    const autor = $("#p-autor").value;
    $("#form-parte").reset();
    $("#p-autor").value = autor;
    $("#texto-parte").value = "";
    $("#dudas-parte").innerHTML = "";
    $("#aviso-parte").className = "aviso oculto";
    quitarMarcasIA();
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
      </tr>`).join("") || '<tr><td colspan="7" class="vacio">Sin partes con este filtro. O la flota está impecable, o el taller está de café.</td></tr>';
  } catch (e) {
    notificar(`No se pudieron cargar los partes: ${e.message}`);
  }
}
$("#filtro-parte-sistema").addEventListener("change", cargarPartes);
$("#filtro-parte-matricula").addEventListener("change", cargarPartes);

// ---------- Problema 4: nueva salida ----------
const NOMBRES_DATO = { personas: "personas", dias: "días", tipo_emergencia: "tipo de emergencia" };

// Marca en qué punto de la salida estamos: 0 misión, 1 datos, 2 plan, 3 guardada, 4 cargada
function marcarPaso(n) {
  document.querySelectorAll("#progreso-salida li").forEach((li, i) => {
    li.className = i < n ? "hecho" : i === n ? "actual" : "";
    if (i === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
  });
}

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
  boton.textContent = "Leyendo la misión…";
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
    marcarPaso(1);
  } catch (e) {
    marcarPaso(1);
    // Si la IA falla, la app no se rompe: se rellena a mano.
    mostrarAviso("error", textoFalloIA(e));
    $("#personas").focus();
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
    ? '<div class="aviso ok">Plan completo: hay material y vehículos suficientes. Hasta las mantas están dobladas.</div>'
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

  // Barra: cuánto de la capacidad asignada ocupa la carga; entera y en rojo si no alcanza
  const lleno = t.capacidad_kg ? Math.min(1, plan.peso_total_kg / t.capacidad_kg) : 1;
  const barra = $("#barra-capacidad");
  barra.style.transform = `scaleX(${t.suficiente ? lleno : 1})`;
  barra.classList.toggle("insuficiente", !t.suficiente);

  // Cifras clave y camión 3D: la carga sube hasta donde llena la capacidad asignada
  $("#k-peso").textContent = `${plan.peso_total_kg.toLocaleString("es-ES")} kg`;
  $("#k-capacidad").textContent = `${t.capacidad_kg.toLocaleString("es-ES")} kg`;
  $("#k-vehiculos").textContent = t.vehiculos.length;
  $("#k-faltas").textContent = plan.lineas.filter((l) => l.falta > 0).length;
  const camion = $("#camion-mini");
  camion.style.setProperty("--lleno", t.suficiente ? lleno : 1);
  camion.classList.toggle("insuficiente", !t.suficiente);
  marcarPaso(2);

  // Plan nuevo: hay que guardarlo antes de poder confirmarlo
  salidaGuardada = null;
  $("#btn-guardar").classList.remove("oculto");
  $("#btn-confirmar").classList.add("oculto");
  $("#aviso-confirmar").className = "aviso oculto";
  $("#paso-plan").scrollIntoView({ behavior: "smooth" });
}

let salidaGuardada = null;  // id de la salida recién guardada, para poder confirmarla

$("#btn-guardar").addEventListener("click", async () => {
  try {
    const r = await api("/api/salidas", { method: "POST", body: JSON.stringify(datosMision()) });
    notificar(`Salida n.º ${r.id} guardada`);
    celebrar("parte", `Salida n.º ${r.id} guardada`);
    // Guardar no es cargar el camión: confirmar (y descontar stock) es un segundo paso
    salidaGuardada = r.id;
    marcarPaso(3);
    $("#btn-guardar").classList.add("oculto");
    $("#btn-confirmar").classList.remove("oculto");
  } catch (e) {
    notificar(`No se pudo guardar: ${e.message}`);
  }
});

function avisoEn(el, tipo, texto) {
  el.className = `aviso ${tipo}`;
  el.textContent = texto;
}

// Confirma una salida: el servidor descuenta el stock y dice qué ha quedado bajo mínimo.
async function confirmarSalida(id, aviso) {
  if (!confirm(`¿Confirmar la salida n.º ${id}? Se descontará del almacén el material a cargar.`)) return false;
  try {
    const r = await api(`/api/salidas/${id}/confirmar`, { method: "POST" });
    const bajos = r.materiales_bajo_minimo ?? [];
    avisoEn(aviso, bajos.length ? "atencion" : "ok", bajos.length
      ? `Salida n.º ${id} confirmada y stock descontado. Han quedado bajo mínimo: ${bajos.join(", ")}. Conviene reponerlos.`
      : `Salida n.º ${id} confirmada y stock descontado. Todo el material sigue por encima del mínimo.`);
    cargarAlertas();
    celebrar("carga", `Salida n.º ${id} cargada y en marcha`);
    return true;
  } catch (e) {
    avisoEn(aviso, "error", noDisponible(e)
      ? "Confirmar salidas todavía no está disponible en el servidor."
      : e.status === 409
        ? `No se puede confirmar la salida n.º ${id}: ${e.message}`
        : `No se pudo confirmar la salida: ${e.message}`);
    return false;
  }
}

$("#btn-confirmar").addEventListener("click", async () => {
  if (await confirmarSalida(salidaGuardada, $("#aviso-confirmar"))) {
    $("#btn-confirmar").classList.add("oculto");
    marcarPaso(5);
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
        <td>${s.confirmada ? '<span class="estado disponible">Cargada</span>' : `<button type="button" data-confirmar="${Number(s.id)}">Confirmar</button>`}</td>
      </tr>`).join("") || '<tr><td colspan="6" class="vacio">Todavía no hay salidas guardadas. La base está tranquila… de momento.</td></tr>';
  } catch (e) {
    notificar(`No se pudieron cargar las salidas: ${e.message}`);
  }
}

$("#tabla-salidas").addEventListener("click", async (ev) => {
  const b = ev.target.closest("button[data-confirmar]");
  if (b && await confirmarSalida(b.dataset.confirmar, $("#aviso-salidas"))) cargarSalidas();
});

// ---------- Problema 3: inventario ----------
let materialReponiendo = null;

function textoDias(dias) {
  if (dias == null) return '<span class="sin-datos">sin datos</span>';  // null o campo aún sin crear
  return dias === 1 ? "1 día" : `${Number(dias)} días`;  // Number(): si llegara texto, no entra como HTML
}

// Nivel de 0 a 1 para la barrita: lleno = 3 veces el mínimo; la marca del mínimo queda al 33 %
const nivel = (m) => Math.min(1, Number(m.stock) / (Number(m.stock_minimo) * 3 || 1)).toFixed(3);

async function cargarInventario() {
  try {
    const materiales = await api("/api/materiales");
    $("#tabla-materiales").innerHTML = materiales.map((m) => `
      <tr class="${m.bajo_minimo ? "bajo-minimo" : ""}">
        <td><strong>${esc(m.nombre)}</strong></td>
        <td>${m.stock.toLocaleString("es-ES")} ${esc(m.unidad)}${m.bajo_minimo ? ' <span class="estado taller">Bajo mínimo</span>' : ""}</td>
        <td><span class="nivel" style="--n: ${nivel(m)}"></span></td>
        <td>${m.stock_minimo.toLocaleString("es-ES")}</td>
        <td>${textoDias(m.dias_restantes)}</td>
        <td><button data-id="${m.id}" data-nombre="${esc(m.nombre)}" data-unidad="${esc(m.unidad)}" data-stock="${Number(m.stock)}" data-minimo="${Number(m.stock_minimo)}">Reponer</button></td>
      </tr>`).join("") || '<tr><td colspan="6" class="vacio">No hay materiales en el inventario. Ni una triste manta.</td></tr>';
  } catch (e) {
    notificar(`No se pudo cargar el inventario: ${e.message}`);
  }
}

$("#tabla-materiales").addEventListener("click", (ev) => {
  const b = ev.target.closest("button[data-id]");
  if (!b) return;
  materialReponiendo = b.dataset.id;
  $("#rep-nombre").textContent = b.dataset.nombre;
  $("#rep-unidad").textContent = b.dataset.unidad;
  $("#rep-cantidad").value = "";
  repStock = Number(b.dataset.stock) || 0;
  repMinimo = Number(b.dataset.minimo) || 0;
  $("#rep-actual").textContent = repStock.toLocaleString("es-ES");
  $("#rep-minimo").textContent = repMinimo.toLocaleString("es-ES");
  pintarReposicion();
  $("#dialogo-reponer").showModal();
});

// Vista previa del diálogo: cuánto quedará y la barra de nivel (solo pinta, no decide nada: el stock lo calcula el servidor)
let repStock = 0, repMinimo = 0;
function pintarReposicion() {
  const entra = Math.max(0, Math.floor(Number($("#rep-cantidad").value) || 0));
  const total = repStock + entra;
  const tope = Math.max(repMinimo * 3, total, 1);
  $("#rep-despues").textContent = total.toLocaleString("es-ES");
  $("#rep-barra").style.width = `${Math.min(100, (total / tope) * 100).toFixed(1)}%`;
  $("#rep-marca").style.left = `${Math.min(100, (repMinimo / tope) * 100).toFixed(1)}%`;
  $("#rep-despues").closest(".rep-quedara").classList.toggle("bajo", total < repMinimo);
}
function sumarReposicion(n) {
  const nueva = Math.max(0, (Number($("#rep-cantidad").value) || 0) + n);
  $("#rep-cantidad").value = nueva || "";
  pintarReposicion();
}
$("#rep-cantidad").addEventListener("input", pintarReposicion);
$("#rep-menos").addEventListener("click", () => sumarReposicion(-1));
$("#rep-mas").addEventListener("click", () => sumarReposicion(1));
document.querySelectorAll("#dialogo-reponer [data-suma]").forEach((b) =>
  b.addEventListener("click", () => sumarReposicion(Number(b.dataset.suma))));

$("#rep-cancelar").addEventListener("click", () => $("#dialogo-reponer").close());

$("#form-reponer").addEventListener("submit", async (ev) => {
  ev.preventDefault();
  try {
    const m = await api(`/api/materiales/${materialReponiendo}/entrada`, {
      method: "POST",
      body: JSON.stringify({ cantidad: Number($("#rep-cantidad").value), autor: $("#rep-autor").value.trim() }),
    });
    $("#dialogo-reponer").close();
    recordarFirma($("#rep-autor").value);
    celebrar("reponer", `${m.nombre}: ${m.stock.toLocaleString("es-ES")} ${m.unidad}`);
    notificar(`${m.nombre}: ahora hay ${m.stock.toLocaleString("es-ES")} ${m.unidad}`);
    cargarInventario();
  } catch (e) {
    notificar(noDisponible(e)
      ? "Reponer todavía no está disponible en el servidor. Inténtalo más tarde."
      : `No se pudo reponer: ${e.message}`);
  }
});

cargarInicio();
comprobarSesion();
