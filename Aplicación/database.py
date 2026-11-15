import mysql.connector
import os
def conectar():
    try:
        conexion = mysql.connector.connect(
            host="localhost",
            user="readmunity_user",
            password=os.getenv("DB_PASSWORD"),
            database="readmunity"
        )
        return conexion
    except mysql.connector.Error as error:
        print("Error al conectar con MySQL:", error)
        return None