#!/usr/bin/env python3
"""
construir_metricas.py — cifras del sitio comercial LB GAS 23 (todo en un solo index.html)

Qué hace:
  1. Lee los CSV PÚBLICOS del tablero (fallback.csv, catalogo_estaciones.csv,
     historico.csv). Solo lee: nunca escribe en el repositorio del tablero.
  2. Calcula cada cifra que el sitio muestra.
  3. Las escribe DENTRO de index.html: en el texto (para que se lea sin JavaScript),
     en las gráficas SVG y en el bloque <script id="metricas"> que usa el selector.
  4. Toma los textos editables de contexto.json.
  5. Recalcula las huellas sha256 de la política de seguridad (CSP) del <style> y
     del <script> de la página, para que el navegador los acepte.

Reglas que hace cumplir:
  1.1  Ninguna cifra se escribe a mano: todo sale de los CSV del corte indicado.
  1.5  Valida el CONTENIDO (encabezado, BOM, HTML en lugar de CSV, cortes truncados,
       cifras fuera de rango). Si algo falla, termina con error y NO toca index.html:
       el sitio sigue mostrando la última cifra buena con su fecha.

Uso:
  python3 construir_metricas.py --origen ruta/al/clon/del/tablero
  python3 construir_metricas.py --origen https://raw.githubusercontent.com/<dueño>/<repositorio-del-tablero>/main
  python3 construir_metricas.py --solo-html   (no recalcula: aplica contexto.json con las cifras ya incrustadas)
"""
import argparse
import base64
import hashlib
import html
import re
import csv
import io
import json
import math
import os
import sys
import tempfile
import urllib.request
from collections import Counter, defaultdict
from datetime import date, datetime, timezone

# Caja envolvente de México: la misma que usa el tablero para sanear coordenadas.
LAT_MIN, LAT_MAX, LON_MIN, LON_MAX = 14.0, 33.0, -118.5, -86.0
RADIO_KM = 5.0            # radio por omisión del tablero (CONFIG.RADIO_KM)
TOPE = {"Regular": 24.00, "Diesel": 27.00}   # Estrategia Nacional; Premium sin tope
PELDANOS_POR_ESTADO = 8   # peldaños más poblados que se publican por estado

ENC_FALLBACK = ["Fecha", "Region", "Estado", "Municipio", "Marca", "Estacion",
                "Permiso CRE", "Direccion", "Regular", "Premium", "Diesel"]
ENC_CATALOGO = ["Permiso CRE", "Place ID", "Marca", "Estacion", "Direccion",
                "Municipio", "Estado", "Region", "Lat", "Lon"]
ENC_HISTORICO = ["Fecha", "Ambito", "Clave", "Producto", "Promedio", "Estaciones"]


class ErrorDeContenido(Exception):
    pass


# ----------------------------------------------------------------- lectura
def leer_texto(origen, nombre):
    if origen.startswith("http://") or origen.startswith("https://"):
        url = origen.rstrip("/") + "/" + nombre
        with urllib.request.urlopen(url, timeout=120) as r:
            crudo = r.read()
    else:
        with open(os.path.join(origen, nombre), "rb") as f:
            crudo = f.read()
    texto = crudo.decode("utf-8-sig")          # tolera BOM (regla 1.5)
    if texto.lstrip().startswith("<"):
        raise ErrorDeContenido(f"{nombre}: llegó HTML en lugar de CSV")
    return texto


def leer_csv(origen, nombre, encabezado):
    texto = leer_texto(origen, nombre)
    lector = csv.reader(io.StringIO(texto, newline=""))
    enc = next(lector, None)
    if enc != encabezado:
        raise ErrorDeContenido(f"{nombre}: encabezado inesperado {enc!r}")
    filas = [dict(zip(enc, f)) for f in lector if f]
    return filas


def num(v):
    v = (v or "").strip()
    if not v:
        return None
    try:
        x = float(v)
    except ValueError:
        return None
    return x


def pct(a, b, dec=1):
    """Porcentaje con redondeo «mitad hacia arriba», igual que toFixed del
    tablero en estos casos (11.545 → 11.6, no 11.5 como haría round())."""
    if not b:
        return None
    from decimal import Decimal, ROUND_HALF_UP
    q = Decimal(1).scaleb(-dec)
    return float((Decimal(a) * 100 / Decimal(b)).quantize(q, rounding=ROUND_HALF_UP))


# ------------------------------------------------------------ geometría
def haversine(lat1, lon1, lat2, lon2):
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def sin_vecino(puntos):
    """puntos: lista de (permiso, lat, lon). Devuelve el conjunto de permisos
    sin otra estación (del mismo producto) a <= RADIO_KM."""
    paso = 0.05  # ~5.5 km de latitud por celda
    celdas = defaultdict(list)
    for p in puntos:
        celdas[(math.floor(p[1] / paso), math.floor(p[2] / paso))].append(p)
    solos = set()
    for p in puntos:
        ci, cj = math.floor(p[1] / paso), math.floor(p[2] / paso)
        # ancho en celdas de longitud corregido por latitud
        dj = max(1, math.ceil(1 / max(0.2, math.cos(math.radians(p[1])))))
        hallado = False
        for i in range(ci - 1, ci + 2):
            for j in range(cj - dj, cj + dj + 1):
                for q in celdas.get((i, j), ()):
                    if q[0] == p[0]:
                        continue
                    if haversine(p[1], p[2], q[1], q[2]) <= RADIO_KM:
                        hallado = True
                        break
                if hallado:
                    break
            if hallado:
                break
        if not hallado:
            solos.add(p[0])
    return solos


# --------------------------------------------------------------- cálculo
def construir(origen):
    fb = leer_csv(origen, "fallback.csv", ENC_FALLBACK)
    cat = leer_csv(origen, "catalogo_estaciones.csv", ENC_CATALOGO)
    his = leer_csv(origen, "historico.csv", ENC_HISTORICO)

    fechas = sorted({f["Fecha"] for f in fb})
    if not fechas:
        raise ErrorDeContenido("fallback.csv sin fechas")
    for f in fechas:
        datetime.strptime(f, "%Y-%m-%d")
    corte = fechas[-1]
    filas = [f for f in fb if f["Fecha"] == corte]
    if len(filas) < 5000:
        raise ErrorDeContenido(f"el corte {corte} trae sólo {len(filas)} filas")
    marcas = sum(1 for f in fb if f["Marca"].strip())

    # catálogo → coordenadas por permiso
    coord = {}
    for c in cat:
        la, lo = num(c["Lat"]), num(c["Lon"])
        if la is None or lo is None:
            continue
        if not (LAT_MIN <= la <= LAT_MAX and LON_MIN <= lo <= LON_MAX):
            continue
        coord[c["Permiso CRE"].strip()] = (la, lo)
    if len(cat) < 10000:
        raise ErrorDeContenido(f"catálogo con sólo {len(cat)} filas")

    # ---------------- nacional
    estaciones = len(filas)
    # Una razón social vacía (registros PLACE/… sin equivalencia en catálogo)
    # no es un grupo operador: se excluye del conteo.
    razones = Counter(f["Estacion"].strip() for f in filas if f["Estacion"].strip())
    municipios = {(f["Estado"], f["Municipio"]) for f in filas}
    entidades = {f["Estado"] for f in filas}

    def producto(rows, prod):
        ps = [num(r[prod]) for r in rows]
        return [p for p in ps if p is not None]

    def bloque_tope(rows, prod):
        ps = producto(rows, prod)
        t = TOPE[prod]
        n = len(ps)
        bajo = sum(1 for p in ps if p < t - 1e-9)
        exacto = sum(1 for p in ps if abs(p - t) < 1e-9)
        sobre = n - bajo - exacto
        return {
            "n": n,
            "tope": t,
            "cumple_estricto": bajo, "cumple_estricto_pct": pct(bajo, n),
            "en_tope_exacto": exacto, "en_tope_exacto_pct": pct(exacto, n),
            "por_encima": sobre, "por_encima_pct": pct(sobre, n),
            "incumple_estricto_pct": pct(exacto + sobre, n),
            "incumple_laxo_pct": pct(sobre, n),
            "brecha_puntos": round(pct(exacto + sobre, n) - pct(sobre, n), 1) if n else None,
            "brecha_estaciones": exacto,
        }

    def percentiles(ps):
        s = sorted(ps)
        def q(p):
            # mismo criterio que el tablero: posición ceil(p*n)-1
            k = max(0, math.ceil(p * len(s)) - 1)
            return round(s[k], 2)
        return {"p25": q(.25), "p50": q(.5), "p75": q(.75), "p90": q(.9)}

    def peldanos(ps, n_max):
        c = Counter(round(p, 2) for p in ps)
        top = c.most_common(n_max)
        return [{"precio": round(p, 2), "estaciones": k, "pct": pct(k, len(ps))}
                for p, k in sorted(top, key=lambda x: x[0])]

    reg_n = producto(filas, "Regular")
    pre_n = producto(filas, "Premium")
    die_n = producto(filas, "Diesel")
    c_reg = Counter(round(p, 2) for p in reg_n)

    # ---------------- sin vecino en 5 km
    def puntos(prod):
        out = []
        for f in filas:
            if num(f[prod]) is None:
                continue
            k = f["Permiso CRE"].strip()
            if k in coord:
                out.append((k, coord[k][0], coord[k][1]))
        return out

    pts_reg, pts_die = puntos("Regular"), puntos("Diesel")
    solos_reg, solos_die = sin_vecino(pts_reg), sin_vecino(pts_die)

    # ---------------- histórico
    fechas_h = sorted({h["Fecha"] for h in his})
    serie = defaultdict(dict)
    universo = {}
    for h in his:
        if h["Ambito"] == "nacional":
            v = num(h["Promedio"])
            if v is not None:
                serie[h["Producto"]][h["Fecha"]] = round(v, 2)
            if h["Producto"] == "Regular" and num(h["Estaciones"]) is not None:
                universo[h["Fecha"]] = num(h["Estaciones"])
    # Un corte cuyo universo de estaciones se aparta más de 5% de la mediana no es
    # comparable con los demás (p. ej. el 19 ago 2026 reporta 15,034 estaciones con
    # Regular, el catálogo entero, contra ~13,770 de los días siguientes). Se excluye
    # de la gráfica y el sitio lo declara.
    med = sorted(universo.values())[len(universo) // 2] if universo else 0
    excluidas = sorted(f for f, u in universo.items() if med and abs(u - med) / med > 0.05)
    faltan = []
    d0 = date.fromisoformat(fechas_h[0]); d1 = date.fromisoformat(fechas_h[-1])
    presentes = set(fechas_h)
    for i in range((d1 - d0).days + 1):
        d = date.fromordinal(d0.toordinal() + i).isoformat()
        if d not in presentes:
            faltan.append(d)

    # ---------------- por estado
    por_estado = {}
    filas_por_estado = defaultdict(list)
    for f in filas:
        filas_por_estado[f["Estado"]].append(f)
    estado_de = {f["Permiso CRE"].strip(): f["Estado"] for f in filas}
    solos_reg_est = Counter(estado_de[k] for k in solos_reg)
    con_coord_reg_est = Counter(estado_de[p[0]] for p in pts_reg)
    for est, rows in sorted(filas_por_estado.items()):
        r_ps, d_ps = producto(rows, "Regular"), producto(rows, "Diesel")
        rz = Counter(r["Estacion"].strip() for r in rows if r["Estacion"].strip())
        por_estado[est] = {
            "estaciones": len(rows),
            "municipios": len({r["Municipio"] for r in rows}),
            "grupos_3_o_mas": sum(1 for v in rz.values() if v >= 3),
            "regular": {
                **{k: v for k, v in bloque_tope(rows, "Regular").items()
                   if k in ("n", "cumple_estricto_pct", "en_tope_exacto_pct", "por_encima_pct")},
                "promedio": round(sum(r_ps) / len(r_ps), 2) if r_ps else None,
                "en_2399": sum(1 for p in r_ps if abs(p - 23.99) < 1e-9),
                "en_2399_pct": pct(sum(1 for p in r_ps if abs(p - 23.99) < 1e-9), len(r_ps)),
                "min": min(r_ps) if r_ps else None, "max": max(r_ps) if r_ps else None,
                "peldanos": peldanos(r_ps, PELDANOS_POR_ESTADO) if r_ps else [],
                "sin_vecino_5km": solos_reg_est.get(est, 0),
                "con_coordenadas": con_coord_reg_est.get(est, 0),
            },
            "diesel": {
                **bloque_tope(rows, "Diesel"),
                "promedio": round(sum(d_ps) / len(d_ps), 2) if d_ps else None,
                "peldanos": peldanos(d_ps, PELDANOS_POR_ESTADO) if d_ps else [],
            },
        }

    m = {
        "esquema": 1,
        "generado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "corte": corte,
        "fuente": "Padrón público de precios y catálogo de estaciones de la Comisión Nacional de Energía (CNE), procesado por el tablero LB GAS 23",
        "archivos": {
            "precios": "fallback.csv (último corte de la ventana)",
            "catalogo": "catalogo_estaciones.csv",
            "historico": "historico.csv",
        },
        "nacional": {
            "estaciones_corte": estaciones,
            "catalogo": len(cat),
            "con_regular": len(reg_n), "con_premium": len(pre_n), "con_diesel": len(die_n),
            "razones_sociales": len(razones),
            "grupos_3_o_mas": sum(1 for v in razones.values() if v >= 3),
            "municipios": len(municipios),
            "entidades": len(entidades),
            "marca_no_vacia": marcas,
            "registros_ventana": len(fb),
            "marca_vacia_pct": pct(len(fb) - marcas, len(fb)),
            "promedios": {
                "Regular": round(sum(reg_n) / len(reg_n), 2),
                "Premium": round(sum(pre_n) / len(pre_n), 2),
                "Diesel": round(sum(die_n) / len(die_n), 2),
            },
            "rango_regular": [min(reg_n), max(reg_n)],
            "percentiles_regular": percentiles(reg_n),
            "regular_en_2399": c_reg.get(23.99, 0),
            "regular_en_2399_pct": pct(c_reg.get(23.99, 0), len(reg_n)),
            "tope": {"Regular": bloque_tope(filas, "Regular"), "Diesel": bloque_tope(filas, "Diesel")},
            "peldanos_regular": peldanos(reg_n, 10),
            "peldanos_diesel": peldanos(die_n, 10),
            "sin_vecino_5km": {
                "radio_km": RADIO_KM,
                "Regular": {"n": len(solos_reg), "de": len(pts_reg), "pct": pct(len(solos_reg), len(pts_reg))},
                "Diesel": {"n": len(solos_die), "de": len(pts_die), "pct": pct(len(solos_die), len(pts_die))},
            },
        },
        "historico": {
            "desde": fechas_h[0], "hasta": fechas_h[-1], "fechas": len(fechas_h),
            "dias_sin_publicacion": faltan,
            "excluidas_de_grafica": [{"fecha": f, "estaciones_regular": int(universo[f]),
                                      "mediana": int(med)} for f in excluidas],
            "serie_nacional": {
                "fechas": fechas_h,
                "Regular": [serie["Regular"].get(f) for f in fechas_h],
                "Diesel": [serie["Diesel"].get(f) for f in fechas_h],
            },
        },
        "estados": por_estado,
    }
    validar(m)
    return m


def validar(m):
    """Cotas de cordura. Si una se rompe, es más probable un archivo dañado que
    un mercado que cambió de la noche a la mañana: se detiene y no publica."""
    n = m["nacional"]
    chequeos = [
        (8000 <= n["estaciones_corte"] <= 20000, "estaciones del corte fuera de rango"),
        (10000 <= n["catalogo"] <= 25000, "catálogo fuera de rango"),
        (15.0 <= n["rango_regular"][0] and n["rango_regular"][1] <= 40.0, "rango de Regular anómalo"),
        (18.0 <= n["promedios"]["Regular"] <= 30.0, "promedio de Regular anómalo"),
        (n["entidades"] >= 30, "faltan entidades"),
        (m["historico"]["fechas"] >= 2, "histórico vacío"),
    ]
    for ok, msg in chequeos:
        if not ok:
            raise ErrorDeContenido(msg)



# ============================================================ HTML
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def obtener(d, ruta):
    cur = d
    for k in ruta.split("."):
        if isinstance(cur, list):
            cur = cur[int(k)]
        elif isinstance(cur, dict) and k in cur:
            cur = cur[k]
        else:
            raise KeyError(f"ruta inexistente: {ruta}")
    return cur


def fecha(iso):
    a, m, d = iso[:10].split("-")
    return f"{int(d)} {MESES[int(m) - 1]} {a}"


def fmt(v, f):
    if v is None:
        raise ValueError("valor vacío")
    if f == "int":
        return f"{int(v):,}"
    if f == "pct":
        return f"{v:.1f}%"
    if f == "pct0":
        return f"{v:.0f}%" if abs(v - round(v)) < 1e-9 else f"{v:.1f}%"
    if f == "pts":
        return f"{v:.1f}"
    if f == "dinero":
        return f"${v:,.2f}"
    if f == "fecha":
        return fecha(v)
    raise ValueError(f"formato desconocido: {f}")


def esc(t):
    return html.escape(str(t), quote=True)


# ----------------------------------------------------------- gráficas SVG
def tip_peldano(p, tope, promedio, ambito):
    """Texto del globo de cada barra: qué es, cuántas y cómo se lee. Solo usa la cifra
    de la propia barra, el promedio y el tope del pacto."""
    partes = [f'${p["precio"]:.2f} · {p["estaciones"]:,} estaciones ({p["pct"]:.1f}% de las que venden Regular {ambito}).']
    if p["precio"] < promedio:
        partes.append(f'Por debajo del promedio {ambito} (${promedio:.2f}).')
    else:
        partes.append(f'En o por encima del promedio {ambito} (${promedio:.2f}).')
    if p["precio"] >= tope - 1e-9:
        partes.append(f'En o por encima del tope del pacto (${tope:.2f}): no cumple «menor a».')
    else:
        partes.append(f'Cumple el tope del pacto (menor a ${tope:.2f}).')
    if p["pct"] >= 20:
        partes.append('Un centavo por debajo de este peldaño rebasa a todas estas estaciones a la vez.')
    return " ".join(partes)


def svg_peldanos(peldanos, tope, promedio, ancho=560, alto=260, clase="peldanos", ambito="del país"):
    """Barras por precio exacto. Verde = por debajo del promedio del ámbito
    (semántica del tablero); línea dorada = tope del pacto. Cada barra es enfocable
    y lleva su explicación en data-tip (globo al pasar el cursor, tocar o tabular)."""
    if not peldanos:
        return '<p class="nota">Sin datos suficientes en este corte.</p>'
    n = len(peldanos)
    mx = max(p["estaciones"] for p in peldanos)
    izq, der, arr, aba = 8, 8, 26, 40
    w = (ancho - izq - der) / n
    h = alto - arr - aba
    partes = [f'<svg class="{clase} interactivo" viewBox="0 0 {ancho} {alto}" role="group" '
              f'aria-label="Estaciones por precio exacto de Regular {ambito}. Pase el cursor o enfoque cada barra para leerla.">']
    tope_x = None
    for i, p in enumerate(peldanos):
        bh = max(2.0, h * p["estaciones"] / mx)
        x = izq + i * w + w * 0.14
        y = arr + h - bh
        bajo = p["precio"] < promedio
        cls = "p p--bajo" if bajo else "p"
        tip = esc(tip_peldano(p, tope, promedio, ambito))
        partes.append(
            f'<g class="{cls}" tabindex="0" role="img" aria-label="{tip}" data-tip="{tip}">'
            f'<rect class="p__zona" x="{izq + i * w:.1f}" y="{arr - 10}" width="{w:.1f}" height="{h + 10 + aba:.1f}"/>'
            f'<rect class="p__barra" x="{x:.1f}" y="{y:.1f}" width="{w * 0.72:.1f}" height="{bh:.1f}" rx="2"/>'
            f'<text class="p__n" x="{x + w * 0.36:.1f}" y="{y - 6:.1f}">{p["estaciones"]:,}</text>'
            f'<text class="p__precio" x="{x + w * 0.36:.1f}" y="{alto - aba + 18:.1f}">{p["precio"]:.2f}</text></g>')
        if tope_x is None and p["precio"] >= tope - 1e-9:
            tope_x = izq + i * w + w * 0.07
    if tope_x is None:
        tope_x = ancho - der
    partes.append(f'<line class="tope" x1="{tope_x:.1f}" y1="{arr - 14}" x2="{tope_x:.1f}" y2="{alto - aba + 4}"/>')
    partes.append(f'<text class="tope__t" x="{tope_x + 5:.1f}" y="{arr - 4}">tope ${tope:.2f}</text>')
    partes.append('</svg>')
    return "".join(partes)


def svg_barra(t, estricta):
    """Barra 100% de diésel: menor / exacto en el tope / por encima. Cada tramo explica
    su conteo y cómo lo trata cada lectura."""
    a, b, c = t["cumple_estricto_pct"], t["en_tope_exacto_pct"], t["por_encima_pct"]
    tot = a + b + c
    wa, wb, wc = 100 * a / tot, 100 * b / tot, 100 * c / tot
    clase_b = "s s--tope" if estricta else "s s--bajo s--absorbido"
    nombre = "Lectura estricta" if estricta else "Lectura laxa"
    inc = t["incumple_estricto_pct"] if estricta else t["incumple_laxo_pct"]
    ta = esc(f'Menor a $27.00: {t["cumple_estricto"]:,} estaciones ({a:.1f}%). Cumplen en cualquier lectura.')
    if estricta:
        tb = esc(f'Exactamente $27.00: {t["en_tope_exacto"]:,} estaciones ({b:.1f}%). El boletín dice «menor a 27»: aquí cuentan como incumplimiento.')
    else:
        tb = esc(f'Exactamente $27.00: {t["en_tope_exacto"]:,} estaciones ({b:.1f}%). En la lectura laxa se cuentan como cumplidas.')
    tc = esc(f'Por encima de $27.00: {t["por_encima"]:,} estaciones ({c:.1f}%). Incumplen en ambas lecturas.')
    return (f'<svg class="barra interactivo" viewBox="0 0 100 10" preserveAspectRatio="none" role="group" '
            f'aria-label="{nombre}: incumple el {inc:.1f}% de las estaciones con diésel">'
            f'<rect class="s s--bajo" x="0" y="0" width="{wa:.2f}" height="10" tabindex="0" role="img" aria-label="{ta}" data-tip="{ta}"/>'
            f'<rect class="{clase_b}" x="{wa:.2f}" y="0" width="{wb:.2f}" height="10" tabindex="0" role="img" aria-label="{tb}" data-tip="{tb}"/>'
            f'<rect class="s s--sobre" x="{wa + wb:.2f}" y="0" width="{wc:.2f}" height="10" tabindex="0" role="img" aria-label="{tc}" data-tip="{tc}"/></svg>')


def svg_serie(fechas, valores, tope, excluir=(), ancho=560, alto=150):
    """Línea del promedio nacional. Escala de al menos un peso alrededor del tope
    para que una serie plana se vea plana, no como volatilidad."""
    pts = [(f, v) for f, v in zip(fechas, valores) if v is not None and f not in excluir]
    fechas = [f for f, _ in pts]
    vs = [v for _, v in pts]
    lo = min(min(vs), tope - 0.5)
    hi = max(max(vs), tope + 0.5)
    izq, der, arr, aba = 44, 8, 10, 22
    n = len(fechas)

    def X(i):
        return izq + (ancho - izq - der) * i / max(1, n - 1)

    def Y(v):
        return arr + (alto - arr - aba) * (hi - v) / (hi - lo)

    d = " ".join(("M" if i == 0 else "L") + f"{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(pts))
    ty = Y(tope)
    puntos = "|".join(f"{f}:{v:.2f}:{X(i):.1f}:{Y(v):.1f}" for i, (f, v) in enumerate(pts))
    return (f'<svg class="serie__svg interactivo" data-puntos="{puntos}" viewBox="0 0 {ancho} {alto}" role="img" '
            f'aria-label="Promedio nacional de diésel por día, de {fecha(fechas[0])} a {fecha(fechas[-1])}, '
            f'entre ${min(vs):.2f} y ${max(vs):.2f}">'
            f'<line class="tope" x1="{izq}" y1="{ty:.1f}" x2="{ancho - der}" y2="{ty:.1f}"/>'
            f'<text class="eje" x="{izq - 6}" y="{Y(hi) + 8:.1f}" text-anchor="end">{hi:.2f}</text>'
            f'<text class="eje eje--oro" x="{izq - 6}" y="{ty + 4:.1f}" text-anchor="end">{tope:.2f}</text>'
            f'<text class="eje" x="{izq - 6}" y="{Y(lo):.1f}" text-anchor="end">{lo:.2f}</text>'
            f'<path class="serie__linea" d="{d}" pathLength="1"/>'
            f'<line class="serie__guia" x1="0" y1="{arr}" x2="0" y2="{alto - aba}"/><circle class="serie__punto" cx="-10" cy="-10" r="4.5"/>'
            f'<text class="eje" x="{izq}" y="{alto - 4}">{fecha(fechas[0])}</text>'
            f'<text class="eje" x="{ancho - der}" y="{alto - 4}" text-anchor="end">{fecha(fechas[-1])}</text></svg>')


# ------------------------------------------------------------- bloques
def bloque_plaza(nombre, e, corte):
    r, d = e["regular"], e["diesel"]
    cifras = [
        (f'{e["estaciones"]:,}', "estaciones publicaron precio", ""),
        (f'{r["en_2399_pct"]:.1f}%' if r["en_2399_pct"] is not None else "—", "vendió Regular en <span class=\"mono\">$23.99</span> exacto", ""),
        (f'{d["incumple_estricto_pct"]:.1f}%' if d["n"] else "—",
         f'del diésel incumple en lectura estricta; {d["incumple_laxo_pct"]:.1f}% en la laxa' if d["n"] else "sin diésel reportado", " cifra--oro"),
        (f'{r["sin_vecino_5km"]:,}', "estaciones de Regular sin un solo competidor a 5 km", ""),
        (f'{e["grupos_3_o_mas"]:,}', "grupos operadores con 3 o más estaciones en el estado", ""),
        (f'${r["promedio"]:.2f}' if r["promedio"] else "—",
         f'promedio de Regular · de ${r["min"]:.2f} a ${r["max"]:.2f}' if r["promedio"] else "promedio de Regular", ""),
    ]
    out = [f'<h3 class="plaza__nombre">{esc(nombre)}</h3><dl class="plaza__cifras">']
    for v, t, c in cifras:
        out.append(f'<div><dt>{t}</dt><dd class="cifra{c}">{v}</dd></div>')
    out.append('</dl>')
    out.append('<div class="plaza__escalera"><p class="plaza__sub">Los precios de Regular más publicados en el estado</p>')
    out.append(svg_peldanos(r["peldanos"], 24.0, r["promedio"] or 0, ancho=560, alto=220, clase="peldanos peldanos--plaza", ambito="del estado"))
    out.append('</div>')
    out.append(f'<p class="nota">Corte del {fecha(corte)} · {r["n"]:,} estaciones con Regular y {d["n"]:,} con diésel · '
               'verde: por debajo del promedio del estado · dorado: tope del pacto.</p>')
    return "".join(out)


def bloque_tabla(planes):
    filas = ['<thead><tr><th scope="col">Estaciones</th><th scope="col">Plan</th>'
             '<th scope="col">Mensual</th><th scope="col">Anual anticipado</th><th scope="col">Equivale al mes</th></tr></thead><tbody>']
    for t in planes["tramos"]:
        rango = (f'{t["desde"]}' if t["hasta"] == t["desde"] else
                 f'{t["desde"]} a {t["hasta"]}' if t["hasta"] else f'{t["desde"]} o más')
        if t["mensual"] is None:
            filas.append(f'<tr data-desde="{t["desde"]}" data-plan="{esc(t["plan"])}">'
                         f'<td class="mono">{rango}</td><td>{esc(t["plan"])}</td>'
                         '<td colspan="3">Cotización</td></tr>')
        else:
            eq = round(t["anual"] / 12)
            filas.append(f'<tr data-desde="{t["desde"]}" data-hasta="{t["hasta"]}" data-plan="{esc(t["plan"])}" '
                         f'data-mensual="{t["mensual"]}" data-anual="{t["anual"]}">'
                         f'<td class="mono">{rango}</td><td>{esc(t["plan"])}</td>'
                         f'<td class="mono">${t["mensual"]:,}</td><td class="mono">${t["anual"]:,}</td>'
                         f'<td class="mono">${eq:,}</td></tr>')
    filas.append('</tbody>')
    return "".join(filas)


def bloque_licencia_precio(c):
    return (f'<p class="licencia__monto"><span class="mono">${c["mensual"]:,}</span> / mes</p>'
            f'<p class="licencia__monto licencia__monto--b">o <span class="mono">${c["anual"]:,}</span> al año</p>'
            '<p class="nota">Más IVA.</p>')


def bloque_noticias(ctx):
    notas = sorted(ctx.get("noticias", []), key=lambda n: n["fecha"], reverse=True)[:4]
    if not notas:
        return '<p class="nota">Sin notas recientes del sector.</p>'
    out = [f'<p class="noticias__revisado"><span class="punto-vivo" aria-hidden="true"></span>'
           f'Revisado el <time datetime="{esc(ctx["noticias_revisado"])}">{fecha(ctx["noticias_revisado"])}</time> · se actualiza cada semana</p>',
           '<div class="noticias">']
    for i, n in enumerate(notas):
        for k in ("fecha", "fuente", "titulo", "resumen", "url"):
            if not n.get(k):
                raise ValueError(f"noticia sin «{k}»: {n.get('titulo', '?')}")
        if not n["url"].startswith("https://"):
            raise ValueError(f"noticia con enlace no https: {n['titulo']}")
        via = f' · {esc(n["con_datos_de"])}' if n.get("con_datos_de") else ""
        lectura = f'<p class="noticia__lectura">{esc(n["lectura"])}</p>' if n.get("lectura") else ""
        out.append(f'<article class="noticia{" noticia--principal" if i == 0 else ""}">'
                   f'<p class="noticia__meta"><time datetime="{esc(n["fecha"])}">{fecha(n["fecha"])}</time> · {esc(n["fuente"])}{via}</p>'
                   f'<h3>{esc(n["titulo"])}</h3><p>{esc(n["resumen"])}</p>{lectura}'
                   f'<a class="noticia__enlace" href="{esc(n["url"])}" rel="noopener" target="_blank">Leer la fuente <span aria-hidden="true">→</span></a></article>')
    out.append('</div>')
    return "".join(out)


def reemplazar_bloque(s, nombre, contenido):
    pat = re.compile(r"(<!--#" + re.escape(nombre) + r"-->)(.*?)(<!--/" + re.escape(nombre) + r"-->)", re.S)
    if not pat.search(s):
        raise KeyError(f"bloque inexistente en index.html: {nombre}")
    return pat.sub(lambda mo: mo.group(1) + "\n" + contenido + "\n" + mo.group(3), s, count=1)


ELEM = re.compile(r'<(?P<tag>[a-z0-9]+)(?P<attrs>\s[^>]*?)>(?P<cuerpo>[^<]*)</(?P=tag)>')


def inyectar(s, m, ctx):
    usados = {"m": 0, "c": 0}

    def sustituir(mo):
        attrs = mo.group("attrs")
        am = re.search(r'\bdata-m="([^"]+)"', attrs)
        ac = re.search(r'\bdata-c="([^"]+)"', attrs)
        cuerpo = mo.group("cuerpo")
        if am:
            f = re.search(r'\bdata-f="([^"]+)"', attrs)
            if not f:
                raise KeyError(f"data-m sin data-f: {am.group(1)}")
            v = obtener(m, am.group(1))
            cuerpo = esc(fmt(v, f.group(1)))
            if mo.group("tag") == "time" and f.group(1) == "fecha":
                attrs = re.sub(r'\sdatetime="[^"]*"', "", attrs) + f' datetime="{v}"'
            usados["m"] += 1
        elif ac:
            cuerpo = esc(obtener(ctx, ac.group(1)))
            usados["c"] += 1
        else:
            return mo.group(0)
        return f'<{mo.group("tag")}{attrs}>{cuerpo}</{mo.group("tag")}>'

    s = ELEM.sub(sustituir, s)

    def href(mo):
        ruta = mo.group(2)
        url = obtener(ctx, ruta)
        return mo.group(1) + f'data-c-href="{ruta}"' + mo.group(3) + f'href="{esc(url)}"'
    s = re.sub(r'(<a\b[^>]*?)data-c-href="([^"]+)"([^>]*?)href="[^"]*"', href, s)

    url = ctx["sitio_url"]
    if not re.match(r"^https://[^\s\"<>]+/$", url):
        raise ValueError("sitio_url debe ser https:// y terminar en /")
    s = reemplazar_bloque(s, "meta-url",
                          f'<link rel="canonical" href="{esc(url)}">\n'
                          f'<meta property="og:url" content="{esc(url)}">\n'
                          f'<meta property="og:image" content="{esc(url)}og-image.png">')
    n = m["nacional"]
    s = reemplazar_bloque(s, "peldanos-nacional",
                          svg_peldanos(n["peldanos_regular"], 24.0, n["promedios"]["Regular"]))
    td = n["tope"]["Diesel"]
    s = reemplazar_bloque(s, "barra-laxa", svg_barra(td, False))
    s = reemplazar_bloque(s, "barra-estricta", svg_barra(td, True))
    h = m["historico"]
    excl = [x["fecha"] for x in h.get("excluidas_de_grafica", [])]
    serie = svg_serie(h["serie_nacional"]["fechas"], h["serie_nacional"]["Diesel"], 27.0, excl)
    validas = [f for f, v in zip(h["serie_nacional"]["fechas"], h["serie_nacional"]["Diesel"]) if v is not None and f not in excl]
    nota = (f'Promedio nacional diario de diésel del {fecha(validas[0])} al {fecha(validas[-1])} '
            f'({len(validas):,} cortes). Línea dorada: tope de <span class="mono">$27.00</span>.')
    if excl:
        x0 = h["excluidas_de_grafica"][0]
        nota += (f' Se excluye{"n" if len(excl) > 1 else ""} {", ".join(fecha(f) for f in excl)}: '
                 f'su universo de estaciones no es comparable ({x0["estaciones_regular"]:,} con Regular contra '
                 f'una mediana de {x0["mediana"]:,}).')
    if h["dias_sin_publicacion"]:
        nota += f' Sin publicación de la fuente: {", ".join(fecha(f) for f in h["dias_sin_publicacion"])}.'
    s = reemplazar_bloque(s, "serie-diesel", serie)
    s = reemplazar_bloque(s, "serie-nota", nota)
    estados = [e for e in sorted(m["estados"]) if e != "No especificado"]
    por_omision = "Jalisco" if "Jalisco" in estados else estados[0]
    s = reemplazar_bloque(s, "opciones-estado", "\n".join(
        f'<option value="{esc(e)}"{" selected" if e == por_omision else ""}>{esc(e)}</option>' for e in estados))
    s = reemplazar_bloque(s, "plaza", bloque_plaza(por_omision, m["estados"][por_omision], m["corte"]))
    pl = ctx["planes"]
    s = reemplazar_bloque(s, "tabla-planes", bloque_tabla(pl))
    s = reemplazar_bloque(s, "condiciones", "\n".join(f"<li>{esc(c)}</li>" for c in pl["condiciones"]))
    s = reemplazar_bloque(s, "licencia", "\n".join(f"<li>{esc(c)}</li>" for c in pl["comercializadora"]["incluye"]))
    s = reemplazar_bloque(s, "licencia-precio", bloque_licencia_precio(pl["comercializadora"]))
    s = reemplazar_bloque(s, "noticias", bloque_noticias(ctx))
    return s, usados


# ------------------------------------------------------------ incrustado
def bloque_json(m):
    texto = json.dumps(m, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/json" id="metricas">{texto}</script>'


def leer_json_incrustado(pagina):
    mo = re.search(r'<script type="application/json" id="metricas">(.*?)</script>', pagina, re.S)
    if not mo:
        raise KeyError("index.html no trae el bloque <script id=\"metricas\">")
    return json.loads(mo.group(1).replace("<\\/", "</"))


def huella(texto):
    return "'sha256-" + base64.b64encode(hashlib.sha256(texto.encode("utf-8")).digest()).decode() + "'"


def actualizar_csp(pagina):
    """Pone en la CSP la huella exacta del <style> y del <script> ejecutable."""
    estilos = re.findall(r"<style>(.*?)</style>", pagina, re.S)
    guiones = re.findall(r"<script>(.*?)</script>", pagina, re.S)
    if len(estilos) != 1 or len(guiones) != 1:
        raise ValueError("index.html debe tener exactamente un <style> y un <script> ejecutable")
    csp = ("default-src 'none'; "
           f"script-src {huella(guiones[0])}; "
           f"style-src {huella(estilos[0])}; "
           "img-src 'self' data:; font-src data:; media-src 'self'; connect-src 'none'; "
           "object-src 'none'; base-uri 'none'; form-action 'none'")
    nueva, n = re.subn(r'(<meta http-equiv="Content-Security-Policy" content=")[^"]*(">)',
                       lambda mo: mo.group(1) + csp + mo.group(2), pagina)
    if n != 1:
        raise ValueError("no se encontró la meta CSP en index.html")
    return nueva


def escribir_atomico(ruta, texto):
    """O queda el archivo nuevo completo, o el anterior intacto."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(ruta), suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    os.chmod(tmp, 0o644)
    os.replace(tmp, ruta)


def main():
    raiz = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("--origen", help="carpeta local del tablero o URL raw del repositorio")
    ap.add_argument("--solo-html", action="store_true",
                    help="no recalcula: aplica contexto.json con las cifras ya incrustadas en index.html")
    a = ap.parse_args()
    ruta_c = os.path.join(raiz, "contexto.json")
    ruta_h = os.path.join(raiz, "index.html")
    try:
        with open(ruta_h, encoding="utf-8") as f:
            pagina = f.read()
        if a.solo_html:
            m = leer_json_incrustado(pagina)
        else:
            if not a.origen:
                ap.error("falta --origen (o usa --solo-html)")
            m = construir(a.origen)
        with open(ruta_c, encoding="utf-8") as f:
            ctx = json.load(f)
        pagina, usados = inyectar(pagina, m, ctx)
        pagina = reemplazar_bloque(pagina, "metricas-json", bloque_json(m))
        pagina = actualizar_csp(pagina)
    except (ErrorDeContenido, OSError, ValueError, KeyError) as e:
        print(f"::error::No se actualizó el sitio: {e}", file=sys.stderr)
        print("index.html queda como estaba, con las cifras de su último corte.", file=sys.stderr)
        sys.exit(1)
    escribir_atomico(ruta_h, pagina)
    n = m["nacional"]
    print(f"Corte {m['corte']}: {n['estaciones_corte']:,} estaciones · "
          f"diésel estricto {n['tope']['Diesel']['incumple_estricto_pct']}% vs laxo "
          f"{n['tope']['Diesel']['incumple_laxo_pct']}% · sin vecino a 5 km {n['sin_vecino_5km']['Regular']['n']:,} · "
          f"{usados['m']} cifras y {usados['c']} textos escritos en index.html "
          f"({os.path.getsize(ruta_h) / 1024:,.0f} KB)")


if __name__ == "__main__":
    main()
