// Base Lista · capa visual «puesto de mando» (solo aspecto: no toca la lógica de app.js).
//  1. Fondo animado de la portada en <canvas>: mapa con curvas de nivel, radar y rutas de convoy.
//  2. Barra de estado sobre la cabecera: sistema operativo, reloj local/UTC y vehículos listos.
//  3. Código de sección sobre cada título (SEC-02 · FLOTA…).
//  4. Entrada escalonada de paneles al hacer scroll.
//  5. Maqueta 3D de la portada: vídeo con transparencia que solo se reproduce cuando se ve.
// Con «reducir movimiento» todo se dibuja una vez y se queda quieto.
(() => {
  const pocoMovimiento = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const AMBAR = "240, 181, 58";
  const ARENA = "228, 214, 167";

  // ---------- 1. Fondo de la portada ----------
  const portada = document.querySelector("#vista-inicio .portada");
  if (portada) {
    const lienzo = document.createElement("canvas");
    lienzo.className = "fondo-tactico";
    lienzo.setAttribute("aria-hidden", "true");
    portada.prepend(lienzo);
    portada.classList.add("con-fondo");
    const ctx = lienzo.getContext("2d");

    let W = 0, H = 0, dpr = 1, curvas = [], rutas = [], radar = null, ecos = [];

    // Generador pseudoaleatorio con semilla: el mapa es siempre el mismo
    let semilla = 7;
    const azar = () => ((semilla = (semilla * 16807) % 2147483647) / 2147483647);

    function preparar() {
      const r = portada.getBoundingClientRect();
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      W = r.width; H = r.height;
      lienzo.width = Math.round(W * dpr); lienzo.height = Math.round(H * dpr);
      semilla = 7;

      // Curvas de nivel alrededor de cuatro «colinas»
      curvas = [];
      const colinas = [[0.12, 0.3, 0.2], [0.42, 0.95, 0.18], [0.9, 0.18, 0.16], [0.78, 0.92, 0.14]];
      for (const [cx, cy, tam] of colinas) {
        const f1 = azar() * 6, f2 = azar() * 6;
        for (let k = 1; k <= 6; k++) {
          const R = Math.max(W, H) * tam * k * 0.32;
          const p = new Path2D();
          for (let i = 0; i <= 96; i++) {
            const a = (i / 96) * Math.PI * 2;
            const rr = R * (1 + 0.16 * Math.sin(3 * a + f1 + k * 0.3) + 0.08 * Math.sin(5 * a + f2));
            const x = cx * W + Math.cos(a) * rr, y = cy * H + Math.sin(a) * rr * 0.72;
            i ? p.lineTo(x, y) : p.moveTo(x, y);
          }
          curvas.push({ p, alfa: k === 3 ? 0.16 : 0.07 });
        }
      }

      // Radar centrado en la escena del palé
      const esc = portada.querySelector(".escena");
      if (esc) {
        const e = esc.getBoundingClientRect();
        radar = { x: e.left - r.left + e.width / 2, y: e.top - r.top + e.height / 2, r: Math.min(e.width, e.height) * 0.58 };
      } else {
        radar = { x: W * 0.7, y: H * 0.45, r: Math.min(W, H) * 0.3 };
      }
      ecos = Array.from({ length: 7 }, () => {
        const a = azar() * Math.PI * 2, d = radar.r * (0.35 + azar() * 0.55);
        return { a, x: radar.x + Math.cos(a) * d, y: radar.y + Math.sin(a) * d };
      });

      // Rutas de convoy desde la base a cuatro sectores
      const destinos = [
        ["SECTOR NORTE", 0.93, 0.1], ["SECTOR ESTE", 0.98, 0.66],
        ["SECTOR SUR", 0.62, 0.97], ["PUESTO AVANZADO", 0.06, 0.82],
      ];
      rutas = destinos.map(([nombre, dx, dy], i) => {
        const x0 = radar.x, y0 = radar.y, x1 = dx * W, y1 = dy * H;
        const cx = (x0 + x1) / 2 + (i % 2 ? 1 : -1) * H * 0.18, cy = (y0 + y1) / 2 - H * 0.12;
        const p = new Path2D(); p.moveTo(x0, y0); p.quadraticCurveTo(cx, cy, x1, y1);
        return { nombre, x0, y0, cx, cy, x1, y1, p, fase: i * 0.27 };
      });
    }

    const punto = (r, t) => {
      const u = 1 - t;
      return [u * u * r.x0 + 2 * u * t * r.cx + t * t * r.x1, u * u * r.y0 + 2 * u * t * r.cy + t * t * r.y1];
    };

    function dibujar(t) {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, W, H);

      // Curvas de nivel que derivan despacio
      ctx.save();
      ctx.translate(Math.sin(t / 9000) * 18, Math.cos(t / 11000) * 12);
      ctx.lineWidth = 1;
      for (const c of curvas) { ctx.strokeStyle = `rgba(${ARENA}, ${c.alfa})`; ctx.stroke(c.p); }
      ctx.restore();

      // Rutas: línea discontinua que avanza y un convoy (punto con estela)
      ctx.lineWidth = 1.4;
      ctx.font = "600 10px 'JetBrains Mono', ui-monospace, monospace";
      for (const r of rutas) {
        ctx.setLineDash([6, 8]);
        ctx.lineDashOffset = -t / 60;
        ctx.strokeStyle = `rgba(${AMBAR}, .32)`;
        ctx.stroke(r.p);
        ctx.setLineDash([]);
        const avance = ((t / 14000) + r.fase) % 1;
        for (let s = 0; s < 8; s++) {
          const [x, y] = punto(r, Math.max(0, avance - s * 0.012));
          ctx.fillStyle = `rgba(${AMBAR}, ${0.9 - s * 0.11})`;
          ctx.beginPath(); ctx.arc(x, y, s ? 1.6 : 3, 0, Math.PI * 2); ctx.fill();
        }
        ctx.fillStyle = `rgba(${ARENA}, .55)`;
        ctx.beginPath(); ctx.arc(r.x1, r.y1, 3, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = `rgba(${ARENA}, .35)`; ctx.beginPath(); ctx.arc(r.x1, r.y1, 9, 0, Math.PI * 2); ctx.stroke();
        const izq = r.x1 > W * 0.8;
        ctx.textAlign = izq ? "right" : "left";
        ctx.fillText(r.nombre, r.x1 + (izq ? -14 : 14), r.y1 + 3);
      }

      // Radar: anillos, cruz, barrido y ecos que se encienden al pasar
      const { x, y, r } = radar;
      ctx.strokeStyle = `rgba(${AMBAR}, .35)`; ctx.lineWidth = 1;
      for (const k of [1, 0.68, 0.36]) { ctx.beginPath(); ctx.arc(x, y, r * k, 0, Math.PI * 2); ctx.stroke(); }
      ctx.beginPath(); ctx.moveTo(x - r, y); ctx.lineTo(x + r, y); ctx.moveTo(x, y - r); ctx.lineTo(x, y + r); ctx.stroke();
      const ang = (t / 5200) * Math.PI * 2;
      const ancho = 0.9;
      if (ctx.createConicGradient) {
        const g = ctx.createConicGradient(ang - ancho, x, y);
        const fin = ancho / (Math.PI * 2);
        g.addColorStop(0, `rgba(${AMBAR}, 0)`);
        g.addColorStop(fin, `rgba(${AMBAR}, .26)`);
        g.addColorStop(fin + 0.0005, `rgba(${AMBAR}, 0)`);
        g.addColorStop(1, `rgba(${AMBAR}, 0)`);
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.fill();
      }
      ctx.strokeStyle = `rgba(${AMBAR}, .7)`; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + Math.cos(ang) * r, y + Math.sin(ang) * r); ctx.stroke();
      for (const e of ecos) {
        let d = (ang - e.a) % (Math.PI * 2); if (d < 0) d += Math.PI * 2;
        const brillo = Math.max(0, 1 - d / 2.4);
        if (brillo <= 0) continue;
        ctx.fillStyle = `rgba(${AMBAR}, ${brillo})`;
        ctx.beginPath(); ctx.arc(e.x, e.y, 2.5 + brillo * 2, 0, Math.PI * 2); ctx.fill();
      }
      ctx.fillStyle = `rgba(${AMBAR}, .9)`;
      ctx.textAlign = "left";
      ctx.fillText("BL-01 · BASE", x + 10, y - 10);
    }

    // Bucle con límite de FPS y pausa si no se ve
    let visible = true, ultimo = 0, id = 0;
    const fpsMax = () => (window.innerWidth < 700 ? 30 : 60);
    function bucle(t) {
      id = requestAnimationFrame(bucle);
      if (t - ultimo < 1000 / fpsMax() - 1) return;
      ultimo = t;
      dibujar(t);
    }
    function arrancar() { if (!id && visible && !document.hidden && !pocoMovimiento) id = requestAnimationFrame(bucle); }
    function parar() { cancelAnimationFrame(id); id = 0; }

    preparar();
    dibujar(4000);
    new ResizeObserver(() => { preparar(); dibujar(performance.now() || 4000); }).observe(portada);
    new IntersectionObserver(([e]) => { visible = e.isIntersecting; visible ? arrancar() : parar(); }).observe(portada);
    document.addEventListener("visibilitychange", () => (document.hidden ? parar() : arrancar()));
    arrancar();
  }

  // ---------- 2. Barra de estado ----------
  const cabecera = document.querySelector(".cabecera");
  if (cabecera) {
    const barra = document.createElement("div");
    barra.className = "barra-estado";
    barra.setAttribute("aria-hidden", "true"); // decorativa: la información está en la propia web
    barra.innerHTML = `
      <span class="be-item be-operativo"><i class="be-led"></i>Sistema operativo</span>
      <span class="be-item">Base BL-01</span>
      <span class="be-item be-reloj">--:--:-- LOCAL</span>
      <span class="be-item be-utc">--:-- UTC</span>
      <span class="be-item be-listos" hidden></span>`;
    cabecera.prepend(barra);
    const reloj = barra.querySelector(".be-reloj"), utc = barra.querySelector(".be-utc"), listos = barra.querySelector(".be-listos");
    const dos = (n) => String(n).padStart(2, "0");
    function tic() {
      const d = new Date();
      reloj.textContent = `${dos(d.getHours())}:${dos(d.getMinutes())}:${dos(d.getSeconds())} LOCAL`;
      utc.textContent = `${dos(d.getUTCHours())}:${dos(d.getUTCMinutes())} UTC`;
    }
    tic(); setInterval(tic, 1000);
    async function cifras() {
      try {
        const r = await fetch("/api/resumen");
        if (!r.ok) throw new Error();
        const d = await r.json();
        listos.textContent = `${d.disponible} vehículos listos · ${d.taller} en taller`;
        listos.hidden = false;
      } catch { listos.hidden = true; }
    }
    cifras(); setInterval(cifras, 60000);
  }

  // ---------- 3. Código de sección sobre cada título ----------
  const CODIGOS = { flota: "SEC-02", partes: "SEC-03", salida: "SEC-04", historial: "SEC-05", inventario: "SEC-06" };
  document.querySelectorAll(".vista").forEach((v) => {
    const clave = v.id.replace("vista-", "");
    const cab = v.querySelector(":scope > .cabecera-vista");
    const h1 = cab && cab.querySelector("h1");
    if (cab && h1 && CODIGOS[clave]) cab.dataset.sec = `${CODIGOS[clave]} · ${h1.textContent.trim().toUpperCase()}`;
  });

  // ---------- 4. Entrada escalonada de paneles ----------
  if (!pocoMovimiento && "IntersectionObserver" in window) {
    document.documentElement.classList.add("fx");
    const io = new IntersectionObserver((entradas) => {
      for (const e of entradas) {
        if (!e.isIntersecting) continue;
        e.target.classList.add("fx-visto");
        io.unobserve(e.target);
      }
    }, { threshold: 0.08 });
    document.querySelectorAll(".vista:not(#vista-inicio) :is(.panel, .paso, .resumen > *)").forEach((el) => {
      const hermanos = [...el.parentElement.children];
      el.style.setProperty("--retraso", `${Math.min(hermanos.indexOf(el), 6) * 70}ms`);
      el.classList.add("fx-entra");
      io.observe(el);
    });
  }

  // ---------- 5. Maqueta 3D de la portada ----------
  // El vídeo es WebM con canal alfa. Safari no muestra la transparencia de WebM
  // (pintaría un recuadro negro), así que allí, y con «reducir movimiento», se queda el póster.
  const maqueta = document.querySelector(".maqueta-base");
  const video = maqueta && maqueta.querySelector(".video-base");
  if (video) {
    const esSafari = /^((?!chrome|android|crios|fxios|edg).)*safari/i.test(navigator.userAgent);
    const admiteAlfa = video.canPlayType('video/webm; codecs="vp09.00.10.08"') !== "" && !esSafari;
    if (pocoMovimiento || !admiteAlfa) {
      maqueta.classList.add("en-pausa");
    } else {
      let cargado = false;
      const reproducir = () => {
        if (!cargado) { video.src = video.dataset.src; cargado = true; }
        video.play().catch(() => maqueta.classList.add("en-pausa"));
      };
      // Si el vídeo falla, se queda el póster: la portada sigue igual
      video.addEventListener("error", () => maqueta.classList.add("en-pausa"));
      if ("IntersectionObserver" in window) {
        new IntersectionObserver(([e]) => {
          if (e.isIntersecting && !document.hidden) reproducir(); else if (cargado) video.pause();
        }, { threshold: 0.15 }).observe(maqueta);
        document.addEventListener("visibilitychange", () => {
          if (document.hidden) video.pause();
          else if (cargado && maqueta.getBoundingClientRect().bottom > 0) video.play().catch(() => {});
        });
      } else {
        reproducir();
      }
    }
  }
})();
