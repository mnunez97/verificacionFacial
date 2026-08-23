# FaceGuard 🔐👤 — Sistema de inicio de sesión seguro con verificación facial

FaceGuard es un proyecto educativo de **visión por computadora** que implementa un inicio de sesión mediante **verificación facial**. El usuario registra una fotografía de referencia y posteriormente puede autenticarse capturando una nueva imagen desde su webcam o subiendo una fotografía.

El backend está construido con **FastAPI** y la verificación biométrica se realiza con **DeepFace**, utilizando el modelo **Facenet512** para comparar rasgos faciales.

> Este proyecto corresponde al \*\*Proyecto 2: Sistema de inicio de sesión seguro con verificación facial\*\* de la actividad de visión por computadora.

\---

## 🎯 Objetivo

Construir una aplicación funcional que demuestre cómo la visión por computadora puede utilizarse como mecanismo de verificación biométrica para controlar el acceso a una sección protegida.

El flujo general es:

```text
\[ Usuario ]
     │
     ▼
\[ Captura facial ]
     │
     ▼
\[ Detección de rostro con OpenCV ]
     │
     ▼
\[ Extracción de rasgos con Facenet512 ]
     │
     ▼
\[ Comparación con DeepFace.verify() ]
     │
     ├── Coincidencia ──> \[ Token de sesión ] ──> \[ Área protegida ]
     │
     └── No coincide ───> \[ Acceso denegado ]
```

\---

## ✨ Funcionalidades

* Registro local de un usuario mediante una fotografía facial.
* Captura desde webcam directamente en el navegador.
* Opción alternativa para subir una fotografía.
* Verificación facial con `DeepFace.verify()`.
* Modelo facial `Facenet512` y distancia coseno.
* Validación de que exista exactamente un rostro en la imagen.
* Bloqueo temporal después de varios intentos fallidos.
* Creación de una sesión temporal mediante token aleatorio.
* Área protegida que solamente se desbloquea después de una verificación exitosa.
* Interfaz responsiva con estilo de dashboard de visión por computadora.

\---

## 📂 Estructura del repositorio

```text
faceguard\_project/
├── app/
│   ├── main.py
│   └── templates/
│       ├── index.html
│       └── style.css
├── data/
│   ├── users/
│   │   └── .gitkeep
│   ├── temp/
│   │   └── .gitkeep
│   └── users.json
├── .gitignore
├── LICENSE
├── README.md
├── requirements.txt
├── start.bat
└── start.sh
```

Las fotografías registradas y los datos locales de usuarios se excluyen de Git mediante `.gitignore`, por lo que cada persona que ejecute el proyecto debe registrar su propio rostro.

\---

## 🛠️ Requisitos

* Python 3.10 o 3.11 recomendado.
* Webcam opcional; también se puede subir una imagen.
* Conexión a internet en la primera ejecución para que DeepFace pueda descargar los pesos necesarios del modelo facial.

\---

## 🚀 Instalación en Windows

### Opción rápida

Desde PowerShell o CMD, dentro de la carpeta del proyecto:

```bat
start.bat
```

El script crea el entorno virtual, instala las dependencias y levanta el servidor.

### Instalación manual

```powershell
py -m venv .venv
.venv\\Scripts\\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Después abre:

```text
http://127.0.0.1:8000
```

\---

## 🚀 Instalación en macOS / Linux

```bash
chmod +x start.sh
./start.sh
```

O manualmente:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Después abre:

```text
http://127.0.0.1:8000
```

\---

## 🧪 Cómo probar el proyecto

1. Abre la aplicación en el navegador.
2. Escribe un nombre de usuario, por ejemplo `usuario\_demo`.
3. Activa la cámara o sube una fotografía donde aparezca un solo rostro.
4. Presiona **Registrar rostro**.
5. Captura o sube una segunda fotografía de la misma persona.
6. Presiona **Verificar e iniciar sesión**.
7. Si DeepFace determina que ambos rostros corresponden a la misma identidad, se mostrará **Acceso concedido** y se desbloqueará el área protegida.
8. Para comprobar el rechazo, prueba con una fotografía de otra persona.

También puedes revisar el estado del backend en:

```text
http://127.0.0.1:8000/api/health
```

\---

## 🧠 ¿Cómo funciona la verificación facial?

DeepFace no compara fotografías píxel por píxel. Primero un modelo neuronal transforma cada rostro en una representación numérica llamada **embedding**. Estos vectores contienen características relevantes de la identidad facial.

Después, FaceGuard utiliza una métrica de distancia para comparar los embeddings. Si la distancia calculada se encuentra dentro del umbral definido por el modelo, la identidad se considera verificada.

En este proyecto se utiliza:

* **Detector:** OpenCV
* **Modelo:** Facenet512
* **Métrica:** cosine
* **Framework:** DeepFace

\---

## 🔒 Medidas de seguridad incluidas

Aunque el proyecto es académico, se añadieron algunas medidas básicas:

* Los nombres de usuario tienen validación de formato.
* Se verifica que exista exactamente un rostro antes de guardar o comparar una imagen.
* Las imágenes de intento de inicio de sesión son temporales y se eliminan después del análisis.
* Después de 5 intentos fallidos para un usuario, el sistema aplica un bloqueo temporal de 60 segundos.
* Una autenticación exitosa genera un token aleatorio con una duración de 10 minutos.
* El endpoint protegido valida que el token exista y no haya expirado.
* Las imágenes faciales registradas no se incluyen en el repositorio Git.

\---

## ⚠️ Limitaciones

Este sistema es una demostración académica y **no debe utilizarse como sistema biométrico de producción**. Entre sus limitaciones se encuentran:

* No incluye detección de vida (*liveness detection*), por lo que una fotografía podría intentar engañar al sistema.
* Almacena localmente una imagen facial de referencia en lugar de utilizar infraestructura biométrica especializada.
* No cifra los datos biométricos almacenados.
* La precisión depende de iluminación, ángulo, cámara y calidad de la imagen.
* En un sistema real sería necesario implementar consentimiento, cifrado, políticas de privacidad, auditoría y un segundo factor de autenticación.

\---

## ⚡ Tecnologías utilizadas

* **Python** — lógica principal.
* **FastAPI** — servidor web y endpoints de autenticación.
* **DeepFace** — verificación facial.
* **Facenet512** — modelo neuronal para embeddings faciales.
* **OpenCV** — detección facial.
* **HTML5 / CSS3 / JavaScript** — interfaz, webcam y comunicación con la API.

\---



