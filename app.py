from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
import pandas as pd
import os

app = Flask(__name__)
CORS(app)

FILE_PATH = 'datos_rendimiento_universidad.csv'

def get_df():
    if not os.path.exists(FILE_PATH): return pd.DataFrame()
    return pd.read_csv(FILE_PATH)

@app.route('/api/filtros', methods=['GET'])
def obtener_filtros():
    df = get_df()
    if df.empty: return jsonify({"carreras": [], "anios": []})
    
    # Extrae automáticamente valores únicos para que el HTML sea dinámico
    carreras = sorted(df['carrera'].unique().tolist())
    anios = sorted([str(a) for a in df['año'].unique().tolist()], reverse=True)
    return jsonify({"carreras": carreras, "anios": anios})

@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    df = get_df()
    if df.empty: return jsonify({"error": "Sin datos"}), 404

    carrera = request.args.get('carrera')
    anio = request.args.get('anio')

    # Aplicar filtros si no son los valores por defecto
    if carrera and carrera != 'Todas las Carreras':
        df = df[df['carrera'] == carrera]
    if anio and anio != 'Todos':
        df = df[df['año'] == int(anio)]

    # Cálculos
    avg = df['calificacion'].mean()
    fail_rate = (len(df[df['calificacion'] < 6.0]) / len(df)) * 100
    risk_count = len(df[df['calificacion'] < 6.0].drop_duplicates(subset=['id_estudiante']))
    
    # Materias Críticas
    repro_m = df[df['calificacion'] < 6.0].groupby('materia').size()
    total_m = df.groupby('materia').size()
    materias_stats = ((repro_m / total_m) * 100).fillna(0).sort_values(ascending=False).head(4).to_dict()
    
    # Carreras promedio
    carreras_prom = df.groupby('carrera')['calificacion'].mean().sort_values(ascending=False).to_dict()

    # Tabla de riesgo
    tabla = df[df['calificacion'] < 6.0].sort_values(by='calificacion').head(5).to_dict(orient='records')

    # Tendencia por semestre
    trend = df.groupby('semestre')['calificacion'].mean().sort_index().to_dict()
    return jsonify({
        "avg": round(avg, 2),
        "fail_rate": round(fail_rate, 1),
        "risk_count": str(risk_count).zfill(2),
        "materias": materias_stats,
        "carreras": carreras_prom,
        "tabla_riesgo": tabla,
        "trend": trend
    })

@app.route('/api/import', methods=['POST'])
def importar():
    file = request.files['file']
    df = pd.read_excel(file) if file.filename.endswith('.xlsx') else pd.read_csv(file)
    df.to_csv(FILE_PATH, index=False)
    return jsonify({"status": "success"})

@app.route('/api/export', methods=['GET'])
def exportar():
    df = get_df()
    df.to_excel('reporte_academico.xlsx', index=False)
    return send_file('reporte_academico.xlsx', as_attachment=True)

if __name__ == '__main__':
    app.run(port=5000, debug=True)