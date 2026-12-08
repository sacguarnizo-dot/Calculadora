import math
import os
import re

from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.screenmanager import SlideTransition
from kivy.uix.widget import Widget
from kivy.utils import platform
from kivymd.app import MDApp
from kivymd.toast import toast
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton
from kivymd.uix.card import MDCard
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.label import MDIcon, MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.textfield import MDTextField

from BD_calculadora import BaseDatos

# Paleta refinada: Obsidian Nocturno + Índigo Eléctrico, Cian y Esmeralda
COLOR_FONDO = "#07090E"
COLOR_SUPERFICIE = "#10141F"
COLOR_SUPERFICIE_ALT = "#141A29"
COLOR_BORDE = "#1E263B"
COLOR_BORDE_SCI = "#23304C"
COLOR_BORDE_OP = "#2C3566"
COLOR_BORDE_LIMPIAR = "#40212E"
COLOR_BORDE_ACENTO = "#344473"
COLOR_PILL = "#181E2E"
COLOR_TECLA_NUM = "#141926"
COLOR_TECLA_SCI = "#151E30"
COLOR_TECLA_OP = "#1C2242"
COLOR_TECLA_LIMPIAR = "#281720"
COLOR_ACENTO_PRIMARIO = "#5548F5"
COLOR_ACENTO_INDIGO = "#8B93FF"
COLOR_ACENTO_CIAN = "#22D3EE"
COLOR_ACENTO_CIAN_SUAVE = "#7DD3FC"
COLOR_ACENTO_ESMERALDA = "#34D399"
COLOR_PELIGRO = "#FB7185"
COLOR_BORRAR = "#FBBF24"
COLOR_TEXTO_PRIMARIO = "#F8FAFC"
COLOR_TEXTO_SECUNDARIO = "#94A3B8"


class BotonMovil(MDCard):
    """Botón táctil redondeado con borde sutil para la interfaz móvil."""

    def __init__(
        self,
        texto="",
        icono=None,
        color_fondo=COLOR_TECLA_NUM,
        color_borde=None,
        color_texto=COLOR_TEXTO_PRIMARIO,
        tamano_fuente=21,
        radio=18,
        negrita=True,
        on_press_callback=None,
        **kwargs,
    ):
        kwargs.setdefault("size_hint", (1, 1))
        card_kwargs = dict(
            md_bg_color=color_fondo,
            radius=[dp(radio)],
            elevation=0,
            ripple_behavior=True,
            **kwargs,
        )
        if color_borde:
            card_kwargs["line_color"] = color_borde
            card_kwargs["line_width"] = 1

        super().__init__(**card_kwargs)
        contenedor = AnchorLayout(anchor_x="center", anchor_y="center")

        if icono:
            self.contenido = MDIcon(
                icon=icono,
                theme_text_color="Custom",
                text_color=color_texto,
                font_size=sp(tamano_fuente),
                halign="center",
                valign="middle",
            )
        else:
            self.contenido = MDLabel(
                text=texto,
                halign="center",
                valign="middle",
                bold=negrita,
                font_size=sp(tamano_fuente),
                theme_text_color="Custom",
                text_color=color_texto,
            )
            self.contenido.bind(size=self.contenido.setter("text_size"))

        contenedor.add_widget(self.contenido)
        self.add_widget(contenedor)

        if on_press_callback is not None:
            self.bind(on_release=on_press_callback)


class PillSuperior(MDCard):
    """Botón tipo cápsula compacto para barras de navegación y filtros."""

    def __init__(
        self,
        texto,
        icono=None,
        color_fondo=COLOR_PILL,
        color_borde=COLOR_BORDE,
        color_texto=COLOR_TEXTO_PRIMARIO,
        ancho=None,
        altura=36,
        tamano_fuente=13,
        on_press_callback=None,
    ):
        card_kwargs = dict(
            orientation="horizontal",
            md_bg_color=color_fondo,
            radius=[dp(altura / 2)],
            elevation=0,
            ripple_behavior=True,
            size_hint=(None, None),
            height=dp(altura),
            padding=[dp(11), 0, dp(11), 0],
            spacing=dp(5),
        )
        if color_borde:
            card_kwargs["line_color"] = color_borde
            card_kwargs["line_width"] = 1
        super().__init__(**card_kwargs)

        if ancho is not None:
            self.width = dp(ancho)
        else:
            self.bind(minimum_width=self.setter("width"))

        if icono:
            self.icono_widget = MDIcon(
                icon=icono,
                theme_text_color="Custom",
                text_color=color_texto,
                font_size=sp(tamano_fuente + 3),
                adaptive_size=True,
                pos_hint={"center_y": 0.5},
            )
            self.add_widget(self.icono_widget)
        else:
            self.icono_widget = None

        self.lbl_texto = MDLabel(
            text=texto,
            halign="center",
            valign="middle",
            bold=True,
            font_size=sp(tamano_fuente),
            theme_text_color="Custom",
            text_color=color_texto,
            adaptive_width=ancho is None,
            pos_hint={"center_y": 0.5},
        )
        if ancho is not None:
            self.lbl_texto.bind(size=self.lbl_texto.setter("text_size"))
        self.add_widget(self.lbl_texto)

        if on_press_callback is not None:
            self.bind(on_release=on_press_callback)


class CalculadoraApp(MDApp):

    def build(self):
        self.title = "Calculadora Científica"
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Indigo"
        self.theme_cls.accent_palette = "Cyan"

        # Simular tamaño de pantalla móvil al ejecutar en escritorio
        if platform not in ("android", "ios"):
            Window.size = (390, 780)

        self.expresion = ""
        self.entrada_actual = "0"
        self.reiniciar_siguiente = False
        self.es_grados = True
        self.integral_en_grados = False
        self.cientifica_visible = False
        self.memoria = 0.0
        self.botones_memoria = {}
        self.ultimo_resultado_integral = None
        self.filtro_historial = "todos"
        self.botones_filtro_hist = {}

        os.makedirs(self.user_data_dir, exist_ok=True)
        self.bd = BaseDatos(
            os.path.join(self.user_data_dir, "calculadora.db")
        )

        self.gestor_pantallas = MDScreenManager()
        self.gestor_pantallas.add_widget(self._construir_pantalla_calculadora())
        self.gestor_pantallas.add_widget(self._construir_pantalla_integral())
        self.gestor_pantallas.add_widget(self._construir_pantalla_historial())

        Window.bind(on_key_down=self._al_presionar_tecla_fisica)
        self.consultar_historial(None)

        return self.gestor_pantallas

    def _crear_contenedor_movil(self):
        """Contenedor centrado con ancho máximo móvil para evitar estiramiento en escritorio."""
        return MDBoxLayout(
            orientation="vertical",
            size_hint_max_x=dp(460),
            pos_hint={"center_x": 0.5},
            padding=[dp(14), dp(12), dp(14), dp(14)],
            spacing=dp(10),
        )

    def _construir_pantalla_calculadora(self):
        pantalla = MDScreen(name="calculadora", md_bg_color=COLOR_FONDO)
        self.layout_calc = self._crear_contenedor_movil()

        # --- Barra superior ---
        barra_superior = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(40),
            spacing=dp(6),
        )

        self.btn_modo_angulo = PillSuperior(
            texto="DEG",
            color_fondo=COLOR_PILL,
            color_borde=COLOR_BORDE,
            color_texto=COLOR_ACENTO_CIAN,
            ancho=58,
            on_press_callback=self.cambiar_modo_angulo,
        )

        self.btn_cientifica = PillSuperior(
            texto="SCI",
            icono="function-variant",
            color_fondo=COLOR_PILL,
            color_borde=COLOR_BORDE,
            color_texto=COLOR_TEXTO_PRIMARIO,
            on_press_callback=self.alternar_cientifica,
        )

        btn_integral = PillSuperior(
            texto="∫ dx",
            color_fondo=COLOR_TECLA_OP,
            color_borde=COLOR_BORDE_OP,
            color_texto=COLOR_ACENTO_INDIGO,
            on_press_callback=lambda *_: self.ir_a_integral(),
        )

        boton_historial = PillSuperior(
            texto="Historial",
            icono="history",
            color_fondo=COLOR_PILL,
            color_borde=COLOR_BORDE,
            color_texto=COLOR_TEXTO_PRIMARIO,
            on_press_callback=lambda *_: self.ir_a_historial(),
        )

        barra_superior.add_widget(self.btn_modo_angulo)
        barra_superior.add_widget(self.btn_cientifica)
        barra_superior.add_widget(btn_integral)
        barra_superior.add_widget(Widget(size_hint_x=1))
        barra_superior.add_widget(boton_historial)

        # --- Pantalla de resultados ---
        self.panel_pantalla = MDCard(
            orientation="vertical",
            md_bg_color=COLOR_SUPERFICIE,
            line_color=COLOR_BORDE,
            line_width=1,
            radius=[dp(22)],
            elevation=0,
            size_hint_y=0.28,
            padding=[dp(18), dp(10), dp(12), dp(12)],
            spacing=dp(2),
        )

        fila_estado = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(28),
            spacing=dp(6),
        )

        self.lbl_memoria = MDLabel(
            text="",
            halign="left",
            valign="middle",
            font_size=sp(12),
            bold=True,
            theme_text_color="Custom",
            text_color=COLOR_ACENTO_CIAN,
        )
        self.lbl_memoria.bind(size=self.lbl_memoria.setter("text_size"))

        self.lbl_estado_modo = MDLabel(
            text="DEG",
            halign="right",
            valign="middle",
            font_size=sp(12),
            bold=True,
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_SECUNDARIO,
        )
        self.lbl_estado_modo.bind(size=self.lbl_estado_modo.setter("text_size"))

        btn_copiar = MDIconButton(
            icon="content-copy",
            icon_size=sp(17),
            size_hint=(None, None),
            size=(dp(28), dp(28)),
            theme_icon_color="Custom",
            icon_color=COLOR_TEXTO_SECUNDARIO,
            pos_hint={"center_y": 0.5},
            on_release=lambda *_: self.copiar_resultado(),
        )

        fila_estado.add_widget(self.lbl_memoria)
        fila_estado.add_widget(self.lbl_estado_modo)
        fila_estado.add_widget(btn_copiar)

        self.lbl_expresion = MDLabel(
            text="",
            halign="right",
            valign="bottom",
            font_size=sp(16),
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_SECUNDARIO,
            size_hint_y=0.34,
            padding=[0, 0, dp(6), 0],
        )
        self.lbl_expresion.bind(size=self.lbl_expresion.setter("text_size"))

        self.lbl_display = MDLabel(
            text="0",
            halign="right",
            valign="bottom",
            bold=True,
            font_size=sp(44),
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_PRIMARIO,
            size_hint_y=0.48,
            padding=[0, 0, dp(6), 0],
        )
        self.lbl_display.bind(size=self.lbl_display.setter("text_size"))

        self.lbl_preview_calc = MDLabel(
            text="",
            halign="right",
            valign="middle",
            bold=True,
            font_size=sp(14),
            theme_text_color="Custom",
            text_color=COLOR_ACENTO_ESMERALDA,
            size_hint_y=0.18,
            padding=[0, 0, dp(6), 0],
        )
        self.lbl_preview_calc.bind(size=self.lbl_preview_calc.setter("text_size"))

        self.panel_pantalla.add_widget(fila_estado)
        self.panel_pantalla.add_widget(self.lbl_expresion)
        self.panel_pantalla.add_widget(self.lbl_display)
        self.panel_pantalla.add_widget(self.lbl_preview_calc)

        # --- Fila de memoria ---
        fila_memoria = MDGridLayout(
            cols=5,
            size_hint_y=None,
            height=dp(36),
            spacing=dp(6),
        )

        for texto_mem in ["MC", "MR", "M+", "M-", "MS"]:
            btn_mem = BotonMovil(
                texto=texto_mem,
                color_fondo=COLOR_SUPERFICIE,
                color_borde=COLOR_BORDE,
                color_texto=COLOR_TEXTO_SECUNDARIO,
                tamano_fuente=13,
                radio=12,
                on_press_callback=lambda instancia, acc=texto_mem: self.accion_memoria(acc),
            )
            self.botones_memoria[texto_mem] = btn_mem
            fila_memoria.add_widget(btn_mem)

        # --- Panel científico (ocultable sin superposición) ---
        self.panel_cientifico = MDGridLayout(
            cols=5,
            size_hint_y=0.25,
            spacing=dp(7),
        )

        botones_sci = [
            "sin", "cos", "tan", "log", "ln",
            "(", ")", "^", "√", "π",
            "e", "!", "1/x", "|x|", "EXP",
        ]

        for texto_sci in botones_sci:
            es_parentesis = texto_sci in ("(", ")")
            btn_sci = BotonMovil(
                texto=texto_sci,
                color_fondo=COLOR_TECLA_SCI,
                color_borde=COLOR_BORDE_SCI,
                color_texto=COLOR_TEXTO_PRIMARIO if es_parentesis else COLOR_ACENTO_CIAN_SUAVE,
                tamano_fuente=15,
                radio=14,
                on_press_callback=lambda instancia, t=texto_sci: self.procesar_tecla(t),
            )
            self.panel_cientifico.add_widget(btn_sci)

        # --- Teclado principal ---
        self.teclado_principal = MDGridLayout(
            cols=4,
            size_hint_y=0.72,
            spacing=dp(9),
        )

        botones_main = [
            "C", "CE", "⌫", "÷",
            "7", "8", "9", "×",
            "4", "5", "6", "-",
            "1", "2", "3", "+",
            "±", "0", ".", "=",
        ]

        for texto_btn in botones_main:
            if texto_btn in ("C", "CE"):
                bg, border, fg, fsize = COLOR_TECLA_LIMPIAR, COLOR_BORDE_LIMPIAR, COLOR_PELIGRO, 19
                icono = None
            elif texto_btn == "⌫":
                bg, border, fg, fsize = COLOR_PILL, COLOR_BORDE, COLOR_BORRAR, 22
                icono = "backspace-outline"
            elif texto_btn in ("÷", "×", "-", "+"):
                bg, border, fg, fsize = COLOR_TECLA_OP, COLOR_BORDE_OP, COLOR_ACENTO_INDIGO, 25
                icono = None
            elif texto_btn == "=":
                bg, border, fg, fsize = COLOR_ACENTO_PRIMARIO, COLOR_ACENTO_INDIGO, "#FFFFFF", 26
                icono = None
            elif texto_btn == "±":
                bg, border, fg, fsize = COLOR_TECLA_NUM, COLOR_BORDE, COLOR_TEXTO_SECUNDARIO, 21
                icono = None
            else:
                bg, border, fg, fsize = COLOR_TECLA_NUM, COLOR_BORDE, COLOR_TEXTO_PRIMARIO, 22
                icono = None

            btn = BotonMovil(
                texto="" if icono else texto_btn,
                icono=icono,
                color_fondo=bg,
                color_borde=border,
                color_texto=fg,
                tamano_fuente=fsize,
                radio=18,
                on_press_callback=lambda instancia, t=texto_btn: self.procesar_tecla(t),
            )
            self.teclado_principal.add_widget(btn)

        self.layout_calc.add_widget(barra_superior)
        self.layout_calc.add_widget(self.panel_pantalla)
        self.layout_calc.add_widget(fila_memoria)
        self.layout_calc.add_widget(self.teclado_principal)

        pantalla.add_widget(self.layout_calc)
        return pantalla

    def _crear_campo_texto(self, hint_text, texto="", font_size=16):
        """Crea un MDTextField con la paleta Índigo/Cian y sin helper_text superpuesto."""
        return MDTextField(
            hint_text=hint_text,
            text=texto,
            mode="rectangle",
            font_size=sp(font_size),
            line_color_normal=COLOR_BORDE_ACENTO,
            line_color_focus=COLOR_ACENTO_INDIGO,
            text_color_normal=COLOR_TEXTO_PRIMARIO,
            text_color_focus="#FFFFFF",
            hint_text_color_normal=COLOR_TEXTO_SECUNDARIO,
            hint_text_color_focus=COLOR_ACENTO_CIAN,
        )

    def _construir_pantalla_integral(self):
        pantalla_int = MDScreen(name="integral", md_bg_color=COLOR_FONDO)
        layout_int = self._crear_contenedor_movil()

        # --- Barra superior ---
        barra_int = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(42),
            spacing=dp(8),
        )

        btn_volver = PillSuperior(
            texto="Volver",
            icono="arrow-left",
            color_fondo=COLOR_PILL,
            color_borde=COLOR_BORDE,
            color_texto=COLOR_TEXTO_PRIMARIO,
            on_press_callback=lambda *_: self.ir_a_calculadora(),
        )

        lbl_titulo = MDLabel(
            text="Integral Definida",
            halign="center",
            valign="middle",
            bold=True,
            font_size=sp(18),
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_PRIMARIO,
        )
        lbl_titulo.bind(size=lbl_titulo.setter("text_size"))

        btn_limpiar_campos = PillSuperior(
            texto="Limpiar",
            color_fondo=COLOR_TECLA_LIMPIAR,
            color_borde=COLOR_BORDE_LIMPIAR,
            color_texto=COLOR_PELIGRO,
            on_press_callback=lambda *_: self._limpiar_integral(),
        )

        barra_int.add_widget(btn_volver)
        barra_int.add_widget(lbl_titulo)
        barra_int.add_widget(btn_limpiar_campos)

        scroll = MDScrollView()
        cuerpo = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            spacing=dp(12),
            padding=[0, dp(2), 0, dp(12)],
        )

        # --- Vista previa matemática en vivo ---
        tarjeta_preview = MDCard(
            orientation="horizontal",
            md_bg_color=COLOR_SUPERFICIE_ALT,
            line_color=COLOR_BORDE_ACENTO,
            line_width=1,
            radius=[dp(18)],
            elevation=0,
            size_hint_y=None,
            height=dp(92),
            padding=[dp(14), dp(10), dp(12), dp(10)],
            spacing=dp(10),
        )

        col_simbolo = MDBoxLayout(
            orientation="vertical",
            size_hint_x=None,
            width=dp(46),
        )

        self.lbl_prev_b = MDLabel(
            text="3",
            halign="center",
            valign="middle",
            bold=True,
            font_size=sp(12),
            theme_text_color="Custom",
            text_color=COLOR_ACENTO_CIAN,
            size_hint_y=None,
            height=dp(18),
        )
        self.lbl_prev_b.bind(size=self.lbl_prev_b.setter("text_size"))

        lbl_simbolo_int = MDLabel(
            text="∫",
            halign="center",
            valign="middle",
            bold=True,
            font_size=sp(32),
            theme_text_color="Custom",
            text_color=COLOR_ACENTO_INDIGO,
        )
        lbl_simbolo_int.bind(size=lbl_simbolo_int.setter("text_size"))

        self.lbl_prev_a = MDLabel(
            text="0",
            halign="center",
            valign="middle",
            bold=True,
            font_size=sp(12),
            theme_text_color="Custom",
            text_color=COLOR_ACENTO_CIAN,
            size_hint_y=None,
            height=dp(18),
        )
        self.lbl_prev_a.bind(size=self.lbl_prev_a.setter("text_size"))

        col_simbolo.add_widget(self.lbl_prev_b)
        col_simbolo.add_widget(lbl_simbolo_int)
        col_simbolo.add_widget(self.lbl_prev_a)

        col_preview_texto = MDBoxLayout(
            orientation="vertical",
            spacing=dp(4),
        )
        self.lbl_prev_fx = MDLabel(
            text="(x^2) dx",
            halign="left",
            valign="middle",
            bold=True,
            font_size=sp(18),
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_PRIMARIO,
            shorten=True,
            shorten_from="right",
        )
        self.lbl_prev_fx.bind(size=self.lbl_prev_fx.setter("text_size"))

        self.lbl_prev_sub = MDLabel(
            text="Simpson adaptativo",
            halign="left",
            valign="middle",
            font_size=sp(11),
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_SECUNDARIO,
            size_hint_y=None,
            height=dp(18),
        )
        self.lbl_prev_sub.bind(size=self.lbl_prev_sub.setter("text_size"))

        col_preview_texto.add_widget(self.lbl_prev_fx)
        col_preview_texto.add_widget(self.lbl_prev_sub)

        self.btn_modo_integral = PillSuperior(
            texto="RAD",
            color_fondo=COLOR_PILL,
            color_borde=COLOR_BORDE_ACENTO,
            color_texto=COLOR_ACENTO_CIAN,
            ancho=56,
            altura=32,
            tamano_fuente=12,
            on_press_callback=lambda *_: self._alternar_modo_integral(),
        )
        self.btn_modo_integral.pos_hint = {"center_y": 0.5}

        tarjeta_preview.add_widget(col_simbolo)
        tarjeta_preview.add_widget(col_preview_texto)
        tarjeta_preview.add_widget(self.btn_modo_integral)

        # --- Tarjeta de formulario ---
        tarjeta_form = MDCard(
            orientation="vertical",
            md_bg_color=COLOR_SUPERFICIE,
            line_color=COLOR_BORDE,
            line_width=1,
            radius=[dp(20)],
            elevation=0,
            size_hint_y=None,
            padding=[dp(16), dp(14), dp(16), dp(16)],
            spacing=dp(10),
        )
        tarjeta_form.bind(minimum_height=tarjeta_form.setter("height"))

        self.txt_funcion_integral = self._crear_campo_texto(
            hint_text="Función f(x)",
            texto="x^2",
            font_size=17,
        )

        lbl_ejemplo = MDLabel(
            text="Ej: x^2 + sin(x),  2x*exp(-x),  sqrt(x+1)",
            font_size=sp(11),
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_SECUNDARIO,
            adaptive_height=True,
        )

        # Chips rápidos de inserción matemática (2 filas × 5 columnas)
        chips_grid = MDGridLayout(
            cols=5,
            size_hint_y=None,
            height=dp(76),
            spacing=dp(6),
        )
        for chip in ["x", "^", "(", ")", "pi", "sin(", "cos(", "sqrt(", "ln(", "exp("]:
            btn_chip = BotonMovil(
                texto=chip,
                color_fondo=COLOR_TECLA_SCI,
                color_borde=COLOR_BORDE_SCI,
                color_texto=COLOR_ACENTO_CIAN_SUAVE,
                tamano_fuente=12,
                radio=11,
                on_press_callback=lambda inst, c=chip: self._insertar_en_funcion(c),
            )
            chips_grid.add_widget(btn_chip)

        # Límites inferior y superior
        fila_limites = MDGridLayout(
            cols=2,
            size_hint_y=None,
            height=dp(60),
            spacing=dp(10),
        )

        self.txt_limite_a = self._crear_campo_texto(
            hint_text="Límite inferior (a)",
            texto="0",
            font_size=16,
        )
        self.txt_limite_b = self._crear_campo_texto(
            hint_text="Límite superior (b)",
            texto="3",
            font_size=16,
        )

        fila_limites.add_widget(self.txt_limite_a)
        fila_limites.add_widget(self.txt_limite_b)

        # Presets rápidos de límites
        fila_presets = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(32),
            spacing=dp(6),
        )
        lbl_rapido = MDLabel(
            text="Límites:",
            size_hint_x=None,
            width=dp(58),
            font_size=sp(11),
            bold=True,
            valign="middle",
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_SECUNDARIO,
        )
        lbl_rapido.bind(size=lbl_rapido.setter("text_size"))
        fila_presets.add_widget(lbl_rapido)

        for lim_a, lim_b in [("0", "1"), ("0", "pi"), ("-1", "1"), ("1", "e")]:
            btn_preset = BotonMovil(
                texto=f"[{lim_a}, {lim_b}]",
                color_fondo=COLOR_PILL,
                color_borde=COLOR_BORDE,
                color_texto=COLOR_TEXTO_SECUNDARIO,
                tamano_fuente=11,
                radio=10,
                on_press_callback=lambda inst, a=lim_a, b=lim_b: self._aplicar_limites(a, b),
            )
            fila_presets.add_widget(btn_preset)

        btn_calcular_int = BotonMovil(
            texto="Calcular Integral",
            color_fondo=COLOR_ACENTO_PRIMARIO,
            color_borde=COLOR_ACENTO_INDIGO,
            color_texto="#FFFFFF",
            tamano_fuente=16,
            radio=14,
            size_hint=(1, None),
            height=dp(48),
            on_press_callback=lambda *_: self.calcular_integral(),
        )

        self.txt_funcion_integral.bind(text=self._actualizar_preview_integral)
        self.txt_limite_a.bind(text=self._actualizar_preview_integral)
        self.txt_limite_b.bind(text=self._actualizar_preview_integral)

        tarjeta_form.add_widget(self.txt_funcion_integral)
        tarjeta_form.add_widget(lbl_ejemplo)
        tarjeta_form.add_widget(chips_grid)
        tarjeta_form.add_widget(fila_limites)
        tarjeta_form.add_widget(fila_presets)
        tarjeta_form.add_widget(btn_calcular_int)

        # --- Tarjeta de resultado de integral ---
        self.tarjeta_resultado_int = MDCard(
            orientation="vertical",
            md_bg_color=COLOR_SUPERFICIE,
            line_color=COLOR_BORDE,
            line_width=1,
            radius=[dp(20)],
            elevation=0,
            size_hint_y=None,
            padding=[dp(16), dp(14), dp(16), dp(14)],
            spacing=dp(10),
        )
        self.tarjeta_resultado_int.bind(
            minimum_height=self.tarjeta_resultado_int.setter("height")
        )

        self.lbl_integral_expr = MDLabel(
            text="Resultado",
            font_size=sp(12),
            bold=True,
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_SECUNDARIO,
            adaptive_height=True,
        )

        self.lbl_integral_valor = MDLabel(
            text="Presiona Calcular Integral",
            font_size=sp(24),
            bold=True,
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_PRIMARIO,
            adaptive_height=True,
        )

        fila_acciones_int = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(42),
            spacing=dp(8),
        )

        self.btn_usar_integral = BotonMovil(
            texto="Usar en calculadora",
            color_fondo=COLOR_TECLA_OP,
            color_borde=COLOR_BORDE_OP,
            color_texto=COLOR_ACENTO_INDIGO,
            tamano_fuente=14,
            radio=12,
            on_press_callback=lambda *_: self._usar_resultado_integral(),
        )
        self.btn_copiar_integral = BotonMovil(
            icono="content-copy",
            color_fondo=COLOR_PILL,
            color_borde=COLOR_BORDE,
            color_texto=COLOR_ACENTO_CIAN,
            tamano_fuente=18,
            radio=12,
            size_hint=(None, 1),
            width=dp(48),
            on_press_callback=lambda *_: self._copiar_resultado_integral(),
        )
        self._habilitar_acciones_integral(False)

        fila_acciones_int.add_widget(self.btn_usar_integral)
        fila_acciones_int.add_widget(self.btn_copiar_integral)

        self.tarjeta_resultado_int.add_widget(self.lbl_integral_expr)
        self.tarjeta_resultado_int.add_widget(self.lbl_integral_valor)
        self.tarjeta_resultado_int.add_widget(fila_acciones_int)

        cuerpo.add_widget(tarjeta_preview)
        cuerpo.add_widget(tarjeta_form)
        cuerpo.add_widget(self.tarjeta_resultado_int)
        scroll.add_widget(cuerpo)

        layout_int.add_widget(barra_int)
        layout_int.add_widget(scroll)
        pantalla_int.add_widget(layout_int)
        return pantalla_int

    def _construir_pantalla_historial(self):
        pantalla_hist = MDScreen(name="historial", md_bg_color=COLOR_FONDO)
        layout_hist = self._crear_contenedor_movil()

        # --- Barra superior de historial ---
        barra_hist = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(42),
            spacing=dp(8),
        )

        btn_volver = PillSuperior(
            texto="Volver",
            icono="arrow-left",
            color_fondo=COLOR_PILL,
            color_borde=COLOR_BORDE,
            color_texto=COLOR_TEXTO_PRIMARIO,
            on_press_callback=lambda *_: self.ir_a_calculadora(),
        )

        self.lbl_titulo_historial = MDLabel(
            text="Historial",
            halign="center",
            valign="middle",
            bold=True,
            font_size=sp(18),
            theme_text_color="Custom",
            text_color=COLOR_TEXTO_PRIMARIO,
        )
        self.lbl_titulo_historial.bind(size=self.lbl_titulo_historial.setter("text_size"))

        btn_limpiar = PillSuperior(
            texto="Borrar",
            icono="delete-sweep-outline",
            color_fondo=COLOR_TECLA_LIMPIAR,
            color_borde=COLOR_BORDE_LIMPIAR,
            color_texto=COLOR_PELIGRO,
            on_press_callback=self.limpiar_historial,
        )

        barra_hist.add_widget(btn_volver)
        barra_hist.add_widget(self.lbl_titulo_historial)
        barra_hist.add_widget(btn_limpiar)

        # --- Filtros de historial ---
        barra_filtros = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(34),
            spacing=dp(8),
        )
        for clave, etiqueta in [
            ("todos", "Todos"),
            ("calculos", "Cálculos"),
            ("integrales", "Integrales"),
        ]:
            es_activo = clave == self.filtro_historial
            pill_filtro = PillSuperior(
                texto=etiqueta,
                color_fondo=COLOR_ACENTO_PRIMARIO if es_activo else COLOR_PILL,
                color_borde=COLOR_ACENTO_INDIGO if es_activo else COLOR_BORDE,
                color_texto="#FFFFFF" if es_activo else COLOR_TEXTO_SECUNDARIO,
                altura=32,
                tamano_fuente=12,
                on_press_callback=lambda inst, c=clave: self._cambiar_filtro_historial(c),
            )
            self.botones_filtro_hist[clave] = pill_filtro
            barra_filtros.add_widget(pill_filtro)
        barra_filtros.add_widget(Widget(size_hint_x=1))

        # --- Lista deslizable de cálculos ---
        self.lista_historial = MDBoxLayout(
            orientation="vertical",
            adaptive_height=True,
            spacing=dp(10),
            padding=[0, dp(2), 0, dp(10)],
        )

        scroll_hist = MDScrollView()
        scroll_hist.add_widget(self.lista_historial)

        layout_hist.add_widget(barra_hist)
        layout_hist.add_widget(barra_filtros)
        layout_hist.add_widget(scroll_hist)
        pantalla_hist.add_widget(layout_hist)
        return pantalla_hist

    def ir_a_historial(self):
        self.consultar_historial(None)
        self.gestor_pantallas.transition = SlideTransition(direction="left", duration=0.22)
        self.gestor_pantallas.current = "historial"

    def ir_a_integral(self):
        self.gestor_pantallas.transition = SlideTransition(direction="left", duration=0.22)
        self.gestor_pantallas.current = "integral"

    def ir_a_calculadora(self):
        self.gestor_pantallas.transition = SlideTransition(direction="right", duration=0.22)
        self.gestor_pantallas.current = "calculadora"

    def copiar_resultado(self, valor=None):
        texto = str(self.entrada_actual if valor is None else valor)
        if texto == "Error":
            return
        Clipboard.copy(texto)
        toast(f"Copiado: {texto}")

    def _alternar_modo_integral(self):
        self.integral_en_grados = not self.integral_en_grados
        self.btn_modo_integral.lbl_texto.text = (
            "DEG" if self.integral_en_grados else "RAD"
        )

    def _actualizar_preview_integral(self, *args):
        fx = self.txt_funcion_integral.text.strip() or "f(x)"
        a = self.txt_limite_a.text.strip() or "a"
        b = self.txt_limite_b.text.strip() or "b"
        self.lbl_prev_fx.text = f"({fx}) dx"
        self.lbl_prev_a.text = a
        self.lbl_prev_b.text = b

    def _aplicar_limites(self, lim_a, lim_b):
        self.txt_limite_a.text = lim_a
        self.txt_limite_b.text = lim_b

    def _habilitar_acciones_integral(self, activo):
        opacidad = 1.0 if activo else 0.4
        for btn in (self.btn_usar_integral, self.btn_copiar_integral):
            btn.disabled = not activo
            btn.opacity = opacidad

    def _copiar_resultado_integral(self):
        if not self.ultimo_resultado_integral:
            return
        self.copiar_resultado(self.ultimo_resultado_integral)

    def _insertar_en_funcion(self, fragmento):
        self.txt_funcion_integral.text += fragmento

    def _limpiar_integral(self):
        self.txt_funcion_integral.text = ""
        self.txt_limite_a.text = ""
        self.txt_limite_b.text = ""
        self.ultimo_resultado_integral = None
        self.lbl_integral_expr.text = "Resultado"
        self.lbl_integral_valor.text = "Presiona Calcular Integral"
        self.lbl_integral_valor.text_color = COLOR_TEXTO_PRIMARIO
        self.tarjeta_resultado_int.line_color = COLOR_BORDE
        self._habilitar_acciones_integral(False)

    def _preparar_expresion_integral(self, expr_cruda):
        expr = expr_cruda.strip()
        if not expr:
            raise ValueError("Expresión vacía")
        expr = (
            expr.replace("^", "**")
            .replace("×", "*")
            .replace("÷", "/")
            .replace("π", "pi")
            .replace("√", "sqrt")
        )
        # Multiplicación implícita segura (sin romper notación científica como 1e-3)
        expr = re.sub(r"(\d)(?![eE][+-]?\d)([a-zA-Z(])", r"\1*\2", expr)
        expr = re.sub(r"(\))([a-zA-Z0-9(])", r"\1*\2", expr)
        expr = re.sub(r"\b(x)\(", r"\1*(", expr)
        return expr

    def _evaluar_expr_matematica(self, expr_preparada, x_val=0.0):
        sin_fn = (lambda v: math.sin(math.radians(v))) if self.integral_en_grados else math.sin
        cos_fn = (lambda v: math.cos(math.radians(v))) if self.integral_en_grados else math.cos
        tan_fn = (lambda v: math.tan(math.radians(v))) if self.integral_en_grados else math.tan

        entorno = {
            "x": x_val,
            "sin": sin_fn,
            "cos": cos_fn,
            "tan": tan_fn,
            "asin": math.asin,
            "acos": math.acos,
            "atan": math.atan,
            "sinh": math.sinh,
            "cosh": math.cosh,
            "tanh": math.tanh,
            "log": math.log10,
            "log10": math.log10,
            "ln": math.log,
            "sqrt": math.sqrt,
            "abs": abs,
            "exp": math.exp,
            "pow": pow,
            "pi": math.pi,
            "e": math.e,
        }
        val = eval(expr_preparada, {"__builtins__": None}, entorno)
        val = float(val)
        if math.isnan(val) or math.isinf(val):
            raise ValueError("Resultado indeterminado")
        return val

    def _simpson_adaptativo(self, f, a, b, tol=1e-9, max_prof=14):
        def simpson_simple(x0, x1):
            xm = 0.5 * (x0 + x1)
            return (x1 - x0) / 6.0 * (f(x0) + 4.0 * f(xm) + f(x1))

        def rec(x0, x1, eps, s_total, prof):
            xm = 0.5 * (x0 + x1)
            s_izq = simpson_simple(x0, xm)
            s_der = simpson_simple(xm, x1)
            delta = s_izq + s_der - s_total
            if prof <= 0 or abs(delta) <= 15.0 * eps:
                return s_izq + s_der + delta / 15.0
            return (
                rec(x0, xm, eps * 0.5, s_izq, prof - 1)
                + rec(xm, x1, eps * 0.5, s_der, prof - 1)
            )

        subdivisiones = 8
        paso = (b - a) / subdivisiones
        suma = 0.0
        for i in range(subdivisiones):
            x0 = a + i * paso
            x1 = a + (i + 1) * paso
            s0 = simpson_simple(x0, x1)
            suma += rec(x0, x1, tol / subdivisiones, s0, max_prof)
        return suma

    def calcular_integral(self):
        expr_texto = self.txt_funcion_integral.text.strip()
        lim_a_texto = self.txt_limite_a.text.strip()
        lim_b_texto = self.txt_limite_b.text.strip()

        try:
            expr_f = self._preparar_expresion_integral(expr_texto)
            expr_a = self._preparar_expresion_integral(lim_a_texto)
            expr_b = self._preparar_expresion_integral(lim_b_texto)

            a = self._evaluar_expr_matematica(expr_a)
            b = self._evaluar_expr_matematica(expr_b)

            if a == b:
                resultado = 0.0
            else:
                signo = 1.0
                if a > b:
                    a, b = b, a
                    signo = -1.0

                def f(x):
                    return self._evaluar_expr_matematica(expr_f, x)

                resultado = signo * self._simpson_adaptativo(f, a, b)

            if abs(resultado) < 1e-11:
                resultado = 0.0

            formateado = self._formatear_numero(resultado)
            modo_int = "DEG" if self.integral_en_grados else "RAD"
            expr_hist = f"∫[{lim_a_texto}, {lim_b_texto}] ({expr_texto}) dx"
            self.bd.insertar_calculo(expr_hist, formateado, modo_int)
            self.consultar_historial(None)

            self.ultimo_resultado_integral = formateado
            self.lbl_integral_expr.text = expr_hist
            self.lbl_integral_valor.text = f"= {formateado}"
            self.lbl_integral_valor.text_color = COLOR_ACENTO_CIAN
            self.tarjeta_resultado_int.line_color = COLOR_BORDE_ACENTO
            self._habilitar_acciones_integral(True)
        except Exception:
            self.ultimo_resultado_integral = None
            self.lbl_integral_expr.text = "No se pudo evaluar la integral"
            self.lbl_integral_valor.text = "Revisa f(x) o los límites"
            self.lbl_integral_valor.text_color = COLOR_PELIGRO
            self.tarjeta_resultado_int.line_color = COLOR_BORDE_LIMPIAR
            self._habilitar_acciones_integral(False)

    def _usar_resultado_integral(self):
        if not self.ultimo_resultado_integral:
            return
        self.entrada_actual = self.ultimo_resultado_integral
        self.reiniciar_siguiente = True
        self._actualizar_pantalla()
        self.ir_a_calculadora()

    def cambiar_modo_angulo(self, instancia):
        self.es_grados = not self.es_grados
        modo = "DEG" if self.es_grados else "RAD"
        self.btn_modo_angulo.lbl_texto.text = modo
        self._actualizar_indicador_modo()

    def alternar_cientifica(self, instancia):
        self.cientifica_visible = not self.cientifica_visible

        if self.cientifica_visible:
            if self.panel_cientifico.parent is None:
                idx = self.layout_calc.children.index(self.teclado_principal)
                self.layout_calc.add_widget(self.panel_cientifico, index=idx + 1)
            self.panel_pantalla.size_hint_y = 0.21
            self.panel_cientifico.size_hint_y = 0.26
            self.teclado_principal.size_hint_y = 0.53
            self.btn_cientifica.md_bg_color = COLOR_ACENTO_PRIMARIO
            self.btn_cientifica.line_color = COLOR_ACENTO_INDIGO
            self.btn_cientifica.lbl_texto.text_color = "#FFFFFF"
            if self.btn_cientifica.icono_widget:
                self.btn_cientifica.icono_widget.text_color = "#FFFFFF"
        else:
            if self.panel_cientifico.parent is not None:
                self.layout_calc.remove_widget(self.panel_cientifico)
            self.panel_pantalla.size_hint_y = 0.28
            self.teclado_principal.size_hint_y = 0.72
            self.btn_cientifica.md_bg_color = COLOR_PILL
            self.btn_cientifica.line_color = COLOR_BORDE
            self.btn_cientifica.lbl_texto.text_color = COLOR_TEXTO_PRIMARIO
            if self.btn_cientifica.icono_widget:
                self.btn_cientifica.icono_widget.text_color = COLOR_TEXTO_PRIMARIO

        self._actualizar_indicador_modo()

    def _actualizar_indicador_modo(self):
        modo = "DEG" if self.es_grados else "RAD"
        self.lbl_estado_modo.text = f"{modo} • SCI" if self.cientifica_visible else modo

    def accion_memoria(self, accion):
        try:
            valor = float(self.entrada_actual)
        except ValueError:
            valor = 0.0

        if accion == "MC":
            self.memoria = 0.0
        elif accion == "MR":
            self.entrada_actual = self._formatear_numero(self.memoria)
            self.reiniciar_siguiente = True
        elif accion == "M+":
            self.memoria += valor
            self.reiniciar_siguiente = True
        elif accion == "M-":
            self.memoria -= valor
            self.reiniciar_siguiente = True
        elif accion == "MS":
            self.memoria = valor
            self.reiniciar_siguiente = True

        tiene_memoria = self.memoria != 0
        self.lbl_memoria.text = (
            f"M = {self._formatear_numero(self.memoria)}"
            if tiene_memoria else ""
        )
        for clave in ("MC", "MR"):
            if clave in self.botones_memoria:
                self.botones_memoria[clave].contenido.text_color = (
                    COLOR_ACENTO_CIAN if tiene_memoria else COLOR_TEXTO_SECUNDARIO
                )
        self._actualizar_pantalla()

    def _termina_en_cierre_parentesis(self):
        return self.expresion.rstrip().endswith(")") and self.reiniciar_siguiente

    def procesar_tecla(self, tecla):
        if tecla.isdigit():
            if self._termina_en_cierre_parentesis():
                self.expresion += " ×"
            if self.entrada_actual in ("0", "Error") or self.reiniciar_siguiente:
                self.entrada_actual = tecla
                self.reiniciar_siguiente = False
            else:
                self.entrada_actual += tecla

        elif tecla == ".":
            if self._termina_en_cierre_parentesis():
                self.expresion += " ×"
            if self.entrada_actual == "Error" or self.reiniciar_siguiente:
                self.entrada_actual = "0."
                self.reiniciar_siguiente = False
            elif "." not in self.entrada_actual:
                self.entrada_actual += "."

        elif tecla == "±":
            if self.entrada_actual not in ("0", "Error"):
                if self.entrada_actual.startswith("-"):
                    self.entrada_actual = self.entrada_actual[1:]
                else:
                    self.entrada_actual = "-" + self.entrada_actual

        elif tecla == "C":
            self.expresion = ""
            self.entrada_actual = "0"
            self.reiniciar_siguiente = False

        elif tecla == "CE":
            self.entrada_actual = "0"

        elif tecla == "⌫":
            if not self.reiniciar_siguiente and self.entrada_actual != "Error":
                self.entrada_actual = self.entrada_actual[:-1] or "0"

        elif tecla in ("+", "-", "×", "÷", "^"):
            if self.entrada_actual == "Error":
                self.entrada_actual = "0"
            if self._termina_en_cierre_parentesis():
                self.expresion += f" {tecla}"
            elif self.expresion and not self.reiniciar_siguiente:
                self.expresion += f" {self.entrada_actual} {tecla}"
            elif self.expresion and self.reiniciar_siguiente:
                self.expresion = self.expresion[:-1] + tecla
            else:
                self.expresion = f"{self.entrada_actual} {tecla}"
            self.reiniciar_siguiente = True

        elif tecla in ("(", ")"):
            if tecla == "(":
                if self._termina_en_cierre_parentesis():
                    self.expresion += " × ("
                elif self.entrada_actual not in ("0", "Error") and not self.reiniciar_siguiente:
                    self.expresion += f" {self.entrada_actual} × ("
                else:
                    self.expresion += " ("
                self.entrada_actual = "0"
                self.reiniciar_siguiente = False
            else:
                if self.expresion.count("(") > self.expresion.count(")"):
                    if self._termina_en_cierre_parentesis():
                        self.expresion += " )"
                    else:
                        self.expresion += f" {self.entrada_actual} )"
                    self.reiniciar_siguiente = True

        elif tecla in ("sin", "cos", "tan", "log", "ln", "√", "!", "1/x", "|x|"):
            self._aplicar_funcion_unaria(tecla)

        elif tecla == "π":
            self.entrada_actual = self._formatear_numero(math.pi)
            self.reiniciar_siguiente = True

        elif tecla == "e":
            self.entrada_actual = self._formatear_numero(math.e)
            self.reiniciar_siguiente = True

        elif tecla == "EXP":
            if self.entrada_actual == "Error":
                self.entrada_actual = "1e+0"
                self.reiniciar_siguiente = False
            elif "e" not in self.entrada_actual:
                self.entrada_actual += "e+0"

        elif tecla == "=":
            self._calcular_resultado()

        self._actualizar_pantalla()

    def _aplicar_funcion_unaria(self, funcion):
        try:
            val = float(self.entrada_actual)
            angulo = math.radians(val) if self.es_grados else val

            if funcion == "sin":
                res = math.sin(angulo)
            elif funcion == "cos":
                res = math.cos(angulo)
            elif funcion == "tan":
                if self.es_grados and val % 180 == 90:
                    raise ValueError("Indefinido")
                res = math.tan(angulo)
            elif funcion == "log":
                res = math.log10(val)
            elif funcion == "ln":
                res = math.log(val)
            elif funcion == "√":
                res = math.sqrt(val)
            elif funcion == "!":
                if val < 0 or not val.is_integer():
                    raise ValueError("Factorial inválido")
                res = math.factorial(int(val))
            elif funcion == "1/x":
                res = 1 / val
            elif funcion == "|x|":
                res = abs(val)

            if abs(res) < 1e-12:
                res = 0.0

            formateado = self._formatear_numero(res)
            expr_texto = f"{funcion}({self.entrada_actual})"
            modo = "DEG" if self.es_grados else "RAD"
            self.bd.insertar_calculo(expr_texto, formateado, modo)

            self.entrada_actual = formateado
            self.reiniciar_siguiente = True
            self.consultar_historial(None)
        except Exception:
            self.entrada_actual = "Error"
            self.reiniciar_siguiente = True

    def _construir_expresion_actual(self):
        if self._termina_en_cierre_parentesis():
            expr_completa = self.expresion.strip()
        else:
            expr_completa = f"{self.expresion} {self.entrada_actual}".strip()

        abiertos = expr_completa.count("(")
        cerrados = expr_completa.count(")")
        if abiertos > cerrados:
            expr_completa += " )" * (abiertos - cerrados)
        return expr_completa

    def _evaluar_expresion_principal(self, expr_completa):
        eval_str = (
            expr_completa.replace("×", "*")
            .replace("÷", "/")
            .replace("^", "**")
        )
        if not re.match(r"^[0-9+\-*/().\seE]+$", eval_str):
            raise ValueError("Expresión inválida")

        resultado = eval(eval_str, {"__builtins__": None}, {})
        if math.isnan(resultado) or math.isinf(resultado):
            raise ValueError("Resultado indeterminado")
        return resultado

    def _calcular_resultado(self):
        if not self.expresion and self.entrada_actual == "Error":
            return

        expr_completa = self._construir_expresion_actual()

        try:
            resultado = self._evaluar_expresion_principal(expr_completa)
            formateado = self._formatear_numero(resultado)
            modo = "DEG" if self.es_grados else "RAD"
            self.bd.insertar_calculo(expr_completa, formateado, modo)

            self.expresion = ""
            self.entrada_actual = formateado
            self.reiniciar_siguiente = True
            self.consultar_historial(None)
        except Exception:
            self.entrada_actual = "Error"
            self.expresion = ""
            self.reiniciar_siguiente = True

    def _previsualizar_resultado(self):
        if not self.expresion or self.entrada_actual == "Error":
            return ""
        if self.reiniciar_siguiente and not self._termina_en_cierre_parentesis():
            return ""
        try:
            expr_completa = self._construir_expresion_actual()
            resultado = self._evaluar_expresion_principal(expr_completa)
            return f"= {self._formatear_numero(resultado)}"
        except Exception:
            return ""

    def _cambiar_filtro_historial(self, filtro):
        self.filtro_historial = filtro
        for clave, pill in self.botones_filtro_hist.items():
            activo = clave == filtro
            pill.md_bg_color = COLOR_ACENTO_PRIMARIO if activo else COLOR_PILL
            pill.line_color = COLOR_ACENTO_INDIGO if activo else COLOR_BORDE
            pill.lbl_texto.text_color = "#FFFFFF" if activo else COLOR_TEXTO_SECUNDARIO
        self.consultar_historial(None)

    def consultar_historial(self, instancia):
        self.lista_historial.clear_widgets()
        registros_totales = self.bd.consultar_historial()

        if self.filtro_historial == "integrales":
            registros = [r for r in registros_totales if str(r[1]).startswith("∫")]
        elif self.filtro_historial == "calculos":
            registros = [r for r in registros_totales if not str(r[1]).startswith("∫")]
        else:
            registros = registros_totales

        self.lbl_titulo_historial.text = (
            f"Historial ({len(registros)})" if registros else "Historial"
        )

        if not registros:
            estado_vacio = MDCard(
                orientation="vertical",
                md_bg_color=COLOR_SUPERFICIE,
                line_color=COLOR_BORDE,
                line_width=1,
                radius=[dp(20)],
                elevation=0,
                size_hint_y=None,
                height=dp(190),
                padding=dp(24),
                spacing=dp(10),
            )
            estado_vacio.add_widget(Widget(size_hint_y=1))
            estado_vacio.add_widget(
                MDIcon(
                    icon="history",
                    halign="center",
                    font_size=sp(44),
                    theme_text_color="Custom",
                    text_color=COLOR_TEXTO_SECUNDARIO,
                    pos_hint={"center_x": 0.5},
                )
            )
            mensaje = (
                "No existen cálculos en el historial"
                if not registros_totales
                else "No hay registros en esta categoría"
            )
            lbl_vacio = MDLabel(
                text=mensaje,
                halign="center",
                bold=True,
                font_size=sp(16),
                theme_text_color="Custom",
                text_color=COLOR_TEXTO_PRIMARIO,
                adaptive_height=True,
            )
            lbl_sub = MDLabel(
                text="Los resultados de tus operaciones aparecerán aquí",
                halign="center",
                font_size=sp(13),
                theme_text_color="Custom",
                text_color=COLOR_TEXTO_SECUNDARIO,
                adaptive_height=True,
            )
            estado_vacio.add_widget(lbl_vacio)
            estado_vacio.add_widget(lbl_sub)
            estado_vacio.add_widget(Widget(size_hint_y=1))
            self.lista_historial.add_widget(estado_vacio)
            return

        for item in registros:
            id_reg, expr, res, modo = item
            es_integral = str(expr).startswith("∫")
            color_meta = COLOR_ACENTO_ESMERALDA if es_integral else COLOR_ACENTO_CIAN
            etiqueta_tipo = f"∫ • {modo}" if es_integral else modo

            tarjeta = MDCard(
                orientation="horizontal",
                md_bg_color=COLOR_SUPERFICIE,
                line_color=COLOR_BORDE,
                line_width=1,
                radius=[dp(16)],
                elevation=0,
                ripple_behavior=True,
                size_hint_y=None,
                height=dp(88),
                padding=[dp(14), dp(12), dp(10), dp(12)],
                spacing=dp(6),
            )
            tarjeta.bind(
                on_release=lambda inst, valor=res: self.cargar_desde_historial(valor)
            )

            col_info = MDBoxLayout(
                orientation="vertical",
                spacing=dp(3),
            )

            meta = MDLabel(
                text=f"#{id_reg}  •  {etiqueta_tipo}",
                font_size=sp(11),
                bold=True,
                theme_text_color="Custom",
                text_color=color_meta,
                size_hint_y=None,
                height=dp(16),
            )
            lbl_expr = MDLabel(
                text=str(expr),
                font_size=sp(14),
                theme_text_color="Custom",
                text_color=COLOR_TEXTO_SECUNDARIO,
                shorten=True,
                shorten_from="left",
                size_hint_y=None,
                height=dp(20),
            )
            lbl_res = MDLabel(
                text=f"= {res}",
                font_size=sp(20),
                bold=True,
                theme_text_color="Custom",
                text_color=COLOR_TEXTO_PRIMARIO,
                shorten=True,
                shorten_from="right",
                size_hint_y=None,
                height=dp(26),
            )

            col_info.add_widget(meta)
            col_info.add_widget(lbl_expr)
            col_info.add_widget(lbl_res)

            btn_copiar_item = BotonMovil(
                icono="content-copy",
                color_fondo=COLOR_PILL,
                color_borde=COLOR_BORDE,
                color_texto=COLOR_ACENTO_CIAN,
                tamano_fuente=17,
                radio=12,
                size_hint=(None, None),
                size=(dp(38), dp(38)),
                pos_hint={"center_y": 0.5},
                on_press_callback=lambda inst, valor=res: self.copiar_resultado(valor),
            )

            btn_eliminar = BotonMovil(
                icono="delete-outline",
                color_fondo=COLOR_TECLA_LIMPIAR,
                color_borde=COLOR_BORDE_LIMPIAR,
                color_texto=COLOR_PELIGRO,
                tamano_fuente=19,
                radio=12,
                size_hint=(None, None),
                size=(dp(38), dp(38)),
                pos_hint={"center_y": 0.5},
                on_press_callback=lambda inst, reg_id=id_reg: self.eliminar_calculo_historial(reg_id),
            )

            tarjeta.add_widget(col_info)
            tarjeta.add_widget(btn_copiar_item)
            tarjeta.add_widget(btn_eliminar)
            self.lista_historial.add_widget(tarjeta)

    def cargar_desde_historial(self, resultado):
        self.entrada_actual = str(resultado)
        self.reiniciar_siguiente = True
        self._actualizar_pantalla()
        self.ir_a_calculadora()

    def eliminar_calculo_historial(self, id_calculo):
        self.bd.eliminar_calculo(id_calculo)
        self.consultar_historial(None)

    def limpiar_historial(self, instancia):
        self.bd.limpiar_historial()
        self.consultar_historial(None)
        toast("Historial borrado")

    def _formatear_numero(self, num):
        if isinstance(num, int):
            return str(num)
        if num.is_integer() and abs(num) < 1e12:
            return str(int(num))
        return f"{num:.10g}"

    def _actualizar_pantalla(self):
        self.lbl_expresion.text = self.expresion
        self.lbl_display.text = self.entrada_actual
        self.lbl_preview_calc.text = self._previsualizar_resultado()

        largo = len(self.entrada_actual)
        if largo <= 10:
            self.lbl_display.font_size = sp(44)
        elif largo <= 14:
            self.lbl_display.font_size = sp(34)
        elif largo <= 20:
            self.lbl_display.font_size = sp(26)
        else:
            self.lbl_display.font_size = sp(20)

    def _al_presionar_tecla_fisica(self, ventana, tecla, scancode, codepoint, modificador):
        if self.gestor_pantallas.current != "calculadora":
            return False

        mapa_teclas = {
            13: "=",
            271: "=",
            8: "⌫",
            27: "C",
            127: "CE",
        }
        if tecla in mapa_teclas:
            self.procesar_tecla(mapa_teclas[tecla])
            return True

        mapa_caracteres = {
            "+": "+", "-": "-", "*": "×", "/": "÷",
            "^": "^", "(": "(", ")": ")", ".": ".", "=": "=",
        }
        if codepoint in mapa_caracteres:
            self.procesar_tecla(mapa_caracteres[codepoint])
            return True
        if codepoint and codepoint.isdigit():
            self.procesar_tecla(codepoint)
            return True
        return False

    def on_stop(self):
        self.bd.cerrar()


if __name__ == "__main__":
    CalculadoraApp().run()