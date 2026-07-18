"""
Utilidad de reintentos con backoff exponencial y jitter para los tres servicios cloud.

Uso en cada script:

    from retry_utils import con_reintento, es_reintentable_aws
    ...
    ents, truncado = con_reintento(
        lambda: llamar_comprehend(client, texto, doc_id),
        es_reintentable=es_reintentable_aws,
        etiqueta=doc_id,
    )
"""

import random
import sys
import time


# ---------------------------------------------------------------------------
# Núcleo: backoff exponencial con full jitter
# ---------------------------------------------------------------------------

MAX_INTENTOS_DEFAULT = 4    # 1 intento original + 3 reintentos
BASE_DEFAULT         = 1.0  # segundos base del primer reintento
CAP_DEFAULT          = 60.0 # máximo de espera por reintento (segundos)


def _espera_backoff(intento: int, base: float, cap: float) -> float:
    """
    Exponential backoff con full jitter.
    intento=0 → primera espera, intento=1 → segunda, etc.
    Fórmula: uniform(0, min(cap, base * 2^intento))
    """
    return random.uniform(0, min(cap, base * (2 ** intento)))


def con_reintento(
    llamada,
    *,
    es_reintentable,
    max_intentos: int = MAX_INTENTOS_DEFAULT,
    base: float      = BASE_DEFAULT,
    cap: float       = CAP_DEFAULT,
    etiqueta: str    = "",
):
    """
    Ejecuta `llamada()` con reintentos automáticos ante errores transitorios.

    Parámetros
    ----------
    llamada        : callable sin argumentos que hace la petición al servicio.
    es_reintentable: callable(exc) → bool — clasifica si el error admite reintento.
    max_intentos   : intentos totales (incluido el primero). Default: 4.
    base, cap      : parámetros del backoff exponencial (segundos).
    etiqueta       : prefijo para los mensajes de stderr (ej. ID del documento).

    Comportamiento
    --------------
    - Si la llamada tiene éxito: devuelve el resultado directamente.
    - Si falla con error reintentable y quedan intentos: espera y reintenta.
    - Si falla con error no reintentable o se agotan los intentos: relanza la excepción.

    Ejemplo de esperas (base=1, cap=60, full jitter):
        intento 1 → uniform(0, 2s)
        intento 2 → uniform(0, 4s)
        intento 3 → uniform(0, 8s)
    """
    prefijo = f"[{etiqueta}] " if etiqueta else ""

    for intento in range(max_intentos):
        try:
            return llamada()

        except Exception as exc:
            ultimo = intento == max_intentos - 1
            reintentable = es_reintentable(exc)

            if ultimo or not reintentable:
                # Sin más intentos o error definitivo → re-lanzar para que el
                # llamador lo capture y registre el documento como fallido.
                raise

            espera = _espera_backoff(intento, base, cap)
            print(
                f"  {prefijo}[REINTENTO {intento + 1}/{max_intentos - 1}] "
                f"{type(exc).__name__}: {_mensaje_corto(exc)} "
                f"— esperando {espera:.1f}s ...",
                file=sys.stderr,
            )
            time.sleep(espera)

    # No se llega aquí (el bucle relanza o retorna), pero satisface al type checker.
    raise RuntimeError("con_reintento: estado inesperado")


def _mensaje_corto(exc: Exception, max_chars: int = 120) -> str:
    msg = str(exc)
    return msg[:max_chars] + ("..." if len(msg) > max_chars else "")


# ---------------------------------------------------------------------------
# Clasificadores de errores por servicio
# ---------------------------------------------------------------------------

def es_reintentable_aws(exc: Exception) -> bool:
    """
    Errores de AWS Comprehend que admiten reintento:
    - ThrottlingException          → demasiadas peticiones (429)
    - ProvisionedThroughputExceededException → cuota superada
    - ServiceUnavailableException  → servicio temporalmente no disponible (503)
    - InternalServerError          → error interno de AWS (500)
    """
    try:
        from botocore.exceptions import ClientError, EndpointResolutionError
        if isinstance(exc, ClientError):
            code = exc.response.get("Error", {}).get("Code", "")
            return code in {
                "ThrottlingException",
                "ProvisionedThroughputExceededException",
                "ServiceUnavailableException",
                "InternalServerError",
            }
        # Problemas de red/DNS (transitorios)
        if isinstance(exc, (EndpointResolutionError, ConnectionError, TimeoutError)):
            return True
    except ImportError:
        pass
    return False


def es_reintentable_azure(exc: Exception) -> bool:
    """
    Errores de Azure AI Language que admiten reintento:
    - HttpResponseError con status 429 (Too Many Requests)
    - HttpResponseError con status 5xx (errores de servidor)
    - ServiceRequestError (problemas de red)
    """
    try:
        from azure.core.exceptions import HttpResponseError, ServiceRequestError
        if isinstance(exc, HttpResponseError):
            return exc.status_code in {429, 500, 502, 503, 504}
        if isinstance(exc, ServiceRequestError):
            return True
    except ImportError:
        pass
    # Errores de red genéricos
    if isinstance(exc, (ConnectionError, TimeoutError, OSError)):
        return True
    return False


def es_reintentable_google(exc: Exception) -> bool:
    """
    Errores de Google Cloud DLP que admiten reintento:
    - ResourceExhausted  → cuota superada (429)
    - ServiceUnavailable → servicio no disponible (503)
    - InternalServerError → error interno de Google (500)
    - DeadlineExceeded   → timeout de la petición
    """
    try:
        from google.api_core import exceptions as gexc
        return isinstance(exc, (
            gexc.ResourceExhausted,
            gexc.ServiceUnavailable,
            gexc.InternalServerError,
            gexc.DeadlineExceeded,
        ))
    except ImportError:
        pass
    if isinstance(exc, (ConnectionError, TimeoutError, OSError)):
        return True
    return False
