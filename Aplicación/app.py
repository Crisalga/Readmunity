from flask import Flask, render_template, request
from werkzeug.security import generate_password_hash
from database import conectar 
app = Flask(__name__)

@app.route("/")
def inicio():
    return render_template("index.html")
@app.route("/registro", methods=["GET", "POST"])
def registro():
    if request.method == "POST":
        nombre_usuario = request.form["nombre_usuario"]
        email = request.form["email"]
        password = request.form["password"]
        if len(password) < 8:
            return render_template("registro.html", error="La contraseña debe tener al menos 8 caracteres.")

        password_hash = generate_password_hash(password)
        conexion = conectar()
        if conexion is None:
            return render_template("registro.html", error="No se ha podido conectar con la base de datos.")
        cursor = conexion.cursor()
        try:
            #Comprobar si el nombre de usuario ya existe
            cursor.execute("SELECT id_usuario FROM usuarios WHERE nombre_usuario = %s", (nombre_usuario,))
            if cursor.fetchone():
                return render_template("registro.html", error="Ese nombre de usuario ya está registrado.")
            #Comprobar si el correo electrónico ya existe
            cursor.execute("SELECT id_usuario FROM usuarios WHERE email = %s", (email,))
            if cursor.fetchone():
                return render_template("registro.html", error="Este correo electrónico ya está registrado.")
            #Guardar el nuevo usuario
            cursor.execute(""" INSERT INTO usuarios (nombre_usuario, email, password)VALUES (%s, %s, %s)""", (nombre_usuario, email, password_hash))
            conexion.commit()
            return render_template("registro.html", exito="¡Tu cuenta se ha creado correctamente!")
        except Exception:
            conexion.rollback()
            return render_template("registro.html", error="El nombre de usuario o el correo electrónico ya están registrados.")
        finally:
            cursor.close()
            conexion.close()
    return render_template("registro.html")
if __name__=="__main__":
    app.run(debug=True)