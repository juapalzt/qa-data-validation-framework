# Reto Técnico: QA Automatizador Datos

**Framework de validación automatizada para auditar la integridad, exactitud y cumplimiento normativo de reportes maestros consolidados ante entes reguladores.**

---

## Objetivo del Reto

La compañía debe presentar un **Reporte Maestro** ante el ente regulador de forma mensual. Este reporte consolida información operativa de **tres sistemas legados diferentes** que utilizan tecnologías heterogéneas.

Como **Senior QA Automation Engineer**, el objetivo es construir un framework de validación que automatice la auditoría de:

**Integridad de datos**: no hay registros fantasmas o huérfanos  
**Exactitud financiera**: consolidación correcta de montos con criterios de redondeo  
**Cumplimiento normativo**: los registros regulatorios cumplen reglas específicas  
**Trazabilidad completa**: cada registro puede ser trazado a sus fuentes origen

---

## Arquitectura de Validación

```
FUENTES ORIGEN (LEGACY)
├─Sistema A: fuente_a.csv (separador: coma)
├─Sistema B: fuente_b.txt (separador: ; + metadatos)
└─Sistema C: fuente_c.csv (separador: tabulación)
        ↓
    NORMALIZACIÓN DE IDs
    TXN-001-2026 → 1
    005 → 5
                    ↓
    CONSOLIDACIÓN POR ID
    Suma de montos por identificador
    Redondeo financiero (ROUND_HALF_UP, 2 decimales)
                    ↓
    AUDITORÍA CONTRA MASTER REPORT
     VALIDACIÓN 1: COMPLETITUD (sin registros huérfanos)
     VALIDACIÓN 2: EXACTITUD (montos coinciden)
     VALIDACIÓN 3: NORMATIVA (reglas cumplen)
                    ↓
    GENERACIÓN DE EVIDENCIAS
     logs/hallazgos.log (reporte legible)
     logs/hallazgos.csv (importable en Excel)
     logs/hallazgos.json (para APIs/CI-CD)
```

---

## Estructura del Proyecto

```
ReporteMaster/
│
├── data/                               # INSUMOS
│   ├── fuente_a.csv
│   ├── fuente_b.txt
│   ├── fuente_c.csv
│   └── Master_Report.xlsx
│
├── logs/                               # EVIDENCIAS (generadas automáticamente)
│   ├── hallazgos.log
│   ├── hallazgos.csv
│   └── hallazgos.json
│
├── validar_reporte.py                  # Motor principal
├── requirements.txt
├── README.md
└── .gitignore
```

---

## Reglas de Auditoría

### Validación 1: Completitud (Integridad)
**Objetivo**: Garantizar que no existan registros "fantasmas" en el reporte maestro.  
**Assert**: No debe haber registros en `Master_Report.xlsx` que no existan en las fuentes origen.

### Validación 2: Exactitud Financiera
**Objetivo**: Verificar que la suma consolidada de montos coincida exactamente.  
**Assert**: `Suma(origen por ID) = TOTAL_REPORTADO` con redondeo `ROUND_HALF_UP` a 2 decimales.  
**Criterio**: Tolerancia: exactitud de 0.01 (centavos) - diferencias incluso mínimas son críticas en contexto financiero.

### Validación 3: Cumplimiento Normativo
**Objetivo**: Verificar que registros regulatorios cumplan reglas específicas.  
**Regla Aplicada**: Si `tipo_norma = "A1"` entonces `estado = "APROBADO"` (obligatorio).  
**Riesgo**: Incumplimiento regulatorio. Riesgo legal y reputacional.

---

## Requisitos

- Python 3.9+
- `pandas` (procesamiento de datos)
- `openpyxl` (lectura de Excel)

## Instalación

1. **Crear entorno virtual**:

```powershell
python -m venv venv
```

2. **Activar entorno**:

```powershell
venv\Scripts\activate
```

3. **Instalar dependencias**:

```powershell
pip install -r requirements.txt
```

---

## Uso

### Pasos

1. Coloque los archivos en `data/`
2. Ejecute el script:

```powershell
python validar_reporte.py
```

3. Revise hallazgos en `logs/`

### Ejemplo de Salida

```
==============================
INICIO VALIDACIONES QA
==============================

VALIDACIÓN 1 - COMPLETITUD
Se encontraron registros huérfanos
ID 6 no existe en las fuentes de origen

VALIDACIÓN 2 - EXACTITUD DE MONTOS
Se encontraron inconsistencias de montos
ID 5: MASTER=2900.00 | ORIGEN=3000.00 -> Diferencia de monto

VALIDACIÓN 3 - REGLA NORMATIVA
Se encontraron incumplimientos normativos
ID 3: estado='RECHAZADO' -> Estado incorrecto para norma A1

==============================
FIN VALIDACIONES QA
==============================

El log de hallazgos se guardó en logs/hallazgos.log
Los hallazgos se guardaron en logs/hallazgos.csv
Los hallazgos se guardaron en logs/hallazgos.json
```

### Formato de Hallazgos

**hallazgos.csv** (importable en Excel):
| validacion | id | tipo_fallo | detalles |
|---|---|---|---|
| COMPLETITUD | 6 | Registro huérfano | ID no existe en origen |
| EXACTITUD_MONTOS | 5 | Diferencia de monto | Master: 2900.00, Origen: 3000.00 |
| REGLA_NORMATIVA | 3 | Estado incorrecto | Esperado: APROBADO, Actual: RECHAZADO |

---

## Tecnologías

| Tecnología | Propósito |
|---|---|
| **Python 3.9+** | Lenguaje principal |
| **Pandas** | Procesamiento de DataFrames |
| **OpenPyXL** | Lectura de archivos Excel |
| **Decimal (stdlib)** | Redondeo financiero preciso |
| **Pathlib (stdlib)** | Manejo de rutas |

---

## Control de Versiones

Este proyecto se mantiene en la rama `Prueba_tecnica`.

Archivos ignorados (`.gitignore`):
- `__pycache__/`, `*.pyc`
- `venv/`, `.env`
- `logs/hallazgos.*` (evidencias generadas)
