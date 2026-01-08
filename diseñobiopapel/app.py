from flask import Flask, request, jsonify, send_file, render_template
from flask_pymongo import PyMongo
import csv
import io
import os
from bson import ObjectId
from datetime import datetime

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['MONGO_URI'] = os.getenv('MONGO_URI', 'mongodb://localhost:27017/biopapel')
mongo = PyMongo(app)

@app.route('/')
def index():
    response = send_file('diseño.html', max_age=0)
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response


@app.route('/nuevo')
def nuevo():
    return render_template('nuevo_diseno.html')

@app.route('/guardar', methods=['POST'])
def guardar():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'status': 'error', 'message': 'JSON inválido'}), 400

    data['createdAt'] = datetime.utcnow().isoformat() + 'Z'
    try:
        result = mongo.db.registros.insert_one(data)
        inserted_id = str(result.inserted_id)
        try:
            db_name = mongo.db.name
        except Exception:
            db_name = None
        print(f"[guardar] inserted_id={inserted_id} db={db_name} collection=registros")
        return jsonify({'status': 'ok', 'id': inserted_id, 'db': db_name, 'collection': 'registros'})
    except Exception as e:
        print(f"[guardar][error] {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/mongo_status', methods=['GET'])
def mongo_status():
    try:
        db_name = mongo.db.name
        registros_count = mongo.db.registros.count_documents({})
        riesgos_count = mongo.db.riesgos.count_documents({})
        return jsonify({
            'status': 'ok',
            'db': db_name,
            'counts': {
                'registros': registros_count,
                'riesgos': riesgos_count
            }
        })
    except Exception as e:
        print(f"[mongo_status][error] {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/descargar', methods=['GET'])
def descargar():
    registros = list(mongo.db.registros.find({}, {'_id': 0}))
    if not registros:
        return 'No hay datos', 404
    output = io.StringIO()
    keys = registros[0].keys()
    writer = csv.DictWriter(output, fieldnames=keys)
    writer.writeheader()
    writer.writerows(registros)
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode()), mimetype='text/csv', as_attachment=True, download_name='registros.csv')


@app.route('/api/registros', methods=['GET'])
def obtener_registros():
    registros = list(mongo.db.registros.find({}, {'_id': 1}))
    out = []
    for r in registros:
        _id = r.get('_id')
        out.append({'_id': str(_id) if isinstance(_id, ObjectId) else _id})
    return jsonify(out)

@app.route('/api/registros_full', methods=['GET'])
def obtener_registros_full():
    registros = list(mongo.db.registros.find({}))
    for r in registros:
        if isinstance(r.get('_id'), ObjectId):
            r['_id'] = str(r['_id'])
    return jsonify(registros)

@app.route('/datos')
def ver_datos():
    return """<!doctype html>
<html lang=\"es\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>Registros Guardados</title>
  <style>
    body { font-family: system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif; margin: 0; padding: 18px; background: #f7fbf8; color: #0f172a; }
    .topbar { display: flex; gap: 12px; align-items: center; justify-content: space-between; margin-bottom: 12px; }
    .topbar h1 { font-size: 18px; margin: 0; }
    .controls { display: flex; gap: 10px; align-items: center; }
    input[type=\"search\"] { padding: 8px 10px; border: 1px solid rgba(148,163,184,.7); border-radius: 8px; min-width: 260px; }
    button { padding: 8px 10px; border: 1px solid rgba(148,163,184,.7); background: white; border-radius: 8px; cursor: pointer; }
    .record-list { display: grid; gap: 12px; }
    .record { border: 1px solid rgba(148,163,184,.55); border-radius: 12px; background: rgba(255,255,255,.95); overflow: hidden; }
    .record summary { cursor: pointer; list-style: none; padding: 12px 14px; display: flex; gap: 10px; align-items: baseline; justify-content: space-between; }
    .record summary::-webkit-details-marker { display: none; }
    .record summary:hover { background: rgba(20,184,166,.05); }
    .record-meta { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; }
    .tables-wrap { padding: 12px 14px 16px; display: grid; gap: 12px; }
    .table-title { font-weight: 700; font-size: 13px; margin: 0; }
    .data-table-wrap { overflow: auto; border: 1px solid rgba(148,163,184,.45); border-radius: 10px; background: white; }
    table.data-table { border-collapse: collapse; width: 100%; min-width: 1000px; }
    table.data-table th, table.data-table td { border: 1px solid rgba(15,23,42,.15); padding: 8px 10px; font-size: 12px; vertical-align: top; }
    table.data-table thead th { background: #e6f6ef; text-align: center; position: sticky; top: 0; z-index: 1; }
    table.data-table tbody tr:hover td { background: rgba(20,184,166,.06); }
    table.risk-table { border-collapse: collapse; width: 100%; min-width: 1000px; }
    table.risk-table th, table.risk-table td { border: 1px solid rgba(15,23,42,.15); padding: 8px 10px; font-size: 12px; vertical-align: top; }
    table.risk-table thead th { background: #e6f6ef; text-align: center; position: sticky; top: 0; z-index: 1; }
    table.risk-table tbody tr:hover td { background: rgba(20,184,166,.06); }
    table.risk-table input, table.risk-table select, table.risk-table textarea { width: 100%; box-sizing: border-box; font-size: 12px; }
    .muted { color: rgba(15,23,42,.75); font-size: 12px; }
    .pill { display: inline-block; padding: 2px 8px; border-radius: 999px; background: rgba(20,184,166,.12); border: 1px solid rgba(20,184,166,.25); font-size: 11px; }
    .right { margin-left: auto; }
  </style>
</head>
<body>
  <div class=\"topbar\">
    <div>
      <h1>Registros guardados en MongoDB</h1>
      <div class=\"muted\">Fuente: <code>/api/registros_full</code></div>
    </div>
    <div class=\"controls\">
      <input id=\"q\" type=\"search\" placeholder=\"Buscar (id, fecha, texto)...\" />
      <button id=\"reload\" type=\"button\">Recargar</button>
    </div>
  </div>

  <div id=\"list\" class=\"record-list\"></div>

  <script>
    let allRows = [];

    function safeStringify(obj) {
      try { return JSON.stringify(obj, null, 2); } catch (e) { return String(obj); }
    }

    function escapeHtml(s) {
      return String(s ?? '')
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#039;');
    }

    function getDateFromRecord(r) {
      return r.createdAt || r.fecha || r.timestamp || '';
    }

    function getTableCounts(r) {
      const a = r.matrizRiesgos?.body?.length ?? r.matrizRiesgos?.length ?? 0;
      const b = r.reevaluacion?.body?.length ?? r.reevaluacion?.length ?? 0;
      return { a, b };
    }

    function buildTable(struct) {
      if (!struct) return '<div class=\"muted\">(sin datos)</div>';
      const header = Array.isArray(struct.header) ? struct.header : [];
      const body = Array.isArray(struct.body) ? struct.body : [];

      const thead = header.length
        ? `<thead>${header.map((row) => `<tr>${(row || []).map((c) => `<th>${escapeHtml(c)}</th>`).join('')}</tr>`).join('')}</thead>`
        : '';
      const tbody = body.length
        ? `<tbody>${body.map((row) => `<tr>${(row || []).map((c) => `<td>${escapeHtml(c)}</td>`).join('')}</tr>`).join('')}</tbody>`
        : '<tbody><tr><td class="muted">(sin filas)</td></tr></tbody>';

      return `<div class=\"data-table-wrap\"><table class=\"data-table\">${thead}${tbody}</table></div>`;
    }

    function buildTableFromHtml(html) {
      if (!html) return '';
      return `<div class=\"data-table-wrap\">${html}</div>`;
    }

    function render(rows) {
      const list = document.getElementById('list');
      if (!rows.length) {
        list.innerHTML = '<div class="muted">No hay registros.</div>';
        return;
      }

      list.innerHTML = rows.map((r) => {
        const d = getDateFromRecord(r);
        const c = getTableCounts(r);

        return `
          <details class=\"record\">
            <summary>
              <div class=\"record-meta\">
                <span class=\"pill\">${escapeHtml(r._id ?? '')}</span>
                <span class=\"muted\">${d ? escapeHtml(d) : '(sin fecha)'}</span>
                <span class=\"muted\"><strong>Matriz:</strong> ${c.a}</span>
                <span class=\"muted\"><strong>Reeval:</strong> ${c.b}</span>
              </div>
              <span class=\"muted right\">Abrir</span>
            </summary>

            <div class=\"tables-wrap\">
              <div>
                <div class=\"table-title\">Matriz de Riesgos</div>
                ${r.matrizRiesgosHtml ? buildTableFromHtml(r.matrizRiesgosHtml) : buildTable(r.matrizRiesgos)}
              </div>
              <div>
                <div class=\"table-title\">Reevaluación</div>
                ${r.reevaluacionHtml ? buildTableFromHtml(r.reevaluacionHtml) : buildTable(r.reevaluacion)}
              </div>
            </div>
          </details>
        `;
      }).join('');
    }

    function applyFilter() {
      const q = (document.getElementById('q').value || '').trim().toLowerCase();
      if (!q) return render(allRows);
      const filtered = allRows.filter((r) => safeStringify(r).toLowerCase().includes(q));
      render(filtered);
    }

    async function load() {
      const list = document.getElementById('list');
      list.innerHTML = '<div class="muted">Cargando...</div>';
      const res = await fetch('/api/registros_full', { cache: 'no-store' });
      const data = await res.json();
      allRows = Array.isArray(data) ? data.reverse() : [];
      applyFilter();
    }

    document.getElementById('reload').addEventListener('click', load);
    document.getElementById('q').addEventListener('input', applyFilter);
    load();
  </script>
</body>
</html>"""

@app.route('/riesgos')
def riesgos():
    return render_template('riesgos.html')

@app.route('/guardar_riesgos', methods=['POST'])
def guardar_riesgos():
    data = request.json
    mongo.db.riesgos.insert_one(data)
    return jsonify({'status': 'ok'})

@app.route('/descargar_riesgos', methods=['GET'])
def descargar_riesgos():
    registros = list(mongo.db.riesgos.find({}, {'_id': 0}))
    if not registros:
        return 'No hay datos de riesgos', 404
    output = io.StringIO()
    # Aplanar los datos para CSV
    flattened_records = []
    for record in registros:
        flat_record = {}
        # Datos principales
        for i, item in enumerate(record.get('mainTable', [])):
            flat_record[f'proceso_{i}'] = item.get('proceso', '')
            flat_record[f'riesgo_{i}'] = item.get('riesgo', '')
            flat_record[f'oportunidad_{i}'] = item.get('oportunidad', '')
            flat_record[f'actualizacion_{i}'] = item.get('actualizacion', '')
            flat_record[f'fecha_{i}'] = item.get('fecha', '')
            flat_record[f'descripcion_{i}'] = item.get('descripcion', '')
            flat_record[f'consecuencia_{i}'] = item.get('consecuencia', '')
            flat_record[f'impacto_{i}'] = item.get('impacto', '')
            flat_record[f'probabilidad_{i}'] = item.get('probabilidad', '')
            flat_record[f'nivel_{i}'] = item.get('nivel', '')
        # Datos de acciones
        for i, item in enumerate(record.get('actionsTable', [])):
            flat_record[f'control_{i}'] = item.get('control', '')
            flat_record[f'eficacia_{i}'] = item.get('eficacia', '')
            flat_record[f'cp_{i}'] = item.get('cp', '')
            flat_record[f'ip_{i}'] = item.get('ip', '')
            flat_record[f'sg_{i}'] = item.get('sg', '')
            flat_record[f'sc_{i}'] = item.get('sc', '')
            flat_record[f'ma_{i}'] = item.get('ma', '')
        flattened_records.append(flat_record)
    
    if flattened_records:
        keys = flattened_records[0].keys()
        writer = csv.DictWriter(output, fieldnames=keys)
        writer.writeheader()
        writer.writerows(flattened_records)
    output.seek(0)
    return send_file(io.BytesIO(output.getvalue().encode()), mimetype='text/csv', as_attachment=True, download_name='riesgos.csv')

if __name__ == '__main__':
    app.run(debug=True, port=5001)
