import socket
import tkinter as tk
import cv2
from PIL import Image, ImageTk

from vision import BGR_COLORS, get_color_ranges, open_camera

ESP32_IP = "192.168.4.1"
ESP32_PORT = 8266


def enviar_datos_wifi(colores_detectados):
    """Envía la lista de colores detectados al ESP32 por UDP."""
    try:
        mensaje = ",".join(colores_detectados) if colores_detectados else "ninguno"
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(mensaje.encode(), (ESP32_IP, ESP32_PORT))
        print(f"📡 Enviado al ESP32: {mensaje}")
    except Exception as e:
        print(f"Error al enviar datos: {e}")


class ColorDetectorUDPApp:
    """Interfaz simple de detección de colores con envío por UDP."""

    def __init__(self, root):
        self.root = root
        self.root.title("Detección de Colores (Sin Matriz)")
        self.root.geometry("900x700")
        self.root.configure(bg="#f0f0f0")

        self.detected_colors_list = []
        self.capturar = False
        self.cap = open_camera((1, 0))

        video_text = "" if self.cap else "Error: No se pudo abrir la cámara."
        self.video_label = tk.Label(self.root, text=video_text)
        self.video_label.pack(pady=10)

        self.btn = tk.Button(
            self.root,
            text="📸 Capturar",
            font=("Arial", 14),
            bg="#0078D7",
            fg="white",
            padx=20,
            pady=10,
            command=self.boton_capturar,
        )
        self.btn.pack(pady=15)

        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        if self.cap:
            self.procesar_frame()

    def boton_capturar(self):
        self.capturar = True

    def procesar_frame(self):
        if not self.cap:
            return
        ret, frame = self.cap.read()
        if not ret:
            self.root.after(30, self.procesar_frame)
            return

        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        self.detected_colors_list = []

        for name, bgr in BGR_COLORS.items():
            lower, upper = get_color_ranges(name)
            if lower is None:
                continue

            mask = cv2.inRange(hsv, lower, upper)
            mask = cv2.erode(mask, None, iterations=2)
            mask = cv2.dilate(mask, None, iterations=2)

            contours, _ = cv2.findContours(
                mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            for cnt in contours:
                if cv2.contourArea(cnt) > 800:
                    x, y, w, h = cv2.boundingRect(cnt)
                    self.detected_colors_list.append(name)
                    cv2.rectangle(frame, (x, y), (x + w, y + h), bgr, 3)
                    cv2.putText(
                        frame,
                        name,
                        (x, y - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.6,
                        bgr,
                        2,
                    )

        if self.capturar:
            print("\n📸 Captura realizada:")
            if not self.detected_colors_list:
                print("No se detectaron colores.")
            else:
                for color in self.detected_colors_list:
                    print(f"- Detectado: {color}")
            print("-" * 40)
            enviar_datos_wifi(self.detected_colors_list)
            self.capturar = False

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        imgtk = ImageTk.PhotoImage(image=Image.fromarray(frame_rgb))
        self.video_label.imgtk = imgtk
        self.video_label.configure(image=imgtk)

        self.root.after(30, self.procesar_frame)

    def on_closing(self):
        if self.cap and self.cap.isOpened():
            self.cap.release()
        self.root.destroy()


if __name__ == "__main__":
    ventana = tk.Tk()
    ColorDetectorUDPApp(ventana)
    ventana.mainloop()
