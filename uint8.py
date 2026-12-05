import numpy as np
import cv2

def get_limits(color_name, color_bgr):
    """
    Retorna los límites HSV inferiores y superiores
    dependiendo del color solicitado.
    """

    # Convertir BGR a HSV (se mantiene para el fallback 'else')
    c = np.uint8([[color_bgr]])
    hsvC = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)
    hue = hsvC[0][0][0]

    # --- Rango especial por color ---
    if color_name == "red":
        # Rojo modificado a rango único según solicitud
        lower = np.array([135, 200, 103])
        upper = np.array([179, 255, 255])

    elif color_name == "orange" or color_name == "naranja":
        # Nuevo color agregado
        lower = np.array([0, 240, 94])
        upper = np.array([8, 255, 255])

    elif color_name == "pink" or color_name == "rosa":
        # Nuevo color agregado
        lower = np.array([110, 130, 150])
        upper = np.array([165, 255, 255])
    
    elif color_name == "yellow":
        lower = np.array([10, 225, 175])
        upper = np.array([20, 255, 255])
    
    elif color_name == "green":
        lower = np.array([25, 100, 50])
        upper = np.array([85, 255, 255])
    
    elif color_name == "blue":
        lower = np.array([90, 90, 111])
        upper = np.array([110, 255, 255])
        
    elif color_name == "purple":
        lower = np.array([120, 80, 70])
        upper = np.array([125, 255, 255])
    
    else:
        # fallback general basado en el color_bgr recibido
        lower = np.array([max(hue - 10, 0), 100, 100])
        upper = np.array([min(hue + 10, 179), 255, 255])

    return lower, upper