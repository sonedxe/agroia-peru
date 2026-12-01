# Manual de instalación — AgroIA Perú

Tiempo estimado: 10 a 15 minutos (la mayor parte es la descarga de dependencias).

## 1. Requisitos

| Necesitas | Versión | Cómo comprobarlo |
|---|---|---|
| Python | **3.12 o superior** (numpy y scipy no instalan en 3.11) | Linux/macOS: `python3 --version` · Windows: `py --version` |
| Node.js | **20.19+ o 22.12+** (lo pide Vite) | `node --version` |
| Git | cualquiera | `git --version` |
| Internet | solo para instalar | — |

No hace falta GPU. Ocupa unos 2 GB en disco con las dependencias.

**Si usas Windows** y te falta algo, instálalo desde su página oficial:
[python.org](https://www.python.org/downloads/) (en el instalador marca **"Add python.exe to PATH"**),
[nodejs.org](https://nodejs.org/) (versión LTS) y [git-scm.com](https://git-scm.com/download/win).

## 2. Descargar el proyecto

```bash
git clone https://github.com/sonedxe/agroia-peru.git
cd agroia-peru
git checkout feat/datos-reales   # versión con datos reales (mientras no esté en main)
```

## 3. Instalar y arrancar en Linux o macOS

### Opción rápida

```bash
bash start.sh
```

Crea el entorno, instala todo, genera el único modelo que falta y levanta la app.
Cuando veas `Local: http://localhost:5173/`, ya está.

### Paso a paso

**1. Entorno de Python e instalación** (una sola vez)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**2. Generar el modelo de cultivos** (una sola vez, ~1 minuto)

```bash
python scripts/train_cultivo.py
```

Los demás modelos y todos los datos reales ya vienen en el repositorio.

**3. Arrancar** (dos terminales, cada vez que quieras usar la app)

```bash
# Terminal 1 — servidor (con el entorno activado)
uvicorn backend.main:app --port 8000

# Terminal 2 — pantalla
cd frontend
npm install        # solo la primera vez
npm run dev
```

Abre **http://localhost:5173** en el navegador.

## 4. Instalar y arrancar en Windows

`start.sh` no funciona en Windows: sigue estos pasos en **PowerShell** (menú Inicio → "PowerShell"),
dentro de la carpeta `agroia-peru`.

**1. Entorno de Python e instalación** (una sola vez)

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Si PowerShell responde que **"la ejecución de scripts está deshabilitada"**, ejecuta una vez
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, responde **S** y vuelve a activar el entorno.

**2. Generar el modelo de cultivos** (una sola vez, ~1 minuto)

```powershell
python scripts\train_cultivo.py
```

**3. Arrancar** (dos ventanas de PowerShell, cada vez que quieras usar la app)

```powershell
# Ventana 1 — servidor
.venv\Scripts\Activate.ps1
uvicorn backend.main:app --port 8000

# Ventana 2 — pantalla
cd frontend
npm install        # solo la primera vez
npm run dev
```

Abre **http://localhost:5173** en el navegador.

## 5. Comprobar que funciona

1. La página de inicio muestra tres cifras (88%, 12% y 49%), no guiones.
2. En **Cultivo**, pulsa *Ver mi recomendación*: debe responder un cultivo para Puno.
3. Prueba automática del servidor (con el entorno activado y el servidor encendido):

   ```bash
   python scripts/smoke.py      # Windows: python scripts\smoke.py · debe terminar en "14/14 en verde"
   ```

Para probar el módulo de hojas puedes usar las fotos de `tests/e2e/fixtures/`.

## 6. Problemas comunes

| Lo que ves | Qué hacer |
|---|---|
| `pip` falla instalando numpy o scipy | Tu Python es anterior a 3.12: instala 3.12 o superior y crea el entorno de nuevo |
| `ModuleNotFoundError` | No activaste el entorno: `source .venv/bin/activate` (Windows: `.venv\Scripts\Activate.ps1`) |
| Windows: `python` o `py` "no se reconoce como un comando" | Reinstala Python marcando **"Add python.exe to PATH"** y abre una ventana nueva de PowerShell |
| Windows: "la ejecución de scripts está deshabilitada" | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` (una sola vez) |
| La app dice **"No hay conexión con el servidor"** | El servidor (terminal o ventana 1) no está encendido o falló al arrancar: revisa esa terminal |
| La página de inicio muestra guiones (—) | Igual que arriba: el servidor no responde |
| `Address already in use` / puerto ocupado | Cierra lo que use el puerto 8000 o 5173. La app necesita exactamente esos puertos |
| `npm: command not found` o error de Vite al arrancar | Instala Node.js 20.19+ o 22.12+ |
| Cultivo muestra "Modelo de cultivo no entrenado" | Falta el paso 2: `python scripts/train_cultivo.py` |

## 7. Opcional: volver a descargar datos o reentrenar

Solo si quieres reproducir todo desde cero (necesita internet y más tiempo):

```bash
python scripts/descargar_precios.py        # precios MIDAGRI (SISAP), ~4 min
python scripts/descargar_enso.py           # índice El Niño (NOAA)
python scripts/descargar_cultivo_peru.py   # INEI ENA + WorldClim, ~240 MB
python scripts/descargar_resumenes.py      # artículos de SciELO Perú
python scripts/train_precios.py            # varios minutos
python scripts/train_grupos.py
python scripts/train_hojas.py              # baja PlantVillage y PlantDoc, ~10 min
python scripts/evaluar_resumen.py
```
