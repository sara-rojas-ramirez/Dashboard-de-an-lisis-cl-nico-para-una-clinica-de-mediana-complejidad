# Parametros: Periodo, volumenes, municipios y factores de dengue, rangos de edad, cronicos, estacionalidad, horarios y mapeo de medicamentos.


import os # Importa modulo operating system para leer variables de entorno y navegar entre carpetas y archivos
from datetime import date # Importa unicamente date desde el modulo de fechas datetime para obtener la fecha actual y manipular dias, meses y años
from dotenv import load_dotenv # Importa la funcion de load_dotenv, su funcion es facilitar la lectura de .env 

load_dotenv()


# Conexion y parametros generales 
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5432"),
    "dbname": os.getenv("DB_NAME", "red_medica"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}


# 1. Configuracion de la generacion de datos
SEED = 42 
FECHA_INICIO = date(2023,1,1)
FECHA_FIN = date(2026,11,30)

# Volumen de datos a generar
TOTAL_PACIENTES = 32000
TOTAL_AUDITORIA_OBJETIVO = 500000

# Probabilidades 
PROB_RECETA_CONSULTA = 0.75
PROB_DATO_VITAL_FALTANTE = 0.03



# 2. Datos geograficos y efectos del dengue
# -- Municipios: Incluye departamento, % pacientes, altitud, nivel_riesgo, factor_dengue
# Con respecto a % pacientes: Valle del cauca tiene el 60%, risaralda el 28%, quindio el 6% y caldas el 6%

# El nivel de riesgo de cada municipio depende de la altitud de su cabecera.
# Hasta 1.100m (alto 1.0), 1.101 - 1.600 (medio 0.5), 1.600 en adelante (bajo 0.15)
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


# -- Intensidad epidemica anual de dengue.
# (2023 media-alta), (2024 alta), (2025 baja-moderada), (2026 alta)
INTENSIDAD_DENGUE_ANUAL = {
    2023: 0.70,
    2024: 1.00,
    2025: 0.35,
    2026: 1.00,
}



# 3. Datos demograficos y pacientes cronicos
# -- Agrupación por rango de edad
# Incluye la categoria de edad, edad minima y maxima, % de la poblacion, % de genero, % de enfermedad cronica y # promedio de antecedentes medicos. 
GRUPOS_EDAD = {
    "Bebés": {"min": 0, "max": 2, "prob": 0.05, "prob_hombre": 0.51, "prob_cronico": 0.00, "antecedentes_prom": 0.2},
    "Niños": {"min": 3, "max": 11, "prob": 0.10, "prob_hombre": 0.51, "prob_cronico": 0.01, "antecedentes_prom": 0.6},
    "Jóvenes": {"min": 12, "max": 28, "prob": 0.25, "prob_hombre": 0.50, "prob_cronico": 0.04, "antecedentes_prom": 1.3},
    "Adultos": {"min": 29, "max": 59, "prob": 0.28, "prob_hombre": 0.48, "prob_cronico": 0.14, "antecedentes_prom": 2.2},
    "Adultos mayores": {"min": 60, "max": 95, "prob": 0.32, "prob_hombre": 0.45, "prob_cronico": 0.32, "antecedentes_prom": 3.2},
}


# -- Asignador de diagnosticos
# Incluye el codigo CIE-10 (clasificacion internacional de enfermedades), nombre clinico de la patologia y el peso (frecuencia relativa o prevalencia)
ENFERMEDADES_CRONICAS = [
    {"cie10": "I10", "nombre": "Hipertensión", "peso": 0.45},
    {"cie10": "E11.9", "nombre": "Diabetes tipo 2", "peso": 0.22},
    {"cie10": "E78.5", "nombre": "Dislipidemia", "peso": 0.20},
    {"cie10": "E66.9", "nombre": "Obesidad", "peso": 0.13},
    {"cie10": "J45.9", "nombre": "Asma", "peso": 0.12},
    {"cie10": "E03.9", "nombre": "Hipotiroidismo", "peso": 0.08},
    {"cie10": "J44.9", "nombre": "EPOC", "peso": 0.05},
    {"cie10": "N40", "nombre": "Hiperplasia prostática", "peso": 0.04},   # Solo hombres mayores
    {"cie10": "N18.9", "nombre": "Enfermedad renal crónica", "peso": 0.04},
    {"cie10": "I25.1", "nombre": "Cardiopatía aterosclerótica", "peso": 0.04},
    {"cie10": "I50.9", "nombre": "Insuficiencia cardíaca", "peso": 0.03},
    {"cie10": "M10.9", "nombre": "Gota", "peso": 0.03},
    {"cie10": "F33.9", "nombre": "Depresión recurrente", "peso": 0.03},
    {"cie10": "M81.0", "nombre": "Osteoporosis", "peso": 0.03},             # Solo mujeres >= 55
    {"cie10": "G40.9", "nombre": "Epilepsia", "peso": 0.02},
]



# -- Comportamiento de pacientes cronicos
# Define la cantidad de enfermedades cronicas simultaneas que puede tener un paciente cronico, donde 60% tendra 1, 30% tendra 2 y el 10% tendra 3 al tiempo.
COMORBILIDAD_CANTIAD = {1: 0.60, 2: 0.30, 3: 0.10}

# Simula que tan adherente es un paciente con su tratamiento
ADHERENCIA_CRONICOS = {"adherente": 0.70, "irregular": 0.20, "abandona": 0.10}



# -- Datos biologicos y sociales
# Asignacion de grupo sanguineo y factor Rh a partir de una distribucion veridica de la población
TIPOS_SANGRE = {
    "O+": 0.55, "A+": 0.25, "B+": 0.08, "AB+": 0.02,
    "O-": 0.05, "A-": 0.03, "B-": 0.015, "AB-": 0.005,
}


# Condiciona el estado civil segun la edad del paciente
ESTADO_CIVIL_POR_GRUPO = {
    "Bebés": {"Soltero": 1.0},
    "Niños": {"Soltero": 1.0},
    "Jóvenes": {"Soltero": 0.65, "Unión libre": 0.25, "Casado": 0.08, "Separado": 0.02},
    "Adultos": {"Casado": 0.35, "Unión libre": 0.30, "Soltero": 0.20, "Separado": 0.12, "Viudo": 0.03},
    "Adultos mayores": {"Casado": 0.40, "Viudo": 0.25, "Unión libre": 0.15, "Separado": 0.10, "Soltero": 0.10},
}

# Lista simple con ocupaciones generales mas comunes
OCUPACIONES_GENERALES = [
    "Empleado",
    "Independiente",
    "Comerciante",
    "Empresario",
    "Agricultor / Ganadero",
    "Estudiante",
    "Hogar / Ama de casa",
    "Pensionado / Jubilado",
    "Desempleado",
    "Otro"
]





# 4. Horarios y estacionalidad
# -- Crecimiento anual y dias de atencion
# Simula el crecimiento progresivo de la clinica año tras año (2023-2026)
CONSULTAS_DIARIAS_OBJETIVO = {2023: 120, 2024: 150, 2025: 180, 2026: 210}

# Distribuye el volumen semanal entre lunes y sabdado
PESOS_DIA_SEMANA = {
    0: 0.20,  # Lunes
    1: 0.17,  # Martes
    2: 0.16,  # Miércoles
    3: 0.16,  # Jueves
    4: 0.17,  # Viernes
    5: 0.14,  # Sábado (7:00 a 13:00)
}


# -- Distribucion horaria 
# Refleja las horas pico y las caidas de atención
PESOS_HORA_LV = {
    7: 0.08, 8: 0.12, 9: 0.12, 10: 0.11, 11: 0.10, 12: 0.05,
    13: 0.06, 14: 0.10, 15: 0.10, 16: 0.09, 17: 0.07,
}

# Concentra toda la atención del sabado debido a su horario de 7 a 1pm
PESOS_HORA_SABADO = {7: 0.14, 8: 0.20, 9: 0.20, 10: 0.18, 11: 0.16, 12: 0.12}


# -- Estacionalidad epidemiologica
# Ajusta los patrones climáticos de la región andina colombiana. Los multiplicadores mayores a 1.0 incrementan la aparición de casos, mientras que los valores inferiores a 1.0 la reducen a lo largo de los doce meses del año.

# Contiene las temporadas de lluvia (marzo-mayo y septiembre-noviembre)
# Contiene las temporadas secas o de vaciones (enero-febrero y junio_agosto y diciembre)
ESTACIONALIDAD_TRIMESTRE = {
    1: (0.85, 1.20), 2: (0.85, 1.20), 3: (1.35, 0.85),
    4: (1.35, 0.85), 5: (1.35, 0.85), 6: (0.80, 1.25),
    7: (0.80, 1.25), 8: (0.80, 1.25), 9: (1.30, 0.85),
    10: (1.30, 0.85), 11: (1.30, 0.85), 12: (0.85, 1.20),
}




# 5. Clinica: signos vitales, diagnosticos, medicamentos y motimos de consulta
# -- Signos vitales por rangos de edad
# Contiene tuplas con los valores minimos y maximos, cada tupla representa la presion arterial sistolica y diastolica, frecuencia cardiaca, peso y talla
RANGOS_VITALES = {
    "Bebés": {"pas": None, "pad": None, "fc": (110, 140), "peso": (3, 14), "talla": (50, 90)},
    "Niños": {"pas": (95, 110), "pad": (55, 70), "fc": (80, 110), "peso": (14, 45), "talla": (95, 150)},
    "Jóvenes": {"pas": (105, 125), "pad": (65, 80), "fc": (60, 95), "peso": (45, 85), "talla": (150, 180)},
    "Adultos": {"pas": (110, 135), "pad": (70, 85), "fc": (60, 100), "peso": (55, 100), "talla": (150, 180)},
    "Adultos mayores": {"pas": (125, 155), "pad": (70, 90), "fc": (58, 95), "peso": (50, 90), "talla": (145, 172)},
}


# -- Diagnosticos y motivos de consulta
# Filtra que codigos CIE-10 pueden asignarse segun la edad 
DIAGNOSTICOS_POR_GRUPO = {
    "Bebés": ["Z00.1", "J00", "J21.9", "A09.9", "R50.9", "L20.9"],
    "Niños": ["J02.9", "J03.9", "J06.9", "A09.9", "B82.9", "J45.9", "J30.4"],
    "Jóvenes": ["J06.9", "N39.0", "Z30.0", "Z34.9", "L70.0", "F41.9", "M54.5", "S93.4"],
    "Adultos": ["I10", "E11.9", "E78.5", "M54.5", "K29.7", "R51", "N39.0", "E66.9"],
    "Adultos mayores": ["I10", "E11.9", "E78.5", "M81.0", "N40", "J44.9", "I50.9", "Z76.0"],
}


# Traduce cada codigo clinico CIE-10 a tres sintomas conocidos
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
}

# Se incluyen algunas expresiones cotidianas como motivo de consulta tanto coloquial como genericos
MOTIVOS_COLOQUIALES = [
    "Me siento muy maluco del cuerpo", "Vengo por un dolorcito que no se quita",
    "Amanecí con mucho desaliento", "Tengo un fastidio en el pecho",
    "Me está molestando mucho el estómago", "Vengo a que me miren unos exámenes", "Vengo a que me formule unos medicamentos"
]
MOTIVOS_GENERICOS = ["Control", "Chequeo", "Revisión médica", "Consulta general"]



# -- Formulacion de medicamentos y seguridad clinica
# Agrupa los farmacos por categoria para recetar tratamiento coherentes con el diagnostico
MAPEO_MEDICAMENTOS = {
    "hipertension": ["Losartán", "Amlodipino", "Enalapril", "Hidroclorotiazida", "Losartán + Hidroclorotiazida", "Atenolol", "Metoprolol"],
    "diabetes": ["Metformina", "Glibenclamida", "Glimepirida", "Sitagliptina", "Empagliflozina", "Insulina"],
    "dislipidemia": ["Atorvastatina", "Simvastatina"],
    "asma_epoc": ["Salbutamol", "Budesonida", "Montelukast", "Ipratropio", "Salmeterol + Fluticasona"],
    "resfriado": ["Acetaminofén", "Loratadina", "Clorfeniramina", "Dextrometorfano", "Ambroxol"],
    "faringitis_neumonia": ["Amoxicilina", "Amoxicilina + Ácido clavulánico", "Azitromicina", "Penicilina benzatínica"],
    "itu": ["Nitrofurantoína", "Trimetoprima + Sulfametoxazol", "Ciprofloxacino"],
    "gastritis": ["Omeprazol", "Esomeprazol", "Famotidina"],
    "lumbalgia": ["Ibuprofeno", "Naproxeno", "Diclofenaco", "Ciclobenzaprina"],
    "dengue_fiebre": ["Acetaminofén"],
    "parasitosis": ["Albendazol", "Ivermectina"],
    "ansiedad_depresion": ["Sertralina", "Fluoxetina", "Amitriptilina", "Alprazolam", "Clonazepam"],
    "anemia": ["Sulfato ferroso", "Ácido fólico", "Cianocobalamina", "Colecalciferol"],
}


# Define cuantos medicamentos se incluyen dentro de una misma formula medica. 
# Donde el 45% lleva 1, el 35% lleva 2, el 15% lleva 3 y el 5% lleva 4.
CANTIDAD_MEDS_RECETA = {1: 0.45, 2: 0.35, 3: 0.15, 4: 0.05}


# Listas negras de seguridad clínica
# Funcionan como filtros de seguridad para bloquear ciertos medicamentos si el paciente tiene alergias registradas, esta embarazada o tiene dengue
AINES_PROHIBIDOS = ["ibuprofeno", "diclofenaco", "naproxeno", "aspirina", "ácido acetilsalicílico", "meloxicam", "ketoprofeno"]
PENICILINAS_PROHIBIDAS = ["amoxicilina", "penicilina", "dicloxacilina", "ampicilina"]
ESTATINAS_PROHIBIDAS = ["atorvastatina", "simvastatina", "rosuvastatina", "lovastatina"]





# 6. Auditoria
# -- Datos tecnicos de auditoria que definen la distribucion de navegadores y so desde donde el personal pmedico o administrativo accede al software clinico
DISPOSITIVOS_AUDITORIA = {
    "Chrome / Windows": 0.80,
    "Edge / Windows": 0.10,
    "Chrome / Android": 0.05,
    "Safari / macOS": 0.05,
}



# 7. Generacion de datos Colombianos
# Incluye nombres y apellidos segun genero mas comunes del pais para los pacientes y personal medico y administrativo

NOMBRES_MASCULINOS = [
    "Carlos", "Andrés", "Juan", "José", "Luis", "Jorge", "Diego", "Camilo",
    "Sebastián", "Alejandro", "David", "Daniel", "Miguel", "Santiago", "Nicolás",
    "Mateo", "Julián", "Felipe", "Fernando", "Ricardo", "Javier", "Mauricio",
    "Óscar", "Héctor", "Jhon", "Jairo", "William", "Wilson", "Nelson", "Álvaro",
    "Gustavo", "Eduardo", "Germán", "Fabio", "Rubén", "Iván", "Cristian",
    "Brayan", "Kevin", "Esteban", "Manuel", "Pedro", "Rafael", "Sergio",
    "Alexander", "Hernán", "Darío", "Ramiro", "César", "Edgar"
]

NOMBRES_FEMENINOS = [
    "María", "Ana", "Laura", "Carolina", "Andrea", "Paula", "Camila", "Valentina",
    "Daniela", "Natalia", "Juliana", "Mariana", "Sofía", "Isabela", "Valeria",
    "Lucía", "Gabriela", "Sara", "Manuela", "Alejandra", "Diana", "Sandra",
    "Claudia", "Patricia", "Mónica", "Martha", "Luz", "Gloria", "Yolanda",
    "Liliana", "Adriana", "Beatriz", "Esperanza", "Nubia", "Blanca", "Rosa",
    "Carmen", "Teresa", "Olga", "Nildelly", "Ángela", "Paola", "Tatiana",
    "Jessica", "Leidy", "Yulieth", "Marisol", "Rocío", "Obdilia", "Amparo"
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
    "Cruz", "Ríos", "Parra", "Cortés", "Guerrero", "Cano", "Becerra", "Hoyos", "Patiño"
]