# Importacion de librerias necesarias
import cv2
import mediapipe as mp
import pygame
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import threading
import math
from pathlib import Path
import numpy as np
import random

# Configuración de MediaPipe para detección de manos
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# Inicializar el sistema de audio de pygame
pygame.mixer.init()

class ModernMusicPlayer:
    """Clase principal del reproductor de música"""
    
    def __init__(self):
        # Estado del reproductor
        self.playing = False
        self.volume = 0.7
        self.playlist = []
        self.current_index = 0
        self.current_song_name = "Sin canciones"
        self.progress = 0
        self.duration = 0
        self.spectrum_data = [random.randint(20, 100) for _ in range(32)]
        
    def load_playlist(self, folder_path="."):
        """Carga archivos de audio"""
        audio_extensions = ['.mp3', '.wav', '.ogg']
        path = Path(folder_path)
        
        # Buscar archivos con extensiones de audio
        for ext in audio_extensions:
            self.playlist.extend(list(path.glob(f"*{ext}")))
        
        # Ordenar la playlist alfabéticamente
        self.playlist.sort()
        
        # Cargar la primera canción si hay archivos
        if self.playlist:
            self.load_song(0)
            return True
        return False
    
    def load_song(self, index):
        """Carga una canción específica por índice en la playlist"""
        if 0 <= index < len(self.playlist):
            self.current_index = index
            # Cargar el archivo de audio en pygame
            pygame.mixer.music.load(str(self.playlist[index]))
            pygame.mixer.music.set_volume(self.volume)
            # Obtener el nombre del archivo sin extensión
            self.current_song_name = self.playlist[index].stem
            self.progress = 0
            return True
        return False
    
    def play(self):
        """Inicia o reanuda la reproducción de música"""
        if len(self.playlist) == 0:
            return
        if not self.playing:
            if pygame.mixer.music.get_busy():
                pygame.mixer.music.unpause()
            else:
                pygame.mixer.music.play()
            self.playing = True
    
    def pause(self):
        """Pausa la reproducción de música"""
        if self.playing:
            pygame.mixer.music.pause()
            self.playing = False
    
    def toggle_play_pause(self):
        """Alterna entre play y pause"""
        if self.playing:
            self.pause()
        else:
            self.play()
    
    def next_song(self):
        """Avanza a la siguiente canción en la playlist"""
        if len(self.playlist) > 0:
            self.current_index = (self.current_index + 1) % len(self.playlist)
            was_playing = self.playing
            self.load_song(self.current_index)
            if was_playing:
                pygame.mixer.music.play()
                self.playing = True
    
    def prev_song(self):
        """Retrocede a la canción anterior en la playlist"""
        if len(self.playlist) > 0:
            self.current_index = (self.current_index - 1) % len(self.playlist)
            was_playing = self.playing
            self.load_song(self.current_index)
            if was_playing:
                pygame.mixer.music.play()
                self.playing = True
    
    def volume_up(self):
        """Aumenta el volumen en 10%"""
        self.volume = min(1.0, self.volume + 0.1)
        pygame.mixer.music.set_volume(self.volume)
        return self.volume
    
    def volume_down(self):
        """Disminuye el volumen en 10%"""
        self.volume = max(0.0, self.volume - 0.1)
        pygame.mixer.music.set_volume(self.volume)
        return self.volume
    
    def set_volume(self, vol):
        """Establece el volumen a un valor específico (0.0 a 1.0)"""
        self.volume = max(0.0, min(1.0, vol))
        pygame.mixer.music.set_volume(self.volume)
    
    def update_spectrum(self):
        """Actualiza los datos del visualizador de espectro"""
        if self.playing:
            # Generar datos aleatorios simulando un espectro musical
            for i in range(len(self.spectrum_data)):
                target = random.randint(30, 120 if i % 3 == 0 else 80)
                self.spectrum_data[i] += (target - self.spectrum_data[i]) * 0.3
        else:
            # Reducir gradualmente cuando no hay música
            for i in range(len(self.spectrum_data)):
                self.spectrum_data[i] *= 0.9

class GestureButton:
    """Clase para botones virtuales controlados por gestos"""
    
    def __init__(self, x, y, w, h, action, label="", icon=""):
        # Posición y tamaño del botón
        self.x = x
        self.y = y
        self.w = w
        self.h = h
        # Función a ejecutar cuando se presiona el botón
        self.action = action
        # Texto e icono del botón
        self.label = label
        self.icon = icon
        # Estados del botón
        self.hover = False
        self.cooldown = 0
        self.click_animation = 0
        
    def check_click(self, finger_x, finger_y):
        """Verifica si el dedo está tocando el botón y ejecuta la acción"""
        if self.cooldown > 0:
            self.cooldown -= 1
            self.hover = False 
            return False
        
        # Verificar si el dedo está dentro del área del botón
        self.hover = (self.x < finger_x < self.x + self.w and 
                    self.y < finger_y < self.y + self.h)
        
        # Si hay hover, ejecutar acción y activar animación
        if self.hover:
            self.cooldown = 25  # Tiempo de espera entre clics
            self.click_animation = 20  # Duración de la animación de clic
            self.action()  # Ejecutar la función asociada
            self.hover = False
            return True
        return False

    def draw(self, frame):
        """Dibuja el botón en el frame de video"""
        # Determinar colores según el estado del botón
        if self.click_animation > 0:
            # Color cuando se acaba de hacer clic
            bg_color = (50, 250, 150)
            border_color = (100, 255, 200)
            text_color = (20, 20, 30)
            icon_color = (20, 20, 30)
            alpha = 0.95
        elif self.hover:
            # Color cuando el dedo está sobre el botón
            bg_color = (80, 150, 255)
            border_color = (150, 200, 255)
            text_color = (255, 255, 255)
            icon_color = (255, 255, 255)
            alpha = 0.9
        else:
            # Color normal del botón
            bg_color = (35, 40, 60)
            border_color = (100, 110, 140)
            text_color = (200, 210, 230)
            icon_color = (180, 190, 210)
            alpha = 0.85
        
        # Reducir el contador de animación
        if self.click_animation > 0:
            self.click_animation -= 1
        
        # Dibujar sombra del botón
        overlay = frame.copy()
        shadow_offset = 2
        cv2.rectangle(overlay, 
                     (self.x + shadow_offset, self.y + shadow_offset), 
                     (self.x + self.w + shadow_offset, self.y + self.h + shadow_offset), 
                     (0, 0, 0), -1)
        cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
        
        # Dibujar fondo del botón con transparencia
        overlay = frame.copy()
        cv2.rectangle(overlay, (self.x, self.y), 
                     (self.x + self.w, self.y + self.h), 
                     bg_color, -1)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        
        # Dibujar borde del botón
        border_thickness = 3 if self.click_animation > 0 else (2 if self.hover else 1)
        cv2.rectangle(frame, (self.x, self.y), 
                     (self.x + self.w, self.y + self.h), 
                     border_color, border_thickness)
        
        # Dibujar borde interno para efecto de profundidad
        if self.hover or self.click_animation > 0:
            cv2.rectangle(frame, (self.x + 2, self.y + 2), 
                         (self.x + self.w - 2, self.y + self.h - 2), 
                         border_color, 1)
        
        # Configurar fuente para texto
        font = cv2.FONT_HERSHEY_SIMPLEX
        
        # Dibujar icono del botón
        if self.icon:
            icon_scale = 0.5
            icon_thickness = 2
            
            text_size = cv2.getTextSize(self.icon, font, icon_scale, icon_thickness)[0]
            icon_x = self.x + (self.w - text_size[0]) // 2
            icon_y = self.y + 18
            
            # Sombra del icono
            cv2.putText(frame, self.icon, (icon_x + 1, icon_y + 1), 
                       font, icon_scale, (0, 0, 0), icon_thickness + 1)
            
            # Icono principal
            cv2.putText(frame, self.icon, (icon_x, icon_y), 
                       font, icon_scale, icon_color, icon_thickness)
        
        # Dibujar etiqueta del botón
        if self.label:
            label_scale = 0.25
            label_thickness = 1
            
            text_size = cv2.getTextSize(self.label, font, label_scale, label_thickness)[0]
            label_x = self.x + (self.w - text_size[0]) // 2
            label_y = self.y + self.h - 5
            
            # Sombra del texto
            cv2.putText(frame, self.label, (label_x + 1, label_y + 1), 
                       font, label_scale, (0, 0, 0), label_thickness + 1)
            
            # Texto principal
            cv2.putText(frame, self.label, (label_x, label_y), 
                       font, label_scale, text_color, label_thickness)

class UnifiedMusicPlayerGUI:
    """Clase principal de la interfaz gráfica - Une el reproductor con la cámara y controles"""
    
    def __init__(self, player):
        self.player = player
        # Configurar ventana principal
        self.root = tk.Tk()
        self.root.title("Music Player Pro - Control por Gestos")
        self.root.geometry("1200x650")
        self.root.configure(bg="#0f0f1e")
        self.root.resizable(False, False)
        
        # Variables de estado
        self.gesture_status = tk.StringVar(value="Apunta con tu dedo para controlar")
        self.animation_frame = 0
        self.camera_running = True
        self.current_frame = None
        
        # Configurar cámara
        self.cap = cv2.VideoCapture(0)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Configurar detector de manos de MediaPipe
        self.hands = mp_hands.Hands(
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7,
            max_num_hands=2
        )
        
        # Configurar tecla ESC para salir
        self.root.bind('<Escape>', lambda e: self.on_closing())
        
        # Inicializar componentes
        self.create_ui()
        self.setup_gesture_buttons()
        self.update_camera()
        self.update_ui()
        self.animate()
        
    def create_ui(self):
        """Crea todos los elementos de la interfaz gráfica"""
        # Frame izquierdo para controles e información
        left_frame = tk.Frame(self.root, bg="#0f0f1e", width=400)
        left_frame.pack(side="left", fill="both", expand=False)
        left_frame.pack_propagate(False)
        
        # Frame derecho para la cámara y botones de gestos
        right_frame = tk.Frame(self.root, bg="#1a1a2e", width=800)
        right_frame.pack(side="right", fill="both", expand=True)
        
        # Título de la aplicación
        title_frame = tk.Frame(left_frame, bg="#1e1e3f", height=50)
        title_frame.pack(fill="x", pady=(0, 8))
        title_frame.pack_propagate(False)
        
        title = tk.Label(
            title_frame,
            text="♫ MUSIC PLAYER",
            font=("Helvetica", 16, "bold"),
            fg="#00d9ff",
            bg="#1e1e3f"
        )
        title.pack(pady=10)
        
        # Frame central para controles principales
        center_frame = tk.Frame(left_frame, bg="#0f0f1e")
        center_frame.pack(fill="both", expand=True, padx=12)
        
        # Canvas para el artwork del álbum
        self.artwork_canvas = tk.Canvas(
            center_frame,
            width=140,
            height=140,
            bg="#0f0f1e",
            highlightthickness=0
        )
        self.artwork_canvas.pack(pady=8)
        self.draw_artwork()
        
        # Frame para información de la canción
        song_frame = tk.Frame(center_frame, bg="#0f0f1e")
        song_frame.pack(pady=6)
        
        self.song_label = tk.Label(
            song_frame,
            text=self.player.current_song_name,
            font=("Helvetica", 10, "bold"),
            fg="#ffffff",
            bg="#0f0f1e",
            wraplength=320
        )
        self.song_label.pack()
        
        self.song_counter = tk.Label(
            song_frame,
            text=f"Canción 1 de {len(self.player.playlist)}",
            font=("Helvetica", 7),
            fg="#888888",
            bg="#0f0f1e"
        )
        self.song_counter.pack(pady=2)
        
        # Barra de progreso
        progress_frame = tk.Frame(center_frame, bg="#0f0f1e")
        progress_frame.pack(fill="x", padx=12, pady=6)
        
        self.progress_canvas = tk.Canvas(
            progress_frame,
            height=4,
            bg="#1e1e3f",
            highlightthickness=0
        )
        self.progress_canvas.pack(fill="x")
        
        # Controles de reproducción
        control_frame = tk.Frame(center_frame, bg="#0f0f1e")
        control_frame.pack(pady=8)
        
        # Botón anterior
        self.btn_prev = tk.Button(
            control_frame,
            text="⏮",
            bg="#1e1e3f",
            fg="#00d9ff",
            width=2,
            font=("Helvetica", 12),
            bd=0,
            relief="flat",
            cursor="hand2",
            activebackground="#2a2a4e",
            command=self.player.prev_song
        )
        self.btn_prev.pack(side="left", padx=4)
        
        # Botón play/pause
        self.btn_play = tk.Button(
            control_frame,
            text="▶",
            bg="#00d9ff",
            fg="#0f0f1e",
            width=3,
            font=("Helvetica", 14, "bold"),
            bd=0,
            relief="flat",
            cursor="hand2",
            activebackground="#00b8d4",
            command=self.player.toggle_play_pause
        )
        self.btn_play.pack(side="left", padx=6)
        
        # Botón siguiente
        self.btn_next = tk.Button(
            control_frame,
            text="⏭",
            bg="#1e1e3f",
            fg="#00d9ff",
            width=2,
            font=("Helvetica", 12),
            bd=0,
            relief="flat",
            cursor="hand2",
            activebackground="#2a2a4e",
            command=self.player.next_song
        )
        self.btn_next.pack(side="left", padx=4)
        
        # Control de volumen
        volume_frame = tk.Frame(center_frame, bg="#0f0f1e")
        volume_frame.pack(fill="x", padx=15, pady=8)
        
        tk.Label(
            volume_frame,
            text="🔊",
            font=("Helvetica", 9),
            fg="#00d9ff",
            bg="#0f0f1e"
        ).pack(side="left", padx=2)
        
        self.volume_label = tk.Label(
            volume_frame,
            text=f"{int(self.player.volume * 100)}%",
            font=("Helvetica", 8, "bold"),
            fg="#00d9ff",
            bg="#0f0f1e",
            width=4
        )
        self.volume_label.pack(side="right")
        
        self.volume_slider = ttk.Scale(
            volume_frame,
            from_=0,
            to=100,
            orient="horizontal",
            command=self.on_volume_change
        )
        self.volume_slider.set(self.player.volume * 100)
        self.volume_slider.pack(side="left", fill="x", expand=True, padx=4)
        
        # Visualizador de espectro
        self.spectrum_canvas = tk.Canvas(
            center_frame,
            height=50,
            bg="#1e1e3f",
            highlightthickness=0
        )
        self.spectrum_canvas.pack(fill="x", padx=10, pady=6)
        
        # Barra de estado inferior
        status_frame = tk.Frame(left_frame, bg="#1e1e3f", height=35)
        status_frame.pack(side="bottom", fill="x")
        status_frame.pack_propagate(False)
        
        self.status_label = tk.Label(
            status_frame,
            textvariable=self.gesture_status,
            font=("Helvetica", 7),
            fg="#00d9ff",
            bg="#1e1e3f"
        )
        self.status_label.pack(pady=10)
        
        # Título de la sección de cámara
        camera_title = tk.Label(
            right_frame,
            text="Control por Gestos - Apunta con tu dedo",
            font=("Helvetica", 14, "bold"),
            fg="#00d9ff",
            bg="#1a1a2e"
        )
        camera_title.pack(pady=10)
        
        # Canvas para mostrar la cámara
        self.camera_canvas = tk.Label(right_frame, bg="#000000")
        self.camera_canvas.pack(padx=10, pady=10, fill="both", expand=True)
        
        # Instrucciones para el usuario
        instructions = tk.Label(
            right_frame,
            text="Toca los botones virtuales con tu dedo índice\nPresiona ESC para salir",
            font=("Helvetica", 9),
            fg="#888888",
            bg="#1a1a2e",
            justify="center"
        )
        instructions.pack(pady=5)
    
    def setup_gesture_buttons(self):
        """Inicializa la lista de botones de gestos (se crean dinámicamente)"""
        self.gesture_buttons = []
    
    def draw_artwork(self):
        """Dibuja el artwork del álbum en el canvas"""
        self.artwork_canvas.delete("all")
        
        # Círculo exterior
        self.artwork_canvas.create_oval(
            10, 10, 130, 130,
            fill="",
            outline="#00d9ff",
            width=2
        )
        
        # Círculos concéntricos de colores
        colors = ["#ff006e", "#8338ec", "#3a86ff", "#00d9ff"]
        for i, color in enumerate(colors):
            offset = i * 8
            self.artwork_canvas.create_oval(
                18 + offset, 18 + offset,
                122 - offset, 122 - offset,
                fill=color,
                outline=""
            )
        
        # Símbolo musical central
        self.artwork_canvas.create_text(
            70, 70,
            text="♫",
            font=("Helvetica", 35, "bold"),
            fill="#ffffff"
        )
    
    def draw_spectrum(self):
        """Dibuja el visualizador de espectro de audio"""
        self.spectrum_canvas.delete("all")
        width = self.spectrum_canvas.winfo_width()
        height = 50
        
        if width <= 1:
            return
        
        # Calcular ancho de cada barra
        bar_width = width / len(self.player.spectrum_data)
        
        # Dibujar cada barra del espectro
        for i, value in enumerate(self.player.spectrum_data):
            x = i * bar_width
            bar_height = (value / 120) * height * 0.85
            y = height - bar_height
            
            # Determinar color según la altura de la barra
            if bar_height > height * 0.6:
                color = "#00d9ff"  # Azul claro para barras altas
            elif bar_height > height * 0.3:
                color = "#8338ec"  # Púrpura para barras medias
            else:
                color = "#ff006e"  # Rosa para barras bajas
            
            # Dibujar barra
            self.spectrum_canvas.create_rectangle(
                x + 1, y, x + bar_width - 1, height,
                fill=color,
                outline=""
            )
    
    def update_camera(self):
        """Actualiza el feed de la cámara y procesa los gestos"""
        if not self.camera_running:
            return
        
        # Capturar frame de la cámara
        ret, frame = self.cap.read()
        if not ret:
            self.root.after(30, self.update_camera)
            return
        
        # Espejar el frame para modo espejo
        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        
        # Crear botones de gestos si no existen
        if not self.gesture_buttons:
            button_w, button_h = 33, 33
            spacing = 15
            total_width = button_w * 5 + spacing * 4
            start_x = (w - total_width) // 2
            start_y = 45
            
            # Crear botones virtuales para controles
            self.gesture_buttons = [
                GestureButton(start_x, start_y, button_w, button_h, 
                             self.player.prev_song, "PREV", "<<"),
                GestureButton(start_x + button_w + spacing, start_y, 
                             button_w, button_h, self.player.toggle_play_pause, "PLAY", ">"),
                GestureButton(start_x + (button_w + spacing) * 2, start_y, 
                             button_w, button_h, self.player.next_song, "NEXT", ">>"),
                GestureButton(start_x + (button_w + spacing) * 3, start_y, 
                             button_w, button_h, self.update_volume_down_ui, "VOL-", "-"),
                GestureButton(start_x + (button_w + spacing) * 4, start_y, 
                             button_w, button_h, self.update_volume_up_ui, "VOL+", "+"),
            ]
        
        # Convertir frame a RGB para MediaPipe
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(frame_rgb)
        
        # Dibujar área de controles en la parte superior
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 95), (18, 20, 28), -1)
        cv2.addWeighted(overlay, 0.88, frame, 0.12, 0, frame)
        
        # Líneas decorativas
        cv2.line(frame, (0, 90), (w, 90), (50, 150, 255), 2)
        cv2.line(frame, (0, 92), (w, 92), (100, 200, 255), 1)
        
        hands_detected = 0
        
        # Procesar detección de manos
        if results.multi_hand_landmarks:
            for idx, hand_landmarks in enumerate(results.multi_hand_landmarks):
                hands_detected += 1
                
                # Dibujar landmarks y conexiones de la mano
                mp_draw.draw_landmarks(
                    frame, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                    mp_draw.DrawingSpec(color=(100, 255, 200), thickness=2, circle_radius=2),
                    mp_draw.DrawingSpec(color=(0, 200, 255), thickness=2)
                )
                
                # Obtener posición del dedo índice (landmark 8)
                index_tip = hand_landmarks.landmark[8]
                finger_x = int(index_tip.x * w)
                finger_y = int(index_tip.y * h)
                
                # Color diferente para cada mano
                color = (100, 255, 200) if idx == 0 else (255, 100, 200)
                
                # Dibujar cursor del dedo
                cv2.circle(frame, (finger_x, finger_y), 22, color, 2)
                cv2.circle(frame, (finger_x, finger_y), 18, color, 1)
                cv2.circle(frame, (finger_x, finger_y), 14, (255, 255, 255), 3)
                cv2.circle(frame, (finger_x, finger_y), 11, color, -1)
                cv2.circle(frame, (finger_x, finger_y), 4, (255, 255, 255), -1)
                
                # Verificar clics en botones virtuales
                for button in self.gesture_buttons:
                    if button.check_click(finger_x, finger_y):
                        self.gesture_status.set(f"✨ {button.label} activado!")
        
        # Dibujar todos los botones virtuales
        for button in self.gesture_buttons:
            button.draw(frame)
        
        # Texto de estado en la parte inferior
        status_text = f"Manos: {hands_detected} | Vol: {int(self.player.volume * 100)}%"
        
        text_size = cv2.getTextSize(status_text, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 2)[0]
        cv2.rectangle(frame, (10, h - 40), (text_size[0] + 25, h - 10), 
                     (20, 20, 30), -1)
        cv2.rectangle(frame, (10, h - 40), (text_size[0] + 25, h - 10), 
                     (100, 255, 200), 2)
        
        cv2.putText(frame, status_text, (18, h - 20),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (100, 255, 200), 2)
        
        # Convertir y mostrar frame en Tkinter
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)
        img = img.resize((830, 480), Image.Resampling.LANCZOS)
        photo = ImageTk.PhotoImage(image=img)
        
        self.camera_canvas.config(image=photo)
        self.camera_canvas.image = photo
        
        # Programar próxima actualización
        self.root.after(30, self.update_camera)
    
    def update_volume_up_ui(self):
        """Actualiza volumen + y sincroniza con la UI"""
        vol = self.player.volume_up()
        self.volume_slider.set(vol * 100)
        self.volume_label.config(text=f"{int(vol * 100)}%")
    
    def update_volume_down_ui(self):
        """Actualiza volumen - y sincroniza con la UI"""
        vol = self.player.volume_down()
        self.volume_slider.set(vol * 100)
        self.volume_label.config(text=f"{int(vol * 100)}%")
    
    def on_volume_change(self, value):
        """Maneja cambios en el control deslizante de volumen"""
        vol = float(value) / 100
        self.player.set_volume(vol)
        if hasattr(self, 'volume_label'):
            self.volume_label.config(text=f"{int(vol * 100)}%")
    
    def update_ui(self):
        """Actualiza todos los elementos de la interfaz de usuario"""
        # Actualizar nombre de la canción
        self.song_label.config(text=self.player.current_song_name)
        
        # Actualizar contador de canciones
        if len(self.player.playlist) > 0:
            self.song_counter.config(
                text=f"Canción {self.player.current_index + 1} de {len(self.player.playlist)}"
            )
        
        # Actualizar botón play/pause
        if self.player.playing:
            self.btn_play.config(text="⏸", bg="#ff006e")
        else:
            self.btn_play.config(text="▶", bg="#00d9ff")
        
        # Actualizar visualizador de espectro
        self.player.update_spectrum()
        self.draw_spectrum()
        
        # Avanzar automáticamente a la siguiente canción si es necesario
        if self.player.playing and not pygame.mixer.music.get_busy():
            self.player.next_song()
        
        # Programar próxima actualización
        self.root.after(50, self.update_ui)
    
    def animate(self):
        """Animaciones de la interfaz"""
        self.animation_frame = (self.animation_frame + 1) % 360
        
        # Animación de la barra de progreso
        if self.player.playing:
            progress = (self.animation_frame / 360) * 100
            self.progress_canvas.delete("all")
            width = self.progress_canvas.winfo_width()
            if width > 1:
                prog_width = (progress / 100) * width
                self.progress_canvas.create_rectangle(
                    0, 0, prog_width, 4,
                    fill="#00d9ff",
                    outline=""
                )
        
        # Programar próxima animación
        self.root.after(30, self.animate)
    
    def on_closing(self):
        self.camera_running = False
        self.hands.close()
        self.cap.release()
        pygame.mixer.quit()
        self.root.destroy()
    
    def run(self):
        """Inicia la aplicación"""
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

def main():
    """Función principal que inicia la aplicación"""
    # Crear reproductor de música
    player = ModernMusicPlayer()
    
    # Cargar playlist desde el directorio actual
    if not player.load_playlist("."):
        print("No se encontraron archivos de audio")
        print("Coloca archivos MP3, WAV u OGG en este directorio")
    else:
        print(f"✓ {len(player.playlist)} canciones cargadas")
    
    # Crear y ejecutar interfaz gráfica
    gui = UnifiedMusicPlayerGUI(player)
    gui.run()

if __name__ == "__main__":
    main()