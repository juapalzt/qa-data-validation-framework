from __future__ import annotations

import json
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any

import pandas as pd

SOURCE_DEFINITIONS = [
    ("fuente_a.csv", ",", 0),
    ("fuente_b.txt", ";", 3),
    ("fuente_c.csv", "\t", 0),
]
MASTER_FILE = "Master_Report.xlsx"
LOG_FILE = "hallazgos.log"
CSV_OUTPUT_FILE = "hallazgos.csv"
JSON_OUTPUT_FILE = "hallazgos.json"


def normalizar_id(valor: Any) -> int | None:
    """Extrae un identificador numérico válido y lo convierte en entero.

    Args:
        valor: Entrada que puede contener un identificador con texto y dígitos.

    Returns:
        Un entero con la parte numérica normalizada o None si no es válido.
    """
    if pd.isna(valor):
        return None

    texto = str(valor).strip()
    if texto == "":
        return None

    numeros = re.findall(r"\d+", texto)
    if not numeros:
        return None

    return int(numeros[0])


def redondear(valor: Any) -> float | None:
    """Aplica redondeo financiero a dos decimales usando ROUND_HALF_UP.

    Args:
        valor: Valor numérico o texto que representa un monto.

    Returns:
        Un valor flotante redondeado a 2 decimales o None si el dato es nulo.
    """
    if pd.isna(valor):
        return None
    return float(Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def buscar_columna(df: pd.DataFrame, candidatos: list[str]) -> str | None:
    """Devuelve el nombre de la primera columna coincidente en el DataFrame.

    Args:
        df: DataFrame en el que se busca la columna.
        candidatos: Lista de nombres alternativos de columna a verificar.

    Returns:
        El nombre original de la columna encontrada o None si no existe ninguna coincidencia.
    """
    columnas = {str(col).lower().strip(): col for col in df.columns}
    for candidato in candidatos:
        clave = candidato.lower().strip()
        if clave in columnas:
            return columnas[clave]
    return None


def cargar_fuente(path: str, sep: str, skiprows: int = 0) -> pd.DataFrame:
    """Carga un archivo de origen desde la carpeta data y normaliza nombres de columna.

    Args:
        path: Nombre del archivo de origen relativo a la carpeta data.
        sep: Separador de columnas utilizado en el archivo.
        skiprows: Cantidad de filas a omitir al inicio del archivo.

    Returns:
        Un DataFrame con los datos cargados y las columnas limpiadas.
    """
    full_path = Path("data") / path
    df = pd.read_csv(full_path, sep=sep, skiprows=skiprows, engine="python")
    df.columns = [str(col).strip() for col in df.columns]
    return df


def cargar_master(path: str) -> pd.DataFrame:
    """Carga el archivo maestro en formato Excel y limpia los nombres de columna.

    Args:
        path: Nombre del archivo maestro relativo a la carpeta data.

    Returns:
        Un DataFrame con los datos del reporte maestro y los encabezados normalizados.
    """
    full_path = Path("data") / path
    df = pd.read_excel(full_path)
    df.columns = [str(col).strip() for col in df.columns]
    return df


def asegurar_logs_dir() -> Path:
    """Crea la carpeta logs cuando no existe y devuelve su ruta.

    Returns:
        La ruta de la carpeta logs lista para escribir archivos.
    """
    logs_dir = Path("logs")
    logs_dir.mkdir(exist_ok=True)
    return logs_dir


def escribir_log(path: str, lineas: list[str]) -> None:
    """Guarda texto de log en un archivo dentro de la carpeta logs.

    Args:
        path: Nombre del archivo de log a escribir dentro de logs.
        lineas: Lista de líneas que se guardarán en el archivo.
    """
    logs_dir = asegurar_logs_dir()
    full_path = logs_dir / path
    with open(full_path, "w", encoding="utf-8") as archivo:
        archivo.write("\n".join(lineas))


def escribir_hallazgos_csv(path: str, hallazgos: list[dict[str, Any]]) -> None:
    """Escribe la lista de hallazgos como CSV en la carpeta logs.

    Args:
        path: Nombre del archivo CSV de salida dentro de logs.
        hallazgos: Lista de diccionarios con los hallazgos detectados.
    """
    logs_dir = asegurar_logs_dir()
    full_path = logs_dir / path
    df_hallazgos = pd.DataFrame(hallazgos)
    df_hallazgos.to_csv(full_path, index=False, encoding="utf-8")


def escribir_hallazgos_json(path: str, hallazgos: list[dict[str, Any]]) -> None:
    """Escribe la lista de hallazgos como JSON en la carpeta logs.

    Args:
        path: Nombre del archivo JSON de salida dentro de logs.
        hallazgos: Lista de diccionarios con los hallazgos detectados.
    """
    logs_dir = asegurar_logs_dir()
    full_path = logs_dir / path
    with open(full_path, "w", encoding="utf-8") as archivo:
        json.dump(hallazgos, archivo, indent=2, ensure_ascii=False)


def imprimir_y_registrar(log: list[str], mensaje: str) -> None:
    """Imprime un mensaje en consola y lo agrega al historial de logs.

    Args:
        log: Lista de mensajes de log acumulados.
        mensaje: Texto que se mostrará y guardará en el registro.
    """
    print(mensaje)
    log.append(mensaje)


def cargar_datos_origen() -> pd.DataFrame:
    """Carga todas las fuentes de origen y consolida IDs, montos y tipos de norma.

    Returns:
        Un DataFrame unificado con columnas normalizadas: ID_NORMALIZADO, MONTO_ORIGEN y TIPO_NORMA.
    """
    origenes: list[pd.DataFrame] = []

    for path, sep, skiprows in SOURCE_DEFINITIONS:
        df = cargar_fuente(path, sep=sep, skiprows=skiprows)

        id_col = buscar_columna(df, ["id_transaccion", "id", "id_normativo", "transaction_id"])
        if id_col is None:
            raise ValueError(f"No se encontró la columna de identificación en '{path}'.")

        monto_col = buscar_columna(df, ["monto", "amount", "valor"])
        if monto_col is None:
            raise ValueError(f"No se encontró la columna de monto en '{path}'.")

        tipo_norma_col = buscar_columna(df, ["tipo_norma", "norma", "type_norm"])

        df["ID_NORMALIZADO"] = df[id_col].apply(normalizar_id)
        df["MONTO_ORIGEN"] = df[monto_col].apply(redondear)
        df["TIPO_NORMA"] = (
            df[tipo_norma_col].astype(str).str.strip().str.upper()
            if tipo_norma_col is not None
            else pd.Series([None] * len(df))
        )

        origenes.append(df[["ID_NORMALIZADO", "MONTO_ORIGEN", "TIPO_NORMA"]])

    df_origen = pd.concat(origenes, ignore_index=True)
    df_origen = df_origen[df_origen["ID_NORMALIZADO"].notna()].copy()
    df_origen["ID_NORMALIZADO"] = df_origen["ID_NORMALIZADO"].astype(int)
    return df_origen


def consolidar_montos_origen(df_origen: pd.DataFrame) -> pd.DataFrame:
    """Suma los montos de origen por ID normalizado y aplica redondeo uniforme.

    Args:
        df_origen: DataFrame de fuentes de origen con montos y IDs normalizados.

    Returns:
        Un DataFrame con la suma de montos por ID normalizado.
    """
    montos_origen = df_origen.groupby("ID_NORMALIZADO", as_index=False)["MONTO_ORIGEN"].sum()
    montos_origen["MONTO_ORIGEN"] = montos_origen["MONTO_ORIGEN"].apply(redondear)
    return montos_origen


def preparar_master(master: pd.DataFrame) -> pd.DataFrame:
    """Normaliza columnas clave del reporte maestro y prepara el DataFrame para validaciones.

    Args:
        master: DataFrame cargado del reporte maestro.

    Returns:
        Un DataFrame maestro con columnas normalizadas y el estado ya formateado.
    """
    id_master_col = buscar_columna(master, ["id_normativo", "id", "id_transaccion", "id_master"])
    total_col = buscar_columna(master, ["total_reportado", "total", "monto", "amount"])
    estado_col = buscar_columna(master, ["estado", "status", "estado_final"])

    if id_master_col is None or total_col is None or estado_col is None:
        raise ValueError(
            "El archivo Master_Report.xlsx debe contener las columnas de ID, TOTAL_REPORTADO y ESTADO."
        )

    master = master.copy()
    master["ID_NORMALIZADO"] = master[id_master_col].apply(normalizar_id)
    master = master[master["ID_NORMALIZADO"].notna()].copy()
    master["ID_NORMALIZADO"] = master["ID_NORMALIZADO"].astype(int)
    master["TOTAL_REPORTADO"] = master[total_col].apply(redondear)
    master["ESTADO_FINAL"] = master[estado_col].astype(str).str.strip().str.upper()
    return master


def validar_completitud(
    master: pd.DataFrame, montos_origen: pd.DataFrame, hallazgos: list[dict[str, Any]], log: list[str]
) -> None:
    """Valida la existencia de registros maestros que no tienen origen asociado.

    Args:
        master: DataFrame del reporte maestro con IDs normalizados.
        montos_origen: DataFrame de montos consolidados por ID.
        hallazgos: Lista donde se agregan los hallazgos de validación.
        log: Lista de mensajes de log acumulados.
    """
    imprimir_y_registrar(log, "VALIDACIÓN 1 - COMPLETITUD")

    ids_origen = set(montos_origen["ID_NORMALIZADO"])
    ids_master = set(master["ID_NORMALIZADO"])
    ids_huerfanos = sorted(ids_master - ids_origen)

    if not ids_huerfanos:
        imprimir_y_registrar(log, "No existen registros huérfanos en Master_Report.xlsx")
        return

    imprimir_y_registrar(log, "Se encontraron registros huérfanos")
    for valor in ids_huerfanos:
        detalle = f"ID {valor} no existe en las fuentes de origen"
        imprimir_y_registrar(log, detalle)
        hallazgos.append(
            {
                "validacion": "COMPLETITUD",
                "id": int(valor),
                "tipo_fallo": "Registro huérfano",
                "detalles": "ID no existe en las fuentes de origen",
            }
        )


def validar_exactitud_montos(
    master: pd.DataFrame, montos_origen: pd.DataFrame, hallazgos: list[dict[str, Any]], log: list[str]
) -> None:
    """Valida que el total reportado en el maestro coincida con la suma de las fuentes.

    El nombre `validar_exactitud_montos` describe la intención de la función:
    - validar: ejecutar una comprobación de calidad de datos
    - exactitud: asegurar que el valor sea correcto frente a un origen de verdad
    - montos: aplicar esta comprobación sobre los totales reportados

    Args:
        master: DataFrame del reporte maestro con totales y IDs normalizados.
        montos_origen: DataFrame de montos consolidados por ID de las fuentes.
        hallazgos: Lista donde se agregan los hallazgos de validación.
        log: Lista de mensajes de log acumulados.
    """
    imprimir_y_registrar(log, "\nVALIDACIÓN 2 - EXACTITUD DE MONTOS")

    # Combina los montos del reporte maestro con los montos acumulados de origen
    master_merge = master.merge(
        montos_origen,
        on="ID_NORMALIZADO",
        how="left",
        suffixes=("_MASTER", "_ORIGEN"),
    )

    fallos_montos: list[dict[str, Any]] = []
    for _, fila in master_merge.iterrows():
        monto_master = fila["TOTAL_REPORTADO"]
        monto_origen = fila["MONTO_ORIGEN"]

        # Si el registro maestro no tiene monto asociado en las fuentes de origen,
        # se considera un fallo de exactitud porque la suma de origen está incompleta.
        if pd.isna(monto_origen):
            fallos_montos.append(
                {
                    "ID": int(fila["ID_NORMALIZADO"]),
                    "MASTER": monto_master,
                    "ORIGEN": None,
                    "MOTIVO": "ID ausente en fuentes de origen",
                }
            )
            hallazgos.append(
                {
                    "validacion": "EXACTITUD_MONTOS",
                    "id": int(fila["ID_NORMALIZADO"]),
                    "tipo_fallo": "ID ausente en origen",
                    "monto_master": float(monto_master),
                    "monto_origen": None,
                    "diferencia": float(monto_master),
                }
            )
            continue

        # Si el monto maestro difiere del monto de origen, se registra la desviación.
        if monto_master != monto_origen:
            diferencia = abs(monto_master - monto_origen)
            fallos_montos.append(
                {
                    "ID": int(fila["ID_NORMALIZADO"]),
                    "MASTER": monto_master,
                    "ORIGEN": monto_origen,
                    "MOTIVO": "Diferencia de monto",
                }
            )
            hallazgos.append(
                {
                    "validacion": "EXACTITUD_MONTOS",
                    "id": int(fila["ID_NORMALIZADO"]),
                    "tipo_fallo": "Diferencia de monto",
                    "monto_master": float(monto_master),
                    "monto_origen": float(monto_origen),
                    "diferencia": float(diferencia),
                }
            )

    if not fallos_montos:
        imprimir_y_registrar(
            log, "Los totales reportados coinciden con la suma de las fuentes de origen"
        )
        return

    imprimir_y_registrar(log, "Se encontraron inconsistencias de montos")
    for error in fallos_montos:
        origen_text = "N/A" if error["ORIGEN"] is None else f"{error['ORIGEN']:.2f}"
        detalle = (
            f"ID {error['ID']}: MASTER={error['MASTER']:.2f} | ORIGEN={origen_text} -> {error['MOTIVO']}"
        )
        imprimir_y_registrar(log, detalle)


def validar_regla_normativa(
    df_origen: pd.DataFrame, master: pd.DataFrame, hallazgos: list[dict[str, Any]], log: list[str]
) -> None:
    """Valida las reglas específicas para registros con tipo_norma A1.

    Esta función comprueba que los registros A1 presentes en las fuentes de origen
    existan en el maestro y que su estado final sea APROBADO.

    Args:
        df_origen: DataFrame consolidado de las fuentes de origen.
        master: DataFrame del reporte maestro con estados normalizados.
        hallazgos: Lista donde se agregan los hallazgos de validación.
        log: Lista de mensajes de log acumulados.
    """
    imprimir_y_registrar(log, "\nVALIDACIÓN 3 - REGLA NORMATIVA")

    registros_a1 = df_origen[df_origen["TIPO_NORMA"] == "A1"]["ID_NORMALIZADO"].unique()
    fallos_norma: list[dict[str, Any]] = []

    for registro in sorted(registros_a1):
        fila_master = master[master["ID_NORMALIZADO"] == registro]
        if fila_master.empty:
            fallos_norma.append(
                {
                    "ID": int(registro),
                    "ESTADO": None,
                    "MOTIVO": "ID con tipo_norma A1 no existe en Master_Report.xlsx",
                }
            )
            hallazgos.append(
                {
                    "validacion": "REGLA_NORMATIVA",
                    "id": int(registro),
                    "tipo_fallo": "Registro A1 ausente en reporte",
                    "tipo_norma": "A1",
                    "estado_esperado": "APROBADO",
                    "estado_actual": None,
                }
            )
            continue

        estado = fila_master.iloc[0]["ESTADO_FINAL"]
        if estado != "APROBADO":
            fallos_norma.append(
                {
                    "ID": int(registro),
                    "ESTADO": estado,
                    "MOTIVO": "Estado incorrecto para norma A1",
                }
            )
            hallazgos.append(
                {
                    "validacion": "REGLA_NORMATIVA",
                    "id": int(registro),
                    "tipo_fallo": "Estado incorrecto para norma A1",
                    "tipo_norma": "A1",
                    "estado_esperado": "APROBADO",
                    "estado_actual": estado,
                }
            )

    if not fallos_norma:
        imprimir_y_registrar(log, "Todas las reglas normativas se cumplen para los registros A1")
        return

    imprimir_y_registrar(log, "Se encontraron incumplimientos normativos")
    for error in fallos_norma:
        estado_text = error["ESTADO"] if error["ESTADO"] is not None else "NO ENCONTRADO"
        detalle = f"ID {error['ID']}: estado='{estado_text}' -> {error['MOTIVO']}"
        imprimir_y_registrar(log, detalle)


def main() -> None:
    """Ejecuta el flujo completo de validación de datos y genera los hallazgos.

    Esta función orquesta la carga de datos, la preparación del maestro,
    la ejecución de las validaciones y el registro de los resultados.
    """
    log: list[str] = ["INICIO VALIDACIONES QA"]
    hallazgos: list[dict[str, Any]] = []

    print("\n==============================")
    print("INICIO VALIDACIONES QA")
    print("==============================\n")

    try:
        df_origen = cargar_datos_origen()
    except FileNotFoundError as exc:
        mensaje = f"ERROR: No se encontró el archivo de origen: {exc.filename}"
        imprimir_y_registrar(log, mensaje)
        escribir_log(LOG_FILE, log)
        return
    except Exception as exc:
        mensaje = f"ERROR al cargar fuentes de origen: {exc}"
        imprimir_y_registrar(log, mensaje)
        escribir_log(LOG_FILE, log)
        return

    montos_origen = consolidar_montos_origen(df_origen)

    try:
        master = preparar_master(cargar_master(MASTER_FILE))
    except FileNotFoundError as exc:
        mensaje = f"ERROR: No se encontró el archivo '{MASTER_FILE}'. Verifique la ruta y el nombre."
        imprimir_y_registrar(log, mensaje)
        escribir_log(LOG_FILE, log)
        return
    except Exception as exc:
        mensaje = f"ERROR al cargar Master_Report.xlsx: {exc}"
        imprimir_y_registrar(log, mensaje)
        escribir_log(LOG_FILE, log)
        return

    try:
        validar_completitud(master, montos_origen, hallazgos, log)
        validar_exactitud_montos(master, montos_origen, hallazgos, log)
        validar_regla_normativa(df_origen, master, hallazgos, log)
    except Exception as exc:
        imprimir_y_registrar(log, f"ERROR en validación: {exc}")
        escribir_log(LOG_FILE, log)
        return

    imprimir_y_registrar(log, "\nFIN VALIDACIONES QA")
    escribir_log(LOG_FILE, log)
    print("El log de hallazgos se guardó en hallazgos.log")

    if hallazgos:
        escribir_hallazgos_csv(CSV_OUTPUT_FILE, hallazgos)
        print("Los hallazgos se guardaron en hallazgos.csv")
        escribir_hallazgos_json(JSON_OUTPUT_FILE, hallazgos)
        print("Los hallazgos se guardaron en hallazgos.json")
    else:
        print("No se encontraron hallazgos durante la validación")


if __name__ == "__main__":
    main()
