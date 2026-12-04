from flask import Flask, render_template, redirect, request, url_for, session, flash
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'flasktiid'
app.secret_key = 'mysecretkey'

mysql = MySQL(app)


# Crear la tabla de autos si todavía no existe (evita error 500 al entrar a los paneles)
with app.app_context():
    con = mysql.connection.cursor()
    con.execute("""
        CREATE TABLE IF NOT EXISTS tb_autos (
            id INT AUTO_INCREMENT PRIMARY KEY,
            marca VARCHAR(255) NOT NULL,
            modelo VARCHAR(255) NOT NULL,
            anio INT NOT NULL,
            color VARCHAR(255) NOT NULL
        )
    """)
    mysql.connection.commit()
    con.close()


# ===================== SESIÓN =====================

@app.before_request
def refrescar_sesion():
    """En cada petición vuelve a leer el usuario de la BD.
    Si el admin lo eliminó se cierra su sesión; si le cambió el rol o el nombre se actualiza."""
    if "id_usuario" not in session or request.endpoint == "static":
        return

    con = mysql.connection.cursor()
    con.execute("""
        SELECT usuarios.nombre, roles.nombre
        FROM usuarios
        INNER JOIN roles ON usuarios.id_rol = roles.id
        WHERE usuarios.id = %s
    """, (session["id_usuario"],))
    fila = con.fetchone()
    con.close()

    if not fila:
        session.clear()
        flash("Tu cuenta ya no existe, inicia sesión de nuevo", "error")
        return redirect(url_for("login"))

    session["nombre"] = fila[0]
    session["rol"] = fila[1]


@app.after_request
def no_cache(response):
    # Evita que con el botón "Atrás" se vea el panel después de cerrar sesión
    if "text/html" in response.content_type:
        response.headers["Cache-Control"] = "no-store"
    return response


def panel_actual():
    if session.get("rol") == "Administrador":
        return redirect(url_for("admin"))
    return redirect(url_for("usuario"))


# ===================== HELPERS =====================

def es_usuario():
    # Usuarios y administradores pueden gestionar autos
    return "id_usuario" in session and session.get("rol") in ("Usuario", "Administrador")


def es_admin():
    return "id_usuario" in session and session.get("rol") == "Administrador"


def obtener_roles():
    con = mysql.connection.cursor()
    con.execute("SELECT id, nombre FROM roles ORDER BY id")
    roles = con.fetchall()
    con.close()
    return roles


# ===================== LOGIN / REGISTRO =====================

@app.route("/")
def home():
    if "id_usuario" in session:
        return panel_actual()
    return render_template("login.html")


@app.route("/registro", methods=["GET", "POST"])
def registro():
    if "id_usuario" in session:
        return panel_actual()

    if request.method == "POST":
        nombres = request.form["nombre"]
        apellido_p = request.form["apellido_p"]
        apellido_m = request.form["apellido_m"]
        correo = request.form["correo"]
        password = request.form["password_hash"]
        id_rol = request.form["id_rol"]

        password_hash = generate_password_hash(password)

        cursor = mysql.connection.cursor()
        cursor.execute("SELECT id FROM usuarios WHERE correo = %s", (correo,))

        if cursor.fetchone():
            cursor.close()
            return render_template("registro.html", error="El correo ya está registrado", roles=obtener_roles())

        cursor.execute(
            """INSERT INTO usuarios
            (nombre, apellido_p, apellido_m, correo, password_hash, id_rol)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (nombres, apellido_p, apellido_m, correo, password_hash, id_rol)
        )

        mysql.connection.commit()
        cursor.close()

        flash("Cuenta creada, ya puedes iniciar sesión", "success")
        return redirect(url_for("home"))

    return render_template("registro.html", roles=obtener_roles())


@app.route("/login", methods=["GET", "POST"])
def login():
    if "id_usuario" in session:
        return panel_actual()

    if request.method == "POST":
        correo = request.form["correo"]
        password = request.form["password"]

        cursor = mysql.connection.cursor()

        sql = """
            SELECT
                usuarios.id,
                usuarios.nombre,
                usuarios.apellido_p,
                usuarios.apellido_m,
                usuarios.correo,
                usuarios.password_hash,
                roles.nombre
            FROM usuarios
            INNER JOIN roles ON usuarios.id_rol = roles.id
            WHERE usuarios.correo = %s
        """

        cursor.execute(sql, (correo,))
        usuario = cursor.fetchone()
        cursor.close()

        if usuario and check_password_hash(usuario[5], password):
            session.clear()
            session["id_usuario"] = usuario[0]
            session["nombre"] = usuario[1]
            session["rol"] = usuario[6]

            flash("Bienvenido, " + usuario[1], "success")
            return panel_actual()

        return render_template("login.html", error="Correo o contraseña incorrectos", correo=correo)

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente", "success")
    return redirect(url_for("login"))


# ===================== PANEL DE ADMINISTRADOR =====================

@app.route("/admin")
def admin():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if session.get("rol") != "Administrador":
        return redirect(url_for("usuario"))

    con = mysql.connection.cursor()
    con.execute("""
        SELECT usuarios.id, usuarios.nombre, usuarios.apellido_p, usuarios.apellido_m,
               usuarios.correo, roles.nombre
        FROM usuarios
        INNER JOIN roles ON usuarios.id_rol = roles.id
        ORDER BY usuarios.id
    """)
    listUsuarios = con.fetchall()
    con.close()

    return render_template("administrador.html", nombre=session["nombre"],
                           listUsuarios=listUsuarios, roles=obtener_roles())


# CREATE usuario (desde el admin)
@app.route("/admin/usuarios/crear", methods=["POST"])
def crear_usuario():
    if not es_admin():
        return redirect(url_for("login"))

    nombre = request.form["nombre"]
    apellido_p = request.form["apellido_p"]
    apellido_m = request.form["apellido_m"]
    correo = request.form["correo"]
    password = request.form["password"]
    id_rol = request.form["id_rol"]

    con = mysql.connection.cursor()
    con.execute("SELECT id FROM usuarios WHERE correo = %s", (correo,))
    if con.fetchone():
        con.close()
        flash("El correo " + correo + " ya está registrado", "error")
        return redirect(url_for("admin"))

    con.execute(
        """INSERT INTO usuarios (nombre, apellido_p, apellido_m, correo, password_hash, id_rol)
        VALUES (%s, %s, %s, %s, %s, %s)""",
        (nombre, apellido_p, apellido_m, correo, generate_password_hash(password), id_rol)
    )
    mysql.connection.commit()
    con.close()

    flash("Usuario " + nombre + " creado correctamente", "success")
    return redirect(url_for("admin"))


# UPDATE usuario: mostrar formulario
@app.route("/admin/usuarios/editar/<int:id>")
def editar_usuario(id):
    if not es_admin():
        return redirect(url_for("login"))

    con = mysql.connection.cursor()
    con.execute(
        "SELECT id, nombre, apellido_p, apellido_m, correo, id_rol FROM usuarios WHERE id=%s",
        (id,)
    )
    consultarId = con.fetchone()
    con.close()

    if not consultarId:
        flash("El usuario no existe", "error")
        return redirect(url_for("admin"))

    return render_template("editarUsuario.html", nombre=session["nombre"],
                           Usuario=consultarId, roles=obtener_roles())


# UPDATE usuario: guardar cambios
@app.route("/admin/usuarios/actualizar/<int:id>", methods=["POST"])
def actualizar_usuario(id):
    if not es_admin():
        return redirect(url_for("login"))

    nombre = request.form["nombre"]
    apellido_p = request.form["apellido_p"]
    apellido_m = request.form["apellido_m"]
    correo = request.form["correo"]
    id_rol = request.form["id_rol"]
    password = request.form.get("password", "").strip()

    con = mysql.connection.cursor()

    # El correo no debe repetirse con otro usuario
    con.execute("SELECT id FROM usuarios WHERE correo=%s AND id<>%s", (correo, id))
    if con.fetchone():
        con.close()
        flash("El correo " + correo + " ya lo usa otro usuario", "error")
        return redirect(url_for("editar_usuario", id=id))

    # Un administrador no puede quitarse su propio rol
    if id == session["id_usuario"]:
        con.execute("SELECT id_rol FROM usuarios WHERE id=%s", (id,))
        id_rol = con.fetchone()[0]
        session["nombre"] = nombre

    con.execute(
        "UPDATE usuarios SET nombre=%s, apellido_p=%s, apellido_m=%s, correo=%s, id_rol=%s WHERE id=%s",
        (nombre, apellido_p, apellido_m, correo, id_rol, id)
    )

    # La contraseña solo se cambia si se escribió una nueva
    if password:
        con.execute("UPDATE usuarios SET password_hash=%s WHERE id=%s",
                    (generate_password_hash(password), id))

    mysql.connection.commit()
    con.close()

    flash("Se actualizó el usuario " + nombre, "success")
    return redirect(url_for("admin"))


# DELETE usuario: GET muestra la confirmación, POST elimina
@app.route("/admin/usuarios/eliminar/<int:id>", methods=["GET", "POST"])
def eliminar_usuario(id):
    if not es_admin():
        return redirect(url_for("login"))

    if id == session["id_usuario"]:
        flash("No puedes eliminar tu propia cuenta", "error")
        return redirect(url_for("admin"))

    con = mysql.connection.cursor()

    if request.method == "POST":
        con.execute("SELECT nombre FROM usuarios WHERE id=%s", (id,))
        fila = con.fetchone()
        con.execute("DELETE FROM usuarios WHERE id=%s", (id,))
        mysql.connection.commit()
        con.close()

        flash("Se eliminó el usuario " + (fila[0] if fila else ""), "success")
        return redirect(url_for("admin"))

    con.execute("""
        SELECT usuarios.id, usuarios.nombre, usuarios.apellido_p, usuarios.apellido_m,
               usuarios.correo, roles.nombre
        FROM usuarios
        INNER JOIN roles ON usuarios.id_rol = roles.id
        WHERE usuarios.id=%s
    """, (id,))
    consultarId = con.fetchone()
    con.close()

    if not consultarId:
        flash("El usuario no existe", "error")
        return redirect(url_for("admin"))

    return render_template("eliminarUsuario.html", nombre=session["nombre"], Usuario=consultarId)


# ===================== PANEL DE USUARIO (CRUD DE AUTOS) =====================

@app.route("/usuario")
def usuario():
    if "id_usuario" not in session:
        return redirect(url_for("login"))

    if not es_usuario():
        return redirect(url_for("login"))

    # READ: listar autos
    con = mysql.connection.cursor()
    con.execute("SELECT * FROM tb_autos")
    conAutos = con.fetchall()
    con.close()

    return render_template("usuario.html", nombre=session["nombre"], listAutos=conAutos)


# CREATE
@app.route("/autos/guardar", methods=["POST"])
def guardar_auto():
    if not es_usuario():
        return redirect(url_for("login"))

    marca = request.form["txtMarca"]
    modelo = request.form["txtModelo"]
    anio = request.form["txtAnio"]
    color = request.form["txtColor"]

    con = mysql.connection.cursor()
    con.execute(
        "INSERT INTO tb_autos(marca, modelo, anio, color) VALUES(%s, %s, %s, %s)",
        (marca, modelo, anio, color)
    )
    mysql.connection.commit()
    con.close()

    flash("El auto fue agregado correctamente!", "success")
    return redirect(url_for("usuario"))


# UPDATE: mostrar formulario con los datos del auto
@app.route("/autos/editar/<int:id>")
def editar_auto(id):
    if not es_usuario():
        return redirect(url_for("login"))

    con = mysql.connection.cursor()
    con.execute("SELECT * FROM tb_autos WHERE id=%s", (id,))
    consultarId = con.fetchone()
    con.close()

    if not consultarId:
        flash("El auto no existe", "error")
        return redirect(url_for("usuario"))

    return render_template("editarAuto.html", nombre=session["nombre"], Auto=consultarId)


# UPDATE: guardar cambios
@app.route("/autos/actualizar/<int:id>", methods=["POST"])
def actualizar_auto(id):
    if not es_usuario():
        return redirect(url_for("login"))

    marca = request.form["txtMarca"]
    modelo = request.form["txtModelo"]
    anio = request.form["txtAnio"]
    color = request.form["txtColor"]

    con = mysql.connection.cursor()
    con.execute(
        "UPDATE tb_autos SET marca=%s, modelo=%s, anio=%s, color=%s WHERE id=%s",
        (marca, modelo, anio, color, id)
    )
    mysql.connection.commit()
    con.close()

    flash("Se actualizó el auto " + marca + " " + modelo, "success")
    return redirect(url_for("usuario"))


# DELETE: GET muestra la confirmación, POST elimina
@app.route("/autos/eliminar/<int:id>", methods=["GET", "POST"])
def eliminar_auto(id):
    if not es_usuario():
        return redirect(url_for("login"))

    con = mysql.connection.cursor()

    if request.method == "POST":
        marca = request.form["txtMarca"]
        con.execute("DELETE FROM tb_autos WHERE id=%s", (id,))
        mysql.connection.commit()
        con.close()

        flash("Se eliminó el auto " + marca, "success")
        return redirect(url_for("usuario"))

    con.execute("SELECT * FROM tb_autos WHERE id=%s", (id,))
    consultarId = con.fetchone()
    con.close()

    if not consultarId:
        flash("El auto no existe", "error")
        return redirect(url_for("usuario"))

    return render_template("eliminarAuto.html", nombre=session["nombre"], Auto=consultarId)


if __name__ == "__main__":
    app.run(port=5000, debug=True)
