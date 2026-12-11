# Generador de datos – Red Médica

# Estado: En construcción.

Genera datos sintéticos (pacientes, consultas, historias clínicas y auditoría) en PostgreSQL
para el dashboard interactivo de Red Médica.

## Estructura
```
generadorDatos/
├── src/
│   ├── __init__.py
│   ├── config.py      # Parámetros (única fuente de verdad)
│   ├── utils.py       # RNG, documentos únicos, teléfonos, edades, filtros de medicamentos
│   ├── personal.py    # 1. Usuarios, médicos y administradores
│   ├── pacientes.py   # 2. Pacientes y asignaciones medico_paciente
│   ├── consultas.py   # 3. Consultas (turnos secuenciales por médico)
│   ├── clinico.py     # 4. Diagnósticos, signos vitales, antecedentes, recetas
│   ├── auditoria.py   # 5. Registros de auditoría
│   ├── carga.py       # 6. Inserción en PostgreSQL
│   ├── validar.py     # 7. Validación de coherencia
│   └── main.py        # Orquestador
├── sql/schema.sql     # DDL de PostgreSQL
├── catalogos/         # enfermedades.csv, medicamentos.csv (100 medicamentos)
├── .env.example
└── requirements.txt
```

## Uso
```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env          # y editar credenciales
psql -U postgres -d red_medica -f sql/schema.sql
python -m src.main              # siempre desde la raíz del proyecto
```

## Convenciones
- Todo parámetro vive en `config.py`; lo marcado `SUPUESTO` no está en los documentos del proyecto.
- Un único RNG con semilla (`utils.crear_rng()`) pasado a cada módulo para reproducibilidad.
- Comparar medicamentos con `utils.contiene_alguno()` (sin tildes ni mayúsculas).
