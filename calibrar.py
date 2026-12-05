import cv2
import numpy as np
import tkinter as tk
from tkinter import Scale, HORIZONTAL
from PIL import Image, ImageTk


# ------------------- CONFIGURACIÓN DE CÁMARA -------------------
cap = cv2.VideoCapture(1)
if not cap.isOpened():
    print("❗ Error: no se pudo abrir la cámara")


# ------------------- TKINTER -------------------
ventana = tk.Tk()
ventana.title("Calibrador HSV para Cubos de Color")
ventana.geometry("1100x700")
ventana.configure(bg="#222222")


# ------------------- SLIDERS HSV -------------------
def crear_slider(texto, desde, hasta, inicio):
    label = tk.Label(ventana, text=texto, fg="white", bg="#222222", font=("Arial", 12))
    label.pack()
    slider = Scale(ventana, from_=desde, to=hasta, orient=HORIZONTAL,
                   length=400, bg="#333333", fg="white", troughcolor="#555555")
    slider.set(inicio)
    slider.pack()
    return slider


# Límites HSV inferiores
h_low = crear_slider("Hue LOW", 0, 179, 110)
s_low = crear_slider("Sat LOW", 0, 255, 40)
v_low = crear_slider("Val LOW", 0, 255, 40)

# Límites HSV superiores
h_high = crear_slider("Hue HIGH", 0, 179, 140)
s_high = crear_slider("Sat HIGH", 0, 255, 255)
v_high = crear_slider("Val HIGH", 0, 255, 255)


# ------------------- LABEL PARA VIDEO -------------------
video_label = tk.Label(ventana, bg="#222222")
video_label.pack(pady=10)


# ------------------- PROCESAMIENTO -------------------
def procesar():
    ret, frame = cap.read()
    if not ret:
        ventana.after(10, procesar)
        return

    frame = cv2.resize(frame, (700, 500))
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

    # Obtener valores de sliders
    lower = np.array([h_low.get(), s_low.get(), v_low.get()])
    upper = np.array([h_high.get(), s_high.get(), v_high.get()])

    # Crear máscara
    mask = cv2.inRange(hsv, lower, upper)
    mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)

    # Combinar: original + máscara lado a lado
    combinado = np.hstack((frame, mask_bgr))

    # Convertir a Tkinter
    img_rgb = cv2.cvtColor(combinado, cv2.COLOR_BGR2RGB)
    img_pil = Image.fromarray(img_rgb)
    img_tk = ImageTk.PhotoImage(img_pil)

    video_label.imgtk = img_tk
    video_label.configure(image=img_tk)

    ventana.after(10, procesar)


procesar()
ventana.mainloop()
cap.release()
