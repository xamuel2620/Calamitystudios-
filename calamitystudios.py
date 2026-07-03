"""
Calamity Studios — Registro de Juegos Independientes
------------------------------------------------
Proyecto de Aula (ACA) - Programación Avanzada
GUI de escritorio en Python (Tkinter) con conexión a una base de datos en la
nube (Google Sheets, usada como base de datos NoSQL a través de la API REST
gratuita de SheetDB: https://sheetdb.io).

¿POR QUÉ EN LA NUBE Y NO SQLite LOCAL?
Antes la app guardaba todo en un archivo .db dentro de cada celular/PC, así
que cada dispositivo tenía sus propios datos por separado. Ahora todos los
dispositivos leen y escriben la MISMA hoja de Google Sheets a través de
internet, así que los datos se ven idénticos en cualquier parte, y la propia
hoja se puede compartir con un simple link de Google Sheets.

CONFIGURACIÓN NECESARIA ANTES DE CORRER LA APP (una sola vez):
  Ver las instrucciones completas al final de este mensaje del chat.
  En resumen: 1) crear una hoja de Google Sheets con 2 pestañas ("juegos" y
  "configuracion"), 2) conectarla en https://sheetdb.io (gratis) para obtener
  una URL de API, 3) pegar esa URL abajo en SHEETDB_URL, 4) instalar la
  librería "requests" en Pydroid (Pip -> requests).

SECCIONES DE ESTE ARCHIVO:
  1. Conexión a la base de datos en la nube (funciones INSERT / SELECT /
     UPDATE / DELETE vía HTTP a SheetDB; contraseña de administrador
     guardada como hash, no en texto plano)
  2. Paleta de colores (tokens de diseño)
  3. Utilidades para mezclar colores (degradado animado)
  4. Clase FondoAnimado: Canvas con degradado diagonal que cambia de color
  5. Clase CalamityStudiosApp:
       - Detecta la resolución y el tamaño físico real de la pantalla
       - Calcula el DPI del dispositivo y decide si es celular o computador
       - Calcula fuentes, márgenes y anchos de columna en función de eso
       - Carga el logo (logo.png, debe estar en la misma carpeta que este
         archivo) y lo muestra en la parte superior de ambas páginas
       - Construye el formulario (con descripción y link de descarga) y la
         tabla de consulta, con edición/eliminación protegidas por clave
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import hashlib
import requests

# ----------------------------------------------------------------------------
# 1) BASE DE DATOS EN LA NUBE (Google Sheets a través de la API de SheetDB)
# ----------------------------------------------------------------------------
# 1. Ve a https://sheetdb.io y crea una cuenta gratis (500 peticiones/mes).
# 2. Conecta tu hoja de Google Sheets (debe tener 2 pestañas llamadas
#    exactamente "juegos" y "configuracion", ver instrucciones completas).
# 3. Copia la URL que te dan (algo como https://sheetdb.io/api/v1/abcd1234)
#    y pégala aquí abajo, reemplazando el texto de ejemplo:
SHEETDB_URL = "https://sheetdb.io/api/v1/1ql2kzbs2ptfs"

HOJA_JUEGOS = "juegos"
HOJA_CONFIG = "configuracion"
CLAVE_POR_DEFECTO = "cierraelpapoi2026"


def _peticion(metodo, url, **kwargs):
    """Envía una petición HTTP a SheetDB y atrapa cualquier error de red
    (sin internet, SheetDB caído, URL mal pegada, etc.) para que la app
    nunca se cierre de golpe: en caso de error devuelve None, y quien llamó
    a esta función decide qué mensaje mostrar."""
    try:
        respuesta = requests.request(metodo, url, timeout=10, **kwargs)
        respuesta.raise_for_status()
        if respuesta.text.strip():
            return respuesta.json()
        return {}
    except requests.exceptions.RequestException as error:
        print("Error de conexión con la base de datos en la nube:", error)
        return None


def _hash_clave(texto):
    # Nunca se guarda la contraseña en texto plano, sólo su hash SHA-256.
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def _id_seguro(fila):
    try:
        return int(fila.get("id", 0))
    except (TypeError, ValueError):
        return 0


def _inicializar_clave_si_falta():
    filas = _peticion("GET", SHEETDB_URL, params={"sheet": HOJA_CONFIG})
    if not filas:
        fila = {"id": 1, "hash_clave": _hash_clave(CLAVE_POR_DEFECTO)}
        _peticion("POST", SHEETDB_URL, params={"sheet": HOJA_CONFIG}, json={"data": [fila]})


_inicializar_clave_si_falta()


def verificar_clave(intento):
    filas = _peticion("GET", SHEETDB_URL, params={"sheet": HOJA_CONFIG})
    if not filas:
        return False
    hash_guardado = filas[0].get("hash_clave")
    return hash_guardado is not None and _hash_clave(intento) == hash_guardado


def cambiar_clave(nueva_clave):
    url = f"{SHEETDB_URL}/id/1"
    resultado = _peticion("PATCH", url, params={"sheet": HOJA_CONFIG},
                           json={"data": {"hash_clave": _hash_clave(nueva_clave)}})
    return resultado is not None


# -- operaciones CRUD sobre los juegos (todas vía HTTP a la hoja "juegos") --
def insertar_juego(nombre, desarrollador, genero, descripcion, link):
    fila = {"id": "INCREMENT", "nombre": nombre, "desarrollador": desarrollador,
            "genero": genero, "descripcion": descripcion, "link_descarga": link}
    resultado = _peticion("POST", SHEETDB_URL, params={"sheet": HOJA_JUEGOS}, json={"data": [fila]})
    return resultado is not None


def actualizar_juego(id_juego, nombre, desarrollador, genero, descripcion, link):
    datos = {"nombre": nombre, "desarrollador": desarrollador, "genero": genero,
             "descripcion": descripcion, "link_descarga": link}
    url = f"{SHEETDB_URL}/id/{id_juego}"
    resultado = _peticion("PATCH", url, params={"sheet": HOJA_JUEGOS}, json={"data": datos})
    return resultado is not None


def eliminar_juego(id_juego):
    url = f"{SHEETDB_URL}/id/{id_juego}"
    resultado = _peticion("DELETE", url, params={"sheet": HOJA_JUEGOS})
    return resultado is not None


def obtener_juegos(filtro=""):
    """Devuelve la lista de juegos, o None si hubo un problema de conexión
    (así la interfaz puede distinguir 'no hay juegos' de 'no hay internet')."""
    if filtro:
        url = f"{SHEETDB_URL}/search_or"
        parametros = {"sheet": HOJA_JUEGOS, "nombre": f"*{filtro}*", "desarrollador": f"*{filtro}*"}
    else:
        url = SHEETDB_URL
        parametros = {"sheet": HOJA_JUEGOS}

    filas = _peticion("GET", url, params=parametros)
    if filas is None:
        return None
    filas_ordenadas = sorted(filas, key=_id_seguro, reverse=True)
    return [
        (f.get("id", ""), f.get("nombre", ""), f.get("desarrollador", ""),
         f.get("genero", ""), f.get("descripcion", ""), f.get("link_descarga", ""))
        for f in filas_ordenadas
    ]


# ----------------------------------------------------------------------------
# 2) PALETA DE COLORES
# ----------------------------------------------------------------------------
PALETA_FONDO = ["#0B0F19", "#1B1035", "#001F3F", "#2B0030", "#0B0F19"]

VERDE_NEON, VERDE_NEON_HI = "#00E676", "#66FFA6"
AZUL_NEON, AZUL_NEON_HI = "#2979FF", "#75A7FF"
ROSA_NEON, ROSA_NEON_HI = "#FF3D81", "#FF7EAE"

CARD_BG = "#12172A"
CARD_BORDE = "#2A3352"
CAMPO_BG = "#1C2340"
TEXTO_CLARO = "#F5F6FA"
TEXTO_TENUE = "#9AA3C7"
ERROR_COLOR = "#FF5C5C"


# ----------------------------------------------------------------------------
# 3) UTILIDADES DE COLOR (para el degradado animado)
# ----------------------------------------------------------------------------
def hex_a_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_a_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(c))) for c in rgb)


def mezclar(c1, c2, t):
    r1, g1, b1 = hex_a_rgb(c1)
    r2, g2, b2 = hex_a_rgb(c2)
    return rgb_a_hex((r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t))


def color_en_fase(paleta, fase):
    n = len(paleta) - 1
    fase = fase % n
    i = int(fase)
    t = fase - i
    return mezclar(paleta[i], paleta[i + 1], t)


# ----------------------------------------------------------------------------
# 4) FONDO ANIMADO: degradado diagonal que cambia de color suavemente
# ----------------------------------------------------------------------------
class FondoAnimado(tk.Canvas):
    """Canvas que dibuja un degradado diagonal y lo anima con el tiempo."""

    PASO = 8
    VELOCIDAD = 0.006

    def __init__(self, maestro, **kwargs):
        super().__init__(maestro, highlightthickness=0, bd=0, **kwargs)
        self.fase = 0.0
        self._animando = True
        self.bind("<Configure>", lambda e: self._dibujar(e.width, e.height))
        self._animar()

    def _animar(self):
        if not self._animando:
            return
        w, h = self.winfo_width(), self.winfo_height()
        if w > 1 and h > 1:
            self.fase += self.VELOCIDAD
            self._dibujar(w, h)
        self.after(60, self._animar)

    def _dibujar(self, w, h):
        self.delete("degradado")
        color_a = color_en_fase(PALETA_FONDO, self.fase)
        color_b = color_en_fase(PALETA_FONDO, self.fase + 1.6)
        maximo = max(w + h, 1)
        for s in range(0, maximo + self.PASO, self.PASO):
            t = s / maximo
            color = mezclar(color_a, color_b, t)
            x0, y0 = max(0, s - h), min(s, h)
            x1, y1 = min(s, w), max(0, s - w)
            self.create_line(x0, y0, x1, y1, fill=color, width=self.PASO + 2, tags="degradado")
        self.tag_lower("degradado")

    def detener(self):
        self._animando = False


def boton_neon(maestro, texto, color_base, color_hover, fuente, comando=None, ancho=16, pady=8):
    """Botón plano que 'se enciende' (cambia de color) al pasar el mouse o tocarlo."""
    btn = tk.Button(
        maestro, text=texto, command=comando,
        bg=color_base, fg="#0B0F19", activebackground=color_hover,
        activeforeground="#0B0F19", font=fuente, width=ancho,
        bd=0, relief="flat", cursor="hand2", pady=pady,
    )
    btn.bind("<Enter>", lambda e: btn.configure(bg=color_hover))
    btn.bind("<Leave>", lambda e: btn.configure(bg=color_base))
    return btn


# ----------------------------------------------------------------------------
# 5) APLICACIÓN PRINCIPAL
# ----------------------------------------------------------------------------
class CalamityStudiosApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Calamity Studios — Registro de Juegos Independientes")

        self._detectar_pantalla()
        self._cargar_logo()

        # -- Fuente más chica para los cuadros de diálogo nativos de Tk
        # (simpledialog.askstring de la contraseña, messagebox.showinfo/
        # showerror/showwarning, etc.). No afecta a los widgets propios de
        # la app porque esos ya definen su propia fuente explícitamente;
        # esto sólo se aplica a los que no la definen (los de Tk).
        self.fuente_dialogos = ("Segoe UI", 10 if not self.es_movil else 12)
        self.root.option_add("*Font", self.fuente_dialogos)
        self.root.option_add("*Dialog.msg.font", self.fuente_dialogos)

        # -- Fuente y alto de la lista desplegable del combo de género
        # (Tk la maneja como un widget aparte -el "popdown"- así que no se
        # achica con .configure(), sólo por la base de opciones de Tk).
        self.root.option_add("*TCombobox*Listbox.font", self.f_combo)
        self.root.option_add("*TCombobox*Listbox.height", 5)

        self.id_en_edicion = None  # None = registrando un juego nuevo; si no, es el id que se edita

        self.fondo = FondoAnimado(self.root, bg=PALETA_FONDO[0])
        self.fondo.pack(fill="both", expand=True)

        self._crear_pagina_formulario()
        self._crear_pagina_consulta()

        self.item_formulario = self.fondo.create_window(0, 0, window=self.card_formulario, anchor="center")
        self.item_consulta = self.fondo.create_window(0, 0, window=self.card_consulta, anchor="center")

        self.fondo.bind("<Configure>", self._centrar_paginas, add="+")
        self.root.update_idletasks()
        self._centrar_paginas()
        self.mostrar_formulario()

        self.root.protocol("WM_DELETE_WINDOW", self.salir)
        self.root.mainloop()

    # -- detección de pantalla y cálculo de escala ------------------------
    def _detectar_pantalla(self):
        """Busca la resolución real de la pantalla del dispositivo y decide
        si es un celular o un computador, para ajustar el tamaño de ventana
        y usar un juego de fuentes/márgenes ya probado para cada caso.

        NOTA: en un primer intento, el tamaño de las fuentes se calculaba
        multiplicando por el DPI que reporta el dispositivo (winfo_screenmm*).
        En la práctica, algunos entornos como Pydroid en Android devuelven
        una densidad mucho más alta de la real, lo que producía fuentes y
        botones gigantes que se salían de la pantalla. Por eso ahora sólo
        usamos las medidas físicas para decidir la CATEGORÍA del dispositivo
        (celular/computador), y usamos tamaños de fuente fijos y ya
        verificados para cada categoría — así no dependemos de un dato que
        puede venir mal desde el sistema operativo."""
        self.root.update_idletasks()
        ancho_px = self.root.winfo_screenwidth()
        alto_px = self.root.winfo_screenheight()
        ancho_mm = self.root.winfo_screenmmwidth()
        alto_mm = self.root.winfo_screenmmheight()

        datos_fisicos_validos = 20 < ancho_mm < 2000 and 20 < alto_mm < 2000
        if datos_fisicos_validos:
            diagonal_in = ((ancho_mm / 25.4) ** 2 + (alto_mm / 25.4) ** 2) ** 0.5
            # Con datos físicos confiables: menos de 7.5" de diagonal es,
            # casi con certeza, un celular.
            self.es_movil = diagonal_in < 7.5
        else:
            # Sin datos físicos confiables: nos guiamos por resolución y
            # proporción. Un celular en vertical es notablemente más alto
            # que ancho.
            es_portrait_alargado = alto_px > ancho_px * 1.3
            self.es_movil = ancho_px < 500 or es_portrait_alargado

        if self.es_movil:
            self.ancho_ventana = ancho_px
            self.alto_ventana = alto_px
        else:
            self.ancho_ventana = min(840, ancho_px - 80) if ancho_px > 900 else ancho_px
            self.alto_ventana = min(680, alto_px - 100) if alto_px > 750 else alto_px

        self.root.geometry(f"{self.ancho_ventana}x{self.alto_ventana}")
        self.root.minsize(min(360, self.ancho_ventana), min(480, self.alto_ventana))

        # Tamaños en píxeles reales (números negativos = Tk no los vuelve a
        # escalar por su cuenta). Un solo juego de valores por categoría,
        # ya probados para que quepan cómodos en la pantalla.
        if self.es_movil:
            self.f_titulo = ("Segoe UI", -26, "bold")
            self.f_encabezado = ("Segoe UI", -18, "bold")
            self.f_subtitulo = ("Segoe UI", -13)
            self.f_etiqueta = ("Segoe UI", -13, "bold")
            self.f_campo = ("Segoe UI", -15)
            self.f_boton = ("Segoe UI", -15, "bold")
            self.pad_card = 16
            self.alto_fila_tabla = 32
        else:
            self.f_titulo = ("Segoe UI", -24, "bold")
            self.f_encabezado = ("Segoe UI", -16, "bold")
            self.f_subtitulo = ("Segoe UI", -11)
            self.f_etiqueta = ("Segoe UI", -10, "bold")
            self.f_campo = ("Segoe UI", -12)
            self.f_boton = ("Segoe UI", -12, "bold")
            self.pad_card = 22
            self.alto_fila_tabla = 26

        # Fuente para el combo de género: un poco más chica que la de los
        # demás campos, para que se vea como un recuadro más compacto.
        # (en Tk el tamaño negativo son píxeles: sumar acerca a cero, o
        # sea, achica la letra).
        self.f_combo = (self.f_campo[0], self.f_campo[1] + 2)

        # Ancho máximo de texto (en píxeles) antes de pasar a una segunda
        # línea, para que ninguna frase larga fuerce la tarjeta a ser más
        # ancha que la pantalla real del dispositivo.
        self.ancho_texto = max(260, self.ancho_ventana - 2 * self.pad_card - 24)

    # -- logo -----------------------------------------------------------
    def _cargar_logo(self):
        """Carga logo.png (debe estar en la misma carpeta que este archivo)
        y lo reduce al tamaño adecuado para la tarjeta. Se usa el
        PhotoImage propio de Tk (no necesita Pillow instalado en el
        celular). Si el archivo no aparece, self.logo queda en None y las
        páginas muestran el nombre en texto como respaldo."""
        ancho_max = min(self.ancho_texto, 300 if self.es_movil else 340)
        try:
            base = tk.PhotoImage(file="logo.png")
            factor = max(1, -(-base.width() // ancho_max))  # división hacia arriba
            self.logo = base.subsample(factor, factor) if factor > 1 else base
        except tk.TclError:
            self.logo = None

    def _fila_logo(self, maestro, pady=(0, 10)):
        """Crea la fila con el logo en la parte superior de una página; si
        el logo no se pudo cargar, muestra el nombre del proyecto en texto
        para que la app nunca se quede sin encabezado."""
        if self.logo is not None:
            tk.Label(maestro, image=self.logo, bg=CARD_BG, bd=0).pack(pady=pady)
        else:
            tk.Label(maestro, text="Calamity Studios", font=self.f_titulo,
                     bg=CARD_BG, fg=VERDE_NEON).pack(pady=pady)

    # -- centrado de páginas sobre el fondo animado ------------------------
    def _centrar_paginas(self, evento=None):
        ancho = evento.width if evento else self.fondo.winfo_width()
        alto = evento.height if evento else self.fondo.winfo_height()
        if ancho <= 1 or alto <= 1:
            return
        cx, cy = ancho // 2, alto // 2
        self.fondo.coords(self.item_formulario, cx, cy)
        self.fondo.coords(self.item_consulta, cx, cy)

    # -- página 1: formulario --------------------------------------------
    def _campo(self, maestro, etiqueta):
        tk.Label(maestro, text=etiqueta, font=self.f_etiqueta, bg=CARD_BG,
                 fg=TEXTO_CLARO, anchor="w").pack(fill="x", pady=(8, 2))
        entrada = tk.Entry(maestro, font=self.f_campo, bg=CAMPO_BG, fg=TEXTO_CLARO,
                            insertbackground=TEXTO_CLARO, relief="flat",
                            highlightthickness=1, highlightbackground=CARD_BORDE,
                            highlightcolor=VERDE_NEON)
        entrada.pack(fill="x", ipady=max(4, self.pad_card // 3))
        return entrada

    def _campo_texto(self, maestro, etiqueta, lineas=3):
        tk.Label(maestro, text=etiqueta, font=self.f_etiqueta, bg=CARD_BG,
                 fg=TEXTO_CLARO, anchor="w").pack(fill="x", pady=(8, 2))
        texto = tk.Text(maestro, font=self.f_campo, bg=CAMPO_BG, fg=TEXTO_CLARO,
                         insertbackground=TEXTO_CLARO, relief="flat", height=lineas, width=20, wrap="word",
                         highlightthickness=1, highlightbackground=CARD_BORDE,
                         highlightcolor=VERDE_NEON)
        texto.pack(fill="x")
        return texto

    def _crear_pagina_formulario(self):
        card = tk.Frame(self.fondo, bg=CARD_BG, highlightbackground=CARD_BORDE,
                         highlightthickness=1, padx=self.pad_card, pady=self.pad_card)
        self.card_formulario = card

        self._fila_logo(card)

        tk.Frame(card, bg=VERDE_NEON, height=3, width=max(60, self.pad_card * 3)).pack(pady=(0, 10))

        tk.Label(card, text="Registro de Juegos Independientes e Innovadores",
                 font=self.f_subtitulo, bg=CARD_BG, fg=TEXTO_TENUE,
                 wraplength=self.ancho_texto, justify="center").pack(pady=(0, 16))

        self.entrada_nombre = self._campo(card, "Nombre del juego")
        self.entrada_desarrollador = self._campo(card, "Desarrollador / Estudio")

        tk.Label(card, text="Género", font=self.f_etiqueta, bg=CARD_BG,
                 fg=TEXTO_CLARO, anchor="w").pack(fill="x", pady=(8, 2))
        self.combo_genero = ttk.Combobox(
            card, font=self.f_combo, width=16,
            state="readonly",  # <- así se toca en CUALQUIER parte del recuadro
                                #    (no sólo la flechita) y se abre la lista;
                                #    de paso evita géneros mal escritos.
            values=["Plataformas", "Aventura", "Rompecabezas", "RPG",
                    "Acción", "Sandbox", "Terror", "Otro"],
        )
        self.combo_genero.pack(fill="x", ipady=max(2, self.pad_card // 6))

        self.texto_descripcion = self._campo_texto(card, "Descripción (opcional)", lineas=3)
        self.entrada_link = self._campo(card, "Link de descarga (opcional)")

        self.etiqueta_modo = tk.Label(card, text="", font=self.f_subtitulo, bg=CARD_BG, fg=AZUL_NEON,
                                       wraplength=self.ancho_texto, justify="center")
        self.etiqueta_modo.pack(pady=(6, 0))

        self.etiqueta_estado = tk.Label(card, text="", font=self.f_subtitulo, bg=CARD_BG, fg=ERROR_COLOR,
                                         wraplength=self.ancho_texto, justify="center")
        self.etiqueta_estado.pack(pady=(4, 0))

        pady_boton = max(6, self.pad_card // 2)
        fila_botones = tk.Frame(card, bg=CARD_BG)
        fila_botones.pack(fill="x", pady=(16, 0))
        fila_botones.columnconfigure(0, weight=1)
        fila_botones.columnconfigure(1, weight=1)
        self.boton_guardar = boton_neon(fila_botones, "✔ Guardar", VERDE_NEON, VERDE_NEON_HI, self.f_boton,
                   comando=self.guardar, ancho=1, pady=pady_boton)
        self.boton_guardar.grid(row=0, column=0, padx=(0, 4), pady=4, sticky="ew")
        boton_neon(fila_botones, "Consultar →", AZUL_NEON, AZUL_NEON_HI, self.f_boton,
                   comando=self.ir_a_consulta, ancho=1, pady=pady_boton).grid(row=0, column=1, padx=(4, 0), pady=4, sticky="ew")

        self.boton_cancelar_edicion = boton_neon(card, "Cancelar edición", CARD_BORDE, "#3A4570", self.f_boton,
                   comando=self.cancelar_edicion, ancho=30, pady=pady_boton)
        # No se empaqueta aquí: sólo aparece mientras se edita un juego existente.

        boton_neon(card, "✕ Salir", ROSA_NEON, ROSA_NEON_HI, self.f_boton,
                   comando=self.salir, ancho=30, pady=pady_boton).pack(pady=(18, 0))

    # -- página 2: consulta -----------------------------------------------
    def _crear_pagina_consulta(self):
        card = tk.Frame(self.fondo, bg=CARD_BG, highlightbackground=CARD_BORDE,
                         highlightthickness=1, padx=self.pad_card, pady=int(self.pad_card * 0.8))
        self.card_consulta = card
        pady_boton = max(6, self.pad_card // 2)

        self._fila_logo(card, pady=(0, 8))

        encabezado = tk.Frame(card, bg=CARD_BG)
        encabezado.pack(fill="x")
        boton_neon(encabezado, "⬅ Volver", AZUL_NEON, AZUL_NEON_HI, self.f_campo,
                   comando=self.mostrar_formulario, ancho=9, pady=pady_boton).pack(side="left")
        tk.Label(encabezado, text="★ Juegos Registrados", font=self.f_encabezado,
                 bg=CARD_BG, fg=VERDE_NEON).pack(side="left", padx=15)

        buscador = tk.Frame(card, bg=CARD_BG)
        buscador.pack(fill="x", pady=(14, 8))
        tk.Label(buscador, text="Buscar:", bg=CARD_BG, fg=TEXTO_TENUE, font=self.f_subtitulo).pack(side="left")
        self.entrada_busqueda = tk.Entry(buscador, font=self.f_campo, bg=CAMPO_BG, fg=TEXTO_CLARO,
                                          insertbackground=TEXTO_CLARO, relief="flat")
        self.entrada_busqueda.pack(side="left", fill="x", expand=True,
                                    ipady=max(4, self.pad_card // 4), padx=8)
        self.entrada_busqueda.bind("<KeyRelease>", lambda e: self.consultar())

        estilo = ttk.Style()
        estilo.theme_use("clam")
        estilo.configure("Neon.Treeview", background=CAMPO_BG, fieldbackground=CAMPO_BG,
                          foreground=TEXTO_CLARO, rowheight=self.alto_fila_tabla,
                          font=self.f_campo, borderwidth=0)
        estilo.configure("Neon.Treeview.Heading", background=CARD_BG, foreground=VERDE_NEON,
                          font=self.f_etiqueta, borderwidth=0)
        estilo.map("Neon.Treeview", background=[("selected", AZUL_NEON)])

        # Anchos de columna calculados para que la tabla quepa en el ancho
        # real disponible de la ventana (evita que se desborde del celular).
        ancho_disponible = max(300, self.ancho_ventana - 2 * self.pad_card - 40)
        base = {"ID": 45, "Nombre": 150, "Desarrollador": 170, "Genero": 110,
                "Descripcion": 220, "Link": 170}
        escala_col = ancho_disponible / sum(base.values())
        escala_col = max(0.6, min(escala_col, 2.6))
        anchos = {k: int(v * escala_col) for k, v in base.items()}
        titulos = {"ID": "ID", "Nombre": "Nombre", "Desarrollador": "Desarrollador",
                   "Genero": "Género", "Descripcion": "Descripción", "Link": "Link"}

        contenedor_tabla = tk.Frame(card, bg=CARD_BG)
        contenedor_tabla.pack(fill="both", expand=True, pady=(0, 8))

        columnas_tabla = ("ID", "Nombre", "Desarrollador", "Genero", "Descripcion", "Link")
        self.tabla = ttk.Treeview(contenedor_tabla, columns=columnas_tabla,
                                   show="headings", height=8, style="Neon.Treeview")
        barra_scroll_v = ttk.Scrollbar(contenedor_tabla, orient="vertical", command=self.tabla.yview)
        barra_scroll_h = ttk.Scrollbar(card, orient="horizontal", command=self.tabla.xview)
        self.tabla.configure(yscrollcommand=barra_scroll_v.set, xscrollcommand=barra_scroll_h.set)

        for col, ancho in anchos.items():
            self.tabla.heading(col, text=titulos[col])
            self.tabla.column(col, width=ancho, anchor="center" if col == "ID" else "w")
        self.tabla.tag_configure("par", background=CAMPO_BG)
        self.tabla.tag_configure("impar", background="#161B33")

        self.tabla.grid(row=0, column=0, sticky="nsew")
        barra_scroll_v.grid(row=0, column=1, sticky="ns")
        contenedor_tabla.rowconfigure(0, weight=1)
        contenedor_tabla.columnconfigure(0, weight=1)
        barra_scroll_h.pack(fill="x", pady=(0, 8))

        self.etiqueta_contador = tk.Label(card, text="", font=self.f_subtitulo, bg=CARD_BG, fg=TEXTO_TENUE)
        self.etiqueta_contador.pack(anchor="w")

        # -- acciones de administrador (requieren contraseña) --------------
        fila_acciones = tk.Frame(card, bg=CARD_BG)
        fila_acciones.pack(fill="x", pady=(10, 0))
        boton_neon(fila_acciones, "✎ Editar seleccionado", AZUL_NEON, AZUL_NEON_HI, self.f_boton,
                   comando=self.solicitar_edicion, ancho=26, pady=pady_boton).pack(fill="x", pady=3)
        boton_neon(fila_acciones, "Eliminar seleccionado", ROSA_NEON, ROSA_NEON_HI, self.f_boton,
                   comando=self.solicitar_eliminacion, ancho=26, pady=pady_boton).pack(fill="x", pady=3)
        boton_neon(fila_acciones, "Cambiar contraseña", CARD_BORDE, "#3A4570", self.f_boton,
                   comando=self.solicitar_cambio_clave, ancho=26, pady=pady_boton).pack(fill="x", pady=3)

    # -- navegación entre páginas ------------------------------------------
    def ir_a_consulta(self):
        self.consultar()
        self.fondo.itemconfigure(self.item_formulario, state="hidden")
        self.fondo.itemconfigure(self.item_consulta, state="normal")

    def mostrar_formulario(self):
        self.fondo.itemconfigure(self.item_consulta, state="hidden")
        self.fondo.itemconfigure(self.item_formulario, state="normal")

    # -- lógica de negocio ---------------------------------------------------
    def _limpiar_formulario(self):
        self.entrada_nombre.delete(0, tk.END)
        self.entrada_desarrollador.delete(0, tk.END)
        self.combo_genero.set("")
        self.entrada_link.delete(0, tk.END)
        self.texto_descripcion.delete("1.0", "end")

    def cancelar_edicion(self, limpiar_campos=True):
        self.id_en_edicion = None
        self.boton_guardar.configure(text="✔ Guardar")
        self.boton_cancelar_edicion.pack_forget()
        self.etiqueta_modo.configure(text="")
        if limpiar_campos:
            self._limpiar_formulario()

    def guardar(self):
        nombre = self.entrada_nombre.get().strip()
        desarrollador = self.entrada_desarrollador.get().strip()
        genero = self.combo_genero.get().strip()
        link = self.entrada_link.get().strip()
        descripcion = self.texto_descripcion.get("1.0", "end").strip()

        if not nombre or not desarrollador or not genero:
            self.etiqueta_estado.configure(text="⚠ Nombre, desarrollador y género son obligatorios.",
                                            fg=ERROR_COLOR)
            return

        if self.id_en_edicion is None:
            if not insertar_juego(nombre, desarrollador, genero, descripcion, link):
                self.etiqueta_estado.configure(
                    text="⚠ No se pudo guardar: revisa tu conexión a internet.", fg=ERROR_COLOR)
                return
            mensaje = "✔ ¡Juego guardado correctamente!"
        else:
            if not actualizar_juego(self.id_en_edicion, nombre, desarrollador, genero, descripcion, link):
                self.etiqueta_estado.configure(
                    text="⚠ No se pudo guardar el cambio: revisa tu conexión a internet.", fg=ERROR_COLOR)
                return
            mensaje = "✔ ¡Cambios guardados!"
            self.cancelar_edicion(limpiar_campos=False)

        self.etiqueta_estado.configure(text=mensaje, fg=VERDE_NEON)
        self._limpiar_formulario()
        self.root.after(2200, lambda: self.etiqueta_estado.configure(text=""))

    def consultar(self):
        self.tabla.delete(*self.tabla.get_children())
        filtro = self.entrada_busqueda.get().strip()
        juegos = obtener_juegos(filtro)
        if juegos is None:
            self.etiqueta_contador.configure(text="⚠ Sin conexión a la base de datos. Revisa tu internet.")
            return
        for i, juego in enumerate(juegos):
            id_j, nombre, desarrollador, genero, descripcion, link = juego
            descripcion_visible = " ".join(descripcion.split())  # sin saltos de línea en la tabla
            valores = (id_j, nombre, desarrollador, genero, descripcion_visible, link)
            etiqueta = "par" if i % 2 == 0 else "impar"
            self.tabla.insert("", tk.END, values=valores, tags=(etiqueta,))
        self.etiqueta_contador.configure(text=f"{len(juegos)} juego(s) registrado(s).")

    # -- edición, eliminación y contraseña de administrador ------------------
    def _fila_seleccionada(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            messagebox.showwarning("Sin selección", "Primero toca un juego de la lista para seleccionarlo.")
            return None
        return self.tabla.item(seleccion[0], "values")

    def _pedir_clave(self, titulo):
        intento = simpledialog.askstring(titulo, "Contraseña de administrador:",
                                          show="*", parent=self.root)
        if intento is None:
            return False  # el usuario canceló el cuadro de diálogo
        if not verificar_clave(intento):
            messagebox.showerror("Contraseña incorrecta",
                                  "La contraseña no es válida (o no hay conexión a internet).")
            return False
        return True

    def solicitar_edicion(self):
        fila = self._fila_seleccionada()
        if fila is None:
            return
        if not self._pedir_clave("Editar juego"):
            return
        id_juego, nombre, desarrollador, genero, descripcion, link = fila
        self.id_en_edicion = int(id_juego)
        self.mostrar_formulario()
        self._limpiar_formulario()
        self.entrada_nombre.insert(0, nombre)
        self.entrada_desarrollador.insert(0, desarrollador)
        self.combo_genero.set(genero)
        self.entrada_link.insert(0, link)
        self.texto_descripcion.insert("1.0", descripcion)
        self.boton_guardar.configure(text="✔ Guardar cambios")
        self.boton_cancelar_edicion.pack(pady=(8, 0), fill="x")
        self.etiqueta_modo.configure(text=f"Editando: {nombre}")

    def solicitar_eliminacion(self):
        fila = self._fila_seleccionada()
        if fila is None:
            return
        if not self._pedir_clave("Eliminar juego"):
            return
        id_juego, nombre = fila[0], fila[1]
        if messagebox.askyesno("Confirmar eliminación", f"¿Eliminar «{nombre}» de forma permanente?"):
            if eliminar_juego(id_juego):
                self.consultar()
            else:
                messagebox.showerror("Sin conexión", "No se pudo eliminar: revisa tu conexión a internet.")

    def solicitar_cambio_clave(self):
        if not self._pedir_clave("Cambiar contraseña"):
            return
        nueva = simpledialog.askstring("Nueva contraseña", "Escribe la nueva contraseña:",
                                        show="*", parent=self.root)
        if not nueva:
            return
        confirmacion = simpledialog.askstring("Confirmar contraseña", "Repite la nueva contraseña:",
                                               show="*", parent=self.root)
        if nueva != confirmacion:
            messagebox.showerror("No coincide", "Las dos contraseñas no son iguales. Intenta de nuevo.")
            return
        if cambiar_clave(nueva):
            messagebox.showinfo("Listo", "La contraseña se actualizó correctamente.")
        else:
            messagebox.showerror("Sin conexión", "No se pudo cambiar la contraseña: revisa tu conexión a internet.")

    def salir(self):
        self.fondo.detener()
        messagebox.showinfo("¡Hasta pronto!", "¡Adiós! Gracias por usar Calamity Studios.")
        self.root.destroy()


if __name__ == "__main__":
    CalamityStudiosApp()
