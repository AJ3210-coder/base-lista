# Simulación de la base BL-01: rutas, tiempos y comprobación de choques.
# Python puro: se ejecuta igual en el sandbox (pruebas) y dentro de Blender (horneado).
import math, bisect

FIN = 960            # 40 s a 24 fps, bucle perfecto
VMAX = 0.22          # velocidad máxima de los vehículos coreografiados (u/fotograma)
ACEL = 0.010


def smooth01(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def escala_borde(x, y):
    """Los vehículos aparecen/desaparecen al cruzar el borde de la isla."""
    e = max(abs(x), abs(y))
    return smooth01((22.6 - e) / 2.4)


# ---------------- Rutas ----------------
def redondear(pts, r=2.0, paso=0.12):
    """Sustituye cada esquina de la polilínea por un arco de radio r."""
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        p0, p1, p2 = pts[i - 1], pts[i], pts[i + 1]
        d1 = (p1[0] - p0[0], p1[1] - p0[1]); l1 = math.hypot(*d1); d1 = (d1[0] / l1, d1[1] / l1)
        d2 = (p2[0] - p1[0], p2[1] - p1[1]); l2 = math.hypot(*d2); d2 = (d2[0] / l2, d2[1] / l2)
        cruz = d1[0] * d2[1] - d1[1] * d2[0]
        ang = math.acos(max(-1.0, min(1.0, d1[0] * d2[0] + d1[1] * d2[1])))
        if ang < 1e-3:
            out.append(p1); continue
        t = min(r * math.tan(ang / 2), 0.5 * l1 if i > 1 else 0.95 * l1, 0.5 * l2 if i < len(pts) - 2 else 0.95 * l2)
        re = t / math.tan(ang / 2)
        a = (p1[0] - d1[0] * t, p1[1] - d1[1] * t)
        n = (-d1[1], d1[0]) if cruz > 0 else (d1[1], -d1[0])
        c = (a[0] + n[0] * re, a[1] + n[1] * re)
        a0 = math.atan2(a[1] - c[1], a[0] - c[0])
        signo = 1 if cruz > 0 else -1
        k = max(2, int(ang * re / paso))
        for j in range(k + 1):
            th = a0 + signo * ang * j / k
            out.append((c[0] + re * math.cos(th), c[1] + re * math.sin(th)))
    out.append(pts[-1])
    return out


class Ruta:
    def __init__(self, pts, cerrada=False, r=2.0):
        if not cerrada: pts = redondear(pts, r)
        else: pts = list(pts) + [pts[0]]
        self.p = pts; self.s = [0.0]
        for i in range(1, len(pts)):
            self.s.append(self.s[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
        self.L = self.s[-1]; self.cerrada = cerrada

    def pos(self, s):
        if self.cerrada: s %= self.L
        s = max(0.0, min(self.L, s))
        i = max(1, min(len(self.s) - 1, bisect.bisect_left(self.s, s)))
        s0, s1 = self.s[i - 1], self.s[i]; f = 0 if s1 == s0 else (s - s0) / (s1 - s0)
        a, b = self.p[i - 1], self.p[i]
        return (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)

    def rumbo(self, s, h=0.3):
        if self.cerrada: a, b = self.pos(s - h), self.pos(s + h)
        else: a, b = self.pos(max(0, s - h)), self.pos(min(self.L, s + h))
        return math.atan2(b[1] - a[1], b[0] - a[0])


def rect_redondeado(h, r, pasos=10):
    pts = []
    for cx, cy, a0 in ((h - r, -(h - r), -90), (h - r, h - r, 0), (-(h - r), h - r, 90), (-(h - r), -(h - r), 180)):
        for i in range(pasos + 1):
            a = math.radians(a0 + 90 * i / pasos); pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def perfil(L, vmax=VMAX, a=ACEL):
    """Posiciones por fotograma con arranque y frenada suaves."""
    s, v, out = 0.0, 0.0, [0.0]
    while L - s > 1e-4:
        resto = L - s
        v = min(vmax, v + a, max(math.sqrt(2 * a * resto), 0.012))
        s += min(v, resto); out.append(s)
    return out


# ---------------- Huellas y choques ----------------
DIM = {"camion": (4.1, 1.72, 0.0), "pickup": (3.15, 1.45, 0.0), "grua": (4.65, 1.72, -0.22)}


def esquinas(st, dim, margen=0.0):
    x, y, h = st[0], st[1], st[2]
    L, W, xo = dim
    c, s = math.cos(h), math.sin(h)
    cx, cy = x + c * xo, y + s * xo
    hl, hw = L / 2 + margen, W / 2
    return [(cx + c * a - s * b, cy + s * a + c * b) for a, b in ((hl, hw), (-hl, hw), (-hl, -hw), (hl, -hw))]


def _sep(A, B):
    for P in (A, B):
        for i in range(4):
            ex, ey = P[(i + 1) % 4][0] - P[i][0], P[(i + 1) % 4][1] - P[i][1]
            nx, ny = -ey, ex
            pa = [nx * q[0] + ny * q[1] for q in A]; pb = [nx * q[0] + ny * q[1] for q in B]
            if max(pa) < min(pb) or max(pb) < min(pa): return True
    return False


def choca(sa, da, sb, db, margen=0.25):
    if sa is None or sb is None or sa[5] < 0.3 or sb[5] < 0.3: return False
    if abs(sa[0] - sb[0]) > 6 or abs(sa[1] - sb[1]) > 6: return False
    return not _sep(esquinas(sa, da, margen), esquinas(sb, db, margen))


class Cuerpo:
    def __init__(self, nombre, tipo, anillo=False):
        self.nombre, self.dim, self.anillo = nombre, DIM[tipo], anillo
        self.tl = [None] * (FIN + 2)


# estado: (x, y, rumbo, z, cabeceo, escala)
def estado(x, y, h, z=0.0, cab=0.0):
    return (x, y, h, z, cab, escala_borde(x, y))


class Planificador:
    def __init__(self):
        self.planificados = []   # cuerpos ya fijados, por prioridad
        self.avisos = []

    def conflicto(self, cand, ignorar=()):
        """cand: {cuerpo: {t: estado}} -> primer (t, otro) en conflicto o None."""
        for cu, estados in cand.items():
            for t, st in estados.items():
                for o in self.planificados:
                    if o.nombre in ignorar: continue
                    if choca(st, cu.dim, o.tl[t], o.dim): return (t, o.nombre)
        return None


class Movil:
    """Vehículo coreografiado: espera y recorre tramos, opcionalmente con remolque."""
    def __init__(self, plan, cuerpo, st0, t0=1):
        self.plan, self.cu, self.st, self.t = plan, cuerpo, st0, t0
        self.remolque = None   # (cuerpo_remolcado, estado_remolcado)
        self.ignorar = ()      # compañeros que no cuentan (la grúa y su coche)
        cuerpo.tl[t0] = st0

    def _remolcar(self, st, rst):
        # Punto de enganche: detrás de la grúa; el coche le sigue como un remolque
        hx, hy = st[0] - math.cos(st[2]) * 2.45, st[1] - math.sin(st[2]) * 2.45
        dx, dy = hx - rst[0], hy - rst[1]; d = math.hypot(dx, dy) or 1
        ux, uy = dx / d, dy / d
        x, y = hx - ux * 1.62, hy - uy * 1.62
        return (x, y, math.atan2(uy, ux), 0.16, -math.radians(6), escala_borde(x, y))

    def _candidato(self, desde, hasta_espera, movs):
        cand = {self.cu: {}}; st = self.st
        rst = self.remolque[1] if self.remolque else None
        if self.remolque: cand[self.remolque[0]] = {}
        t = desde
        for _ in range(desde, hasta_espera):
            cand[self.cu][t] = st
            if rst: rst = self._remolcar(st, rst); cand[self.remolque[0]][t] = rst
            t += 1
        for st in movs:
            if t > FIN: return None, None
            cand[self.cu][t] = st
            if rst: rst = self._remolcar(st, rst); cand[self.remolque[0]][t] = rst
            t += 1
        return cand, (t, st, rst)

    def tramo(self, pts, marcha_atras=False, minimo=None, r=2.0, vmax=VMAX):
        ruta = Ruta(pts, r=r)
        movs = []
        for s in perfil(ruta.L, vmax)[1:]:
            x, y = ruta.pos(s); h = ruta.rumbo(s) + (math.pi if marcha_atras else 0)
            movs.append(estado(x, y, h))
        inicio = max(self.t + 1, minimo or 0)
        for arranque in range(inicio, FIN):
            cand, fin = self._candidato(self.t + 1, arranque, movs)
            if cand is None: break
            if self.plan.conflicto(cand, self.ignorar) is None:
                self._fijar(cand, fin); return arranque
        self.plan.avisos.append(f"{self.cu.nombre}: sin hueco para el tramo que empieza en {pts[0]}")
        return None

    def esperar(self, hasta):
        cand, fin = self._candidato(self.t + 1, min(hasta, FIN + 1), [])
        c = self.plan.conflicto(cand, self.ignorar)
        if c: self.plan.avisos.append(f"{self.cu.nombre}: choque esperando en t={c[0]} con {c[1]}")
        self._fijar(cand, fin)

    def _fijar(self, cand, fin):
        for cu, est in cand.items():
            for t, st in est.items(): cu.tl[t] = st
        self.t = fin[0] - 1; self.st = fin[1]
        if self.remolque: self.remolque = (self.remolque[0], fin[2])

    def ajustar_estado(self, nuevo):
        self.st = nuevo; self.cu.tl[self.t] = nuevo


def completar(cu):
    """Rellena hacia delante los fotogramas sin estado con el último conocido."""
    ult = None
    for t in range(1, FIN + 1):
        if cu.tl[t] is None: cu.tl[t] = ult
        else: ult = cu.tl[t]


# ---------------- Escena ----------------
BAHIA = (7.0, -8.4)                    # zona de carga del patio, mirando al oeste
PALES = [(5.4, -10.6), (7.0, -10.6), (8.6, -10.6)]
HUECOS_CAMION = [(-1.5, -0.42), (-1.5, 0.42), (-0.65, -0.42), (-0.65, 0.42), (0.2, -0.42), (0.2, 0.42)]
Z_CAJA_CAMION = 1.30
Z_PALE = (0.62, 1.42)

R_A1 = [BAHIA, (3.4, -8.4), (3.4, 0.9), (-8.0, 0.9), (-8.0, 7.0)]            # al almacén
R_A2 = [(-8.0, 7.0), (-8.0, -0.9), (-10.8, -0.9)]                            # sale marcha atrás
R_A3 = [(-10.8, -0.9), (12.0, -0.9), (12.0, -8.4), BAHIA]                    # vuelve al patio
R_B1 = [(1.1, -25.0), (1.1, -0.9), (12.0, -0.9), (12.0, -8.4), BAHIA]        # entra por el control
R_B2 = [BAHIA, (3.4, -8.4), (3.4, 0.9), (-1.1, 0.9), (-1.1, -25.0)]          # sale por el control
R_C1 = [(-1.1, 24.0), (-1.1, -0.9), (6.0, -0.9), (6.0, 10.1)]                # grúa al taller
R_C2 = [(6.0, 10.1), (6.0, 16.1), (1.1, 16.1), (1.1, 24.5)]                  # grúa sale por el norte
R_D2 = [(6.0, 6.25), (6.0, 16.1), (1.1, 16.1), (1.1, 24.5)]                  # coche reparado sale


def simular():
    plan = Planificador(); cuerpos = {}

    # 1) Tráfico del anillo: prioridad absoluta, velocidad constante, una vuelta por bucle
    ext = Ruta(rect_redondeado(16.1, 3.4), cerrada=True)
    inn = Ruta(list(reversed(rect_redondeado(13.9, 2.4))), cerrada=True)
    anillo = [("Camion_BL-101", "camion", ext, 0.0), ("Pickup_BL-205", "pickup", ext, 1 / 3), ("Camion_BL-103", "camion", ext, 2 / 3),
              ("Camion_BL-104", "camion", inn, 0.25), ("Pickup_BL-207", "pickup", inn, 0.75)]
    for nombre, tipo, ruta, fase in anillo:
        cu = Cuerpo(nombre, tipo, anillo=True)
        for t in range(1, FIN + 2):
            s = fase * ruta.L + ruta.L * (t - 1) / FIN
            x, y = ruta.pos(s); cu.tl[t] = estado(x, y, ruta.rumbo(s))
        plan.planificados.append(cu); cuerpos[nombre] = cu

    oeste = math.pi
    # 2) Camión A: se carga en el patio y entra en el almacén
    A = Cuerpo("Plataforma_BL-120", "camion"); cuerpos[A.nombre] = A
    mA = Movil(plan, A, estado(*BAHIA, oeste))
    CARGA_FIN = 10 + 5 * 10 + 18
    mA.esperar(CARGA_FIN + 4)
    mA.tramo(R_A1)
    a_dentro = mA.t
    t_a_salida_min = 610
    plan.planificados.append(A)   # provisional (se amplía abajo)

    # 3) Grúa C con el coche averiado D
    C = Cuerpo("Grua_BL-301", "grua"); D = Cuerpo("Averiado_BL-230", "pickup"); cuerpos[C.nombre] = C; cuerpos[D.nombre] = D
    st_c = estado(-1.1, 24.0, -math.pi / 2)
    st_d = (-1.1, 24.0 + 2.45 + 1.62, -math.pi / 2, 0.16, -math.radians(6), 0.0)
    mC = Movil(plan, C, st_c); D.tl[1] = st_d; mC.remolque = (D, st_d)
    mC.tramo(R_C1, minimo=1)
    c_llega = mC.t
    # baja el coche: 20 fotogramas
    mC.esperar(c_llega + 1)
    x, y, h = mC.remolque[1][:3]
    for k in range(1, 21):
        f = smooth01(k / 20)
        D.tl[c_llega + k] = (x, y, h, 0.16 * (1 - f), -math.radians(6) * (1 - f), 1.0)
    mC.remolque = None
    d_parado = D.tl[c_llega + 20]
    for t in range(c_llega + 21, FIN + 1): D.tl[t] = d_parado     # provisional
    mC.esperar(c_llega + 30)
    mC.tramo(R_C2, minimo=c_llega + 30)
    for t in range(mC.t + 1, FIN + 1): C.tl[t] = C.tl[mC.t]
    plan.planificados.append(C)

    # 4) Coche reparado D sale (después de la reparación)
    for t in range(c_llega + 21, FIN + 1): D.tl[t] = None
    mD = Movil(plan, D, d_parado, t0=c_llega + 20); mD.ignorar = (C.nombre,)
    mD.tramo(R_D2, minimo=mC.t + 170)
    for t in range(mD.t + 1, FIN + 1): D.tl[t] = D.tl[mD.t]
    plan.planificados.append(D)

    # 5) Camión A: sale del almacén y vuelve al patio (se planifica antes que B)
    plan.planificados.remove(A)
    mA.esperar(t_a_salida_min)
    mA.tramo(R_A2, marcha_atras=True, minimo=t_a_salida_min, r=2.0)
    mA.tramo(R_A3)
    a_vuelve = mA.t
    mA.esperar(FIN + 1)
    plan.planificados.append(A)

    # 6) Camión B de suministro: entra con las cajas, las descarga en los palés y se va
    B = Cuerpo("Plataforma_BL-121", "camion"); cuerpos[B.nombre] = B
    mB = Movil(plan, B, estado(1.1, -25.0, math.pi / 2))
    for t in range(1, a_dentro + 6): B.tl[t] = B.tl[1]
    mB.t = a_dentro + 5
    b_aparece = mB.tramo(R_B1, minimo=a_dentro + 6)
    b_llega = mB.t
    DESCARGA_FIN = b_llega + 8 + 5 * 10 + 18
    mB.esperar(DESCARGA_FIN + 4)
    mB.tramo(R_B2, minimo=DESCARGA_FIN + 4)
    b_fuera = mB.t
    for t in range(mB.t + 1, FIN + 1): B.tl[t] = B.tl[mB.t]
    plan.planificados.append(B)

    for cu in cuerpos.values(): completar(cu)
    tiempos = dict(a_dentro=a_dentro, a_vuelve=a_vuelve, c_llega=c_llega, c_fuera=mC.t, d_fuera=mD.t,
                   b_aparece=b_aparece, b_llega=b_llega, b_fuera=b_fuera, carga_fin=CARGA_FIN, descarga_fin=DESCARGA_FIN)
    return cuerpos, tiempos, plan.avisos


# ---------------- Cajas ----------------
def en_camion(st, hueco):
    c, s = math.cos(st[2]), math.sin(st[2])
    return (st[0] + c * hueco[0] - s * hueco[1], st[1] + s * hueco[0] + c * hueco[1])


def cajas(cuerpos, tiempos):
    A, B = cuerpos["Plataforma_BL-120"], cuerpos["Plataforma_BL-121"]
    # caja k: palé k//2, nivel k%2 ; hueco en el camión k
    out = []
    orden_carga = sorted(range(6), key=lambda k: (-(k % 2), k))        # primero las de arriba
    orden_descarga = sorted(range(6), key=lambda k: ((k % 2), k))      # primero las de abajo
    for k in range(6):
        px, py = PALES[k // 2]; pz = Z_PALE[k % 2]
        h_ini = 10 + orden_carga.index(k) * 10
        h_des = tiempos["b_llega"] + 8 + orden_descarga.index(k) * 10
        tl = [None] * (FIN + 2)
        for t in range(1, FIN + 1):
            if t < h_ini or t >= h_des + 18:
                tl[t] = (px, py, pz, 0.0, 1.0)
            elif t < h_ini + 18 or t >= h_des:
                carga = t < h_ini + 18
                f = (t - (h_ini if carga else h_des)) / 18
                camion = A if carga else B
                st = camion.tl[h_ini + 17 if carga else h_des]
                cx, cy = en_camion(st, HUECOS_CAMION[k])
                p0 = (px, py, pz, 0.0) if carga else (cx, cy, Z_CAJA_CAMION, st[2])
                p1 = (cx, cy, Z_CAJA_CAMION, st[2]) if carga else (px, py, pz, 0.0)
                e = smooth01(f)
                yaw = p0[3] + ((p1[3] - p0[3] + math.pi) % (2 * math.pi) - math.pi) * e
                tl[t] = (p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e,
                         p0[2] + (p1[2] - p0[2]) * e + 1.6 * math.sin(math.pi * f), yaw, 1.0)
            else:
                camion = B if t >= tiempos["b_aparece"] else A
                st = camion.tl[t]; e = st[5]
                hx, hy = HUECOS_CAMION[k]
                cx, cy = en_camion(st, (hx * e, hy * e))       # al aparecer, la carga crece con el camión
                tl[t] = (cx, cy, Z_CAJA_CAMION * e, st[2], e)
        out.append(tl)
    return out


# ---------------- Barrera y puertas ----------------
ZONAS = {"barrera": (-2.3, 2.3, -21.5, -15.8), "almacen": (-9.4, -6.6, 0.3, 4.0),
         "taller_sur": (4.7, 7.3, 0.3, 4.25), "taller_norte": (4.7, 7.3, 12.4, 15.8)}


def en_zona(st, dim, z):
    if st is None or st[5] < 0.05: return False
    xs = [p[0] for p in esquinas(st, dim)]; ys = [p[1] for p in esquinas(st, dim)]
    return not (max(xs) < z[0] or min(xs) > z[1] or max(ys) < z[2] or min(ys) > z[3])


def aperturas(cuerpos, previo=24, paso=1 / 18):
    res = {}
    moviles = [c for c in cuerpos.values() if not c.anillo]
    for nombre, z in ZONAS.items():
        ocupado = [any(en_zona(c.tl[t], c.dim, z) for c in moviles) for t in range(FIN + 1)]
        objetivo = [0.0] * (FIN + 1)
        for t in range(1, FIN + 1):
            objetivo[t] = 1.0 if any(ocupado[t:min(FIN, t + previo) + 1]) else 0.0
        # dos pasadas para que el bucle empiece donde termina
        v = 0.0; serie = [0.0] * (FIN + 1)
        for _ in range(2):
            for t in range(1, FIN + 1):
                v = min(1.0, v + paso) if objetivo[t] > v else max(0.0, v - paso) if objetivo[t] < v else v
                serie[t] = v
        res[nombre] = serie
    return res


def verificar(cuerpos, tiempos, margen=0.05):
    lista = list(cuerpos.values()); choques = []
    for t in range(1, FIN + 1):
        for i in range(len(lista)):
            for j in range(i + 1, len(lista)):
                par = {lista[i].nombre, lista[j].nombre}
                if par == {"Grua_BL-301", "Averiado_BL-230"} and t <= tiempos["c_fuera"]: continue  # van enganchados
                if choca(lista[i].tl[t], lista[i].dim, lista[j].tl[t], lista[j].dim, margen):
                    choques.append((t, lista[i].nombre, lista[j].nombre))
    return choques


if __name__ == "__main__":
    import time
    t0 = time.time()
    cuerpos, tiempos, avisos = simular()
    print("tiempos", tiempos)
    print("avisos", avisos)
    ch = verificar(cuerpos, tiempos)
    print("choques", len(ch), ch[:10])
    ap = aperturas(cuerpos)
    for k, s in ap.items(): print(k, "abierta en", sum(1 for v in s if v > 0.99), "fotogramas")
    cj = cajas(cuerpos, tiempos)
    print("seg", round(time.time() - t0, 1))
