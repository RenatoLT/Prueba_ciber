import os
from flask import Flask, request, render_template_string, redirect, make_response
import sqlite3
from prometheus_flask_exporter import PrometheusMetrics
from werkzeug.serving import WSGIRequestHandler

app = Flask(__name__)
metrics = PrometheusMetrics(app)

def db_query(query, params=(), fetch=True):
    """Ejecución mediante consultas parametrizadas (soluciona alertas Bandit B608)"""
    conn = sqlite3.connect('vulnerable.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(query, params)
    result = cursor.fetchall() if fetch else None
    conn.commit()
    conn.close()
    return result

#Cabeceras HTTP y ocultamiento de versión
@app.after_request
def aplicar_cabeceras_seguridad(response):
    # 10020 Previene Clickjacking
    response.headers['X-Frame-Options'] = 'DENY'
    # 10021 Previene MIME-sniffing
    response.headers['X-Content-Type-Options'] = 'nosniff'
    # 10038 Política de Seguridad de Contenido
    response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self' 'unsafe-inline'"
    # 10063 Restricción de permisos del navegador
    response.headers['Permissions-Policy'] = "geolocation=(), microphone=(), camera=()"
    # 90004 Aislamiento Cross-Origin
    response.headers['Cross-Origin-Embedder-Policy'] = 'require-corp'
    response.headers['Cross-Origin-Opener-Policy'] = 'same-origin'
    response.headers['Cross-Origin-Resource-Policy'] = 'same-origin'
    # 10036 Oculta versión exacta de Python en cabecera Server
    response.headers['Server'] = 'SecureDev-Server'
    return response
    response.headers['Content-Security-Policy'] = (  # <--- CAMBIO 2: CSP completo
        "default-src 'self'; "
        "style-src 'self' 'unsafe-inline'; "
        "frame-ancestors 'none'; "
        "form-action 'self'; "
        "base-uri 'self'"
    )

# --- MITIGACIÓN 10023 y 90022: Manejo controlado de errores sin exponer errores
@app.errorhandler(500)
def error_interno(e):
    return "<h3>Solicitud no procesada. Intente nuevamente.</h3><a href='/login'>Volver</a>", 400

@app.errorhandler(404)
def pagina_no_encontrada(e):
    return "<h3>Recurso no encontrado.</h3><a href='/login'>Volver</a>", 404

# --- LOGIN ---
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form.get('username', '').strip()
        pw = request.form.get('password', '')

        if not user or not pw:
            return "<h3>Debe ingresar usuario y contraseña</h3><a href='/login'>Volver</a>", 400

        try:
            usuarios = db_query("SELECT * FROM usuarios WHERE username = ? AND password = ?", (user, pw))
        except Exception:
            return "<h3>Error en los datos enviados</h3><a href='/login'>Volver</a>", 400

        if usuarios:
            usuario = usuarios[0]
            resp = make_response(redirect('/dashboard'))
            resp.set_cookie('user_session', usuario['username'])
            return resp
        return "<h3>Acceso denegado</h3><a href='/login'>Volver</a>", 401

    return '''
        <h2>Login del Sistema Académico</h2>
        <form method="post">
            Usuario: <input type="text" name="username"><br>
            Password: <input type="password" name="password"><br>
            <input type="submit" value="Ingresar">
        </form>
    '''

# --- DASHBOARD ---
@app.route('/dashboard')
def dashboard():
    username = request.cookies.get('user_session')
    if not username:
        return redirect('/login')

    try:
        usuarios = db_query("SELECT * FROM usuarios WHERE username = ?", (username,))
    except Exception:
        return redirect('/login')

    if not usuarios:
        return redirect('/login')
    datos = usuarios[0]

    html = f"""
    <h1>Panel de {datos['username']}</h1>
    <p><b>Rol:</b> {datos['rol']}</p>
    <p><b>Biografía:</b> {datos['bio']}</p>
    <hr>
    <h3>Actualizar Biografía (Objetivo CSRF)</h3>
    <form action="/update_bio" method="POST">
        <input type="text" name="nueva_bio" placeholder="Escribe algo...">
        <input type="submit" value="Guardar Cambios">
    </form>
    <br><a href="/logout">Cerrar Sesión</a>
    """
    return render_template_string(html)

@app.route('/update_bio', methods=['POST'])
def update_bio():
    username = request.cookies.get('user_session')
    if username:
        nueva_bio = request.form.get('nueva_bio', '')
        db_query("UPDATE usuarios SET bio = ? WHERE username = ?", (nueva_bio, username), fetch=False)
    return redirect('/dashboard')

@app.route('/logout')
def logout():
    resp = make_response(redirect('/login'))
    resp.set_cookie('user_session', '', expires=0)
    return resp

@app.route('/')
def home():
    return redirect('/login')

if __name__ == '__main__':
    WSGIRequestHandler.server_version = "SecureDev-Server"
    WSGIRequestHandler.sys_version = ""
    
    host_app = os.environ.get('FLASK_RUN_HOST', '127.0.0.1')
    app.run(host=host_app, port=5000, debug=False)