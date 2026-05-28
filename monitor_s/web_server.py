from flask import Flask, request, jsonify, render_template_string
from controller_asg.autoscaler import config
import logging

# Desactivar los logs por defecto de Flask para no ensuciar tu consola
log = logging.getLogger('werkzeug')
log.disabled = True

app = Flask(__name__)

# Referencia a las instancias que pasaremos desde el servidor principal
global_instances = {}

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>ASG Dashboard</title>
    <style>
        body { font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background-color: #fcfcfc; color: #2d3748; margin: 0; padding: 40px; display: flex; justify-content: center; }
        .container { background: #ffffff; padding: 40px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.03); width: 100%; max-width: 600px; }
        h1 { font-weight: 400; font-size: 24px; color: #1a202c; border-bottom: 1px solid #edf2f7; padding-bottom: 16px; margin-top: 0; }
        .card { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 20px; margin-bottom: 20px; }
        .metric { display: flex; justify-content: space-between; padding: 8px 0; border-bottom: 1px solid #edf2f7; font-size: 15px; }
        .metric:last-child { border-bottom: none; }
        .bold { font-weight: 600; }
        .controls { display: flex; gap: 10px; align-items: center; margin-top: 15px; }
        input { border: 1px solid #cbd5e0; padding: 10px; border-radius: 6px; font-family: inherit; width: 80px; text-align: center; }
        button { background: #2b6cb0; color: #fff; border: none; padding: 10px 20px; border-radius: 6px; cursor: pointer; font-family: inherit; font-weight: 500; transition: background 0.2s; }
        button:hover { background: #2c5282; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Monitor de Instancias</h1>
        
        <div class="card">
            <div class="metric"><span>Instancias Activas:</span> <span class="bold">{{ instances|length }}</span></div>
            <div class="metric"><span>Carga Promedio Global:</span> <span class="bold">{{ avg_load }}%</span></div>
        </div>

        <h3>Detalle de Nodos</h3>
        <div class="card">
            {% for id, data in instances.items() %}
                <div class="metric"><span>{{ id }} ({{ data.ip }})</span> <span class="bold">{{ "%.2f"|format(data.cpu_load) }}%</span></div>
            {% else %}
                <div class="metric">No hay instancias registradas.</div>
            {% endfor %}
        </div>

        <h3>Configuración de Autoescalamiento</h3>
        <div class="card">
            <form onsubmit="updateConfig(event)">
                <div class="metric">
                    <span>Umbral Escalar (MAX %)</span> 
                    <input type="number" id="max_thresh" value="{{ config.SCALE_UP_THRESHOLD }}" required>
                </div>
                <div class="metric">
                    <span>Umbral Destruir (MIN %)</span> 
                    <input type="number" id="min_thresh" value="{{ config.SCALE_DOWN_THRESHOLD }}" required>
                </div>
                <div class="controls">
                    <button type="submit">Actualizar Parámetros</button>
                    <span id="status" style="color: #48bb78; font-size: 14px; margin-left: 10px;"></span>
                </div>
            </form>
        </div>
    </div>

    <script>
        // Refrescar la página cada 5 segundos para ver los datos en vivo
        setTimeout(() => window.location.reload(), 5000);

        async function updateConfig(e) {
            e.preventDefault();
            const maxVal = document.getElementById('max_thresh').value;
            const minVal = document.getElementById('min_thresh').value;
            
            const response = await fetch('/api/config', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ scale_up: parseFloat(maxVal), scale_down: parseFloat(minVal) })
            });
            
            if(response.ok) {
                document.getElementById('status').innerText = "¡Actualizado!";
                setTimeout(() => document.getElementById('status').innerText = "", 2000);
            }
        }
    </script>
</body>
</html>
"""

@app.route('/')
def dashboard():
    # Calculamos el promedio para mostrarlo en el frontend
    avg_load = 0
    if global_instances:
        total = sum(data["cpu_load"] for data in global_instances.values())
        avg_load = round(total / len(global_instances), 2)
        
    return render_template_string(HTML_TEMPLATE, instances=global_instances, avg_load=avg_load, config=config)

@app.route('/api/config', methods=['POST'])
def update_config():
    data = request.json
    if 'scale_up' in data:
        config['SCALE_UP_THRESHOLD'] = data['scale_up']
    if 'scale_down' in data:
        config['SCALE_DOWN_THRESHOLD'] = data['scale_down']
    
    print(f"\n[WEB API] Configuración actualizada: MAX={config['SCALE_UP_THRESHOLD']}% | MIN={config['SCALE_DOWN_THRESHOLD']}%\n")
    return jsonify({"status": "success", "config": config})

def run_web_server(instances_ref):
    global global_instances
    global_instances = instances_ref
    # Corre en el puerto 8080 para no chocar con gRPC
    app.run(host='0.0.0.0', port=8080, debug=False, use_reloader=False)