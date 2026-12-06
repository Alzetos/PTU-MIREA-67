"""Локальное веб-приложение практической работы №8, вариант 9."""
from flask import Flask, jsonify, render_template, request
from model import Parameters, study

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 4096


@app.get('/')
def index():
    return render_template('index.html')


@app.post('/api/simulate')
def calculate():
    try:
        data = request.get_json()
        if not isinstance(data, dict):
            raise ValueError('Ожидается объект JSON.')
        allowed = set(Parameters.__dataclass_fields__)
        if set(data)-allowed:
            raise ValueError('Неизвестный параметр.')
        if any(isinstance(v, bool) for v in data.values()):
            raise ValueError('Ожидаются числа.')
        parameters = Parameters(**{k: float(v) for k, v in data.items()})
        parameters.validate()
        return jsonify(study(parameters))
    except (ValueError, TypeError) as error:
        return jsonify(error=str(error)), 400


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8008)
    args = parser.parse_args()
    print(f'Откройте http://127.0.0.1:{args.port}')
    app.run(host='127.0.0.1', port=args.port, debug=False)
