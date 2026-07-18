# Publicación y actualización del repositorio en GitHub

Guía de referencia rápida: cómo se publicó este repositorio y cómo subir cambios nuevos cuando los haya.

## 1. Publicación inicial (ya realizada — para referencia)

```powershell
# 1. Configurar tu identidad en Git (una sola vez por máquina)
git config --global user.name "Tu Nombre"
git config --global user.email "tu-correo@ejemplo.com"

# 2. Entrar a la carpeta del proyecto e inicializar el repo
cd "ruta\a\tu\carpeta"
git init

# 3. Preparar y revisar qué se va a subir (¡importante revisar antes de confirmar!)
git add .
git status

# 4. Primer commit
git commit -m "Version inicial publica"

# 5. Conectar con el repositorio remoto en GitHub
git remote add origin https://github.com/jctolkien/TFM_multi-cloud-deid-evaluation.git
git branch -M main

# 6. Subir por primera vez
git push -u origin main
```

El `-u` del paso 6 solo se necesita **una vez**: deja el enlace guardado entre la rama local `main` y `origin/main`, así que de ahí en adelante basta con `git push` a secas.

## 2. Cómo actualizar el repo cuando tengas cambios locales

Ciclo a repetir cada vez que quieras subir cambios nuevos:

```powershell
cd "ruta\a\tu\carpeta"

# Paso 0 — Como el repo es compartido entre los tres autores, trae primero
# cualquier cambio que ellos hayan subido, ANTES de empezar a editar:
git pull origin main
```

```powershell
# Paso 1 — Haz tus cambios normalmente: edita código, documentación, agrega archivos, etc.
```

```powershell
# Paso 2 — Revisa qué cambió antes de decidir qué subir
git status
git diff              # ver el contenido exacto de los cambios (opcional pero recomendable)
```

```powershell
# Paso 3 — Prepara los cambios (staging)
git add .                          # agrega todo lo modificado/nuevo
# o, más selectivo:
git add ruta/al/archivo.py         # agrega solo un archivo específico

git status                          # vuelve a revisar qué quedó listo para el commit
```

```powershell
# Paso 4 — Confirma el commit con un mensaje que describa QUÉ cambió y POR QUÉ
git commit -m "Corrige bug en build_comparativa_real.py y actualiza baseline_scores"
```

```powershell
# Paso 5 — Sube los cambios a GitHub
git push
```

### Si el `push` es rechazado

Esto pasa si alguien más (un coautor, o tú desde otra máquina) subió cambios que tú no tienes localmente:

```powershell
git pull origin main       # trae e integra los cambios remotos con los tuyos
# Si no hay conflictos, Git hace el merge automáticamente
git push                    # ahora sí debería funcionar
```

Si Git marca un **conflicto** (el mismo archivo fue editado de dos formas distintas), te mostrará el archivo con marcas `<<<<<<<`, `=======`, `>>>>>>>` — edítalo a mano para dejar la versión correcta, luego:

```powershell
git add archivo-con-conflicto.md
git commit -m "Resuelve conflicto de merge"
git push
```

### Recordatorios rápidos

| Situación | Comando |
|---|---|
| Ver qué archivos cambiaron | `git status` |
| Ver el contenido exacto del cambio | `git diff` |
| Ver historial de commits | `git log --oneline` |
| Deshacer cambios de un archivo (antes de `add`) | `git checkout -- archivo` |
| Sacar un archivo del staging (después de `add`, antes de `commit`) | `git restore --staged archivo` |

**Hábito a mantener:** siempre corre `git status` (y `git diff` si algo da duda) antes de cada `commit`, para confirmar que no se cuela algo indebido — como pasó con `credenciales.py`, que por eso vive en `.gitignore` y nunca aparece en `git status`.
