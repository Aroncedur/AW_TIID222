# LIBRERÍAS
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_mysqldb import MySQL

# CREAR APLICACIÓN
app = Flask(__name__)

app.config["TEMPLATES_AUTO_RELOAD"] = True

# CONEXIÓN A MYSQL
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'crud_autos'

app.secret_key = 'mysecretkey'

mysql = MySQL(app)


# RUTA PRINCIPAL: READ
@app.route('/')
def index():
    con = mysql.connection.cursor()
    con.execute('SELECT * FROM tb_autos')
    conAutos = con.fetchall()
    con.close()
    return render_template('index.html', listAutos=conAutos)


# CREATE
@app.route('/guardar', methods=['POST'])
def guardar():
    if request.method == 'POST':
        marca = request.form['txtMarca']
        modelo = request.form['txtModelo']
        anio = request.form['txtAnio']
        color = request.form['txtColor']
        print(marca, modelo, anio, color)

        con = mysql.connection.cursor()
        con.execute('INSERT INTO tb_autos(marca, modelo, anio, color) VALUES(%s,%s,%s,%s)', (marca, modelo, anio, color))
        mysql.connection.commit()
        con.close()

    flash('El auto fue agregado correctamente!')
    return redirect(url_for('index'))


# UPDATE: mostrar formulario
@app.route('/editar/<int:id>')
def editar(id):
    con = mysql.connection.cursor()
    con.execute('SELECT * FROM tb_autos WHERE id=%s', (id,))
    consultarId = con.fetchone()
    con.close()
    return render_template('editarAuto.html', Auto=consultarId)


# UPDATE: guardar cambios
@app.route('/actualizar/<int:id>', methods=['POST'])
def actualizar(id):
    if request.method == 'POST':
        marca = request.form['txtMarca']
        modelo = request.form['txtModelo']
        anio = request.form['txtAnio']
        color = request.form['txtColor']

        con = mysql.connection.cursor()
        con.execute('UPDATE tb_autos SET marca=%s, modelo=%s, anio=%s, color=%s WHERE id=%s', (marca, modelo, anio, color, id))
        mysql.connection.commit()
        con.close()

    flash('Se actualizó el auto ' + marca + ' ' + modelo)
    return redirect(url_for('index'))


# DELETE
@app.route('/eliminar/<int:id>', methods=['POST'])
def eliminar():
    if request.method == 'POST':
        marca = request.form['txtMarca']

        con = mysql.connection.cursor()
        con.execute('DELETE FROM tb_autos WHERE id=%s', (id,))
        mysql.connection.commit()

    flash('Se eliminó el auto ' + marca)
    return redirect(url_for('index'))

    con.execute('SELECT * FROM tb_autos WHERE id=%s', (id,))
    consultarId = con.fetchone()
    con.close()
    return render_template('eliminarAuto.html', Auto=consultarId)


# EJECUTAR APLICACIÓN
if __name__ == '__main__':
    app.run(debug=True)
    