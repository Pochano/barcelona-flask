import os
from flask import Flask, render_template, request, redirect, url_for, flash, session 
from flask_mysqldb import MySQL 
import bcrypt
from markupsafe import escape
from datetime import datetime

app = Flask(__name__)

# MYSQL Configuración desde variables de entorno (con valores por defecto si no están)
app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'root')
app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD', '')
app.config['MYSQL_DB'] = os.getenv('MYSQL_DB', 'barcelona')

mysql = MySQL(app)

# settings
app.secret_key = os.getenv('SECRET_KEY', 'myllavesecreta')
class Usuario:
    def __init__(self, usuario_dado):

        cur = mysql.connection.cursor()
        
        cur.execute('SELECT * FROM usuario WHERE Nombre_Usuario = %s', (usuario_dado,))
        Datos = cur.fetchone()

        if Datos:
            self.ID_Usuario = Datos[0]
            self.Nombre_Usuario = Datos[1]
            self.Contraseña = Datos[2]
            self.Direccion = Datos[3]
            self.Correo_Electronico_User = Datos[4]

        else:
            
            self.ID_Usuario = None
            self.Nombre_Usuario = None
            self.Contraseña = None
            self.Direccion = None
            self.Correo_Electronico_User = None
        
        cur.close()

@app.route('/')
def Index():

    cur = mysql.connection.cursor()
    cur.execute('CALL Obtener_Ultimas_Noticias();')
    Ultimas_Noticias = cur.fetchall()

    cur.execute('CALL Proximo_Partido();')
    Proximo_Partido = cur.fetchall()

    if("cookie_id_nueva" in session):
        cookie_activa = True
    else:
        cookie_activa = False

    return render_template("index.html", Ultimas_Noticias_R = Ultimas_Noticias, Proximo_Partido_R = Proximo_Partido, cookie_activa_R = cookie_activa)

@app.route('/Login')
def Login():
    return render_template("login.html")

@app.route('/Verificacion_Login', methods = ['POST'])
def Verficacion_Login():

    if(request.method == 'POST'):

        Usuario_Login = request.form['Usuario_Login']
        Contraseña_Login = request.form['Contraseña_Login']

        cur = mysql.connection.cursor()
        consulta_usuario = cur.execute('SELECT Nombre_Usuario FROM usuario WHERE Nombre_Usuario = %s', (Usuario_Login,))
        mysql.connection.commit()

        if(consulta_usuario):
            Contraseña_Login_utf_8 = bytes(Contraseña_Login, 'utf-8')

            Usuario_l = Usuario(Usuario_Login)  

            if(bcrypt.checkpw(Contraseña_Login_utf_8, Usuario_l.Contraseña.encode('utf-8'))):

                session["cookie_id_nueva"] = Usuario_l.ID_Usuario
                return redirect(url_for('Index'))

            else:

                flash('Usuario o Contraseña erroneas, verifique su informacion')
                return redirect(url_for('Login'))
        else:
            flash('Usuario o Contraseña erroneas, verifique su informacion')
            return redirect(url_for('Login'))
            

    return redirect(url_for('Index'))

@app.route('/Register')
def Registro():
    return render_template('register.html')

@app.route('/Verificacion_Registro', methods = ['POST'])
def Verificacion_Registro():

    if(request.method == 'POST'):

        usuario = request.form['Usuario']
        contraseña = request.form['Contraseña']
        direccion = request.form['Direccion']
        correo = request.form['Correo']
        

        a = mysql.connection.cursor()
        consulta_usuario = a.execute('SELECT Nombre_Usuario FROM usuario WHERE Nombre_Usuario = %s',(usuario,))
        mysql.connection.commit()

        if(consulta_usuario):
            flash('Este Usuario ya esta ocupado')
            return redirect(url_for('Registro'))
        
        
        #Encriptacion de contraseña --

        contra_utf8 = contraseña.encode('utf-8')
        sal = bcrypt.gensalt()

        contraseña_encriptada = bcrypt.hashpw(contra_utf8, sal)

        # -- Termino de encriptacion

        cur = mysql.connection.cursor()

        cur.execute('CALL Agregar_Usuario(%s, %s, %s, %s)', (usuario, contraseña_encriptada, direccion, correo))
        mysql.connection.commit()

        flash('Ingresado Correctamente')

        return redirect(url_for('Login'))


@app.route('/Instalaciones')
def Instalaciones():

    if("cookie_id_nueva" in session):

        cur = mysql.connection.cursor()

        cur.execute('SELECT * FROM estadio')

        Estadios = cur.fetchall()

        cur.execute('SELECT ID_Instalacion, Fecha_de_Inicio_Operaciones, Ubicacion, img FROM instalaciones')

        Instalaciones = cur.fetchall()
        
        return render_template("instalaciones.html", Estadios_R = Estadios, Instalaciones_R = Instalaciones)
    
    else:
        return render_template("login.html")

@app.route('/Deportes')
def Deportes():

    if("cookie_id_nueva" in session):
        
        cur = mysql.connection.cursor()

        cur.execute('CALL Mostrar_Deporte()')

        Deportes = cur.fetchall()

        return render_template("deportes.html", Deportes_R = Deportes)
    
    else:
        return render_template("login.html")

def calcular_edad(fecha_nacimiento):
    if isinstance(fecha_nacimiento, datetime):
        fecha_nacimiento = fecha_nacimiento.date() 
    elif isinstance(fecha_nacimiento, str): 
        fecha_nacimiento = datetime.strptime(fecha_nacimiento, "%Y-%m-%d").date()

    fecha_actual = datetime.now().date()  
    edad = fecha_actual.year - fecha_nacimiento.year

    if (fecha_actual.month, fecha_actual.day) < (fecha_nacimiento.month, fecha_nacimiento.day):
        edad -= 1
    
    return edad

@app.route('/Directiva')
def Directiva():

    if("cookie_id_nueva" in session):
        cur = mysql.connection.cursor()

        cur.execute('CALL Mostrar_Miembro()')

        Miembros = cur.fetchall()

        for miembro in Miembros:

            miembro = list(miembro)
            miembro.append(calcular_edad(miembro[1]))
            print(miembro)

        cur.execute('CALL Mostrar_Presidente()')

        Presidente = cur.fetchall()

        Presidente = list(Presidente[0])
        
        Presidente.append(calcular_edad(Presidente[1]))

        return render_template("directiva.html", Miembros_R = Miembros, Presidente_R = Presidente)

    else:
            return render_template("login.html")

@app.route('/Descripcion')
def Descripcion():

    deporte_id = request.args.get('id')

    cur = mysql.connection.cursor()

    cur.execute('CALL Obtener_Deporte_Por_ID(%s)', (deporte_id, ))

    Datos_Deporte = cur.fetchall()

    return render_template("descripcion.html", Datos_Deporte_R = Datos_Deporte, deporte_id_n = deporte_id)

@app.route('/Primer_Equipo')
def Primer_Equipo():

    deporte_id = request.args.get('id')

    cur = mysql.connection.cursor()

    cur.execute('CALL Obtener_Jugadores_Por_Equipo(%s)', (deporte_id, ))

    Equipo = cur.fetchall()


    return render_template("primer_equipo.html", Equipo_R = Equipo, deporte_id_n = deporte_id)

@app.route('/Cuerpo_Tecnico')
def Cuerpo_Tecnico():

    deporte_id = request.args.get('id')

    cur = mysql.connection.cursor()
    cur.execute('CALL Obtener_Directores_Tecnicos_Por_Staff(%s)', (deporte_id, ))
    DT = cur.fetchall()

    cur.execute('CALL Obtener_Entrenadores_Por_Staff(%s)', (deporte_id, ))
    entrenador = cur.fetchall()

    cur.execute('CALL Obtener_Medicos_Por_Staff(%s)', (deporte_id, ))
    Medicos = cur.fetchall()

    print(DT)



    return render_template("cuerpo_tecnico.html", deporte_id_n = deporte_id, Director_R = DT, Entrenadores_R = entrenador, Medicos_R = Medicos)

@app.route('/Patrocinadores')
def Patrocinadores():

    deporte_id = request.args.get('id')

    cur = mysql.connection.cursor()
    cur.execute('CALL Obtener_Patrocinadores_Equipo(%s)', (deporte_id, ))
    Patrocinadores = cur.fetchall()

    print(Patrocinadores)

    return render_template("patrocinadores.html", Patrocinadores_R = Patrocinadores, deporte_id_n = deporte_id )

@app.route('/Noticias')
def Noticias():

    if("cookie_id_nueva" in session):
        cur = mysql.connection.cursor()
        cur.execute('CALL Obtener_Noticias_Institucion(1)')
        Futbol_Masculino = cur.fetchall()
        cur.execute('CALL Obtener_Noticias_Institucion(2)')
        Futol_Femenino= cur.fetchall()
        cur.execute('CALL Obtener_Noticias_Institucion(3)')
        Basquet_Masculino = cur.fetchall()
        cur.execute('CALL Obtener_Noticias_Institucion(4)')
        Basquet_Femenino = cur.fetchall()
        cur.execute('CALL Obtener_Noticias_Institucion(5)')
        Balonmano = cur.fetchall()
        cur.execute('CALL Obtener_Noticias_Institucion(6)')
        Futol_Sala = cur.fetchall()
        cur.execute('CALL Obtener_Noticias_Institucion(7)')
        Hockey_Patines= cur.fetchall()

        return render_template("noticias.html", Futbol_Masculino_R = Futbol_Masculino,
        Futol_Femenino_R = Futol_Femenino, Basquet_Masculino_R = Basquet_Masculino,
        Basquet_Femenino_R = Basquet_Femenino, Balonmano_R = Balonmano, Futol_Sala_R = Futol_Sala,
        Hockey_Patines_R = Hockey_Patines)
    
    else:
        return render_template("login.html")

@app.route('/Torneos')
def Torneos():

    deporte_id = request.args.get('id')

    cur = mysql.connection.cursor()
    cur.execute('CALL Obtener_Torneos_Por_Equipo(%s)', (deporte_id, ))
    Torneos = cur.fetchall()


    return render_template("torneos.html", deporte_id_n = deporte_id, Torneos_R = Torneos)

@app.route('/Partidos_Torneos')
def Partidos_Torneos():

    deporte_id = request.args.get('id')
    torneo_id = request.args.get('torneo')

    cur = mysql.connection.cursor()

    cur.execute('CALL Obtener_Torneo_Por_Id(%s)', (torneo_id, ))
    Nombre_Torneo = cur.fetchall()

    cur.execute('CALL Filtrar_Partidos_Por_Torneo(%s)', (torneo_id, ))
    Partidos = cur.fetchall()

    return render_template("partidos_torneo.html", Partidos_R = Partidos, Nombre_Torneo_R = Nombre_Torneo, deporte_id_n = deporte_id)

@app.route('/Logout')
def Logout():
    session.pop("cookie_id_nueva", None)
    return redirect(url_for('Index'))


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3002))
    app.run(host='0.0.0.0', port=port, debug=False)