import os
from datetime import datetime, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename
from sqlalchemy import func, extract 

app = Flask(__name__)
app.config['SECRET_KEY'] = 'una_llave_secreta_muy_dificil_de_adivinar'

app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://cc5002:programacionweb@localhost:3306/tarea2'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER


class Region(db.Model):
    __tablename__ = 'region'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(200), nullable=False)
    comunas = db.relationship('Comuna', backref='region', lazy=True)

class Comuna(db.Model):
    __tablename__ = 'comuna'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(200), nullable=False)
    region_id = db.Column(db.Integer, db.ForeignKey('region.id'), nullable=False)

class AvisoAdopcion(db.Model):
    __tablename__ = 'aviso_adopcion'
    id = db.Column(db.Integer, primary_key=True)
    fecha_ingreso = db.Column(db.DateTime, nullable=False, default=datetime.now)
    comuna_id = db.Column(db.Integer, db.ForeignKey('comuna.id'), nullable=False)
    sector = db.Column(db.String(100), nullable=True)
    nombre = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    celular = db.Column(db.String(15), nullable=True)
    tipo = db.Column(db.Enum('gato', 'perro'), nullable=False)
    cantidad = db.Column(db.Integer, nullable=False)
    edad = db.Column(db.Integer, nullable=False)
    unidad_medida = db.Column(db.Enum('a', 'm'), nullable=False)
    fecha_entrega = db.Column(db.DateTime, nullable=False)
    descripcion = db.Column(db.Text, nullable=True)

    comuna = db.relationship('Comuna', backref='avisos')
    fotos = db.relationship('Foto', backref='aviso', lazy=True, cascade="all, delete-orphan")
    contactos_rrss = db.relationship('ContactarPor', backref='aviso', lazy=True, cascade="all, delete-orphan")
    comentarios = db.relationship('Comentario', backref='aviso', lazy=True, cascade="all, delete-orphan")

class Foto(db.Model):
    __tablename__ = 'foto'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True) 
    ruta_archivo = db.Column(db.String(300), nullable=False)
    nombre_archivo = db.Column(db.String(300), nullable=False)
    actividad_id = db.Column(db.Integer, db.ForeignKey('aviso_adopcion.id'), primary_key=True, nullable=False)

class ContactarPor(db.Model):
    __tablename__ = 'contactar_por'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.Enum('whatsapp', 'telegram', 'X', 'instagram', 'tiktok', 'otra'), nullable=False)
    identificador = db.Column(db.String(150), nullable=False)
    actividad_id = db.Column(db.Integer, db.ForeignKey('aviso_adopcion.id'), primary_key=True, nullable=False)

# NUEVO MODELO COMENTARIO 
class Comentario(db.Model):
    __tablename__ = 'comentario'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(80), nullable=False)
    texto = db.Column(db.String(300), nullable=False)
    fecha = db.Column(db.TIMESTAMP, nullable=False, default=datetime.now)
    aviso_id = db.Column(db.Integer, db.ForeignKey('aviso_adopcion.id'), nullable=False)


# FUNCIONES AUXILIARES 
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# RUTAS DE LA APLICACIÓN

@app.route('/')
def index():
    """ Portada: Muestra los últimos 5 avisos de adopción. """
    ultimos_avisos = AvisoAdopcion.query.order_by(AvisoAdopcion.fecha_ingreso.desc()).limit(5).all()
    return render_template('index.html', ultimos_avisos=ultimos_avisos)

@app.route('/agregar', methods=['GET', 'POST'])
def agregar_aviso():
    """ Muestra el formulario para agregar un aviso y procesa el envío. """
    if request.method == 'POST':
        errores = []
        # Recolección de datos del formulario
        comuna_id = request.form.get('comuna')
        sector = request.form.get('sector')
        nombre_contacto = request.form.get('nombre')
        email = request.form.get('email')
        celular = request.form.get('celular')
        medios_contacto = request.form.getlist('contactar_por_tipo[]')
        valores_contacto = request.form.getlist('contactar_por_valor[]')
        tipo_mascota = request.form.get('tipo_mascota')
        cantidad = request.form.get('cantidad')
        edad = request.form.get('edad')
        unidad_edad_form = request.form.get('unidad_medida_edad')
        fecha_entrega_str = request.form.get('fecha_disponible')
        descripcion = request.form.get('descripcion')
        fotos = request.files.getlist('foto')

        #  VALIDACIÓN DEL LADO DEL SERVIDOR 
        if not comuna_id: errores.append("Debe seleccionar una comuna.")
        if not nombre_contacto or not (3 <= len(nombre_contacto) <= 200): errores.append("El nombre debe tener entre 3 y 200 caracteres.")
        if not email or len(email) > 100: errores.append("El email es obligatorio y no debe exceder los 100 caracteres.")
        if celular and len(celular) > 15: errores.append("El celular no debe exceder los 15 caracteres.")
        if not tipo_mascota: errores.append("Debe seleccionar un tipo de mascota.")
        if not cantidad or not cantidad.isdigit() or int(cantidad) < 1: errores.append("La cantidad debe ser un número entero mayor a 0.")
        if not edad or not edad.isdigit() or int(edad) < 1: errores.append("La edad debe ser un número entero mayor a 0.")
        if not unidad_edad_form: errores.append("Debe seleccionar la unidad de medida para la edad.")
        if not fecha_entrega_str: errores.append("La fecha de entrega es obligatoria.")
        
        fotos_validas = [f for f in fotos if f and f.filename]
        if not fotos_validas:
            errores.append("Debe subir al menos una foto.")
        elif len(fotos_validas) > 5:
             errores.append("No puede subir más de 5 fotos.")
        else:
            for foto in fotos_validas:
                if not allowed_file(foto.filename):
                    errores.append(f"El archivo '{foto.filename}' no tiene un formato de imagen válido.")

        if errores:
            for error in errores: flash(error, 'danger')
            regiones = Region.query.order_by(Region.nombre).all()
            return render_template('agregar_aviso.html', regiones=regiones, form_data=request.form)

        #PROCESAMIENTO SI NO HAY ERRORES 
        try:
            unidad_medida_db = 'm' if unidad_edad_form == 'meses' else 'a'
            fecha_entrega = datetime.strptime(fecha_entrega_str, '%Y-%m-%dT%H:%M')
            
            nuevo_aviso = AvisoAdopcion(
                comuna_id=comuna_id, sector=sector, nombre=nombre_contacto, email=email,
                celular=celular, tipo=tipo_mascota, cantidad=int(cantidad), edad=int(edad),
                unidad_medida=unidad_medida_db, fecha_entrega=fecha_entrega, descripcion=descripcion)
            db.session.add(nuevo_aviso)
            db.session.flush()

            for medio, valor in zip(medios_contacto, valores_contacto):
                if medio and valor:
                    db.session.add(ContactarPor(nombre=medio, identificador=valor, actividad_id=nuevo_aviso.id))
            
            os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
            for foto_file in fotos_validas:
                original_filename = secure_filename(foto_file.filename)
                unique_filename = f"{nuevo_aviso.id}_{datetime.now().timestamp()}_{original_filename}"
                foto_file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))
                db.session.add(Foto(ruta_archivo=unique_filename, nombre_archivo=original_filename, actividad_id=nuevo_aviso.id))

            db.session.commit()
            flash('¡Hemos recibido la información de adopción, muchas gracias y suerte!', 'success')
            return redirect(url_for('index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Ocurrió un error inesperado al guardar el aviso: {e}', 'danger')

    regiones = Region.query.order_by(Region.nombre).all()
    fecha_default = (datetime.now() + timedelta(hours=3)).strftime('%Y-%m-%dT%H:%M')
    return render_template(
     'agregar_aviso.html',
        regiones=regiones,
     fecha_default=fecha_default,
     form_data={}  
        )


@app.route('/listado')
def listado_avisos():
    """ Muestra todos los avisos con paginación de 5 en 5. """
    page = request.args.get('page', 1, type=int)
    paginacion = AvisoAdopcion.query.order_by(AvisoAdopcion.fecha_ingreso.desc()).paginate(page=page, per_page=5, error_out=False)
    return render_template('listado_avisos.html', paginacion=paginacion)

@app.route('/aviso/<int:aviso_id>')
def ver_aviso(aviso_id):
    """ Muestra la información detallada de un aviso. """
    aviso = AvisoAdopcion.query.get_or_404(aviso_id)
    return render_template('ver_aviso.html', aviso=aviso)

#NUEVA RUTA PARA PÁGINA DE ESTADÍSTICAS
@app.route('/estadisticas')
def estadisticas():
    """ Muestra la página de estadísticas (los gráficos se cargan por API). """
    return render_template('estadisticas.html')


# RUTAS DE API 

@app.route('/api/comunas/<int:region_id>')
def api_comunas(region_id):
    """ API para obtener las comunas de una región en formato JSON. """
    comunas = Comuna.query.filter_by(region_id=region_id).order_by(Comuna.nombre).all()
    return jsonify([{'id': c.id, 'nombre': c.nombre} for c in comunas])

# NUEVAS RUTAS API PARA ESTADÍSTICAS

@app.route('/api/stats/avisos_por_dia')
def api_stats_dia():
    """ (Gráfico 1) Avisos por día. """
    data = db.session.query(
        func.date(AvisoAdopcion.fecha_ingreso).label('fecha'),
        func.count(AvisoAdopcion.id).label('cantidad')
    ).group_by(func.date(AvisoAdopcion.fecha_ingreso)).order_by('fecha').all()
    
    return jsonify([{'fecha': d.fecha.strftime('%Y-%m-%d'), 'cantidad': d.cantidad} for d in data])

@app.route('/api/stats/avisos_por_tipo')
def api_stats_tipo():
    """ (Gráfico 2) Total avisos por tipo (gato/perro). """
    data = db.session.query(
        AvisoAdopcion.tipo,
        func.count(AvisoAdopcion.id).label('cantidad')
    ).group_by(AvisoAdopcion.tipo).all()
    
    return jsonify([{'tipo': d.tipo.capitalize(), 'cantidad': d.cantidad} for d in data])

@app.route('/api/stats/avisos_por_mes')
def api_stats_mes():
    """ (Gráfico 3) Avisos por mes, separados por tipo. """
    data = db.session.query(
        extract('month', AvisoAdopcion.fecha_ingreso).label('mes'),
        AvisoAdopcion.tipo,
        func.count(AvisoAdopcion.id).label('cantidad')
    ).group_by('mes', AvisoAdopcion.tipo).order_by('mes').all()

    meses_data = {}
    for d in data:
        mes = int(d.mes)
        if mes not in meses_data:
            meses_data[mes] = {'gato': 0, 'perro': 0}
        meses_data[mes][d.tipo] = d.cantidad
        
    return jsonify(meses_data)


# NUEVAS RUTAS API PARA COMENTARIOS

@app.route('/api/aviso/<int:aviso_id>/comentarios', methods=['GET'])
def get_comentarios(aviso_id):
    """ Obtiene todos los comentarios para un aviso. """
    aviso = AvisoAdopcion.query.get_or_404(aviso_id)
    comentarios = Comentario.query.filter_by(aviso_id=aviso.id).order_by(Comentario.fecha.desc()).all()
    
    return jsonify([
        {
            'id': c.id,
            'nombre': c.nombre,
            'texto': c.texto,
            'fecha': c.fecha.strftime('%d-%m-%Y %H:%M')
        } for c in comentarios
    ])

@app.route('/api/aviso/<int:aviso_id>/comentarios', methods=['POST'])
def add_comentario(aviso_id):
    """ Agrega un nuevo comentario a un aviso. """
    aviso = AvisoAdopcion.query.get_or_404(aviso_id)
    data = request.json
    nombre = data.get('nombre', '').strip()
    texto = data.get('texto', '').strip()

    # Validación del lado del servidor
    if not (3 <= len(nombre) <= 80):
        return jsonify({'error': 'El nombre debe tener entre 3 y 80 caracteres.'}), 400
    if not (len(texto) >= 5):
        return jsonify({'error': 'El comentario debe tener al menos 5 caracteres.'}), 400

    try:
        nuevo_comentario = Comentario(
            nombre=nombre,
            texto=texto,
            aviso_id=aviso.id
            # 'fecha' se inserta por default
        )
        db.session.add(nuevo_comentario)
        db.session.commit()
        
        # Devolver el comentario recién creado
        return jsonify({
            'id': nuevo_comentario.id,
            'nombre': nuevo_comentario.nombre,
            'texto': nuevo_comentario.texto,
            'fecha': nuevo_comentario.fecha.strftime('%d-%m-%Y %H:%M')
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Error interno al guardar: {str(e)}'}), 500


# RUTA PARA SERVIR ARCHIVOS

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    """ Sirve los archivos subidos. """
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    app.run(debug=True)