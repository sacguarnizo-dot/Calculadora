import sqlite3


class BaseDatos:

    def __init__(self, ruta):
        self.conexion = sqlite3.connect(ruta)
        self.cursor = self.conexion.cursor()
        self.crear_tabla()

    def crear_tabla(self):
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS historial (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                expresion TEXT NOT NULL,
                resultado TEXT NOT NULL,
                modo_angulo TEXT DEFAULT 'DEG'
            )
        """)
        self.conexion.commit()

    def insertar_calculo(self, expresion, resultado, modo_angulo="DEG"):
        self.cursor.execute("""
            INSERT INTO historial (expresion, resultado, modo_angulo)
            VALUES (?, ?, ?)
        """, (expresion, resultado, modo_angulo))
        self.conexion.commit()

    def consultar_historial(self):
        self.cursor.execute("SELECT * FROM historial ORDER BY id DESC")
        return self.cursor.fetchall()

    def eliminar_calculo(self, id_calculo):
        self.cursor.execute(
            "DELETE FROM historial WHERE id = ?",
            (id_calculo,)
        )
        self.conexion.commit()

    def limpiar_historial(self):
        self.cursor.execute("DELETE FROM historial")
        self.conexion.commit()

    def cerrar(self):
        self.conexion.close()