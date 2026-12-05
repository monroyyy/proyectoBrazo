import tkinter as tk
from tkinter import HORIZONTAL, Scale
import cv2
import numpy as np
from PIL import Image, ImageTk

from vision import open_camera


def crear_slider(parent, texto, desde, hasta, inicio):
    """Crea un slider horizontal etiquetado para ajustar un canal HSV."""
    label = tk.Label(parent, text=texto, fg="white", bg="#222222", font=("Arial", 12))
    label.pack()
    slider = Scale(
        parent,
        from_=desde,
        to=hasta,
        orient=HORIZONTAL,
        length=400,
        bg="#333333",
        fg="white",
        troughcolor="#555555",
    )
    slider.set(inicio)
    slider.pack()
    return slider


def main():
    cap = open_camera((1, 0))

    ventana = tk.Tk()
    ventana.title("Calibrador HSV para Cubos de Color")
    ventana.geometry("1100x700")
    ventana.configure(bg="#222222")

    h_low = crear_slider(ventana, "Hue LOW", 0, 179, 110)
    s_low = crear_slider(ventana, "Sat LOW", 0, 255, 40)
    v_low = crear_slider(ventana, "Val LOW", 0, 255, 40)

    h_high = crear_slider(ventana, "Hue HIGH", 0, 179, 140)
    s_high = crear_slider(ventana, "Sat HIGH", 0, 255, 255)
    v_high = crear_slider(ventana, "Val HIGH", 0, 255, 255)

    msg = "" if cap else "❗ Error: no se pudo abrir la cámara"
    video_label = tk.Label(ventana, text=msg, fg="white", bg="#222222")
    video_label.pack(pady=10)

    def procesar():
        if not cap:
            return
        ret, frame = cap.read()
        if not ret:
            ventana.after(30, procesar)
            return

        frame = cv2.resize(frame, (700, 500))
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        lower = np.array([h_low.get(), s_low.get(), v_low.get()])
        upper = np.array([h_high.get(), s_high.get(), v_high.get()])

        mask = cv2.inRange(hsv, lower, upper)
        mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        combinado = np.hstack((frame, mask_bgr))

        img_rgb = cv2.cvtColor(combinado, cv2.COLOR_BGR2RGB)
        img_tk = ImageTk.PhotoImage(Image.fromarray(img_rgb))
        video_label.imgtk = img_tk
        video_label.configure(image=img_tk)

        ventana.after(10, procesar)

    def on_closing():
        if cap and cap.isOpened():
            cap.release()
        ventana.destroy()

    ventana.protocol("WM_DELETE_WINDOW", on_closing)
    if cap:
        procesar()
    ventana.mainloop()


if __name__ == "__main__":
    main()
