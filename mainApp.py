import os
import threading
import time
import cv2
import customtkinter as ctk
from PIL import Image, ImageOps

from arm import RoboticArm, list_serial_ports
from vision import BGR_COLORS, get_color_ranges, get_matrix_pos, open_camera

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    """Interfaz principal: visión artificial en matriz 3x3 y clasificación automática."""

    def __init__(self):
        super().__init__()

        self.title("Control Brazo 5GDL - Visión Artificial")
        self.geometry("1100x750")

        self.brazo = RoboticArm()
        self.cap = open_camera((1, 0))

        self.detected_obj = None  # (color, fila, col)
        self.is_running = False
        self.temp_detection = []

        self.movimientos_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "movimientos"
        )
        self.json_files = {
            "home": "regresoHome.json",
            "recoger": "recogerMas.json",
            "cubo11": "tomar11.json",
            "cubo12": "tomar12.json",
            "cubo13": "tomar13.json",
            "cubo21": "tomar21.json",
            "cubo22": "tomar22.json",
            "cubo23": "tomar23.json",
            "cubo31": "tomar31.json",
            "cubo32": "tomar32.json",
            "cubo33": "tomar33.json",
            "cuboRojo": "cuboRojo.json",
            "cuboVerde": "cuboVerde.json",
            "cuboAzul": "cuboAzul.json",
            "cuboOtros": "cuboOtros.json",
        }

        # --- Layout Principal ---
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # PANEL IZQUIERDO: VIDEO
        self.frame_video = ctk.CTkFrame(self)
        self.frame_video.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")
        video_msg = "Cargando cámara..." if self.cap else "❌ No se detectó cámara"
        self.lbl_video = ctk.CTkLabel(self.frame_video, text=video_msg)
        self.lbl_video.pack(fill="both", expand=True, padx=5, pady=5)

        # PANEL DERECHO: CONTROLES
        self.frame_controls = ctk.CTkFrame(self, width=300)
        self.frame_controls.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")
        self.frame_controls.grid_propagate(False)

        ctk.CTkLabel(
            self.frame_controls, text="CONEXIÓN SERIAL", font=("Arial", 14, "bold")
        ).pack(pady=(20, 5))

        self.combo_ports = ctk.CTkComboBox(
            self.frame_controls, values=list_serial_ports("Sin puertos")
        )
        self.combo_ports.pack(pady=5, padx=20, fill="x")

        self.btn_refresh = ctk.CTkButton(
            self.frame_controls,
            text="↻ Refrescar",
            fg_color="#555",
            command=self.refresh_ports,
        )
        self.btn_refresh.pack(pady=5, padx=20, fill="x")

        self.btn_connect = ctk.CTkButton(
            self.frame_controls, text="Conectar", command=self.toggle_connection
        )
        self.btn_connect.pack(pady=10, padx=20, fill="x")

        ctk.CTkFrame(self.frame_controls, height=2, fg_color="gray").pack(
            fill="x", pady=20, padx=10
        )

        ctk.CTkLabel(
            self.frame_controls, text="VISIÓN Y CONTROL", font=("Arial", 14, "bold")
        ).pack(pady=5)

        self.lbl_info = ctk.CTkLabel(
            self.frame_controls,
            text="---",
            height=40,
            fg_color="#2b2b2b",
            corner_radius=6,
        )
        self.lbl_info.pack(pady=10, padx=10, fill="x")

        self.btn_capturar = ctk.CTkButton(
            self.frame_controls,
            text="📸 CAPTURAR",
            height=45,
            font=("Arial", 14, "bold"),
            command=self.accion_capturar,
        )
        self.btn_capturar.pack(pady=10, padx=20, fill="x")

        self.btn_comenzar = ctk.CTkButton(
            self.frame_controls,
            text="▶ COMENZAR (Espacio)",
            height=45,
            font=("Arial", 14, "bold"),
            fg_color="green",
            state="disabled",
            command=self.accion_comenzar,
        )
        self.btn_comenzar.pack(pady=10, padx=20, fill="x")

        self.btn_stop = ctk.CTkButton(
            self.frame_controls,
            text="⛔ DETENER",
            fg_color="#C0392B",
            command=self.accion_detener,
        )
        self.btn_stop.pack(pady=20, padx=20, fill="x", side="bottom")

        self.lbl_status = ctk.CTkLabel(
            self.frame_controls, text="Desconectado", text_color="gray"
        )
        self.lbl_status.pack(side="bottom", pady=5)

        self.bind("<space>", lambda e: self.accion_comenzar())
        if self.cap:
            self.update_video()

    def refresh_ports(self):
        ports = list_serial_ports("Sin puertos")
        self.combo_ports.configure(values=ports)
        self.combo_ports.set(ports[0])

    def toggle_connection(self):
        if self.brazo.is_connected():
            self.brazo.disconnect()
            self.btn_connect.configure(text="Conectar", fg_color="#3B8ED0")
            self.lbl_status.configure(text="Desconectado", text_color="gray")
        else:
            port = self.combo_ports.get()
            if not port or port == "Sin puertos":
                return
            ok, msg = self.brazo.connect(port)
            if ok:
                self.btn_connect.configure(text="Desconectar", fg_color="#C0392B")
                self.lbl_status.configure(text="Conectado", text_color="#2ECC71")
            else:
                self.lbl_status.configure(text="Error conexión", text_color="red")
                print(msg)

    def update_video(self):
        if not self.cap:
            return
        ret, frame = self.cap.read()
        if ret:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            h, w, _ = frame.shape

            sx, sy = int(w / 3), int(h / 3)
            for i in range(1, 3):
                cv2.line(frame, (sx * i, 0), (sx * i, h), (255, 255, 255), 2)
                cv2.line(frame, (0, sy * i), (w, sy * i), (255, 255, 255), 2)

            temp_list = []
            for name, bgr in BGR_COLORS.items():
                lower, upper = get_color_ranges(name)
                if lower is None:
                    continue

                mask = cv2.inRange(hsv, lower, upper)
                mask = cv2.dilate(mask, None, iterations=2)
                cnts, _ = cv2.findContours(
                    mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
                )

                for c in cnts:
                    if cv2.contourArea(c) > 800:
                        x, y, cw, ch = cv2.boundingRect(c)
                        row, col = get_matrix_pos(x, y, cw, ch, w, h)
                        temp_list.append((name, row, col))
                        cv2.rectangle(frame, (x, y), (x + cw, y + ch), bgr, 3)
                        cv2.putText(
                            frame,
                            f"{name.upper()} {row},{col}",
                            (x, y - 10),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.6,
                            bgr,
                            2,
                        )

            self.temp_detection = temp_list
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            widget_w = self.lbl_video.winfo_width()
            widget_h = self.lbl_video.winfo_height()
            if widget_w > 1 and widget_h > 1:
                img = ImageOps.contain(img, (widget_w, widget_h))
            ctk_img = ctk.CTkImage(img, size=img.size)
            self.lbl_video.configure(image=ctk_img, text="")

        self.after(30, self.update_video)

    def accion_capturar(self):
        if len(self.temp_detection) == 1:
            color, row, col = self.temp_detection[0]
            self.detected_obj = (color, row, col)
            self.lbl_info.configure(
                text=f"✅ {color.upper()} en {row},{col}", text_color="#2ECC71"
            )
            self.btn_comenzar.configure(state="normal")
        elif len(self.temp_detection) == 0:
            self.lbl_info.configure(text="❌ Nada detectado", text_color="#E74C3C")
            self.btn_comenzar.configure(state="disabled")
        else:
            self.lbl_info.configure(
                text="⚠️ Solo 1 cubo a la vez", text_color="#F1C40F"
            )
            self.btn_comenzar.configure(state="disabled")

    def accion_comenzar(self):
        if self.btn_comenzar.cget("state") == "disabled" or self.is_running:
            return
        if not self.brazo.is_connected():
            self.lbl_info.configure(text="⚠️ Conecta el Serial", text_color="orange")
            return
        if not self.detected_obj:
            return

        self.is_running = True
        self.btn_comenzar.configure(state="disabled")
        self.btn_capturar.configure(state="disabled")
        self.brazo.stop_event.clear()

        threading.Thread(target=self.rutina_movimiento, daemon=True).start()

    def accion_detener(self):
        self.brazo.stop_event.set()
        self.is_running = False
        self.detected_obj = None
        self.lbl_status.configure(text="⛔ Detenido por usuario")
        self.btn_comenzar.configure(state="disabled")
        self.btn_capturar.configure(state="normal")

    def rutina_movimiento(self):
        color, row, col = self.detected_obj
        key_pos = f"cubo{row}{col}"

        if color in ["red", "rojo"]:
            key_col = "cuboRojo"
        elif color in ["green", "verde"]:
            key_col = "cuboVerde"
        elif color in ["blue", "azul"]:
            key_col = "cuboAzul"
        else:
            key_col = "cuboOtros"

        secuencia_keys = ["recoger", key_pos, key_col, "home"]
        print(f"🚀 Iniciando secuencia: {secuencia_keys}")

        for key in secuencia_keys:
            if key not in self.json_files:
                print(f"❌ Error: La clave {key} no está en el diccionario")
                continue

            filename = self.json_files[key]
            self.lbl_status.after(
                0, self.lbl_status.configure, {"text": f"Ejecutando: {filename}"}
            )

            ok = self.brazo.run_json_file(self.movimientos_dir, filename)
            if not ok:
                self.lbl_status.after(
                    0, self.lbl_status.configure, {"text": f"❌ Fallo en {filename}"}
                )
                break
            time.sleep(0.5)

        self.lbl_status.after(
            0, self.lbl_status.configure, {"text": "✅ Ciclo Finalizado"}
        )
        self.lbl_info.after(
            0,
            self.lbl_info.configure,
            {"text": "Esperando nueva captura...", "text_color": "white"},
        )
        self.btn_comenzar.after(
            0, self.btn_comenzar.configure, {"state": "disabled"}
        )
        self.btn_capturar.after(
            0, self.btn_capturar.configure, {"state": "normal"}
        )
        self.detected_obj = None
        self.is_running = False

    def on_closing(self):
        self.brazo.stop_event.set()
        self.brazo.disconnect()
        if self.cap and self.cap.isOpened():
            self.cap.release()
        self.destroy()


if __name__ == "__main__":
    app = App()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
