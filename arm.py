import json
import os
import threading
import time
import numpy as np
import serial
import serial.tools.list_ports


def list_serial_ports(empty_label="No se encontró puerto"):
    """Devuelve una lista con los nombres de puertos seriales disponibles."""
    ports = serial.tools.list_ports.comports()
    port_list = [port.device for port in ports]
    return port_list if port_list else [empty_label]


class RoboticArm:
    """Controlador serial de alto nivel para el brazo robótico de 5 GDL."""

    NUM_SERVOS = 5
    DEFAULT_HOME_POSE = [90, 0, 0, 135, 45]
    DEFAULT_ANGLE_MIN = [20, 0, 0, 10, 45]
    DEFAULT_ANGLE_MAX = [180, 120, 175, 180, 180]

    def __init__(self, angle_min=None, angle_max=None, home_pose=None):
        """Inicializa el brazo sin conexión serial activa."""
        self.ser = None
        self.num_servos = self.NUM_SERVOS
        self.angle_min = list(angle_min or self.DEFAULT_ANGLE_MIN)
        self.angle_max = list(angle_max or self.DEFAULT_ANGLE_MAX)
        self.home_pose = list(home_pose or self.DEFAULT_HOME_POSE)

        for i in range(self.num_servos):
            self.home_pose[i] = int(
                np.clip(self.home_pose[i], self.angle_min[i], self.angle_max[i])
            )

        self.current_pose = list(self.home_pose)
        self.stop_event = threading.Event()

    def is_connected(self):
        """Indica si el puerto serial está abierto."""
        return bool(self.ser and self.ser.is_open)

    def connect(self, port, baudrate=115200):
        """Conecta al ESP32 por serial y envía el brazo a la posición HOME."""
        self.disconnect()
        try:
            self.ser = serial.Serial(port, baudrate, timeout=1)
            time.sleep(2)
            self.current_pose = list(self.home_pose)
            self.set_pose(self.current_pose)
            return True, f"Conectado a {port}"
        except serial.SerialException as e:
            if "PermissionError" in str(e):
                return False, f"Error: Puerto {port} en uso. ¿Cerraste el Monitor Serie?"
            if "FileNotFoundError" in str(e):
                return False, f"Error: Puerto {port} no encontrado. ¿Está conectado?"
            return False, f"Error: {e}"
        except Exception as e:
            return False, f"Error: {e}"

    def disconnect(self):
        """Cierra la conexión serial si está abierta."""
        if self.is_connected():
            self.ser.close()

    def set_servo_angle(self, index, angle):
        """Envía el comando `index,angle\\n` al ESP32 aplicando límites de seguridad."""
        if not self.is_connected():
            return

        safe_angle = int(np.clip(angle, self.angle_min[index], self.angle_max[index]))
        command = f"{index},{safe_angle}\n"
        try:
            self.ser.write(command.encode("utf-8"))
            self.current_pose[index] = safe_angle
        except Exception as e:
            print(f"Error escribiendo serial: {e}")

    def set_pose(self, pose_angles):
        """Mueve los 5 servos a una pose completa."""
        if len(pose_angles) != self.num_servos:
            return
        for i, angle in enumerate(pose_angles):
            self.set_servo_angle(i, angle)
            time.sleep(0.01)

    def move_to_pose_smooth(self, target_pose, duration_sec):
        """Interpola suavemente desde la pose actual hasta `target_pose`."""
        if not self.is_connected() or len(target_pose) != self.num_servos:
            return

        steps = max(1, int(duration_sec * 50))
        start_pose = np.array(self.current_pose, dtype=float)
        end_pose = np.array(
            [
                np.clip(target_pose[i], self.angle_min[i], self.angle_max[i])
                for i in range(self.num_servos)
            ],
            dtype=float,
        )

        for i in range(steps + 1):
            if self.stop_event.is_set():
                return
            progress = i / steps
            intermediate_pose = start_pose + progress * (end_pose - start_pose)
            for idx, angle in enumerate(intermediate_pose):
                self.set_servo_angle(idx, angle)
            time.sleep(duration_sec / steps)

        self.current_pose = [int(a) for a in end_pose]

    def run_json_file(self, folder, filename):
        """Carga y ejecuta una secuencia de poses desde un archivo JSON."""
        path = os.path.join(folder, filename)
        try:
            with open(path, "r", encoding="utf-8") as f:
                sequence = json.load(f)
        except Exception as e:
            print(f"Error leyendo {filename}: {e}")
            return False

        for step in sequence:
            if self.stop_event.is_set():
                return False
            if isinstance(step, dict):
                pose = step["pose"]
                duration = step["duration"]
            elif isinstance(step, list) and len(step) >= 2:
                pose = step[0]
                duration = step[1]
            else:
                continue
            self.move_to_pose_smooth(pose, duration)
        return True
