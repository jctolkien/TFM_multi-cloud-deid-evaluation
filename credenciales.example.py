"""
Plantilla de credenciales de acceso a los servicios cloud de desidentificacion.

Copia este archivo como `credenciales.py` (en la raiz del proyecto) y sustituye
los valores de ejemplo por tus propias claves. `credenciales.py` esta excluido
en `.gitignore`: nunca lo subas a un repositorio publico.

Solo son obligatorias las credenciales del servicio que vayas a usar
(puedes dejar los otros dos bloques con los valores de ejemplo si no los usas).
"""

# -- Azure AI Language --------------------------------------------------------
AZURE_ENDPOINT = "https://<tu-recurso>.cognitiveservices.azure.com/"
AZURE_KEY      = "<tu-clave-de-azure>"

# -- AWS Comprehend ------------------------------------------------------------
AWS_ACCESS_KEY_ID     = "<tu-access-key-id>"
AWS_SECRET_ACCESS_KEY = "<tu-secret-access-key>"
AWS_REGION            = "us-east-1"

# -- Google Cloud DLP ----------------------------------------------------------
GOOGLE_PROJECT_ID              = "<tu-project-id>"
GOOGLE_APPLICATION_CREDENTIALS = r"<ruta-a-tu-service-account>.json"
