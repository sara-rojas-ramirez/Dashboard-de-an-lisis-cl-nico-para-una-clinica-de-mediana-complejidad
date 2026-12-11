# Parametros: Periodo, volumenes, personal, municipios y factores de dengue, rangos de edad, cronicos,
# estacionalidad, horarios, clinica, medicamentos y auditoria.
# Convencion: lo marcado como "SUPUESTO" no esta en los documentos del proyecto y es una decision de diseño.

import os  # Variables de entorno y rutas
from datetime import date  # Fechas del periodo
from pathlib import Path  # Rutas del proyecto
from dotenv import load_dotenv  # Lectura de .env

load_dotenv()

# Rutas del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
CATALOGOS_DIR = BASE_DIR / "catalogos"
SQL_DIR = BASE_DIR / "sql"


# 1. Conexion y parametros generales
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "red_medica"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

# VDefinir el numero entero que uutilizara la semilla aleatoria
SEED = 42
FECHA_INICIO = date(2023, 1, 1)
FECHA_FIN = date(2026, 11, 30) 

# Volumen de datos a generar
TOTAL_PACIENTES = 32000
TOTAL_AUDITORIA_OBJETIVO = 500000

# Probabilidades
PROB_RECETA_CONSULTA = 0.75  
PROB_DATO_VITAL_FALTANTE = 0.03


# 2. Personal del sistema (tabla usuario: 17 filas = 14 médicos + 3 administradores)
# -- Médicos: 6 activos al inicio de 2023; se contratan 8 y se retiran 4 -> 10 activos al corte.
MEDICOS_INICIALES = 6
MEDICOS_POR_ANIO = {
    2023: {"altas": 1, "bajas": 1, "activos_cierre": 6, "consultas_dia": 120},
    2024: {"altas": 3, "bajas": 1, "activos_cierre": 8, "consultas_dia": 150},
    2025: {"altas": 2, "bajas": 1, "activos_cierre": 9, "consultas_dia": 180},
    2026: {"altas": 2, "bajas": 1, "activos_cierre": 10, "consultas_dia": 210},  # hasta noviembre
}
TOTAL_MEDICOS = 14
TOTAL_ADMINISTRADORES = 3

# Perfiles diferenciados (los demás médicos usan "estandar")
PERFILES_MEDICO = {
    "rapido": {"cantidad": 1, "minutos_prom": 15},
    "lento": {"cantidad": 1, "minutos_prom": 28},
    "medio_tiempo": {"cantidad": 1, "consultas_dia": 10},
    "estandar": {"consultas_dia": (20, 23), "minutos": (20, 25)},
}

# -- Administradores: 1 activo todo el periodo, 1 se retira a mediados de 2025 y 1 ingresa a mediados de 2025
FECHA_RETIRO_ADMIN = date(2025, 6, 30)   # CONFIRMADO
FECHA_INGRESO_ADMIN = date(2025, 7, 1)   # CONFIRMADO

# -- Resultado esperado del indicador de usuarios activos/inactivos al corte
USUARIOS_ESPERADOS = {"total": 17, "activos": 11, "inactivos": 6}
USUARIOS_RETIRADOS = {"medicos": 4, "administradores": 1}  # estado = false
MEDICOS_EN_LICENCIA = 1          # estado = true pero sin inicio de sesión reciente
DIAS_SIN_LOGIN_INACTIVIDAD = 30

# -- Asignaciones medico_paciente (~35.000 asignaciones para ~32.000 pacientes por reasignaciones)
ASIGNACIONES_OBJETIVO = 35000

DOMINIO_CORREO = "redmedica.example"
PREFIJO_REGISTRO_PROFESIONAL = "RM-"


# 3. Datos geograficos y efectos del dengue
# -- Municipios: departamento, % pacientes, altitud (m), nivel_riesgo, factor_dengue
# Valle del Cauca 60%, Risaralda 28%, Quindío 6% y Caldas 6%
# Riesgo por altitud: hasta 1.100 m alto (1.0), 1.101-1.600 medio (0.5), más de 1.600 bajo (0.15)
MUNICIPIOS_CONFIG = {
    # Valle del Cauca (60%)
    "Cartago": ("Valle del Cauca", 0.360, 917, "Alto", 1.0),
    "Tuluá": ("Valle del Cauca", 0.050, 960, "Alto", 1.0),
    "Zarzal": ("Valle del Cauca", 0.035, 916, "Alto", 1.0),
    "Obando": ("Valle del Cauca", 0.030, 917, "Alto", 1.0),
    "La Victoria": ("Valle del Cauca", 0.025, 915, "Alto", 1.0),
    "Ansermanuevo": ("Valle del Cauca", 0.020, 1035, "Alto", 1.0),
    "Alcalá": ("Valle del Cauca", 0.015, 1290, "Medio", 0.5),
    "Ulloa": ("Valle del Cauca", 0.010, 1350, "Medio", 0.5),
    "Toro": ("Valle del Cauca", 0.010, 950, "Alto", 1.0),
    "Roldanillo": ("Valle del Cauca", 0.010, 966, "Alto", 1.0),
    "Buga": ("Valle del Cauca", 0.010, 969, "Alto", 1.0),
    "Cali": ("Valle del Cauca", 0.010, 995, "Alto", 1.0),
    "El Águila": ("Valle del Cauca", 0.005, 1800, "Bajo", 0.15),
    "La Unión": ("Valle del Cauca", 0.005, 975, "Alto", 1.0),
    "Bugalagrande": ("Valle del Cauca", 0.005, 941, "Alto", 1.0),
    # Risaralda (28%)
    "Pereira": ("Risaralda", 0.110, 1411, "Medio", 0.5),
    "La Virginia": ("Risaralda", 0.080, 899, "Alto", 1.0),
    "Dosquebradas": ("Risaralda", 0.040, 1450, "Medio", 0.5),
    "Santa Rosa de Cabal": ("Risaralda", 0.015, 1701, "Bajo", 0.15),
    "Marsella": ("Risaralda", 0.010, 1766, "Bajo", 0.15),
    "Belén de Umbría": ("Risaralda", 0.008, 1525, "Medio", 0.5),
    "Quinchía": ("Risaralda", 0.007, 1825, "Bajo", 0.15),
    "Apía": ("Risaralda", 0.005, 1630, "Bajo", 0.15),
    "Santuario": ("Risaralda", 0.005, 1565, "Medio", 0.5),
    # Quindío (6%)
    "Armenia": ("Quindío", 0.025, 1483, "Medio", 0.5),
    "La Tebaida": ("Quindío", 0.012, 1200, "Medio", 0.5),
    "Montenegro": ("Quindío", 0.009, 1294, "Medio", 0.5),
    "Quimbaya": ("Quindío", 0.008, 1339, "Medio", 0.5),
    "Calarcá": ("Quindío", 0.006, 1573, "Medio", 0.5),
    # Caldas (6%)
    "Manizales": ("Caldas", 0.025, 2126, "Bajo", 0.15),
    "Chinchiná": ("Caldas", 0.015, 1378, "Medio", 0.5),
    "Villamaría": ("Caldas", 0.008, 1944, "Bajo", 0.15),
    "Anserma": ("Caldas", 0.007, 1790, "Bajo", 0.15),
    "Viterbo": ("Caldas", 0.005, 1000, "Alto", 1.0),
}

# Mapeo municipio -> departamento (capa analítica; la tabla paciente solo guarda el municipio)
MUNICIPIO_A_DEPARTAMENTO = {m: v[0] for m, v in MUNICIPIOS_CONFIG.items()}

# Intensidad epidémica anual de dengue: 2023 media-alta, 2024 alta, 2025 baja-moderada, 2026 alta
INTENSIDAD_DENGUE_ANUAL = {
    2023: 0.70,
    2024: 1.00,
    2025: 0.35,
    2026: 1.00,
}


# 4. Datos demograficos y pacientes cronicos
# -- Grupos de edad: rango, % de pacientes, % hombres, % crónicos y promedio de antecedentes
# La distribución se cumple a la FECHA_FIN (el generador calcula las fechas de nacimiento).
GRUPOS_EDAD = {
    "Bebés": {"min": 0, "max": 2, "prob": 0.05, "prob_hombre": 0.51, "prob_cronico": 0.00, "antecedentes_prom": 0.2},
    "Niños": {"min": 3, "max": 11, "prob": 0.10, "prob_hombre": 0.51, "prob_cronico": 0.01, "antecedentes_prom": 0.6},
    "Jóvenes": {"min": 12, "max": 28, "prob": 0.25, "prob_hombre": 0.50, "prob_cronico": 0.04, "antecedentes_prom": 1.3},
    "Adultos": {"min": 29, "max": 59, "prob": 0.28, "prob_hombre": 0.48, "prob_cronico": 0.14, "antecedentes_prom": 2.2},
    "Adultos mayores": {"min": 60, "max": 95, "prob": 0.32, "prob_hombre": 0.45, "prob_cronico": 0.32, "antecedentes_prom": 3.2},
}

# -- Enfermedades crónicas: CIE-10, nombre y peso.
# OJO: "peso" es el % de los pacientes crónicos que tiene esa enfermedad (suma 1,19), NO una probabilidad
# de un único sorteo. Con la comorbilidad (promedio 1,5), úsalo como prevalencia por paciente
# o normalízalo antes de sortear sin reemplazo.
ENFERMEDADES_CRONICAS = [
    {"cie10": "I10", "nombre": "Hipertensión", "peso": 0.45},
    {"cie10": "E11.9", "nombre": "Diabetes tipo 2", "peso": 0.22},
    {"cie10": "E78.5", "nombre": "Dislipidemia", "peso": 0.20},
    {"cie10": "E66.9", "nombre": "Obesidad", "peso": 0.13},
    {"cie10": "J45.9", "nombre": "Asma", "peso": 0.12},
    {"cie10": "E03.9", "nombre": "Hipotiroidismo", "peso": 0.08},
    {"cie10": "J44.9", "nombre": "EPOC", "peso": 0.05},
    {"cie10": "N40", "nombre": "Hiperplasia prostática", "peso": 0.04},
    {"cie10": "N18.9", "nombre": "Enfermedad renal crónica", "peso": 0.04},
    {"cie10": "I25.1", "nombre": "Cardiopatía aterosclerótica", "peso": 0.04},
    {"cie10": "I50.9", "nombre": "Insuficiencia cardíaca", "peso": 0.03},
    {"cie10": "M10.9", "nombre": "Gota", "peso": 0.03},
    {"cie10": "F33.9", "nombre": "Depresión recurrente", "peso": 0.03},
    {"cie10": "M81.0", "nombre": "Osteoporosis", "peso": 0.03},
    {"cie10": "G40.9", "nombre": "Epilepsia", "peso": 0.02},
]

# Restricciones por sexo/edad de las crónicas
RESTRICCIONES_CRONICAS = {
    "N40": {"sexo": "Masculino", "edad_min": 60},   # "hombres mayores": el umbral de 60 es SUPUESTO
    "M81.0": {"sexo": "Femenino", "edad_min": 55},
}
# Asma con sesgo a jóvenes: multiplicador de peso por grupo (SUPUESTO)
SESGO_ASMA = {"Niños": 2.0, "Jóvenes": 2.0, "Adultos": 1.0, "Adultos mayores": 0.5}

# Asociaciones entre enfermedades (SUPUESTO: probabilidad de arrastre)
ASOCIACIONES_CRONICAS = {
    "metabolicas": ["I10", "E11.9", "E78.5", "E66.9"],  # tienden a aparecer juntas
    "E11.9": {"arrastra": "N18.9", "prob": 0.20},        # la diabetes arrastra enfermedad renal
}

# -- Comportamiento de pacientes crónicos
COMORBILIDAD_CANTIDAD = {1: 0.60, 2: 0.30, 3: 0.10}  # 3 = "tres o más"
ADHERENCIA_CRONICOS = {"adherente": 0.70, "irregular": 0.20, "abandona": 0.10}
INTERVALO_CONTROL_DIAS = 90        # control cada ~3 meses
VARIACION_CONTROL_DIAS = 15        # SUPUESTO: variación del intervalo
PROB_CONSULTA_CONTROL_CRONICO = 0.55  # ~55% de las consultas de crónicos son controles

# -- Datos biologicos y sociales
# Distribución aproximada (cifras sin verificar según el documento)
TIPOS_SANGRE = {
    "O+": 0.55, "A+": 0.25, "B+": 0.08, "AB+": 0.02,
    "O-": 0.05, "A-": 0.03, "B-": 0.015, "AB-": 0.005,
}

ESTADO_CIVIL_POR_GRUPO = {
    "Bebés": {"Soltero": 1.0},
    "Niños": {"Soltero": 1.0},
    "Jóvenes": {"Soltero": 0.65, "Unión libre": 0.25, "Casado": 0.08, "Separado": 0.02},
    "Adultos": {"Casado": 0.35, "Unión libre": 0.30, "Soltero": 0.20, "Separado": 0.12, "Viudo": 0.03},
    "Adultos mayores": {"Casado": 0.40, "Viudo": 0.25, "Unión libre": 0.15, "Separado": 0.10, "Soltero": 0.10},
}

OCUPACIONES_GENERALES = [
    "Estudiante",
    "Empleado",
    "Independiente",
    "Comerciante",
    "Agricultor",
    "Operario de industria",  # por los ingenios de la zona
    "Ama de casa",           # casi solo mujeres
    "Pensionado",
    "Desempleado",
]
OCUPACION_MENOR = {"Bebés": "Menor de edad", "Niños": "Estudiante"}
# Ocupación dominante por grupo (el resto se reparte entre las demás ocupaciones)
OCUPACION_DOMINANTE = {
    "Jóvenes": ("Estudiante", 0.40),
    "Adultos": ("Empleado", 0.40),
    "Adultos mayores": ("Pensionado", 0.40),
}


# 5. Horarios y estacionalidad
CONSULTAS_DIARIAS_OBJETIVO = {2023: 120, 2024: 150, 2025: 180, 2026: 210}

# Volumen semanal entre lunes y sábado (0 = lunes)
PESOS_DIA_SEMANA = {0: 0.20, 1: 0.17, 2: 0.16, 3: 0.16, 4: 0.17, 5: 0.14}

# Distribución horaria lunes a viernes
PESOS_HORA_LV = {
    7: 0.08, 8: 0.12, 9: 0.12, 10: 0.11, 11: 0.10, 12: 0.05,
    13: 0.06, 14: 0.10, 15: 0.10, 16: 0.09, 17: 0.07,
}
# SUPUESTO: el documento solo fija que el sábado se atiende de 7:00 a 13:00
PESOS_HORA_SABADO = {7: 0.14, 8: 0.20, 9: 0.20, 10: 0.18, 11: 0.16, 12: 0.12}

# -- Estacionalidad por MES: (respiratorio, digestivo). Supuesto de diseño: lluvias suben lo respiratorio,
# épocas secas suben lo digestivo. Crónicos y controles = 1.0 siempre.
ESTACIONALIDAD_MES = {
    1: (0.85, 1.20), 2: (0.85, 1.20), 3: (1.35, 0.85),
    4: (1.35, 0.85), 5: (1.35, 0.85), 6: (0.80, 1.25),
    7: (0.80, 1.25), 8: (0.80, 1.25), 9: (1.30, 0.85),
    10: (1.30, 0.85), 11: (1.30, 0.85), 12: (0.85, 1.20),
}

# -- Calendario: factor sobre el volumen de consultas
FACTOR_DICIEMBRE = 0.90
FACTOR_PRIMERA_SEMANA_ENERO = 0.85  # días 1 a 7 de enero

# Grupos de diagnósticos afectados por estacionalidad
CIE10_RESPIRATORIOS = {"J00", "J21.9", "J02.9", "J03.9", "J06.9", "J45.9", "J30.4", "J18.9"}
CIE10_DIGESTIVOS = {"A09.9", "B82.9"}

# -- Duración de consulta (minutos); se combinan con el perfil de cada médico
DURACION_CONSULTA = {
    "control_cronico": (15, 20),
    "primera_consulta": (25, 35),
    "nino_sano": (20, 25),
}


# 6. Clinica: signos vitales, diagnosticos y motivos de consulta
RANGOS_VITALES = {
    "Bebés": {"pas": None, "pad": None, "fc": (110, 140), "peso": (3, 14), "talla": (50, 90)},
    "Niños": {"pas": (95, 110), "pad": (55, 70), "fc": (80, 110), "peso": (14, 45), "talla": (95, 150)},
    "Jóvenes": {"pas": (105, 125), "pad": (65, 80), "fc": (60, 95), "peso": (45, 85), "talla": (150, 180)},
    "Adultos": {"pas": (110, 135), "pad": (70, 85), "fc": (60, 100), "peso": (55, 100), "talla": (150, 180)},
    "Adultos mayores": {"pas": (125, 155), "pad": (70, 90), "fc": (58, 95), "peso": (50, 90), "talla": (145, 172)},
}

# Reglas adicionales de signos vitales
HIPERTENSOS_CONTROLADOS = {"prob": 0.70, "pas": (125, 135), "pas_no_controlada": (150, 170)}
IMC_OBESIDAD_MIN = 30
TEMPERATURA_FEBRIL = (37.5, 40.0)
TEMPERATURA_NORMAL = (36.1, 37.2)
SATURACION_BAJA = (88, 94)
SATURACION_NORMAL = (95, 100)
VARIACION_PESO_ADULTO_KG = 2   # el peso de un adulto varía ~2 kg entre consultas; la talla es fija

# Diagnósticos que llevan temperatura febril: fiebre, dengue, faringitis, neumonía, ITU, gastroenteritis
CIE10_FEBRILES = {"R50.9", "A97.0", "A97.1", "J02.9", "J03.9", "J18.9", "N39.0", "A09.9"}
# Diagnósticos con saturación baja: asma, EPOC, neumonía
CIE10_SATURACION_BAJA = {"J45.9", "J44.9", "J18.9"}
CIE10_DENGUE = {"A97.0", "A97.1"}

# -- Diagnósticos por grupo de edad (filtra los CIE-10 permitidos)
DIAGNOSTICOS_POR_GRUPO = {
    "Bebés": ["Z00.1", "J00", "J21.9", "A09.9", "R50.9", "L20.9", "J18.9"],
    "Niños": ["J02.9", "J03.9", "J06.9", "A09.9", "B82.9", "J45.9", "J30.4", "J18.9", "B86"],
    "Jóvenes": ["J06.9", "N39.0", "Z30.0", "Z34.9", "L70.0", "F41.9", "M54.5", "S93.4", "B86"],
    "Adultos": ["I10", "E11.9", "E78.5", "M54.5", "K29.7", "R51", "N39.0", "E66.9"],
    "Adultos mayores": ["I10", "E11.9", "E78.5", "M81.0", "N40", "J44.9", "I50.9", "Z76.0", "J18.9"]
}


# Diccionario nuevo para el peso neumonia y sarna 
PESOS_ENFERMEDADES_FALTANTES = {
    "J18.9": 0.2, 
    "B86": 0.2
}

# Restricciones por sexo en diagnósticos agudos
DIAGNOSTICOS_SOLO_MUJERES = {"N39.0", "Z34.9"}  # ITU solo mujeres (jóvenes); control prenatal

# -- Motivos de consulta por CIE-10 (vocabulario controlado)
MOTIVOS_POR_CIE10 = {
    "Z00.1": ["Control de crecimiento y desarrollo", "Chequeo de niño sano", "Valoración pediátrica de rutina"],
    "J00": ["Congestión nasal y estornudos", "Malestar general y rinorrea", "Cuadro gripal leve"],
    "J21.9": ["Tos persistente y silbidos al respirar", "Dificultad respiratoria leve y moco", "Fatiga al respirar"],
    "A09.9": ["Deposiciones líquidas y dolor abdominal", "Diarrea y vómito desde ayer", "Malestar estomacal agudo"],
    "R50.9": ["Fiebre alta sin otros síntomas", "Cuadro febril de dos días", "Temperatura elevada y escalofríos"],
    "L20.9": ["Brote y picazón en la piel", "Resequedad e irritación cutánea", "Lesiones en pliegues"],
    "J02.9": ["Dolor de garganta y fiebre", "Ardor al tragar y malestar", "Odinofagia y fiebre"],
    "J03.9": ["Dolor intenso de garganta", "Amígdalas inflamadas y fiebre", "Dificultad para tragar"],
    "J06.9": ["Tos seca, congestión y malestar", "Síntomas respiratorios altos", "Gripa fuerte con dolor de cuerpo"],
    "B82.9": ["Dolor abdominal y falta de apetito", "Sospecha de parásitos", "Cólicos abdominales recurrentes"],
    "J45.9": ["Control de asma", "Sensación de ahogo y sibilancias", "Falta de aire tras esfuerzo"],
    "J30.4": ["Estornudos frecuentes y picazón nasal", "Congestión nasal alérgica", "Alergia respiratoria"],
    "N39.0": ["Ardor al orinar y urgencia", "Dolor pélvico y molestias urinarias", "Orina frecuente con ardor"],
    "Z30.0": ["Asesoría en planificación familiar", "Control de método anticonceptivo", "Inicio de anticoncepción"],
    "Z34.9": ["Control prenatal de rutina", "Seguimiento de embarazo", "Revisión prenatal"],
    "L70.0": ["Lesiones de acné en rostro", "Control dermatológico de acné", "Brote facial persistente"],
    "F41.9": ["Sensación de angustia e insomnio", "Nerviosismo y palpitaciones", "Control de ansiedad"],
    "M54.5": ["Dolor en la espalda baja", "Lumbalgia tras esfuerzo físico", "Dolor lumbar que limita movimiento"],
    "S93.4": ["Torcedura de tobillo", "Dolor e inflamación tras caída", "Trauma en articulación"],
    "I10": ["Control de presión arterial", "Seguimiento de hipertensión", "Toma de tensión y renovación"],
    "E11.9": ["Control de azúcar y glucometrías", "Seguimiento de diabetes", "Revisión metabólica"],
    "E78.5": ["Revisión de perfil lipídico", "Control de colesterol y triglicéridos", "Seguimiento de dislipidemia"],
    "K29.7": ["Ardor en la boca del estómago", "Acidez y reflujo después de comer", "Dolor epigástrico"],
    "R51": ["Dolor de cabeza pulsátil", "Cefalea frecuente", "Dolor de cabeza intenso"],
    "E66.9": ["Control de peso y hábitos", "Seguimiento nutricional", "Valoración por sobrepeso"],
    "M81.0": ["Control de densidad ósea", "Seguimiento de osteoporosis", "Dolor óseo y revisión"],
    "N40": ["Dificultad para iniciar la micción", "Control prostático", "Aumento de frecuencia urinaria nocturna"],
    "J44.9": ["Control de EPOC", "Tos crónica y fatiga", "Revisión pulmonar"],
    "I50.9": ["Control cardiológico", "Hinchazón en piernas y fatiga", "Seguimiento de falla cardíaca"],
    "Z76.0": ["Renovación de fórmula médica", "Transcripción de medicamentos", "Entrega de fórmula mensual"],
    "A97.0": ["Fiebre alta y dolor detrás de los ojos", "Dolor articular intenso y fiebre", "Malestar general, brote y fiebre"],
    "A97.1": ["Fiebre, dolor abdominal y decaimiento", "Sospecha de dengue con signos de alarma", "Fiebre alta y dolor retroocular"],
    # --- NUEVOS (redactados como borrador, revisar): crónicas que no tenían motivo ---
    "E03.9": ["Control de tiroides", "Revisión de TSH y ajuste de dosis", "Cansancio y seguimiento de hipotiroidismo"],
    "N18.9": ["Control de función renal", "Seguimiento de enfermedad renal", "Revisión de creatinina y exámenes"],
    "I25.1": ["Control cardiológico", "Dolor de pecho y seguimiento", "Revisión de enfermedad del corazón"],
    "M10.9": ["Dolor e inflamación en articulación", "Control de ácido úrico", "Crisis de gota"],
    "F33.9": ["Control de depresión", "Tristeza persistente y desgano", "Seguimiento de salud mental"],
    "G40.9": ["Control de epilepsia", "Seguimiento de convulsiones", "Renovación de medicación neurológica"],
    "J18.9": ["Tos con fiebre y dificultad para respirar", "Dolor de pecho al toser", "Fiebre y malestar respiratorio"],
    "B86": ["Picazón intensa nocturna", "Lesiones en la piel por sarna", "Rasquiña con brote en manos"],
}

MOTIVOS_COLOQUIALES = [
    "Me siento muy maluco del cuerpo", "Vengo por un dolorcito que no se quita",
    "Amanecí con mucho desaliento", "Tengo un fastidio en el pecho",
    "Me está molestando mucho el estómago", "Vengo a que me miren unos exámenes",
    "Vengo a que me formule unos medicamentos",
]
MOTIVOS_GENERICOS = ["Control", "Chequeo", "Revisión médica", "Consulta general"]
PROB_MOTIVO_COLOQUIAL = 0.20
PROB_MOTIVO_GENERICO = 0.10


# 7. Antecedentes
TOTAL_ANTECEDENTES_APROX = 65000
TIPOS_ANTECEDENTE = {"Médico": 0.45, "Quirúrgico": 0.20, "Alérgico": 0.15, "Familiar": 0.20}
PROB_ANTECEDENTE_PRIMERA_CONSULTA = 0.70   # el resto se registra en consultas posteriores
PROB_PACIENTE_ALERGICO = 0.08
ALERGENOS = ["Penicilina", "AINE", "Polvo", "Mariscos"]
SOLO_MUJERES_ANTECEDENTES = ["Cesárea", "Histerectomía"]


# 8. Medicamentos y seguridad clinica
# NOTA: los nombres deben coincidir EXACTAMENTE con el catálogo de 100 medicamentos (catalogos/medicamentos.csv).
MAPEO_MEDICAMENTOS = {
    "hipertension": ["Losartán", "Amlodipino", "Enalapril", "Hidroclorotiazida", "Losartán + Hidroclorotiazida", "Atenolol", "Metoprolol"],
    "diabetes": ["Metformina", "Glibenclamida", "Glimepirida", "Sitagliptina", "Empagliflozina"],
    "diabetes_avanzada": ["Insulina"],  # solo casos más avanzados
    "dislipidemia": ["Atorvastatina", "Simvastatina"],
    "asma_epoc": ["Salbutamol", "Budesonida", "Montelukast", "Ipratropio", "Salmeterol + Fluticasona"],
    "resfriado": ["Acetaminofén", "Loratadina", "Clorfeniramina", "Dextrometorfano", "Ambroxol"],
    "faringitis_neumonia": ["Amoxicilina", "Amoxicilina + Ácido clavulánico", "Azitromicina", "Penicilina benzatínica"],
    "itu": ["Nitrofurantoína", "Trimetoprima + Sulfametoxazol", "Ciprofloxacino"],
    "gastritis": ["Omeprazol", "Esomeprazol", "Famotidina"],
    "lumbalgia": ["Ibuprofeno", "Naproxeno", "Diclofenaco", "Ciclobenzaprina"],
    "dengue_fiebre": ["Acetaminofén"],
    "parasitosis": ["Albendazol", "Ivermectina"],
    "ansiedad_depresion": ["Sertralina", "Fluoxetina", "Amitriptilina"],
    "anemia": ["Sulfato ferroso", "Ácido fólico", "Cianocobalamina", "Colecalciferol"],
}

# Reglas probabilísticas (no caben en el diccionario)
PROB_AMOXICILINA_RESFRIADO = 0.125          # 10 a 15% de resfriado/infección respiratoria
MEDS_AMOXICILINA = ["Amoxicilina"]
PROB_BENZODIACEPINA_ANSIEDAD = 0.08         # "menos del 10%"
MEDS_BENZODIACEPINAS = ["Alprazolam", "Clonazepam"]
PROB_INSULINA_DIABETES_AVANZADA = 0.15      # SUPUESTO: proporción de diabéticos "avanzados"

# Diagnóstico CIE-10 -> categoría de MAPEO_MEDICAMENTOS (solo los que el documento define)
CIE10_A_CATEGORIA_MED = {
    "I10": "hipertension", "E11.9": "diabetes", "E78.5": "dislipidemia",
    "J45.9": "asma_epoc", "J44.9": "asma_epoc",
    "J00": "resfriado", "J06.9": "resfriado",
    "J02.9": "faringitis_neumonia", "J03.9": "faringitis_neumonia", "J18.9": "faringitis_neumonia",
    "N39.0": "itu", "K29.7": "gastritis", "M54.5": "lumbalgia",
    "R50.9": "dengue_fiebre", "A97.0": "dengue_fiebre", "A97.1": "dengue_fiebre",
    "B82.9": "parasitosis", "B86": "parasitosis",
    "F41.9": "ansiedad_depresion", "F33.9": "ansiedad_depresion",
}
# PENDIENTE (el documento no define medicamentos): E03.9, N18.9, I25.1, I50.9, M10.9, M81.0, G40.9, N40,
# E66.9, J21.9, J30.4, L20.9, L70.0, A09.9, R51, S93.4, Z30.0 (anticonceptivos), Z34.9 (prenatal), Z00.1, Z76.0.

# Medicamentos por receta, el promedio real es de 1,8. 
CANTIDAD_MEDS_RECETA = {1: 0.45, 2: 0.35, 3: 0.15, 4: 0.05}  # 4 = "4 o más"

# Listas negras de seguridad clínica. Comparar con substring en minúscula (ver utils.contiene_alguno).
AINES_PROHIBIDOS = ["ibuprofeno", "diclofenaco", "naproxeno", "aspirina", "ácido acetilsalicílico", "meloxicam", "ketoprofeno"]
PENICILINAS_PROHIBIDAS = ["amoxicilina", "penicilina", "dicloxacilina", "ampicilina"]
ESTATINAS_PROHIBIDAS = ["atorvastatina", "simvastatina", "rosuvastatina", "lovastatina"]
OTROS_PROHIBIDOS_NINOS = ["tramadol"]
ANTICONCEPTIVOS_EDAD_MIN = 12   # solo mujeres de 12 años o más
# Reglas: dengue -> sin AINES; alérgico a penicilina -> sin PENICILINAS; alérgico a AINE -> sin AINES;
# niños (< 12) -> sin estatinas ni tramadol; gestantes (Z34.9) -> sin ibuprofeno.


# 9. Auditoria
DISPOSITIVOS_AUDITORIA = {
    "Chrome / Windows": 0.70,
    "Edge / Windows": 0.15,
    "Chrome / Android": 0.10,
    "Safari / macOS": 0.05,
}
IP_RED_INTERNA_PREFIJO = "192.168.10."   # SUPUESTO: red interna de la clínica

ACCIONES_POR_CONSULTA = (2, 3)           # consultar paciente + crear consulta (+ editar/imprimir/exportar)
TASA_FALLO_GENERAL = (0.03, 0.05)
TASA_FALLO_LOGIN = 0.08
FALLOS_TIPO = ["contraseña errónea (login)", "documento duplicado (crear paciente)", "error al exportar/imprimir"]

INCIDENTE_FALLOS = {
    "fechas": (date(2025, 3, 17), date(2025, 3, 18)),  # CONFIRMADO
    "tasa_fallo": 0.15,
}

# Horario: médicos lunes-sábado, administradores lunes-viernes. Sin actividad de 19:00 a 6:00 (salvo anómalo).
# SUPUESTO: pesos para logins y acciones de administradores (las acciones de consulta usan la hora de la consulta)
PESOS_HORA_AUDITORIA = {
    6: 0.02, 7: 0.06, 8: 0.12, 9: 0.12, 10: 0.12, 11: 0.11, 12: 0.05,
    13: 0.06, 14: 0.11, 15: 0.11, 16: 0.07, 17: 0.04, 18: 0.01,
}

# Usuario anómalo: médico activo, ~3 semanas de septiembre de 2026
USUARIO_ANOMALO = {
    "fecha_inicio": date(2026, 9, 7),   
    "fecha_fin": date(2026, 9, 27),      
    "acciones": 600,
    "hora_min": 0,
    "hora_max": 5,
    "ip": "203.0.113.45",                # rango reservado para documentación
    "dispositivo": "Firefox / Linux",    
    "acciones_permitidas": ["consultar paciente", "exportar historia"],  # nunca crea consultas
}


# 10. Generacion de datos Colombianos
NOMBRES_MASCULINOS = [
    "Carlos", "Andrés", "Juan", "José", "Luis", "Jorge", "Diego", "Camilo",
    "Sebastián", "Alejandro", "David", "Daniel", "Miguel", "Santiago", "Nicolás",
    "Mateo", "Julián", "Felipe", "Fernando", "Ricardo", "Javier", "Mauricio",
    "Óscar", "Héctor", "Jhon", "Jairo", "William", "Wilson", "Nelson", "Álvaro",
    "Gustavo", "Eduardo", "Germán", "Fabio", "Rubén", "Iván", "Cristian",
    "Brayan", "Kevin", "Esteban", "Manuel", "Pedro", "Rafael", "Sergio",
    "Alexander", "Hernán", "Darío", "Ramiro", "César", "Edgar",
]

NOMBRES_FEMENINOS = [
    "María", "Ana", "Laura", "Carolina", "Andrea", "Paula", "Camila", "Valentina",
    "Daniela", "Natalia", "Juliana", "Mariana", "Sofía", "Isabela", "Valeria",
    "Lucía", "Gabriela", "Sara", "Manuela", "Alejandra", "Diana", "Sandra",
    "Claudia", "Patricia", "Mónica", "Martha", "Luz", "Gloria", "Yolanda",
    "Liliana", "Adriana", "Beatriz", "Esperanza", "Nubia", "Blanca", "Rosa",
    "Carmen", "Teresa", "Olga", "Nildelly", "Ángela", "Paola", "Tatiana",
    "Jessica", "Leidy", "Yulieth", "Marisol", "Rocío", "Obdilia", "Amparo",
]

APELLIDOS_COLOMBIANOS = [
    "Rodríguez", "Gómez", "González", "Martínez", "García", "López", "Hernández",
    "Sánchez", "Ramírez", "Pérez", "Díaz", "Torres", "Muñoz", "Rojas", "Moreno",
    "Jiménez", "Álvarez", "Romero", "Gutiérrez", "Vargas", "Castro", "Ortiz",
    "Ruiz", "Suárez", "Rincón", "Cardona", "Ospina", "Giraldo", "Restrepo",
    "Mejía", "Montoya", "Jaramillo", "Arango", "Vélez", "Botero", "Salazar",
    "Quintero", "Valencia", "Agudelo", "Bedoya", "Castaño", "Henao", "Uribe",
    "Escobar", "Posada", "Duque", "Arias", "Franco", "Buitrago", "Orozco",
    "Londoño", "Tabares", "Marín", "Gil", "Zapata", "Cárdenas", "Molina",
    "Reyes", "Pineda", "Trujillo", "Gallego", "Velásquez", "Soto", "Naranjo",
    "Herrera", "Acosta", "Medina", "Aguilar", "Mendoza", "Castillo", "Peña",
    "Cruz", "Ríos", "Parra", "Cortés", "Guerrero", "Cano", "Becerra", "Hoyos", "Patiño",
]


# 11. Validación de coherencia de la configuración
def _suma_ok(nombre, valores, objetivo=1.0, tol=1e-6):
    total = sum(valores)
    assert abs(total - objetivo) < tol, f"{nombre} suma {total}, se esperaba {objetivo}"


def validar_config():
    _suma_ok("municipios", [v[1] for v in MUNICIPIOS_CONFIG.values()])
    _suma_ok("grupos de edad", [g["prob"] for g in GRUPOS_EDAD.values()])
    _suma_ok("pesos día semana", PESOS_DIA_SEMANA.values())
    _suma_ok("horas L-V", PESOS_HORA_LV.values())
    _suma_ok("horas sábado", PESOS_HORA_SABADO.values())
    _suma_ok("horas auditoría", PESOS_HORA_AUDITORIA.values())
    _suma_ok("comorbilidad", COMORBILIDAD_CANTIDAD.values())
    _suma_ok("adherencia", ADHERENCIA_CRONICOS.values())
    _suma_ok("tipos de sangre", TIPOS_SANGRE.values())
    _suma_ok("dispositivos", DISPOSITIVOS_AUDITORIA.values())
    _suma_ok("tipos de antecedente", TIPOS_ANTECEDENTE.values())
    _suma_ok("meds por receta", CANTIDAD_MEDS_RECETA.values())
    for g, d in ESTADO_CIVIL_POR_GRUPO.items():
        _suma_ok(f"estado civil {g}", d.values())
    # % hombres global ≈ 48 %
    hombres = sum(g["prob"] * g["prob_hombre"] for g in GRUPOS_EDAD.values())
    assert abs(hombres - 0.48) < 0.005, f"% hombres = {hombres:.3f}"
    # Personal
    activos = MEDICOS_INICIALES
    for anio, d in MEDICOS_POR_ANIO.items():
        activos += d["altas"] - d["bajas"]
        assert activos == d["activos_cierre"], f"Médicos activos {anio}: {activos} != {d['activos_cierre']}"
    assert MEDICOS_INICIALES + sum(d["altas"] for d in MEDICOS_POR_ANIO.values()) == TOTAL_MEDICOS
    # Todo CIE-10 usado en diagnósticos debe tener motivo
    usados = {c for lst in DIAGNOSTICOS_POR_GRUPO.values() for c in lst} | {e["cie10"] for e in ENFERMEDADES_CRONICAS}
    faltan = usados - set(MOTIVOS_POR_CIE10)
    assert not faltan, f"CIE-10 sin motivos: {faltan}"


validar_config()