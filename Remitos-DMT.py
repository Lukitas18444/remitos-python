import cv2
import pytesseract
import os
import shutil
import sqlite3
import re
import time
from tkinter import Tk, filedialog, messagebox, simpledialog, Button, Label, Frame, Listbox, Scrollbar, SINGLE
from PIL import Image

# ================= CONFIGURACIÓN DE RED =================
# Cambia esta ruta por tu carpeta compartida en red
RUTA_BASE_RED = r"C:\Users\Mt203\Desktop\prueba-py"
 # Ejemplo local, cambiar a Z:/...
# ========================================================

pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
CARPETA_IMAGENES = os.path.join(RUTA_BASE_RED, "imagenes")
DB_PATH = os.path.join(RUTA_BASE_RED, "remitos_central.db")

class SistemaRemitos:
    def __init__(self, root):
        self.root = root
        self.root.title("Gestor Centralizado de Remitos")
        self.root.geometry("500x500")
        self.root.configure(bg="#f5f5f5")
        
        if not os.path.exists(CARPETA_IMAGENES):
            os.makedirs(CARPETA_IMAGENES, exist_ok=True)
            
        self.inicializar_db()
        self.crear_interfaz()

    def conectar_db(self):
        """Conexión con timeout para evitar colisiones entre múltiples PCs"""
        return sqlite3.connect(DB_PATH, timeout=20)

    def inicializar_db(self):
        conn = self.conectar_db()
        conn.execute("CREATE TABLE IF NOT EXISTS remitos (numero TEXT PRIMARY KEY, ruta TEXT, fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        conn.close()

    def procesar_ocr(self, ruta_img):
        """Pre-procesamiento de imagen para mejorar lectura"""
        img = cv2.imread(ruta_img)
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        # Limpieza de ruido para tickets/remitos borrosos
        processed = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        texto = pytesseract.image_to_string(processed)
        # Busca números formato 0001-00012345 o cadenas largas de 6+ dígitos
        match = re.search(r'(\d{3,4}-\d{6,8})|(\d{6,12})', texto)
        return match.group(0) if match else None

    def cargar_lote(self):
        # 1. Pedir la contraseña
        password_admin = "admin123"
        input_pass = simpledialog.askstring("Acceso Restringido", "Ingrese la contraseña:", show='*')
        
        if input_pass is None: return
        if input_pass != password_admin:
            messagebox.showerror("Error", "Contraseña incorrecta.")
            return

        # 2. SELECCIONAR ARCHIVOS (Permite selección múltiple)
        archivos = filedialog.askopenfilenames(
            title="Seleccionar Remitos", 
            filetypes=[("Imágenes", "*.jpg *.png *.jpeg")]
        )
        
        if not archivos: return

        exitos = 0
        duplicados = []  # Lista para capturar los que ya existen

        for ruta_orig in archivos:
            num = self.procesar_ocr(ruta_orig)
            
            # Si el OCR falla o no encuentra número
            if not num:
                try:
                    # Intenta mostrar la imagen para ayudar al tipeo manual
                    img_temp = Image.open(ruta_orig)
                    img_temp.show()
                except:
                    pass
                num = simpledialog.askstring("Manual", f"No se detectó número en {os.path.basename(ruta_orig)}. Ingrese:")
            
            if num:
                num = num.strip() # Limpia espacios accidentales
                ext = os.path.splitext(ruta_orig)[1]
                nombre_nuevo = f"REMITO_{num}{ext}"
                ruta_dest = os.path.join(CARPETA_IMAGENES, nombre_nuevo)
                
                try:
                    # Intentamos la inserción en la DB primero
                    conn = self.conectar_db()
                    conn.execute("INSERT INTO remitos (numero, ruta) VALUES (?, ?)", (num, ruta_dest))
                    conn.commit()
                    conn.close()
                    
                    # Si la DB lo aceptó, copiamos el archivo físico
                    shutil.copy(ruta_orig, ruta_dest)
                    exitos += 1
                except sqlite3.IntegrityError:
                    # Este error salta si el número ya existe en la base de datos
                    duplicados.append(num)
                except Exception as e:
                    print(f"Error con el archivo {num}: {e}")
        
        # 3. Resumen final para el usuario
        mensaje_final = f"✅ Proceso terminado.\n\n- Cargados con éxito: {exitos}"
        if duplicados:
            mensaje_final += f"\n- Ya existentes (no cargados): {len(duplicados)}\n\nNúmeros repetidos: {', '.join(duplicados)}"
        
        messagebox.showinfo("Resumen de Carga", mensaje_final)

    def buscar(self):
        num = simpledialog.askstring("Buscar", "Ingrese el número de remito:")
        if not num: return
        
        conn = self.conectar_db()
        res = conn.execute("SELECT ruta FROM remitos WHERE numero LIKE ?", (f"%{num}%",)).fetchone()
        conn.close()

        if res:
            os.startfile(res[0]) # Abre con el visor nativo de Windows
        else:
            messagebox.showwarning("Error", "Remito no encontrado.")


    def crear_interfaz(self):
        f = Frame(self.root, bg="#f5f5f5")
        f.pack(pady=30)
        
        Label(f, text="📄 GESTIÓN DE REMITOS", font=("Arial", 16, "bold"), bg="#f5f5f5").pack(pady=20)
        
        btn_style = {"width": 30, "height": 2, "font": ("Arial", 10, "bold")}
        
        Button(f, text="📤 CARGAR IMÁGENES (LOTE)", command=self.cargar_lote, bg="#4CAF50", fg="white", **btn_style).pack(pady=10)
        Button(f, text="🔍 BUSCAR Y VISUALIZAR", command=self.buscar, bg="#2196F3", fg="white", **btn_style).pack(pady=10)

        
        Label(self.root, text=f"Servidor: {RUTA_BASE_RED}", fg="gray", bg="#f5f5f5").pack(side="bottom", pady=10)

if __name__ == "__main__":
    root = Tk()
    app = SistemaRemitos(root)
    root.mainloop()