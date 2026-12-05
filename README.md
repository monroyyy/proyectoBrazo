# 🤖 Brazo Robótico Clasificador de Cubos por Color

[![CI](https://github.com/monroyyy/proyectoBrazo/actions/workflows/ci.yml/badge.svg)](https://github.com/monroyyy/proyectoBrazo/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
![Hardware](https://img.shields.io/badge/Hardware-ESP32%20%2B%20PCA9685-green)
[![YouTube Demo](https://img.shields.io/badge/Demo-YouTube%20Shorts-red?logo=youtube)](https://www.youtube.com/shorts/jE9sJzgjoHE)

Proyecto de visión artificial y robótica que permite **detectar cubos de colores sobre un tablero 3×3 y clasificarlos automáticamente en cajas** usando un brazo robótico de 5 grados de libertad (5 GDL) controlado por un **ESP32**.

El movimiento del brazo funciona mediante **cinemática directa con poses pregrabadas en formato JSON**: en lugar de calcular ecuaciones inversas en tiempo real, cada posición del tablero y cada caja de destino tiene su propia secuencia de ángulos grabada paso a paso.

📺 **Video de funcionamiento:** [Ver demo en YouTube Shorts](https://www.youtube.com/shorts/jE9sJzgjoHE)

---

## ✨ ¿Qué puede hacer este proyecto?

* **Detectar cubos de colores en vivo** con OpenCV en espacio de color **HSV** (`red`, `green`, `blue`, `yellow`, `purple`, `orange`, `pink`).
* **Ubicar el cubo en una matriz 3×3** (`(1,1)` hasta `(3,3)`) dibujada sobre la imagen de la cámara.
* **Recoger y clasificar automáticamente** cada cubo según su color hacia una de 4 cajas (`cuboRojo`, `cuboVerde`, `cuboAzul` o `cuboOtros`) y regresar a la posición `Home`.
* **Grabar y editar movimientos paso a paso** desde una interfaz gráfica con sliders para cada servo y exportarlos a archivos `.json`.
* **Calibrar los rangos de color HSV** en tiempo real para adaptarse a distinta iluminación o cámaras.

---

## 🔄 Diagrama de Flujo

```mermaid
flowchart TD
    A["Inicio: mainApp.py"] --> B["Conectar ESP32 por Serial (115200 baud)"]
    B --> C["Enviar brazo a posición Home"]
    C --> D["Leer cámara en vivo (BGR -> HSV) y dibujar matriz 3x3"]
    D --> E["Presionar CAPTURAR"]
    E --> F{"¿Se detectó exactamente 1 cubo?"}
    F -- "No (0 o varios)" --> G["Mostrar aviso y esperar nueva captura"]
    G --> D
    F -- "Sí" --> H["Identificar (color, fila, columna)"]
    H --> I["Presionar COMENZAR (Espacio)"]
    I --> J["1. Aproximación: recogerMas.json"]
    J --> K["2. Tomar cubo: tomar{fila}{col}.json"]
    K --> L{"3. Clasificar color"}
    L -- "red" --> M1["cuboRojo.json"]
    L -- "green" --> M2["cuboVerde.json"]
    L -- "blue" --> M3["cuboAzul.json"]
    L -- "yellow / purple / orange / pink" --> M4["cuboOtros.json"]
    M1 & M2 & M3 & M4 --> N["4. Regresar a Home: regresoHome.json"]
    N --> O["Ciclo finalizado (esperando nueva captura)"]
    O --> D
```

---

## 📸 Galería del Proyecto

| Brazo tomando un cubo del tablero 3×3 | Depositando el cubo en su caja |
| :---: | :---: |
| ![Brazo tomando cubo](docs/img/brazo_tomando_cubo.jpg) | ![Brazo depositando cubo](docs/img/brazo_depositando_cubo.jpg) |

| Interfaz con detección en matriz 3×3 | Detección múltiple y salida de consola |
| :---: | :---: |
| ![GUI matriz azul](docs/img/gui_matriz_azul.jpg) | ![GUI matriz varios](docs/img/gui_matriz_varios.jpg) |

![Salida de consola](docs/img/consola_matriz.png)

---

## 🔧 Hardware y Electrónica

* **Microcontrolador:** ESP32 (comunicación serial por USB a `115200` baud).
* **Driver de Servos:** Módulo PWM I2C **PCA9685** (16 canales).
* **Alimentación:** Fuente conmutada de **5 V / 10 A** para alimentar los servomotores de forma estable.
* **Actuadores:** 5 servomotores (base, hombro, codo, muñeca y pinza) + estructura con brackets metálicos.
* **Cámara web USB** apuntando al tablero blanco 3×3.

| Piezas del brazo | Ensamble inicial | Electrónica (ESP32 + PCA9685 + 5V 10A) |
| :---: | :---: | :---: |
| ![Piezas](docs/img/piezas_brazo.jpg) | ![Ensamble](docs/img/ensamble_base.jpg) | ![Electrónica](docs/img/electronica_esp32_pca9685.jpg) |

---

## 📁 Estructura del Proyecto

```text
proyectoBrazo/
├── arm.py              # Módulo compartido: controlador serial RoboticArm (5 GDL) y límites de seguridad
├── vision.py           # Módulo compartido: rangos HSV unificados, detección de matriz 3x3 y cámara
├── mainApp.py          # Aplicación principal: cámara 3x3 + detección HSV + ejecución de rutinas JSON
├── controlBrazo.py     # Editor de movimientos: sliders para los 5 servos, grabación y exportación a JSON
├── calibrar.py         # Calibrador HSV con sliders para ajustar los rangos de color en vivo
├── main.py             # Script alternativo de detección de color con envío por WiFi (UDP al ESP32)
├── tests/              # Pruebas unitarias (JSONs de movimiento, RoboticArm y visión)
├── requirements.txt    # Dependencias de Python
├── LICENSE             # Licencia MIT
├── movimientos/        # Secuencias pregrabadas en JSON ([ángulos_5_servos, duración_seg])
│   ├── recogerMas.json # Posición inicial de aproximación antes de tomar el cubo
│   ├── tomar11.json ... tomar33.json  # Rutinas para recoger de cada celda de la matriz 3x3
│   ├── cuboRojo.json, cuboVerde.json, cuboAzul.json, cuboOtros.json  # Rutinas de depósito por color
│   ├── regresoHome.json # Regreso a la posición de descanso (Home)
│   └── modoEspera.json / posicionR.json
└── docs/img/           # Imágenes de documentación
```

---

## 🚀 Instalación y Uso

### 1. Instalar dependencias

Se recomienda usar Python 3.10 o superior:

```bash
pip install -r requirements.txt
```

### 2. Calibrar los colores (opcional según tu iluminación)

Si la luz de tu espacio cambia y no detecta bien algún cubo, ejecuta el calibrador HSV:

```bash
python calibrar.py
```

Ajusta los sliders (`Hue`, `Sat`, `Val` LOW/HIGH) hasta que en la máscara blanca de la derecha solo aparezca el cubo deseado.

| Calibrando rojo | Calibrando amarillo |
| :---: | :---: |
| ![Calibrador rojo](docs/img/calibrador_hsv_rojo.jpg) | ![Calibrador amarillo](docs/img/calibrador_hsv_amarillo.jpg) |

### 3. Crear o ajustar movimientos paso a paso

Para mover el brazo manualmente, probar ángulos y grabar nuevas secuencias JSON:

```bash
python controlBrazo.py
```

1. Selecciona el puerto COM del ESP32 y haz clic en **Conectar** (el brazo irá a su posición `Home`).
2. Mueve los 5 sliders hasta la pose deseada y ajusta la duración en milisegundos.
3. Haz clic en **GUARDAR POSICIÓN** por cada paso.
4. Usa **EXPORTAR POSICIONES** para guardar el archivo `.json` en `movimientos/`.

### 4. Ejecutar la clasificación automática

```bash
python mainApp.py
```

1. Conecta el puerto serial del ESP32.
2. Coloca un cubo en cualquiera de las 9 casillas de la cuadrícula.
3. Presiona **📸 CAPTURAR** para detectar color y posición `(fila, columna)`.
4. Presiona **▶ COMENZAR** (o la tecla `Espacio`) para que el brazo recoja el cubo y lo deposite en su caja correspondiente.

---

## ⚙️ Especificaciones y Consideraciones Técnicas

* **Grados de libertad y control:** Brazo de **5 GDL** controlado por **ESP32 + PCA9685**, alimentado con **5 V / 10 A**, mediante comunicación serial a `115200` baud e interpolación lineal suave a **`50 Hz`**.
* **Área de trabajo y clasificación:** Tablero en matriz **3×3** (9 posiciones), **7 rangos de color HSV** mapeados a **4 cajas de destino** (`cuboRojo`, `cuboVerde`, `cuboAzul` y `cuboOtros`), con **17 secuencias `.json`** pregrabadas en `movimientos/`.
* **Velocidad y tiempo de ciclo:** No es un valor fijo; depende directamente del número de pasos grabados en cada rutina y de la duración en segundos asignada a cada pose en el archivo `.json`.
* **Sensibilidad a la iluminación:** La detección por filtros **HSV** depende de las condiciones de luz del entorno. Con iluminación estable y calibración previa, la detección es consistente; si cambia el entorno o la luz, basta con recalibrar los umbrales usando `calibrar.py`.

