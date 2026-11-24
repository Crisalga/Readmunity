from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import conectar 
app = Flask(__name__)
app.secret_key = "clave_secreta_readmunity_desarrollo"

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
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        conexion = conectar()
        if conexion is None:
            return render_template("login.html", error="No se ha podido conectar con la base de datos.")
        cursor = conexion.cursor()
        try:
            cursor.execute("""SELECT id_usuario, nombre_usuario, password FROM usuarios WHERE email = %s """, (email,))
            usuario = cursor.fetchone()
            if usuario and check_password_hash(usuario[2], password):
                session["id_usuario"] = usuario[0]
                session["nombre_usuario"] = usuario[1]
                return redirect(url_for("inicio"))
            return render_template("login.html", error="El correo electrónico o la contraseña no son correctos.")
        finally:
            cursor.close()
            conexion.close()
    return render_template("login.html")
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("inicio")) 

@app.route("/clubes")
def clubes():
    conexion = conectar()

    if conexion is None:
        return render_template("clubes.html", clubes=[], error="No se ha podido conectar con la base de datos.")
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(""" SELECT c.id_club, c.id_creador, c.nombre, c.descripcion, c.tematica, COUNT(DISTINCT m.id_miembro) AS numero_miembros, s.estado AS estado_solicitud FROM clubes c LEFT JOIN miembros m ON c.id_club = m.id_club LEFT JOIN solicitudes s ON c.id_club = s.id_club AND s.id_usuario = %s GROUP BY c.id_club, c.id_creador, c.nombre, c.descripcion, c.tematica, s.estado ORDER BY c.nombre """, (session.get("id_usuario"),))
        lista_clubes = cursor.fetchall()
        return render_template("clubes.html", clubes=lista_clubes)
    finally:
        cursor.close()
        conexion.close()

@app.route("/crear-club", methods=["GET", "POST"])
def crear_club():
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    if request.method == "POST":
        nombre= request.form["nombre"].strip()
        descripcion= request.form["descripcion"].strip()
        tematica= request.form["tematica"].strip()
        if not nombre or not tematica:
            return render_template("crear_club.html", error="El nombre y la temática son obligatorios.")
        conexion = conectar()
        if conexion is None:
            return render_template("crear_club.html", error="No se ha podido conectar con la base de datos.")
        cursor = conexion.cursor()
        try:
            cursor.execute(""" INSERT INTO clubes (nombre, descripcion, tematica, id_creador) VALUES (%s, %s, %s, %s) """,(nombre, descripcion, tematica, session["id_usuario"]))
            conexion.commit()
            return redirect(url_for("clubes"))
        finally:
            cursor.close()
            conexion.close()
            
    return render_template("crear_club.html")   

@app.route("/solicitar-unirse/<int:id_club>", methods=["POST"])
def solicitar_unirse(id_club):
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    conexion = conectar()
    if conexion is None:
        return redirect(url_for("clubes"))
    cursor = conexion.cursor()

    try:
        cursor.execute("SELECT id_creador FROM clubes WHERE id_club = %s", (id_club,))
        club = cursor.fetchone()
        if club is None:
            return redirect(url_for("clubes"))
        if club[0] == session["id_usuario"]:
            return redirect(url_for("clubes"))
        cursor.execute(""" SELECT id_solicitud, estado FROM solicitudes WHERE id_usuario = %s AND id_club = %s """, (session["id_usuario"], id_club))
        solicitud = cursor.fetchone()
        if solicitud is None:
            cursor.execute(""" INSERT INTO solicitudes (id_usuario, id_club) VALUES (%s, %s) """, (session["id_usuario"], id_club))
            conexion.commit()
        return redirect(url_for("clubes"))
    finally:
        cursor.close()
        conexion.close()
@app.route("/gestionar-solicitudes/<int:id_club>")
def gestionar_solicitudes(id_club):
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    conexion = conectar()
    if conexion is None:
        return redirect(url_for("clubes"))
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(""" SELECT id_creador FROM clubes WHERE id_club = %s """, (id_club,))
        club = cursor.fetchone()
        if club is None or club["id_creador"] != session["id_usuario"]:
            return redirect(url_for("clubes"))
        cursor.execute(""" SELECT s.id_solicitud, s.estado, s.fecha_solicitud, u.id_usuario, u.nombre_usuario FROM solicitudes s INNER JOIN usuarios u ON s.id_usuario = u.id_usuario WHERE s.id_club = %s ORDER BY s.fecha_solicitud DESC """, (id_club,))
        solicitudes = cursor.fetchall()
        return render_template("gestionar_solicitudes.html", solicitudes=solicitudes, id_club=id_club)
    finally:
        cursor.close()
        conexion.close()  
def solicitud_estado_pendiente(id_solicitud, cursor):
    cursor.execute(""" SELECT estado FROM solicitudes WHERE id_solicitud = %s """, (id_solicitud,))
    solicitud = cursor.fetchone()
    return solicitud is not None and solicitud[0] == "pendiente"         
@app.route("/aceptar-solicitud/<int:id_solicitud>", methods=["POST"])
def aceptar_solicitud(id_solicitud):
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    conexion = conectar()
    if conexion is None:
        return redirect(url_for("clubes"))
    cursor = conexion.cursor()
    try:
        cursor.execute(""" SELECT s.id_usuario, s.id_club, c.id_creador FROM solicitudes s INNER JOIN clubes c ON s.id_club = c.id_club WHERE s.id_solicitud = %s """, (id_solicitud,))
        solicitud = cursor.fetchone()
        if solicitud is None or solicitud[2] != session["id_usuario"]:
            return redirect(url_for("clubes"))
        if solicitud_estado_pendiente(id_solicitud, cursor):
            cursor.execute(""" UPDATE solicitudes SET estado = 'aceptada' WHERE id_solicitud = %s """, (id_solicitud,))
            cursor.execute(""" INSERT IGNORE INTO miembros (id_usuario, id_club) VALUES (%s, %s) """, (solicitud[0], solicitud[1]))
            conexion.commit()
        return redirect(url_for("gestionar_solicitudes", id_club=solicitud[1]))
    finally:
        cursor.close()
        conexion.close()  
@app.route("/rechazar-solicitud/<int:id_solicitud>", methods=["POST"])
def rechazar_solicitud(id_solicitud):
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    conexion = conectar()
    if conexion is None:
        return redirect(url_for("clubes"))
    cursor = conexion.cursor()
    try:
        cursor.execute(""" SELECT s.id_club, c.id_creador FROM solicitudes s INNER JOIN clubes c ON s.id_club = c.id_club WHERE s.id_solicitud = %s """, (id_solicitud,))
        solicitud = cursor.fetchone()
        if solicitud is None or solicitud[1] != session["id_usuario"]:
            return redirect(url_for("clubes"))
        if solicitud_estado_pendiente(id_solicitud, cursor):
            cursor.execute(""" UPDATE solicitudes SET estado = 'rechazada' WHERE id_solicitud = %s """, (id_solicitud,))
            conexion.commit()
        return redirect(url_for("gestionar_solicitudes", id_club=solicitud[0]))
    finally:
        cursor.close()
        conexion.close()                                      
if __name__=="__main__":
    app.run(debug=True)