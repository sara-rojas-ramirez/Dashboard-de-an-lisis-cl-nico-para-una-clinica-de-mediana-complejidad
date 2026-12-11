# Los cerca de 32.000 pacientes y sus asignaciones a medicos


# Paso 2 del generador: pacientes (32.000), enfermedades crónicas y asignaciones medico_paciente.
#
# - `pacientes` y `medico_paciente` llevan SOLO las columnas de la BD.
# - `meta` (por id_paciente) lleva lo que no se guarda en la BD: fecha de registro, grupo de edad,
#   enfermedades crónicas y adherencia. Lo usan consultas.py, clinico.py y auditoria.py.
# - paciente.fecha_creacion es PROVISIONAL (00:00 del día de registro): consultas.py debe sobrescribirla
#   con el inicio de la primera consulta (el paciente se crea durante su consulta inicial).
# - Los IDs van en orden cronológico de registro. carga.py debe insertarlos explícitos y reiniciar secuencias.

import bisect
import itertools
import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from src import config, utils
from src.personal import Personal

VIAS = ["Calle", "Carrera", "Avenida", "Diagonal", "Transversal"]


@dataclass
class Pacientes:
    pacientes: list
    medico_paciente: list
    meta: dict   # id_paciente -> info auxiliar


# ---------------------------------------------------------------- helpers
def _cuotas(total: int, pesos: dict) -> dict:
    """Reparte `total` en enteros proporcionales a `pesos` (método del mayor resto)."""
    s = sum(pesos.values())
    exactos = {k: round(total * v / s, 9) for k, v in pesos.items()}
    base = {k: int(v) for k, v in exactos.items()}
    faltan = total - sum(base.values())
    for k in sorted(exactos, key=lambda k: exactos[k] - base[k], reverse=True)[:faltan]:
        base[k] += 1
    return base


def _restar_anios(fecha: date, n: int) -> date:
    return date(fecha.year - n, fecha.month, fecha.day)


def _tabla_fechas_registro():
    """Días laborales (L-S) del periodo con su peso de registro acumulado.
    Peso = día de la semana x calendario, normalizado por año según PACIENTES_NUEVOS_POR_ANIO."""
    fechas, pesos, total_anio = [], [], defaultdict(float)
    d = config.FECHA_INICIO
    while d <= config.FECHA_FIN:
        if d.weekday() in config.PESOS_DIA_SEMANA:
            w = config.PESOS_DIA_SEMANA[d.weekday()] * utils.factor_calendario(d)
            fechas.append(d)
            pesos.append(w)
            total_anio[d.year] += w
        d += timedelta(days=1)
    pesos = [w / total_anio[f.year] * config.PACIENTES_NUEVOS_POR_ANIO[f.year] for f, w in zip(fechas, pesos)]
    return fechas, list(itertools.accumulate(pesos))


def _fecha_registro(rng: random.Random, fechas: list, acum: list, minimo: date) -> date:
    """Sortea un día de registro >= `minimo` (nacimiento o inicio del periodo)."""
    lo = min(bisect.bisect_left(fechas, minimo), len(fechas) - 1)
    inicio = acum[lo - 1] if lo > 0 else 0.0
    r = inicio + rng.random() * (acum[-1] - inicio)
    return fechas[min(bisect.bisect_right(acum, r, lo), len(fechas) - 1)]


# ---------------------------------------------------------------- atributos del paciente
def _ocupacion(rng, grupo: str, sexo: str) -> str:
    if grupo in config.OCUPACION_MENOR:
        return config.OCUPACION_MENOR[grupo]
    dominante, p = config.OCUPACION_DOMINANTE[grupo]
    if rng.random() < p:
        return dominante
    pesos = dict(config.OCUPACION_RESTO_PESOS[grupo])
    if sexo == "Masculino" and "Ama de casa" in pesos:
        pesos["Ama de casa"] *= 0.03   # ama de casa casi solo mujeres
    return utils.elegir_ponderado(rng, pesos)


def _cronicas_elegibles(sexo: str, edad: int, grupo: str) -> dict:
    """{cie10: peso} de las crónicas posibles para este paciente (sexo, edad y sesgo del asma)."""
    pesos = {}
    for e in config.ENFERMEDADES_CRONICAS:
        r = config.RESTRICCIONES_CRONICAS.get(e["cie10"], {})
        if r.get("sexo") and r["sexo"] != sexo:
            continue
        if edad < r.get("edad_min", 0):
            continue
        w = e["peso"] * config.AJUSTE_PESO_CRONICAS.get(e["cie10"], 1.0)
        if e["cie10"] == "J45.9":
            w *= config.SESGO_ASMA[grupo]
        pesos[e["cie10"]] = w
    return pesos


def _sortear_cronicas(rng, elegibles: dict, cantidad: int) -> list:
    """Sortea `cantidad` crónicas sin reemplazo, con asociaciones (metabólicas juntas, diabetes -> renal)."""
    asoc = config.ASOCIACIONES_CRONICAS
    pool, elegidas = dict(elegibles), []
    for _ in range(cantidad):
        if not pool:
            break
        pesos = {}
        for c, w in pool.items():
            if c in asoc["metabolicas"] and any(e in asoc["metabolicas"] for e in elegidas):
                w *= asoc["boost_metabolicas"]
            for base, (destino, boost) in asoc["arrastre"].items():
                if c == destino and base in elegidas:
                    w *= boost
            pesos[c] = w
        c = utils.elegir_ponderado(rng, pesos)
        elegidas.append(c)
        pool.pop(c)
    return elegidas


# ---------------------------------------------------------------- asignaciones medico_paciente
def _simular_asignaciones(personal: Personal, ids: list, registro: dict, fiel: dict, u: dict, p: float, seed: int):
    """Asigna médico al registrarse y reasigna cuando el médico se retira.
    Reasignan: crónicos no desertores siempre; el resto con probabilidad p (los demás dejan de asistir)."""
    rng = random.Random(seed)
    asign, vigente, por_medico = [], {}, defaultdict(list)
    retiros = sorted((m["fecha_baja"], m["id_medico"]) for m in personal.meta_medico.values() if m["fecha_baja"])

    def elegir_medico(fecha):
        activos = personal.medicos_activos(fecha)
        return rng.choices(activos, weights=[m["consultas_dia"] for m in activos])[0]["id_medico"]

    def procesar_retiro(baja, id_medico):
        for pid in por_medico.pop(id_medico, []):
            a = vigente.pop(pid)
            a["fecha_finalizacion"] = baja
            if fiel[pid] or u[pid] < p:
                nuevo = elegir_medico(baja)
                a2 = {"id_paciente": pid, "id_medico": nuevo, "fecha_asignacion": baja, "fecha_finalizacion": None}
                asign.append(a2)
                vigente[pid] = a2
                por_medico[nuevo].append(pid)

    r = 0
    for pid in ids:
        d = registro[pid]
        while r < len(retiros) and retiros[r][0] <= d:
            procesar_retiro(*retiros[r])
            r += 1
        m = elegir_medico(d)
        a = {"id_paciente": pid, "id_medico": m, "fecha_asignacion": d, "fecha_finalizacion": None}
        asign.append(a)
        vigente[pid] = a
        por_medico[m].append(pid)
    while r < len(retiros):
        procesar_retiro(*retiros[r])
        r += 1
    return asign


def _calibrar_asignaciones(rng, personal, ids, registro, fiel):
    """Busca p para que el total de asignaciones se acerque a ASIGNACIONES_OBJETIVO (~35.000)."""
    seed = rng.randint(0, 2**31 - 1)
    u = {pid: rng.random() for pid in ids}
    objetivo = config.ASIGNACIONES_OBJETIVO
    mejor = None
    for p in (0.0, 1.0):
        res = _simular_asignaciones(personal, ids, registro, fiel, u, p, seed)
        if mejor is None or abs(len(res) - objetivo) < abs(len(mejor[1]) - objetivo):
            mejor = (p, res)
    lo, hi = 0.0, 1.0
    for _ in range(14):
        mid = (lo + hi) / 2
        res = _simular_asignaciones(personal, ids, registro, fiel, u, mid, seed)
        if abs(len(res) - objetivo) < abs(len(mejor[1]) - objetivo):
            mejor = (mid, res)
        if len(res) < objetivo:
            lo = mid
        else:
            hi = mid
    return mejor


# ---------------------------------------------------------------- generación principal
def generar_pacientes(rng: random.Random, docs: utils.GeneradorDocumentos, personal: Personal) -> Pacientes:
    total = config.TOTAL_PACIENTES
    fin = config.FECHA_FIN

    # 1) Cuotas exactas: grupo de edad x sexo y municipio
    cuota_grupo = _cuotas(total, {g: v["prob"] for g, v in config.GRUPOS_EDAD.items()})
    grupos_sexo = []
    for g, n in cuota_grupo.items():
        hombres = int(n * config.GRUPOS_EDAD[g]["prob_hombre"] + 0.5)
        grupos_sexo += [(g, "Masculino")] * hombres + [(g, "Femenino")] * (n - hombres)
    cuota_mun = _cuotas(total, {m: v[1] for m, v in config.MUNICIPIOS_CONFIG.items()})
    municipios = [m for m, n in cuota_mun.items() for _ in range(n)]
    rng.shuffle(grupos_sexo)
    rng.shuffle(municipios)

    # 2) Fecha de nacimiento (edad al corte dentro del grupo) y fecha de registro (>= nacimiento)
    fechas, acum = _tabla_fechas_registro()
    ps = []
    for (grupo, sexo), municipio in zip(grupos_sexo, municipios):
        g = config.GRUPOS_EDAD[grupo]
        hasta = _restar_anios(fin, g["min"])                              # edad >= min
        desde = _restar_anios(fin, g["max"] + 1) + timedelta(days=1)      # edad <= max
        nacimiento = desde + timedelta(days=rng.randint(0, (hasta - desde).days))
        registro = _fecha_registro(rng, fechas, acum, max(nacimiento, config.FECHA_INICIO))
        ps.append({"grupo": grupo, "sexo": sexo, "municipio": municipio, "nacimiento": nacimiento,
                   "registro": registro, "edad_reg": utils.edad_en_fecha(nacimiento, registro)})

    # 3) Enfermedades crónicas: cuota exacta por grupo, comorbilidad y adherencia
    for g in config.GRUPOS_EDAD:
        indices = [i for i, p in enumerate(ps) if p["grupo"] == g]
        k = int(len(indices) * config.GRUPOS_EDAD[g]["prob_cronico"] + 0.5)
        for i in rng.sample(indices, k):
            p = ps[i]
            n_enf = utils.elegir_ponderado(rng, config.COMORBILIDAD_CANTIDAD)
            elegibles = _cronicas_elegibles(p["sexo"], p["edad_reg"], g)
            p["cronicas"] = _sortear_cronicas(rng, elegibles, n_enf)
            if p["cronicas"]:
                p["adherencia"] = utils.elegir_ponderado(rng, config.ADHERENCIA_CRONICOS)
    for p in ps:
        p.setdefault("cronicas", [])
        p.setdefault("adherencia", None)

    # 4) Orden cronológico -> IDs
    ps.sort(key=lambda p: (p["registro"], p["nacimiento"]))
    pacientes, meta = [], {}
    for pid, p in enumerate(ps, start=1):
        es_menor = utils.es_menor(p["edad_reg"])
        nombres = config.NOMBRES_MASCULINOS if p["sexo"] == "Masculino" else config.NOMBRES_FEMENINOS
        nombre = rng.choice(nombres) + (" " + rng.choice(nombres) if rng.random() < 0.40 else "")
        apellido = " ".join(rng.sample(config.APELLIDOS_COLOMBIANOS, 2))
        email = None
        if not es_menor and rng.random() < config.PROB_PACIENTE_EMAIL_ADULTO:
            email = (f"{utils.normalizar(nombre).split()[0]}.{utils.normalizar(apellido).split()[0]}"
                     f"{rng.randint(1, 99)}@{config.EMAIL_DOMINIO_PACIENTE}")
        pacientes.append({
            "id_paciente": pid,
            "documento": docs.nuevo(es_menor),
            "nombre": nombre,
            "apellido": apellido,
            "fecha_nacimiento": p["nacimiento"],
            "telefono": utils.generar_telefono(rng) if rng.random() < config.PROB_PACIENTE_TELEFONO else None,
            "email": email,
            "genero": p["sexo"],
            "direccion": f"{rng.choice(VIAS)} {rng.randint(1, 80)} # {rng.randint(1, 99)}-{rng.randint(1, 99)}",
            "ciudad_residencia": p["municipio"],
            "tipo_sangre": utils.elegir_ponderado(rng, config.TIPOS_SANGRE),
            "estado_civil": utils.elegir_ponderado(rng, config.ESTADO_CIVIL_POR_GRUPO[p["grupo"]]),
            "ocupacion": _ocupacion(rng, p["grupo"], p["sexo"]),
            "fecha_creacion": datetime.combine(p["registro"], time(0, 0, 0)),   # PROVISIONAL (ver cabecera)
            "fecha_actualizacion": None,
            "estado": True,
        })
        meta[pid] = {
            "fecha_registro": p["registro"], "grupo_corte": p["grupo"], "sexo": p["sexo"],
            "edad_registro": p["edad_reg"], "municipio": p["municipio"],
            "departamento": config.MUNICIPIO_A_DEPARTAMENTO[p["municipio"]],
            "cronicas": p["cronicas"], "adherencia": p["adherencia"],
        }

    # 5) Asignaciones médico-paciente (con reasignación al retirarse un médico)
    ids = [x["id_paciente"] for x in pacientes]
    registro = {pid: meta[pid]["fecha_registro"] for pid in ids}
    fiel = {pid: bool(meta[pid]["cronicas"]) and meta[pid]["adherencia"] != "abandona" for pid in ids}
    p_reasigna, asign = _calibrar_asignaciones(rng, personal, ids, registro, fiel)
    for i, a in enumerate(asign, start=1):
        a["id_medico_paciente"] = i
    return Pacientes(pacientes, asign, meta)


# ---------------------------------------------------------------- validación
def validar_pacientes(pac: Pacientes, personal: Personal) -> None:
    fin = config.FECHA_FIN
    assert len(pac.pacientes) == config.TOTAL_PACIENTES
    docs = [p["documento"] for p in pac.pacientes]
    assert len(set(docs)) == len(docs), "documentos duplicados"

    # Grupos de edad al corte y % de hombres
    por_grupo = defaultdict(lambda: [0, 0])
    for p in pac.pacientes:
        g = utils.grupo_de_edad(utils.edad_en_fecha(p["fecha_nacimiento"], fin))
        por_grupo[g][0] += 1
        por_grupo[g][1] += p["genero"] == "Masculino"
    esperado = _cuotas(config.TOTAL_PACIENTES, {g: v["prob"] for g, v in config.GRUPOS_EDAD.items()})
    for g, (n, h) in por_grupo.items():
        assert n == esperado[g], f"grupo {g}: {n} != {esperado[g]}"
    pct_h = sum(h for _, h in por_grupo.values()) / config.TOTAL_PACIENTES
    assert abs(pct_h - 0.48) < 0.005, f"% hombres {pct_h:.3f}"

    # Municipios
    cuota = _cuotas(config.TOTAL_PACIENTES, {m: v[1] for m, v in config.MUNICIPIOS_CONFIG.items()})
    cont = defaultdict(int)
    for p in pac.pacientes:
        cont[p["ciudad_residencia"]] += 1
    assert dict(cont) == cuota

    # Registro, edades y formato
    for p in pac.pacientes:
        m = pac.meta[p["id_paciente"]]
        assert config.FECHA_INICIO <= m["fecha_registro"] <= fin
        assert m["edad_registro"] >= 0, "paciente registrado antes de nacer"
        assert p["telefono"] is None or (len(p["telefono"]) == 10 and p["telefono"][0] == "3")
        assert p["email"] is None or m["edad_registro"] >= 18
        for c in m["cronicas"]:
            r = config.RESTRICCIONES_CRONICAS.get(c, {})
            assert not r.get("sexo") or r["sexo"] == m["sexo"], f"{c} en sexo incorrecto"
            assert m["edad_registro"] >= r.get("edad_min", 0), f"{c} con edad {m['edad_registro']}"

    # Crónicos
    n_cron = sum(1 for m in pac.meta.values() if m["cronicas"])
    esperado_cron = sum(int(esperado[g] * config.GRUPOS_EDAD[g]["prob_cronico"] + 0.5) for g in esperado)
    assert abs(n_cron - esperado_cron) <= 5, f"crónicos {n_cron} vs {esperado_cron}"

    # Asignaciones: sin solapes, empiezan al registrarse y respetan alta/baja del médico
    por_pac = defaultdict(list)
    for a in pac.medico_paciente:
        por_pac[a["id_paciente"]].append(a)
    for pid, lst in por_pac.items():
        lst.sort(key=lambda a: a["fecha_asignacion"])
        assert lst[0]["fecha_asignacion"] == pac.meta[pid]["fecha_registro"]
        for a, b in zip(lst, lst[1:]):
            assert a["fecha_finalizacion"] is not None and a["fecha_finalizacion"] <= b["fecha_asignacion"]
        assert all(a["fecha_finalizacion"] is not None for a in lst[:-1])
        for a in lst:
            mm = personal.meta_medico[a["id_medico"]]
            assert mm["fecha_alta"] <= a["fecha_asignacion"]
            if a["fecha_finalizacion"] is not None:
                assert mm["fecha_baja"] == a["fecha_finalizacion"]
            else:
                assert mm["fecha_baja"] is None, "asignación vigente con médico retirado"
    objetivo = config.ASIGNACIONES_OBJETIVO
    assert abs(len(pac.medico_paciente) - objetivo) <= objetivo * 0.01, f"asignaciones {len(pac.medico_paciente)}"


if __name__ == "__main__":
    from src.personal import generar_personal, validar_personal

    rng = utils.crear_rng()
    docs = utils.GeneradorDocumentos(rng)
    personal = generar_personal(rng, docs)
    validar_personal(personal)
    pac = generar_pacientes(rng, docs, personal)
    validar_pacientes(pac, personal)
    print("OK: pacientes válidos\n")

    n = len(pac.pacientes)
    print("Registros por año:", {a: sum(1 for m in pac.meta.values() if m["fecha_registro"].year == a) for a in range(2023, 2027)})
    print("Asignaciones:", len(pac.medico_paciente), "| reasignaciones:", len(pac.medico_paciente) - n)
    cron = [m for m in pac.meta.values() if m["cronicas"]]
    print(f"Crónicos: {len(cron)} ({len(cron) / n:.1%})")
    comorb = defaultdict(int)
    for m in cron:
        comorb[min(len(m["cronicas"]), 3)] += 1
    print("Comorbilidad:", {k: f"{v / len(cron):.0%}" for k, v in sorted(comorb.items())}, "| promedio",
          round(sum(len(m["cronicas"]) for m in cron) / len(cron), 2))
    prev = defaultdict(int)
    for m in cron:
        for c in m["cronicas"]:
            prev[c] += 1
    objetivo = {e["cie10"]: e["peso"] for e in config.ENFERMEDADES_CRONICAS}
    print("\nPrevalencia entre crónicos (real vs documento):")
    for c, v in sorted(prev.items(), key=lambda x: -x[1]):
        print(f"  {c:<6} {v / len(cron):5.1%}   doc {objetivo[c]:5.1%}")
    print("\nPacientes por médico (asignaciones vigentes al corte):")
    vig = defaultdict(int)
    for a in pac.medico_paciente:
        if a["fecha_finalizacion"] is None:
            vig[a["id_medico"]] += 1
    for mid, v in sorted(vig.items()):
        mm = personal.meta_medico[mid]
        print(f"  médico {mid:>2} ({mm['perfil']:<12}) {v}")