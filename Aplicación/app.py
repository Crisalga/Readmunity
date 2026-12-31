from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from database import conectar 
from werkzeug.utils import secure_filename
import os
import uuid
from PIL import Image
from PIL import UnidentifiedImageError
app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = "static/img/perfiles"
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
EXTENSIONES_PERMITIDAS = {"png", "jpg", "gif", "webp"}
def extension_permitida(nombre_archivo):
    return "." in nombre_archivo and nombre_archivo.rsplit(".", 1)[1].lower() in EXTENSIONES_PERMITIDAS
def imagen_valida(archivo):
    try:
        imagen = Image.open(archivo)
        imagen.verify()
        archivo.seek(0)
        return True
    except (UnidentifiedImageError, OSError):
        archivo.seek(0)
        return False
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

@app.route("/perfil")
def perfil():
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    conexion = conectar()
    if conexion is None:
        return redirect(url_for("inicio"))
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(""" SELECT id_usuario, nombre_usuario, description, imagen_perfil FROM usuarios WHERE id_usuario = %s """, (session["id_usuario"],))
        usuario = cursor.fetchone()
        if usuario is None:
            return redirect(url_for("inicio"))
        return render_template("perfil.html", usuario=usuario)
    finally:
        cursor.close()
        conexion.close()

@app.route("/mis-clubes")
def mis_clubes():
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    conexion = conectar()
    if conexion is None:
        return redirect(url_for("inicio"))
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(""" SELECT c.id_club, c.nombre, c.descripcion, c.tematica FROM clubes c INNER JOIN miembros m ON c.id_club = m.id_club WHERE m.id_usuario = %s ORDER BY c.nombre """, (session["id_usuario"],))
        lista_clubes = cursor.fetchall()
        return render_template("mis_clubes.html", clubes=lista_clubes)
    finally:
        cursor.close()
        conexion.close()

@app.route("/editar-perfil", methods=["GET", "POST"])
def editar_perfil():
    if "id_usuario" not in session:
        return redirect(url_for("login"))
    conexion = conectar()
    if conexion is None:
        return redirect (url_for("inicio"))
    cursor = conexion.cursor(dictionary=True)
    try:
        cursor.execute(""" SELECT nombre_usuario, description, imagen_perfil FROM usuarios WHERE id_usuario = %s """, (session["id_usuario"],))
        usuario = cursor.fetchone()
        if usuario is None:
            return redirect(url_for("inicio"))
        if request.method == "POST":
            nombre_usuario = request.form["nombre_usuario"].strip()
            description = request.form["description"].strip()
            archivo_imagen = request.files.get("imagen_perfil")
            nombre_imagen = None
            ruta_imagen = None
            
            if not nombre_usuario:
                usuario["nombre_usuario"] = nombre_usuario
                usuario["description"] = description
                return render_template("editar_perfil.html", usuario=usuario, error="El nombre de usuario es obligatorio.")
            cursor.execute(""" SELECT id_usuario FROM usuarios WHERE nombre_usuario = %s AND id_usuario != %s """, (nombre_usuario, session["id_usuario"]))
            usuario_existente = cursor.fetchone()
            if usuario_existente:
                usuario["nombre_usuario"] = nombre_usuario
                usuario["description"] = description
                return render_template("editar_perfil.html", usuario=usuario, error="Ese nombre de usuario ya está registrado.")
            if archivo_imagen and archivo_imagen.filename:             
                if not extension_permitida(archivo_imagen.filename):
                    usuario["nombre_usuario"] = nombre_usuario
                    usuario["description"] = description
                    return render_template("editar_perfil.html", usuario=usuario, error="El formato de imagen no es válido.")
                if not imagen_valida(archivo_imagen):
                    usuario["nombre_usuario"] = nombre_usuario
                    usuario["description"] = description
                    return render_template("editar_perfil.html", usuario=usuario, error="El archivo seleccionado no es válido.")
                extension = archivo_imagen.filename.rsplit(".", 1)[1].lower()
                nombre_imagen = f"{uuid.uuid4().hex}.{extension}"
                ruta_imagen = os.path.join(app.config["UPLOAD_FOLDER"], nombre_imagen)
                os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
                archivo_imagen.save(ruta_imagen)
            if nombre_imagen is None:
                nombre_imagen = usuario["imagen_perfil"]
            try:
                cursor.execute(""" UPDATE usuarios SET nombre_usuario = %s, description = %s, imagen_perfil = %s WHERE id_usuario = %s """, (nombre_usuario, description, nombre_imagen, session["id_usuario"]))
                conexion.commit()
            except Exception:
                conexion.rollback()
                if ruta_imagen is not None and os.path.exists(ruta_imagen):
                    os.remove(ruta_imagen)
                usuario["nombre_usuario"] = nombre_usuario
                usuario["description"] = description   
                return render_template("editar_perfil.html", usuario=usuario, error="No se han podido guardar los cambios. Inténtalo de nuevo. ")
                
            session["nombre_usuario"] = nombre_usuario
            return redirect(url_for("perfil"))
            
        return render_template("editar_perfil.html", usuario=usuario)
    finally:
        cursor.close()
        conexion.close()

@app.route("/clubes")
def clubes():
    conexion = conectar()

    #Recuperamos los criterios de búsqueda y filtrado.
    busqueda = request.args.get("busqueda", "").strip()
    tematica = request.args.get("tematica", "").strip()

    if conexion is None:
        return render_template("clubes.html", clubes=[], error="No se ha podido conectar con la base de datos.", busqueda=busqueda, tematica_seleccionada=tematica)
    cursor = conexion.cursor(dictionary=True)
    try:
        consulta = """
         SELECT c.id_club, c.id_creador, c.nombre, c.descripcion, c.tematica, COUNT(DISTINCT m.id_miembro) AS numero_miembros, s.estado AS estado_solicitud FROM clubes c LEFT JOIN miembros m ON c.id_club = m.id_club LEFT JOIN solicitudes s ON c.id_club = s.id_club AND s.id_usuario = %s WHERE 1=1 """
        parametros = [session.get("id_usuario")]
        #Aplicamos la búsqueda por nombre si se ha introducido texto.
        if busqueda:
            consulta += " AND c.nombre LIKE %s" 
            parametros.append(f"%{busqueda}%")
        #Aplicamos el filtro por temática si se ha seleccionado una.
        if tematica:
            consulta += " AND c.tematica = %s" 
            parametros.append(tematica)
        consulta += """
        GROUP BY c.id_club, c.id_creador, c.nombre, c.descripcion, c.tematica, s.estado ORDER BY c.nombre"""
        cursor.execute(consulta, tuple(parametros))
        lista_clubes = cursor.fetchall()    
        
        return render_template("clubes.html", clubes=lista_clubes, busqueda=busqueda, tematica_seleccionada=tematica)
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
        tematicas_permitidas = ["Aventuras y acción", "Fantasía", "Thriller", "Terror", "Ciencia ficción", "No ficción", "Ficción histórica"]
        if tematica not in tematicas_permitidas:
            return render_template("crear_club.html", error="Debes seleccionar una temática válida")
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
        elif solicitud[1] == "abandonada":
            cursor.execute(""" UPDATE solicitudes SET estado = 'pendiente', fecha_solicitud = CURRENT_TIMESTAMP WHERE id_solicitud = %s """, (solicitud[0],))
            conexion.commit()     
        return redirect(url_for("clubes"))
    finally:
        cursor.close()
        conexion.close()
@app.route("/abandonar-club/<int:id_club>", methods=["POST"])
def abandonar_club(id_club):
    if "id_usuario" not in session:
        return redirect(url_for('login'))
    conexion = conectar()
    if conexion is None:
        return redirect(url_for("clubes"))
    cursor = conexion.cursor()
    try:
        cursor.execute(""" SELECT id_miembro FROM miembros WHERE id_usuario = %s AND id_club = %s """, (session["id_usuario"], id_club))
        miembro = cursor.fetchone()
        if miembro is None:
            return redirect(url_for("clubes"))
        cursor.execute(""" DELETE FROM miembros WHERE id_usuario = %s AND id_club = %s """, (session["id_usuario"], id_club))
        cursor.execute(""" UPDATE solicitudes SET estado = 'abandonada' WHERE id_usuario = %s AND id_club = %s AND estado = 'aceptada' """, (session["id_usuario"], id_club))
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