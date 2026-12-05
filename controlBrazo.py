import json
import threading
import customtkinter as ctk

from arm import RoboticArm, list_serial_ports


class App(ctk.CTk):
    """Interfaz para calibración manual, grabación y exportación de poses JSON."""

    def __init__(self):
        super().__init__()

        self.servo_min_angle = [20, 0, 10, 10, 45]
        self.servo_max_angle = [180, 120, 175, 180, 175]
        self.servo_home_pos = [90, 0, 0, 135, 45]

        self.brazo = RoboticArm(
            angle_min=[20, 0, 0, 10, 45],
            angle_max=[180, 120, 175, 180, 180],
            home_pose=self.servo_home_pos,
        )
        self.sequence_to_play = []
        self.recorded_sequence = []
        self.playback_thread = None

        self.title("Control de Brazo Robótico (CALIBRADO)")
        self.geometry("1000x600")
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=2)
        self.grid_columnconfigure(2, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # --- Columna 0: Acciones Principales ---
        self.frame_actions = ctk.CTkFrame(self)
        self.frame_actions.grid(
            row=0, column=0, rowspan=2, padx=20, pady=20, sticky="nsew"
        )

        self.label_port = ctk.CTkLabel(self.frame_actions, text="Puerto Serial:")
        self.label_port.pack(pady=(20, 5))

        self.port_frame = ctk.CTkFrame(self.frame_actions)
        self.port_frame.pack(pady=5, padx=20, fill="x")

        self.port_list = list_serial_ports()
        self.port_entry = ctk.CTkComboBox(
            self.port_frame, values=self.port_list, width=150
        )
        self.port_entry.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.refresh_button = ctk.CTkButton(
            self.port_frame, text="↻", width=30, command=self.update_port_list
        )
        self.refresh_button.pack(side="right")

        self.connect_button = ctk.CTkButton(
            self.frame_actions, text="Conectar", command=self.toggle_connection
        )
        self.connect_button.pack(pady=5, padx=20)

        self.save_pose_button = ctk.CTkButton(
            self.frame_actions,
            text="GUARDAR POSICIÓN",
            command=self.save_current_pose,
        )
        self.save_pose_button.pack(pady=(40, 10), padx=20)

        self.play_button = ctk.CTkButton(
            self.frame_actions,
            text="REPRODUCIR MOVIMIENTOS",
            command=self.start_playback_thread,
            fg_color="#8B0000",
        )
        self.play_button.pack(pady=10, padx=20)

        self.stop_button = ctk.CTkButton(
            self.frame_actions,
            text="DETENER MOVIMIENTO",
            command=self.stop_playback,
            state="disabled",
        )
        self.stop_button.pack(pady=10, padx=20)

        self.label_speed = ctk.CTkLabel(
            self.frame_actions, text="Duración (ms) por pose:"
        )
        self.label_speed.pack(pady=(20, 5))
        self.speed_entry = ctk.CTkEntry(
            self.frame_actions, placeholder_text="1000"
        )
        self.speed_entry.insert(0, "1000")
        self.speed_entry.pack(pady=5, padx=20)

        # --- Columna 1: Sliders de Servos ---
        self.frame_sliders = ctk.CTkFrame(self)
        self.frame_sliders.grid(
            row=0, column=1, rowspan=2, padx=20, pady=20, sticky="nsew"
        )
        self.frame_sliders.grid_columnconfigure(0, weight=1)
        self.frame_sliders.grid_columnconfigure(1, weight=3)

        self.sliders = []
        self.slider_labels = []
        for i in range(self.brazo.num_servos):
            home_pos = self.servo_home_pos[i]
            label = ctk.CTkLabel(
                self.frame_sliders, text=f"Servo {i} ({home_pos}°)"
            )
            label.grid(row=i, column=0, padx=10, pady=15, sticky="e")
            self.slider_labels.append(label)

            min_angle = self.servo_min_angle[i]
            max_angle = self.servo_max_angle[i]
            if i in (0, 3):
                slider_from, slider_to = max_angle, min_angle
            else:
                slider_from, slider_to = min_angle, max_angle

            slider = ctk.CTkSlider(
                self.frame_sliders,
                from_=slider_from,
                to=slider_to,
                command=lambda value, index=i: self.update_servo_from_slider(
                    index, value
                ),
            )
            slider.set(home_pos)
            slider.grid(row=i, column=1, padx=20, pady=15, sticky="ew")
            self.sliders.append(slider)

        # --- Columna 2: Edición de Secuencia ---
        self.frame_files = ctk.CTkFrame(self)
        self.frame_files.grid(
            row=0, column=2, rowspan=2, padx=20, pady=20, sticky="nsew"
        )

        self.export_button = ctk.CTkButton(
            self.frame_files,
            text="EXPORTAR POSICIONES",
            command=self.export_sequence,
        )
        self.export_button.pack(pady=20, padx=20)

        self.import_button = ctk.CTkButton(
            self.frame_files,
            text="IMPORTAR POSICIONES",
            command=self.import_sequence,
        )
        self.import_button.pack(pady=10, padx=20)

        self.reset_button = ctk.CTkButton(
            self.frame_files,
            text="RESETEAR POSICIONES",
            command=self.reset_sequence,
        )
        self.reset_button.pack(pady=10, padx=20)

        self.status_label = ctk.CTkLabel(
            self.frame_files, text="Desconectado.", text_color="gray"
        )
        self.status_label.pack(side="bottom", pady=20)

    def update_port_list(self):
        ports = list_serial_ports()
        self.port_entry.configure(values=ports)
        if ports:
            self.port_entry.set(ports[0])

    def toggle_connection(self):
        if self.brazo.is_connected():
            self.brazo.disconnect()
            self.connect_button.configure(text="Conectar")
            self.status_label.configure(text="Desconectado.", text_color="gray")
        else:
            port = self.port_entry.get()
            if not port or port == "No se encontró puerto":
                self.status_label.configure(
                    text="Error: Selecciona un puerto válido", text_color="red"
                )
                return

            success, message = self.brazo.connect(port)
            if success:
                self.connect_button.configure(text="Desconectar")
                self.status_label.configure(text=message, text_color="green")
                self.sync_sliders_to_home()
            else:
                self.status_label.configure(text=message, text_color="red")

    def sync_sliders_to_home(self):
        for i in range(self.brazo.num_servos):
            home_pos = self.servo_home_pos[i]
            self.sliders[i].set(home_pos)
            self.slider_labels[i].configure(text=f"Servo {i} ({home_pos}°)")

    def update_servo_from_slider(self, index, value):
        if not self.brazo.is_connected():
            self.status_label.configure(
                text="Conecta el brazo primero", text_color="yellow"
            )
            self.sliders[index].set(self.servo_home_pos[index])
            return

        angle = int(value)
        self.slider_labels[index].configure(text=f"Servo {index} ({angle}°)")
        self.brazo.set_servo_angle(index, angle)

    def save_current_pose(self):
        current_pose = [int(s.get()) for s in self.sliders]
        duration_ms_str = self.speed_entry.get().strip()
        if not duration_ms_str:
            duration_ms_str = "1000"
            self.speed_entry.insert(0, "1000")

        try:
            duration_ms = int(duration_ms_str)
            if duration_ms <= 0:
                raise ValueError
        except ValueError:
            self.status_label.configure(
                text="Error: Duración debe ser entero > 0 ms", text_color="red"
            )
            return

        self.recorded_sequence.append((current_pose, duration_ms / 1000.0))
        self.status_label.configure(
            text=f"Secuencia: {len(self.recorded_sequence)} poses",
            text_color="yellow",
        )

    def reset_sequence(self):
        self.recorded_sequence.clear()
        self.status_label.configure(text="Secuencia: 0 poses", text_color="gray")

    def export_sequence(self):
        if not self.recorded_sequence:
            self.status_label.configure(text="Nada que exportar", text_color="red")
            return

        filename = ctk.filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Exportar secuencia",
        )
        if filename:
            try:
                with open(filename, "w", encoding="utf-8") as f:
                    json.dump(self.recorded_sequence, f, indent=4)
                self.status_label.configure(
                    text="Secuencia guardada", text_color="green"
                )
            except Exception as e:
                self.status_label.configure(
                    text=f"Error al guardar: {e}", text_color="red"
                )

    def import_sequence(self):
        filename = ctk.filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            title="Importar secuencia",
        )
        if filename:
            try:
                with open(filename, "r", encoding="utf-8") as f:
                    self.recorded_sequence = json.load(f)
                self.status_label.configure(
                    text=f"Secuencia cargada ({len(self.recorded_sequence)} poses)",
                    text_color="cyan",
                )
            except Exception as e:
                self.status_label.configure(
                    text=f"Error al cargar: {e}", text_color="red"
                )

    def start_playback_thread(self):
        if self.playback_thread and self.playback_thread.is_alive():
            return
        if not self.recorded_sequence:
            self.status_label.configure(
                text="No hay secuencia para reproducir", text_color="red"
            )
            return

        self.sequence_to_play = list(self.recorded_sequence)
        self.brazo.stop_event.clear()
        self.playback_thread = threading.Thread(
            target=self.run_playback, daemon=True
        )
        self.playback_thread.start()

    def run_playback(self):
        if not self.brazo.is_connected():
            self.status_label.after(
                0,
                self.status_label.configure,
                {"text": "Error: Conecta el brazo primero.", "text_color": "red"},
            )
            return

        self.status_label.after(
            0,
            self.status_label.configure,
            {"text": "¡REPRODUCIENDO!", "text_color": "green"},
        )
        self.play_button.after(0, self.play_button.configure, {"state": "disabled"})
        self.stop_button.after(0, self.stop_button.configure, {"state": "normal"})

        for i, (pose, duration) in enumerate(self.sequence_to_play):
            if self.brazo.stop_event.is_set():
                break

            self.status_label.after(
                0,
                self.status_label.configure,
                {"text": f"Reproduciendo pose {i + 1}..."},
            )
            for s_index, angle in enumerate(pose):
                self.sliders[s_index].after(0, self.sliders[s_index].set, angle)
                self.slider_labels[s_index].after(
                    0,
                    self.slider_labels[s_index].configure,
                    {"text": f"Servo {s_index} ({int(angle)}°)"},
                )

            self.brazo.move_to_pose_smooth(pose, duration)

        self.status_label.after(
            0,
            self.status_label.configure,
            {"text": "Reproducción finalizada.", "text_color": "gray"},
        )
        self.play_button.after(0, self.play_button.configure, {"state": "normal"})
        self.stop_button.after(0, self.stop_button.configure, {"state": "disabled"})

    def stop_playback(self):
        self.brazo.stop_event.set()

    def on_closing(self):
        self.stop_playback()
        self.brazo.disconnect()
        self.destroy()


if __name__ == "__main__":
    app = App()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()
