import cv2
import numpy as np
import tkinter as tk
from PIL import Image, ImageTk
import socket

# --- Configuración red ESP32 ---
ESP32_IP = "192.168.4.1"   # IP del ESP32 (modo AP)
ESP32_PORT = 8266

def enviar_datos_wifi(colores_detectados):
    """
    Envía la lista de colores detectados al ESP32.
    Formato enviado: "red,blue,orange"
    """
    try:
        if not colores_detectados:
            mensaje = "ninguno"
        else:
            mensaje = ",".join(colores_detectados)
            
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(mensaje.encode(), (ESP32_IP, ESP32_PORT))
        print(f"📡 Enviado al ESP32: {mensaje}")
    except Exception as e:
        print(f"Error al enviar datos: {e}")


# --- RANGOS HSV ACTUALIZADOS ---
# Se han aplicado los valores exactos solicitados
color_ranges = {
    "red":    ([135, 200, 103], [179, 255, 255]), # Rojo modificado (rango único)
    "orange": ([0, 240, 94],    [8, 255, 255]),   # Nuevo: Naranja
    "pink":   ([105, 130, 80], [155, 255, 255]), # Nuevo: Rosa
    "yellow": ([10, 225, 175],  [20, 255, 255]),
    "green":  ([25, 100, 50],   [85, 255, 255]),
    "blue":   ([90, 90, 111],   [110, 255, 255]),
    "purple": ([110, 80, 70],   [125, 255, 255])
}


# --- Colores BGR (para dibujar en pantalla) ---
bgr_colors = {
    "red":    (0, 0, 255),
    "orange": (0, 165, 255),   # BGR para naranja
    "pink":   (180, 105, 255), # BGR para rosa
    "yellow": (0, 255, 255),
    "green":  (0, 255, 0),
    "blue":   (255, 0, 0),
    "purple": (255, 0, 255)
}

# --- Variables globales ---
detected_colors_list = [] # Lista simple de colores
capturar = False


def procesar_frame():
    """Procesa un frame detectando colores sin lógica de matriz 3x3."""
    global capturar, detected_colors_list

    ret, frame = cap.read()
    if not ret:
        return

    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    
    # Se eliminó el dibujo de líneas (la cuadrícula 3x3)
    
    detected_colors_list = []

    # --- Detección de colores ---
    # Iteramos sobre todos los colores definidos
    for name, (lower_val, upper_val) in color_ranges.items():
        lower = np.array(lower_val)
        upper = np.array(upper_val)
        
        mask = cv2.inRange(hsv, lower, upper)

        # Filtrado de ruido
        mask = cv2.erode(mask, None, iterations=2)
        mask = cv2.dilate(mask, None, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        for cnt in contours:
            area = cv2.contourArea(cnt)
            if area > 800: # Filtro de tamaño mínimo
                x, y, w, h = cv2.boundingRect(cnt)
                
                # Guardamos el color detectado en la lista
                detected_colors_list.append(name)
                
                # Dibujamos el rectángulo y nombre
                cv2.rectangle(frame, (x, y), (x + w, y + h), bgr_colors[name], 3)
                cv2.putText(frame, name, (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, bgr_colors[name], 2)

    # --- Captura de datos ---
    if capturar:
        print("\n📸 Captura realizada:")
        if not detected_colors_list:
            print("No se detectaron colores.")
        else:
            for color in detected_colors_list:
                print(f"- Detectado: {color}")
        
        print("-" * 40)
        enviar_datos_wifi(detected_colors_list)
        capturar = False

    # --- Mostrar en Tkinter ---
    frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(frame_rgb)
    imgtk = ImageTk.PhotoImage(image=img)
    video_label.imgtk = imgtk
    video_label.configure(image=imgtk)

    ventana.after(30, procesar_frame)


def boton_capturar():
    global capturar
    capturar = True


# --- Interfaz Tkinter ---
ventana = tk.Tk()
ventana.title("Detección de Colores (Sin Matriz)")
ventana.geometry("900x700")
ventana.configure(bg="#f0f0f0")

video_label = tk.Label(ventana)
video_label.pack(pady=10)

btn = tk.Button(ventana, text="📸 Capturar", font=("Arial", 14),
                bg="#0078D7", fg="white", padx=20, pady=10,
                command=boton_capturar)
btn.pack(pady=15)

# --- Cámara ---
cap = cv2.VideoCapture(1) # Asegúrate que el índice sea el correcto (0 o 1)
if not cap.isOpened():
    print("Error: No se pudo abrir la cámara.")
else:
    procesar_frame()

ventana.mainloop()
cap.release()