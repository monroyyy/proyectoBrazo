import customtkinter as ctk
import cv2
from PIL import Image, ImageTk, ImageOps
import serial
import serial.tools.list_ports
import threading
import time
import json
import os
import numpy as np

# --- CONFIGURACIÓN GENERAL ---
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# =============================================================================
# 1. CLASE DE CONTROL DE HARDWARE (Backend)
# =============================================================================
class RoboticArm:
    NUM_SERVOS = 5 

    def __init__(self):
        self.ser = None
        self.num_servos = self.NUM_SERVOS
        
        # === LÍMITES DE SOFTWARE (GRADOS) ===
        self.angle_min =       [0,   0,   0,   0,   0]
        self.angle_max =       [180, 180, 180, 180, 180]
        
        # Posiciones HOME (Grados)
        self.home_pose =       [90,  0,   0,   135, 45] 
        
        # Verificación de seguridad
        for i in range(self.NUM_SERVOS):
            self.home_pose[i] = np.clip(self.home_pose[i], self.angle_min[i], self.angle_max[i])

        self.current_pose = list(self.home_pose)
        self.stop_event = threading.Event()

    def connect(self, port, baudrate=115200):
        if self.ser and self.ser.is_open:
            self.ser.close()
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
            time.sleep(2) 
            self.current_pose = list(self.home_pose)
            self.set_pose(self.current_pose) 
            return True, f"Conectado a {port}"
        except Exception as e:
            return False, f"Error: {e}"

    def disconnect(self):
        if self.ser and self.ser.is_open:
            self.ser.close()

    def set_servo_angle(self, index, angle):
        if not (self.ser and self.ser.is_open): return
        limit_min = self.angle_min[index]
        limit_max = self.angle_max[index]
        safe_angle = int(np.clip(angle, limit_min, limit_max))
        command = f"{index},{safe_angle}\n"
        try:
            self.ser.write(command.encode('utf-8'))
            self.current_pose[index] = safe_angle
        except Exception as e:
            print(f"Error escribiendo serial: {e}")

    def set_pose(self, pose_angles):
        if len(pose_angles) != self.num_servos: return
        for i, angle in enumerate(pose_angles):
            self.set_servo_angle(i, angle)
            time.sleep(0.01) 

    def move_to_pose_smooth(self, target_pose, duration_sec):
        if not (self.ser and self.ser.is_open): return
        steps = int(duration_sec * 50) 
        if steps < 1: steps = 1
        start_pose = np.array(self.current_pose)
        end_pose = np.array(target_pose)
        for i in range(self.num_servos):
            end_pose[i] = np.clip(end_pose[i], self.angle_min[i], self.angle_max[i])
        
        for i in range(steps + 1):
            if self.stop_event.is_set(): break
            progress = i / steps
            intermediate_pose = start_pose + progress * (end_pose - start_pose)
            for idx, angle in enumerate(intermediate_pose):
                self.set_servo_angle(idx, angle)
            time.sleep(duration_sec / steps)
        self.current_pose = list(end_pose)

    def run_json_file(self, folder, filename):
        path = os.path.join(folder, filename)
        try:
            with open(path, 'r') as f:
                sequence = json.load(f) 
        except Exception as e:
            print(f"❌ Error leyendo {filename}: {e}")
            return False

        print(f"📂 Ejecutando {filename}...")
        for step in sequence:
            if self.stop_event.is_set(): return False
            if isinstance(step, dict):
                pose = step["pose"]
                duration = step["duration"]
            elif isinstance(step, list):
                pose = step[0]
                duration = step[1]
            else:
                continue
            self.move_to_pose_smooth(pose, duration)
        return True


# =============================================================================
# 2. LÓGICA DE VISIÓN ARTIFICIAL
# =============================================================================
def get_color_ranges(name):
    if name == "red":
        return np.array([135, 200, 103]), np.array([179, 255, 255])
    elif name in ["orange", "naranja"]:
        return np.array([0, 240, 94]), np.array([8, 255, 255])
    elif name in ["pink", "rosa"]:
        return np.array([110, 130, 150]), np.array([165, 255, 255])
    elif name == "yellow":
        return np.array([10, 225, 175]), np.array([20, 255, 255])
    elif name == "green":
        return np.array([25, 100, 50]), np.array([85, 255, 255])
    elif name == "blue":
        return np.array([90, 90, 111]), np.array([110, 255, 255])
    elif name == "purple":
        return np.array([120, 80, 70]), np.array([125, 255, 255])
    return None, None

BGR_COLORS = {
    "red": (0, 0, 255), "orange": (0, 165, 255), "pink": (147, 20, 255),
    "yellow": (0, 255, 255), "green": (0, 255, 0), "blue": (255, 0, 0),
    "purple": (255, 0, 255)
}


# =============================================================================
# 3. INTERFAZ GRÁFICA (Frontend)
# =============================================================================
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Control Brazo 5GDL - Visión Artificial")
        self.geometry("1100x750")
        
        # --- Variables ---
        self.brazo = RoboticArm()
        self.cap = cv2.VideoCapture(1)
        if not self.cap.isOpened(): self.cap = cv2.VideoCapture(0)
        
        self.detected_obj = None # (color, fila, col)
        self.is_running = False
        self.temp_detection = []

        # ===================================================================
        # --- RUTAS DE ARCHIVOS ---
        # ===================================================================
        self.movimientos_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "movimientos")
        
        self.json_files = {
            "home": "regresoHome.json",
            "recoger": "recogerMas.json",
            
            # Matriz 3x3
            "cubo11": "tomar11.json", "cubo12": "tomar12.json", "cubo13": "tomar13.json",
            "cubo21": "tomar21.json", "cubo22": "tomar22.json", "cubo23": "tomar23.json",
            "cubo31": "tomar31.json", "cubo32": "tomar32.json", "cubo33": "tomar33.json",
            
            # Colores
            "cuboRojo": "cuboRojo.json",
            "cuboVerde": "cuboVerde.json",
            "cuboAzul": "cuboAzul.json",
            "cuboOtros": "cuboOtros.json"
        }
        # ===================================================================

        # --- Layout Principal ---
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # PANEL IZQUIERDO: VIDEO
        self.frame_video = ctk.CTkFrame(self)
        self.frame_video.grid(row=0, column=0, padx=15, pady=15, sticky="nsew")
        self.lbl_video = ctk.CTkLabel(self.frame_video, text="Cargando cámara...")
        self.lbl_video.pack(fill="both", expand=True, padx=5, pady=5)

        # PANEL DERECHO: CONTROLES
        self.frame_controls = ctk.CTkFrame(self, width=300)
        self.frame_controls.grid(row=0, column=1, padx=15, pady=15, sticky="nsew")
        self.frame_controls.grid_propagate(False)

        # --- Sección Conexión ---
        ctk.CTkLabel(self.frame_controls, text="CONEXIÓN SERIAL", font=("Arial", 14, "bold")).pack(pady=(20, 5))
        
        self.combo_ports = ctk.CTkComboBox(self.frame_controls, values=self.get_ports())
        self.combo_ports.pack(pady=5, padx=20, fill="x")
        
        self.btn_refresh = ctk.CTkButton(self.frame_controls, text="↻ Refrescar", 
                                         fg_color="#555", command=self.refresh_ports)
        self.btn_refresh.pack(pady=5, padx=20, fill="x")

        self.btn_connect = ctk.CTkButton(self.frame_controls, text="Conectar", 
                                         command=self.toggle_connection)
        self.btn_connect.pack(pady=10, padx=20, fill="x")

        ctk.CTkFrame(self.frame_controls, height=2, fg_color="gray").pack(fill="x", pady=20, padx=10)

        # --- Sección Operación ---
        ctk.CTkLabel(self.frame_controls, text="VISIÓN Y CONTROL", font=("Arial", 14, "bold")).pack(pady=5)

        self.lbl_info = ctk.CTkLabel(self.frame_controls, text="---", height=40, 
                                     fg_color="#2b2b2b", corner_radius=6)
        self.lbl_info.pack(pady=10, padx=10, fill="x")

        self.btn_capturar = ctk.CTkButton(self.frame_controls, text="📸 CAPTURAR", 
                                          height=45, font=("Arial", 14, "bold"),
                                          command=self.accion_capturar)
        self.btn_capturar.pack(pady=10, padx=20, fill="x")

        self.btn_comenzar = ctk.CTkButton(self.frame_controls, text="▶ COMENZAR (Espacio)", 
                                          height=45, font=("Arial", 14, "bold"),
                                          fg_color="green", state="disabled",
                                          command=self.accion_comenzar)
        self.btn_comenzar.pack(pady=10, padx=20, fill="x")
        
        self.btn_stop = ctk.CTkButton(self.frame_controls, text="⛔ DETENER", 
                                          fg_color="#C0392B", command=self.accion_detener)
        self.btn_stop.pack(pady=20, padx=20, fill="x", side="bottom")

        self.lbl_status = ctk.CTkLabel(self.frame_controls, text="Desconectado", text_color="gray")
        self.lbl_status.pack(side="bottom", pady=5)

        self.bind('<space>', lambda e: self.accion_comenzar())
        self.update_video()

    # --- Funciones de Serial ---
    def get_ports(self):
        ports = serial.tools.list_ports.comports()
        return [p.device for p in ports] if ports else ["Sin puertos"]

    def refresh_ports(self):
        self.combo_ports.configure(values=self.get_ports())
        self.combo_ports.set(self.get_ports()[0])

    def toggle_connection(self):
        if self.brazo.ser and self.brazo.ser.is_open:
            self.brazo.disconnect()
            self.btn_connect.configure(text="Conectar", fg_color="#3B8ED0")
            self.lbl_status.configure(text="Desconectado", text_color="gray")
        else:
            port = self.combo_ports.get()
            if port == "Sin puertos": return
            ok, msg = self.brazo.connect(port)
            if ok:
                self.btn_connect.configure(text="Desconectar", fg_color="#C0392B")
                self.lbl_status.configure(text="Conectado", text_color="#2ECC71")
            else:
                self.lbl_status.configure(text="Error conexión", text_color="red")
                print(msg)

    # --- Funciones de Visión ---
    def get_matrix_pos(self, x, y, w, h, width, height):
        cx, cy = x + w//2, y + h//2
        col = int(cx // (width/3)) + 1
        row = int(cy // (height/3)) + 1
        return row, col

    def update_video(self):
        ret, frame = self.cap.read()
        if ret:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            h, w, _ = frame.shape
            
            # Dibujar grilla
            sx, sy = int(w/3), int(h/3)
            for i in range(1, 3):
                cv2.line(frame, (sx*i, 0), (sx*i, h), (255, 255, 255), 2)
                cv2.line(frame, (0, sy*i), (w, sy*i), (255, 255, 255), 2)

            # Detección
            temp_list = []
            for name, bgr in BGR_COLORS.items():
                lower, upper = get_color_ranges(name)
                if lower is None: continue

                mask = cv2.inRange(hsv, lower, upper)
                mask = cv2.dilate(mask, None, iterations=2)
                cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
                
                for c in cnts:
                    if cv2.contourArea(c) > 800:
                        x, y, cw, ch = cv2.boundingRect(c)
                        row, col = self.get_matrix_pos(x, y, cw, ch, w, h)
                        if 1 <= row <= 3 and 1 <= col <= 3:
                            temp_list.append((name, row, col))
                            cv2.rectangle(frame, (x,y), (x+cw,y+ch), bgr, 3)
                            cv2.putText(frame, f"{name.upper()} {row},{col}", (x,y-10), 
                                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, bgr, 2)
            
            self.temp_detection = temp_list
            img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            widget_w = self.lbl_video.winfo_width()
            widget_h = self.lbl_video.winfo_height()
            if widget_w > 1 and widget_h > 1:
                img = ImageOps.contain(img, (widget_w, widget_h))
            ctk_img = ctk.CTkImage(img, size=img.size)
            self.lbl_video.configure(image=ctk_img, text="")
        
        self.after(30, self.update_video)

    # --- Lógica de Control ---
    def accion_capturar(self):
        if len(self.temp_detection) == 1:
            color, row, col = self.temp_detection[0]
            self.detected_obj = (color, row, col)
            self.lbl_info.configure(text=f"✅ {color.upper()} en {row},{col}", text_color="#2ECC71")
            self.btn_comenzar.configure(state="normal")
        elif len(self.temp_detection) == 0:
            self.lbl_info.configure(text="❌ Nada detectado", text_color="#E74C3C")
            self.btn_comenzar.configure(state="disabled")
        else:
            self.lbl_info.configure(text="⚠️ Solo 1 cubo a la vez", text_color="#F1C40F")
            self.btn_comenzar.configure(state="disabled")

    def accion_comenzar(self):
        if self.btn_comenzar.cget("state") == "disabled" or self.is_running: return
        if not (self.brazo.ser and self.brazo.ser.is_open):
            self.lbl_info.configure(text="⚠️ Conecta el Serial", text_color="orange")
            return

        self.is_running = True
        self.btn_comenzar.configure(state="disabled")
        self.btn_capturar.configure(state="disabled")
        self.brazo.stop_event.clear()
        
        threading.Thread(target=self.rutina_movimiento, daemon=True).start()

    def accion_detener(self):
        self.brazo.stop_event.set()
        self.is_running = False
        self.lbl_status.configure(text="⛔ Detenido por usuario")
        self.btn_capturar.configure(state="normal")

    def rutina_movimiento(self):
        color, row, col = self.detected_obj
        
        # 1. Obtener claves del diccionario
        key_pos = f"cubo{row}{col}" # Ej: cubo11, cubo23
        
        if color in ["red", "rojo"]: key_col = "cuboRojo"
        elif color in ["green", "verde"]: key_col = "cuboVerde"
        elif color in ["blue", "azul"]: key_col = "cuboAzul"
        else: key_col = "cuboOtros" # Amarillo, rosa, naranja, morado
        
        # Lista de CLAVES del diccionario
        secuencia_keys = ["recoger", key_pos, key_col, "home"]
        
        print(f"🚀 Iniciando secuencia (Claves): {secuencia_keys}")
        
        for key in secuencia_keys:
            # Obtener nombre real del archivo desde el diccionario
            if key in self.json_files:
                filename = self.json_files[key]
                self.lbl_status.after(0, self.lbl_status.configure, {"text": f"Ejecutando: {filename}"})
                
                # Ejecutar usando la ruta
                ok = self.brazo.run_json_file(self.movimientos_dir, filename)
                
                if not ok: 
                    self.lbl_status.after(0, self.lbl_status.configure, {"text": f"❌ Fallo en {filename}"})
                    break
                time.sleep(0.5)
            else:
                print(f"❌ Error: La clave {key} no está en el diccionario")

        self.lbl_status.after(0, self.lbl_status.configure, {"text": "✅ Ciclo Finalizado"})
        self.lbl_info.after(0, self.lbl_info.configure, {"text": "Esperando nueva captura...", "text_color": "white"})
        self.btn_capturar.after(0, self.btn_capturar.configure, {"state": "normal"})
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