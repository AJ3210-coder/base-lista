// Mascota «Sargento Carga» (modelada y animada en Blender: mascota/sargento_carga.blend).
// Vive en su propio archivo y NO toca app.js: observa la página y reacciona.
//  - Entra andando, saluda y espera en la esquina; si nadie hace nada, patrulla.
//  - En Partes y Nueva salida va hasta el cuadro de texto de la IA y se queda en su esquina.
//  - Mientras la IA trabaja, piensa (las antenas se iluminan). Luego reacciona al resultado.
//  - Se puede arrastrar por la página. Al pulsarla se va a la esquina inferior izquierda.
//  - Cada poco da consejos de cómo usar la pantalla en la que estás.
(() => {
  const ANIM = {
    andar: { fps: 14, bucle: true },
    reposo: { fps: 8, bucle: true },
    pensando: { fps: 10, bucle: true },
    contenta: { fps: 12, bucle: false },
    saludo: { fps: 10, bucle: false },
    preocupada: { fps: 8, bucle: true },
  };
  const CADA_CONSEJO = 30000;
  const CONSEJOS = {
    inicio: [
      "Aquí tienes el resumen de la base: cuántos vehículos pueden salir ahora mismo.",
      "Pulsa «Ver la flota» para ver cada vehículo en verde, ámbar o rojo.",
      "Para preparar una ayuda, ve a «Nueva salida»: me cuentas la misión y calculo la carga.",
    ],
    flota: [
      "Verde: puede salir. Ámbar: con limitaciones. Rojo: en taller.",
      "Si ves «revisar», ese vehículo lleva más de 3 días sin actualizar: confírmalo.",
      "Usa los filtros para ver solo los camiones o solo los que están en taller.",
    ],
    partes: [
      "Escribe el parte como te salga, con faltas incluidas: yo lo ordeno.",
      "Revisa siempre lo que entiendo antes de guardar. La última palabra es tuya.",
      "El estado del vehículo no lo decido yo: lo fija una regla según la gravedad.",
      "Si no me llega la señal, puedes rellenar el parte a mano.",
    ],
    salida: [
      "Cuéntame la misión en una frase: cuántas personas, cuántos días y qué ha pasado.",
      "Lo que falta en el almacén sale en rojo. Nunca me invento material.",
      "Al confirmar la salida, el material se descuenta del inventario.",
    ],
    historial: ["Aquí ves todas las salidas preparadas y si salieron completas o con faltas."],
    inventario: [
      "Si un material baja de su mínimo, lo verás marcado para reponerlo a tiempo.",
      "Usa «Reponer» cuando llegue material nuevo al almacén.",
    ],
    general: [
      "Puedes arrastrarme a donde quieras. Si me pulsas, me voy a la esquina.",
      "Pulsa la × que me sale al pasar el ratón si quieres que me retire.",
    ],
  };
  const FOTOGRAMAS = 12;
  const VELOCIDAD = 140; // px por segundo andando
  const ESPERA_PATRULLA = 45000;
  const CAMPOS_IA = {
    partes: { campo: "#texto-parte", boton: "#btn-interpretar-parte" },
    salida: { campo: "#texto-mision", boton: "#btn-interpretar" },
  };
  const BOTONES_IA = { "btn-interpretar-parte": "#aviso-parte", "btn-interpretar": "#aviso-ia" };

  const pocoMovimiento = matchMedia("(prefers-reduced-motion: reduce)").matches;
  // Si se oculta, solo es para esta visita (sessionStorage): al volver a la web la mascota reaparece.
  // Antes se guardaba para siempre y quien la ocultaba sin querer ya no la veía nunca más.
  try { localStorage.removeItem("mascota-oculta"); } catch { /* sin almacenamiento */ }
  const leer = (k) => { try { return sessionStorage.getItem(k); } catch { return null; } };
  const guardar = (k, v) => { try { v === null ? sessionStorage.removeItem(k) : sessionStorage.setItem(k, v); } catch { /* sin almacenamiento */ } };

  // ---------- Elementos ----------
  const raiz = document.createElement("div");
  raiz.className = "mascota";
  raiz.innerHTML = `
    <div class="mascota-bocadillo" role="status" aria-live="polite" hidden>
      <p class="mascota-texto"></p>
      <div class="mascota-atajos"></div>
    </div>
    <button type="button" class="mascota-cuerpo" aria-label="Sargento Carga, la mascota de Base Lista. Pulsa para mandarla a la esquina o arrástrala">
      <span class="mascota-sprite" aria-hidden="true"></span>
    </button>
    <button type="button" class="mascota-ocultar" aria-label="Ocultar la mascota" title="Ocultar">×</button>`;
  const mostrarBtn = document.createElement("button");
  mostrarBtn.type = "button";
  mostrarBtn.className = "mascota-mostrar";
  mostrarBtn.textContent = "Llamar a Sargento Carga";
  mostrarBtn.title = "Volver a mostrar a la mascota";

  const sprite = raiz.querySelector(".mascota-sprite");
  const bocadillo = raiz.querySelector(".mascota-bocadillo");
  const textoBoc = raiz.querySelector(".mascota-texto");
  const atajos = raiz.querySelector(".mascota-atajos");

  // ---------- Estado ----------
  let x = -160, y = 0;          // posición (esquina superior izquierda del sprite, fija a la ventana)
  let mirandoDerecha = true;
  let ancla = null;             // { campo, boton } de la IA junto a los que se queda
  let pensando = false;
  let temporizadorPatrulla = null;
  let temporizadorBoc = null;
  let andandoHasta = 0;
  let fijada = false;           // el usuario la ha colocado: se queda ahí hasta cambiar de pestaña
  let ultimoConsejo = "";

  const tam = () => raiz.getBoundingClientRect().width || 128;
  // El «suelo» es el borde inferior de la ventana, o el de la barra de pestañas si en el móvil va abajo
  function limiteInferior() {
    const nav = document.querySelector(".pestanas");
    if (nav) {
      const r = nav.getBoundingClientRect();
      if (r.height > 0 && r.top > window.innerHeight / 2) return r.top;
    }
    return window.innerHeight;
  }
  const sueloY = () => limiteInferior() - tam() - 6;
  const casaX = () => window.innerWidth - tam() - 24;

  function animar(nombre) {
    const a = ANIM[nombre];
    sprite.dataset.anim = nombre;
    sprite.style.animationDuration = `${FOTOGRAMAS / a.fps}s`;
    sprite.style.animationIterationCount = a.bucle ? "infinite" : "1";
    // reinicia la animación aunque sea la misma
    sprite.style.animationName = "none";
    void sprite.offsetWidth;
    sprite.style.animationName = "";
  }

  function colocar(nx, ny, duracion = 0) {
    raiz.style.transitionDuration = `${duracion}ms`;
    raiz.style.transform = `translate(${Math.round(nx)}px, ${Math.round(ny)}px)`;
    // en la mitad izquierda, el bocadillo se abre hacia la derecha para no salirse
    raiz.classList.toggle("lado-izq", nx + tam() / 2 < window.innerWidth / 2);
    x = nx; y = ny;
  }

  // Anda hasta (nx, ny) y devuelve una promesa que se cumple al llegar
  function andarA(nx, ny) {
    return new Promise((resolver) => {
      const distancia = Math.hypot(nx - x, ny - y);
      if (pocoMovimiento || distancia < 4) { colocar(nx, ny); resolver(); return; }
      mirandoDerecha = nx >= x;
      raiz.classList.toggle("mira-izquierda", !mirandoDerecha);
      if (!pensando) animar("andar");
      const ms = (distancia / VELOCIDAD) * 1000;
      const fin = Date.now() + ms;
      andandoHasta = fin;
      colocar(nx, ny, ms);
      setTimeout(() => {
        if (andandoHasta !== fin) return; // otra orden de andar la ha sustituido
        raiz.classList.remove("mira-izquierda");
        if (!pensando) animar("reposo");
        resolver();
      }, ms);
    });
  }

  function decir(texto, { botones = [], ms = 6000 } = {}) {
    clearTimeout(temporizadorBoc);
    textoBoc.textContent = texto;
    atajos.replaceChildren(...botones.map(([etiqueta, accion]) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = etiqueta;
      b.addEventListener("click", () => { callar(); accion(); });
      return b;
    }));
    bocadillo.hidden = false;
    if (ms) temporizadorBoc = setTimeout(callar, ms);
  }
  function callar() { bocadillo.hidden = true; }

  function preocuparse(ms = 4500) {
    animar("preocupada");
    setTimeout(() => { if (!pensando && sprite.dataset.anim === "preocupada") animar("reposo"); }, ms);
  }

  function saludar() {
    animar("saludo");
    sprite.addEventListener("animationend", () => { if (!pensando) animar("reposo"); }, { once: true });
  }

  function celebrar() {
    animar("contenta");
    sprite.addEventListener("animationend", () => { if (!pensando) animar("reposo"); }, { once: true });
  }

  // ---------- Dónde debe estar ----------
  function vistaActiva() {
    const v = document.querySelector(".vista.activa");
    return v ? v.id.replace("vista-", "") : "inicio";
  }

  function puntoAncla() {
    const c = ancla.campo.getBoundingClientRect();
    const b = ancla.boton.getBoundingClientRect();
    const xs = Math.min(c.right - tam() * 0.92, window.innerWidth - tam() - 8);
    // Si el botón es ancho (móvil) y quedaría debajo de ella, se sube al borde de arriba del cuadro
    if (b.right > xs + tam() * 0.15) return [xs, c.top - tam() + 12];
    // si no, de pie en la esquina inferior derecha del cuadro de texto, a la altura del botón
    return [xs, b.bottom - tam() + 8];
  }

  function fijarAncla(nueva) {
    if (ancla) ancla.campo.classList.remove("con-mascota");
    ancla = nueva;
    // el cuadro deja sitio a la derecha para que el texto no quede debajo de ella
    if (ancla && ancla.boton.getBoundingClientRect().width < ancla.campo.getBoundingClientRect().width * 0.6) {
      ancla.campo.classList.add("con-mascota");
    }
  }

  function ancladaVisible() {
    if (!ancla) return false;
    const r = ancla.boton.getBoundingClientRect();
    return r.width > 0 && r.bottom > 0 && r.top < window.innerHeight;
  }

  async function irASuSitio() {
    if (fijada) return;
    const sel = CAMPOS_IA[vistaActiva()];
    const campo = sel && document.querySelector(sel.campo);
    const boton = sel && document.querySelector(sel.boton);
    fijarAncla(campo && boton ? { campo, boton } : null);
    if (ancla && ancladaVisible()) {
      await andarA(...puntoAncla());
      if (!pensando) decir(vistaActiva() === "partes"
        ? "Escribe aquí el parte como te salga. Yo lo ordeno."
        : "Cuéntame la misión con tus palabras.", { ms: 4500 });
    } else {
      fijarAncla(null);
      await andarA(casaX(), sueloY());
    }
    programarPatrulla();
  }

  // Si la página se mueve, se queda pegada a su cuadro de texto (o vuelve a casa)
  let pendiente = false;
  function seguir() {
    if (pendiente) return;
    pendiente = true;
    requestAnimationFrame(() => {
      pendiente = false;
      if (Date.now() < andandoHasta || arrastrando) return;
      if (fijada) { colocar(Math.min(Math.max(x, 0), window.innerWidth - tam()), Math.min(Math.max(y, 0), sueloY())); return; }
      if (ancla && ancladaVisible()) colocar(...puntoAncla());
      else colocar(ancla ? casaX() : Math.min(x, casaX()), sueloY());
    });
  }

  function programarPatrulla() {
    clearTimeout(temporizadorPatrulla);
    if (pocoMovimiento || ancla || fijada || window.innerWidth < 700) return;
    temporizadorPatrulla = setTimeout(async () => {
      if (ancla || pensando || fijada) return;
      await andarA(24 + Math.random() * (window.innerWidth * 0.4), sueloY());
      await new Promise((r) => setTimeout(r, 1500));
      if (!ancla && !pensando) await andarA(casaX(), sueloY());
      programarPatrulla();
    }, ESPERA_PATRULLA);
  }

  // ---------- Reacciones a la IA ----------
  function vigilarBotonIA(boton, selectorAviso) {
    boton.addEventListener("click", () => {
      if (boton.disabled) return;
      setTimeout(() => {
        if (!boton.disabled) return; // la app no ha llegado a llamar a la IA
        pensando = true;
        animar("pensando");
        decir("Déjame pensar…", { ms: 0 });
      }, 0);
    });
    new MutationObserver(() => {
      if (boton.disabled || !pensando) return;
      pensando = false;
      const aviso = document.querySelector(selectorAviso);
      const clase = aviso ? aviso.className : "";
      if (clase.includes("ok")) { celebrar(); decir("¡Listo! Revísalo antes de guardar."); }
      else if (clase.includes("atencion")) { preocuparse(); decir("Me faltan datos: mira los campos vacíos."); }
      else if (clase.includes("error")) { preocuparse(); decir("No me llega la señal. Rellénalo a mano, que también vale."); }
      else { animar("reposo"); callar(); }
    }).observe(boton, { attributes: true, attributeFilter: ["disabled"] });
  }

  // Cuando la app avisa de que algo se ha guardado, lo celebra
  function vigilarNotificaciones() {
    const n = document.getElementById("notificacion");
    if (!n) return;
    new MutationObserver(() => {
      const t = n.textContent.toLowerCase();
      if (/confirmad/.test(t)) saludar();
      else if (/guardad|repuest/.test(t)) celebrar();
      else if (/no se pudo|error|falta/.test(t)) preocuparse(3000);
    }).observe(n, { childList: true, characterData: true, subtree: true });
  }

  // ---------- Al pulsarla: estado de la flota ----------
  function irAVista(vista) {
    const b = document.querySelector(`.pestana[data-vista="${vista}"]`);
    if (b) b.click();
  }

  // Consejos cada poco, según la pantalla en la que estés
  function darConsejo() {
    const lista = [...(CONSEJOS[vistaActiva()] || []), ...CONSEJOS.general].filter((c) => c !== ultimoConsejo);
    ultimoConsejo = lista[Math.floor(Math.random() * lista.length)];
    decir(ultimoConsejo, { ms: 7000 });
  }
  setInterval(() => {
    if (!raiz.isConnected || pensando || arrastrando || !bocadillo.hidden || document.hidden) return;
    darConsejo();
  }, CADA_CONSEJO);

  // Al pulsarla: se va a la esquina inferior izquierda y da un consejo
  async function alRincon() {
    fijada = true;
    fijarAncla(null);
    clearTimeout(temporizadorPatrulla);
    callar();
    await andarA(16, sueloY());
    saludar();
    darConsejo();
  }

  // Arrastrar con ratón o dedo
  let arrastrando = false;
  let recienArrastrada = false;
  function activarArrastre(cuerpo) {
    let inicio = null;
    cuerpo.addEventListener("pointerdown", (e) => {
      inicio = { px: e.clientX, py: e.clientY, x, y };
      cuerpo.setPointerCapture(e.pointerId);
    });
    cuerpo.addEventListener("pointermove", (e) => {
      if (!inicio) return;
      const dx = e.clientX - inicio.px, dy = e.clientY - inicio.py;
      if (!arrastrando && Math.hypot(dx, dy) < 6) return;
      if (!arrastrando) { arrastrando = true; andandoHasta = 0; callar(); raiz.classList.add("arrastrando"); animar("pensando"); }
      colocar(Math.min(Math.max(inicio.x + dx, 0), window.innerWidth - tam()),
              Math.min(Math.max(inicio.y + dy, 0), window.innerHeight - tam()));
    });
    const soltar = () => {
      if (!inicio) return;
      inicio = null;
      if (!arrastrando) return;
      arrastrando = false;
      recienArrastrada = true;
      raiz.classList.remove("arrastrando");
      fijada = true;
      fijarAncla(null);
      clearTimeout(temporizadorPatrulla);
      animar("reposo");
      decir("¡Aquí me quedo! Pulsa sobre mí y vuelvo a la esquina.", { ms: 3500 });
    };
    cuerpo.addEventListener("pointerup", soltar);
    cuerpo.addEventListener("pointercancel", soltar);
    // un clic sin arrastrar la manda al rincón
    cuerpo.addEventListener("click", () => {
      if (recienArrastrada) { recienArrastrada = false; return; }
      alRincon();
    });
  }

  async function contarEstado() {
    try {
      const r = await fetch("/api/resumen");
      if (!r.ok) throw new Error();
      const d = await r.json();
      let texto = `¡A sus órdenes! Hoy hay ${d.disponible} vehículos listos, ${d.limitado} limitados y ${d.taller} en taller.`;
      if (d.datos_dudosos) texto += ` Ojo: ${d.datos_dudosos} llevan días sin actualizar.`;
      decir(texto, { ms: 9000, botones: [["Escribir parte", () => irAVista("partes")], ["Nueva salida", () => irAVista("salida")]] });
    } catch {
      decir("Ahora mismo no puedo consultar la flota.", { ms: 4000 });
    }
  }

  // ---------- Mostrar / ocultar ----------
  function ocultar() {
    guardar("mascota-oculta", "1");
    raiz.remove();
    document.body.append(mostrarBtn);
  }
  function mostrar() {
    guardar("mascota-oculta", null);
    mostrarBtn.remove();
    arrancar();
  }

  // ---------- Arranque ----------
  let iniciada = false;
  function arrancar() {
    document.body.append(raiz);
    colocar(-tam() - 20, sueloY());
    animar("reposo");
    if (iniciada) { irASuSitio(); return; }
    iniciada = true;

    activarArrastre(raiz.querySelector(".mascota-cuerpo"));
    raiz.querySelector(".mascota-ocultar").addEventListener("click", ocultar);

    for (const [id, aviso] of Object.entries(BOTONES_IA)) {
      const b = document.getElementById(id);
      if (b) vigilarBotonIA(b, aviso);
    }
    vigilarNotificaciones();

    // Cambio de pestaña: la app activa la sección con la clase "activa"
    document.querySelectorAll(".vista").forEach((v) =>
      new MutationObserver(() => { if (v.classList.contains("activa")) { fijada = false; setTimeout(irASuSitio, 350); } })
        .observe(v, { attributes: true, attributeFilter: ["class"] }));
    addEventListener("scroll", seguir, { passive: true });
    addEventListener("resize", seguir);

    // Entrada: cruza andando, saluda y se va a su sitio
    andarA(Math.min(16, casaX()), sueloY()).then(() => {
      saludar();
      contarEstado();
      setTimeout(irASuSitio, 4000);
    });
  }

  // El botón «Llamar» necesita su clic desde el principio: si la página arranca con la mascota oculta, arrancar() aún no ha corrido
  mostrarBtn.addEventListener("click", mostrar);
  if (leer("mascota-oculta")) document.body.append(mostrarBtn);
  else arrancar();
})();
