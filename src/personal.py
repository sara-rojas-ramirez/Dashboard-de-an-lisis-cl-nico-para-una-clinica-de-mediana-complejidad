# Los 17 usuarios, entre estos, los medicos y administradores con bajas y altas

# - Los dicts de `roles`, `usuarios`, `medicos` y `administradores` tienen SOLO las columnas de la BD.
# - La información que no se guarda en la BD (fecha de retiro, perfil de rapidez, licencia, usuario anómalo)
#   va en `meta`, para que consultas.py y auditoria.py la usen.
# - Los IDs se asignan aquí (en orden cronológico de alta). carga.py debe insertarlos explícitos
#   y luego reiniciar las secuencias (setval).

import random
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from src import config, utils

DIAS_MEDICO = (0, 1, 2, 3, 4, 5)   # lunes a sábado
DIAS_ADMIN = (0, 1, 2, 3, 4)       # lunes a viernes
ROL_ADMIN = 1
ROL_MEDICO = 2


@dataclass
class Personal:
    roles: list
    usuarios: list
    medicos: list
    administradores: list
    meta: dict          # id_usuario -> info auxiliar
    meta_medico: dict   # id_medico  -> la misma info (acceso rápido)

    @staticmethod
    def _activo(m: dict, fecha: date) -> bool:
        return m["fecha_alta"] <= fecha and (m["fecha_baja"] is None or fecha < m["fecha_baja"])

    def medicos_activos(self, fecha: date) -> list[dict]:
        """Metas de los médicos que trabajan en esa fecha (para asignar turnos y asignaciones)."""
        return [m for m in self.meta_medico.values() if self._activo(m, fecha)]

    def administradores_activos(self, fecha: date) -> list[dict]:
        return [m for m in self.meta.values() if m["tipo"] == "administrador" and self._activo(m, fecha)]


# ----------- helpers de fechas
def _fecha_aleatoria(rng: random.Random, ini: date, fin: date) -> date:
    return ini + timedelta(days=rng.randint(0, (fin - ini).days))


def _a_dia_habil(fecha: date, dias: tuple) -> date:
    """Retrocede hasta caer en un día de trabajo."""
    while fecha.weekday() not in dias:
        fecha -= timedelta(days=1)
    return fecha


def _hora_laboral(rng: random.Random, fecha: date) -> datetime:
    h = utils.elegir_ponderado(rng, config.PESOS_HORA_AUDITORIA)
    return datetime.combine(fecha, time(h, rng.randint(0, 59), rng.randint(0, 59)))


# ------------- planeación de médicos
def _planear_medicos(rng: random.Random) -> list[dict]:
    """Define altas, bajas y perfiles de los 14 médicos."""
    medicos = []
    # 6 médicos activos al inicio de 2023 (contratados antes del periodo)
    for _ in range(config.MEDICOS_INICIALES):
        alta = _a_dia_habil(_fecha_aleatoria(rng, date(2019, 1, 1), date(2022, 12, 31)), DIAS_ADMIN)
        medicos.append({"fecha_alta": alta, "fecha_baja": None})

    limite = config.FECHA_FIN - timedelta(days=45)  # evita altas sin tiempo para tener consultas
    for anio, d in config.MEDICOS_POR_ANIO.items():
        # Altas del año
        for _ in range(d["altas"]):
            alta = _fecha_aleatoria(rng, date(anio, 1, 15), min(date(anio, 12, 15), limite))
            medicos.append({"fecha_alta": _a_dia_habil(alta, DIAS_ADMIN), "fecha_baja": None})
        # Bajas del año: solo médicos contratados en años anteriores
        for _ in range(d["bajas"]):
            elegibles = [m for m in medicos if m["fecha_baja"] is None and m["fecha_alta"] < date(anio, 1, 1)]
            m = rng.choice(elegibles)
            ini = max(date(anio, 3, 1), m["fecha_alta"] + timedelta(days=90))
            fin = min(date(anio, 12, 15), config.FECHA_FIN - timedelta(days=15))
            m["fecha_baja"] = _a_dia_habil(_fecha_aleatoria(rng, ini, fin), DIAS_ADMIN)

    # Perfiles. Los 3 especiales y el anómalo salen de médicos que siguen activos y con historia suficiente.
    sobrevivientes = [m for m in medicos if m["fecha_baja"] is None]
    con_historia = [m for m in sobrevivientes if m["fecha_alta"] < date(2025, 1, 1)]
    especiales = rng.sample(con_historia, 3)
    for m, perfil in zip(especiales, ("rapido", "lento", "medio_tiempo")):
        m["perfil"] = perfil
    for m in medicos:
        m.setdefault("perfil", "estandar")

    estandar_vivos = [m for m in sobrevivientes if m["perfil"] == "estandar"]
    anomalo = rng.choice([m for m in estandar_vivos if m["fecha_alta"] < date(2025, 1, 1)])
    licencia = rng.choice([m for m in estandar_vivos if m is not anomalo and m["fecha_alta"] < date(2026, 6, 1)])
    for m in medicos:
        m["anomalo"] = m is anomalo
        m["licencia"] = m is licencia

    # Productividad de cada médico (consultas.py aplica estos valores)
    for m in medicos:
        p = config.PERFILES_MEDICO
        if m["perfil"] == "rapido":
            m["minutos_prom"] = float(p["rapido"]["minutos_prom"])
            m["consultas_dia"] = rng.randint(*p["estandar"]["consultas_dia"])
        elif m["perfil"] == "lento":
            m["minutos_prom"] = float(p["lento"]["minutos_prom"])
            m["consultas_dia"] = rng.randint(*p["estandar"]["consultas_dia"])
        elif m["perfil"] == "medio_tiempo":
            m["minutos_prom"] = round(rng.uniform(*p["estandar"]["minutos"]), 1)
            m["consultas_dia"] = p["medio_tiempo"]["consultas_dia"]
        else:
            m["minutos_prom"] = round(rng.uniform(*p["estandar"]["minutos"]), 1)
            m["consultas_dia"] = rng.randint(*p["estandar"]["consultas_dia"])
    return medicos


def _planear_administradores() -> list[dict]:
    return [
        {"fecha_alta": date(2018, 3, 5), "fecha_baja": None},                       # activo todo el periodo
        {"fecha_alta": date(2019, 6, 3), "fecha_baja": config.FECHA_RETIRO_ADMIN},  # se retira a mediados de 2025
        {"fecha_alta": config.FECHA_INGRESO_ADMIN, "fecha_baja": None},              # ingresa a mediados de 2025
    ]


# ------------------ generación principal
def generar_personal(rng: random.Random, docs: utils.GeneradorDocumentos) -> Personal:
    personas = []
    for m in _planear_medicos(rng):
        personas.append({**m, "tipo": "medico"})
    for a in _planear_administradores():
        personas.append({**a, "tipo": "administrador"})
    personas.sort(key=lambda p: (p["fecha_alta"], p["tipo"]))

    roles = [
        {"id_rol": ROL_ADMIN, "nombre": "Administrador", "fecha_creacion": datetime(2018, 1, 2, 8, 0, 0)},
        {"id_rol": ROL_MEDICO, "nombre": "Médico", "fecha_creacion": datetime(2018, 1, 2, 8, 0, 0)},
    ]
    usuarios, medicos, administradores = [], [], []
    meta, meta_medico = {}, {}
    emails_usados: set[str] = set()
    n_medico = n_admin = 0

    for id_usuario, p in enumerate(personas, start=1):
        es_medico = p["tipo"] == "medico"
        dias = DIAS_MEDICO if es_medico else DIAS_ADMIN
        sexo = rng.choice(["M", "F"])
        nombre = rng.choice(config.NOMBRES_MASCULINOS if sexo == "M" else config.NOMBRES_FEMENINOS)
        if rng.random() < 0.40:  # segundo nombre
            nombre += " " + rng.choice(config.NOMBRES_MASCULINOS if sexo == "M" else config.NOMBRES_FEMENINOS)
        apellido = " ".join(rng.sample(config.APELLIDOS_COLOMBIANOS, 2))

        edad_alta = rng.randint(28, 62) if es_medico else rng.randint(30, 55)
        nacimiento = date(p["fecha_alta"].year - edad_alta, rng.randint(1, 12), rng.randint(1, 28))

        fecha_creacion = _hora_laboral(rng, p["fecha_alta"])
        retirado = p["fecha_baja"] is not None
        fecha_actualizacion = _hora_laboral(rng, p["fecha_baja"]) if retirado else None

        # Último inicio de sesión (alimenta el indicador de usuarios activos/inactivos)
        if retirado:
            ultimo = _hora_laboral(rng, _a_dia_habil(p["fecha_baja"] - timedelta(days=1), dias))
        elif p.get("licencia"):
            ultimo = _hora_laboral(rng, _a_dia_habil(config.FECHA_FIN - timedelta(days=rng.randint(35, 60)), dias))
        else:
            ultimo = _hora_laboral(rng, _a_dia_habil(config.FECHA_FIN - timedelta(days=rng.randint(0, 5)), dias))

        usuarios.append({
            "id_usuario": id_usuario,
            "id_rol": ROL_MEDICO if es_medico else ROL_ADMIN,
            "documento": docs.nuevo(es_menor=False),
            "nombre": nombre,
            "apellido": apellido,
            "email_corporativo": utils.generar_email_corporativo(nombre, apellido, emails_usados),
            "telefono": utils.generar_telefono(rng),
            "contrasena": utils.hash_relleno(),
            "ultimo_inicio_sesion": ultimo,
            "fecha_creacion": fecha_creacion,
            "fecha_actualizacion": fecha_actualizacion,
            "estado": not retirado,
        })

        info = {
            "tipo": p["tipo"], "id_usuario": id_usuario, "sexo": sexo,
            "fecha_alta": p["fecha_alta"], "fecha_baja": p["fecha_baja"],
            "dias_laborales": dias,
        }
        if es_medico:
            n_medico += 1
            medicos.append({
                "id_medico": n_medico,
                "id_usuario": id_usuario,
                "fecha_nacimiento": nacimiento,
                "registro_profesional": utils.generar_registro_profesional(1000 + n_medico),
                "fecha_creacion": fecha_creacion,
            })
            info.update({
                "id_medico": n_medico, "perfil": p["perfil"], "minutos_prom": p["minutos_prom"],
                "consultas_dia": p["consultas_dia"], "licencia": p["licencia"], "anomalo": p["anomalo"],
            })
            meta_medico[n_medico] = info
        else:
            n_admin += 1
            administradores.append({
                "id_administrador": n_admin,
                "id_usuario": id_usuario,
                "fecha_nacimiento": nacimiento,
                "registro_profesional": None,   # el administrador no es profesional de la salud
                "fecha_creacion": fecha_creacion,
            })
            info["id_administrador"] = n_admin
        meta[id_usuario] = info

    return Personal(roles, usuarios, medicos, administradores, meta, meta_medico)


# ---------------- validación
def validar_personal(p: Personal) -> None:
    fin = config.FECHA_FIN
    assert len(p.usuarios) == config.USUARIOS_ESPERADOS["total"]
    assert len(p.medicos) == config.TOTAL_MEDICOS
    assert len(p.administradores) == config.TOTAL_ADMINISTRADORES

    inactivos_estado = [u for u in p.usuarios if not u["estado"]]
    assert len(inactivos_estado) == sum(config.USUARIOS_RETIRADOS.values()), "usuarios con estado=false"
    assert sum(1 for u in inactivos_estado if p.meta[u["id_usuario"]]["tipo"] == "medico") == config.USUARIOS_RETIRADOS["medicos"]

    # Indicador: activo = estado true y con inicio de sesión en los últimos 30 días
    activos = [u for u in p.usuarios
               if u["estado"] and (fin - u["ultimo_inicio_sesion"].date()).days <= config.DIAS_SIN_LOGIN_INACTIVIDAD]
    assert len(activos) == config.USUARIOS_ESPERADOS["activos"], f"activos={len(activos)}"
    assert len(p.usuarios) - len(activos) == config.USUARIOS_ESPERADOS["inactivos"]

    # Unicidad
    for campo in ("documento", "email_corporativo"):
        valores = [u[campo] for u in p.usuarios]
        assert len(valores) == len(set(valores)), f"{campo} duplicado"
    registros = [m["registro_profesional"] for m in p.medicos]
    assert len(registros) == len(set(registros))

    # Médicos activos al cierre de cada año
    for anio, d in config.MEDICOS_POR_ANIO.items():
        corte = min(date(anio, 12, 31), fin)
        n = len(p.medicos_activos(corte))
        assert n == d["activos_cierre"], f"médicos activos {anio}: {n} != {d['activos_cierre']}"
    assert len(p.administradores_activos(fin)) == 2

    # Perfiles y casos especiales
    perfiles = [m["perfil"] for m in p.meta_medico.values()]
    assert perfiles.count("rapido") == perfiles.count("lento") == perfiles.count("medio_tiempo") == 1
    assert sum(m["anomalo"] for m in p.meta_medico.values()) == 1
    assert sum(m["licencia"] for m in p.meta_medico.values()) == config.MEDICOS_EN_LICENCIA
    assert not any(m["anomalo"] and m["licencia"] for m in p.meta_medico.values())


if __name__ == "__main__":
    rng = utils.crear_rng()
    personal = generar_personal(rng, utils.GeneradorDocumentos(rng))
    validar_personal(personal)
    print("OK: personal válido\n")
    print(f"{'usuario':>7} {'tipo':<13} {'perfil':<13} {'alta':<11} {'baja':<11} {'estado':<7} extra")
    for uid, m in personal.meta.items():
        u = personal.usuarios[uid - 1]
        extra = ", ".join(k for k in ("licencia", "anomalo") if m.get(k))
        print(f"{uid:>7} {m['tipo']:<13} {m.get('perfil', '-'):<13} {m['fecha_alta']!s:<11} "
              f"{m['fecha_baja'] or '-'!s:<11} {u['estado']!s:<7} {extra}")

