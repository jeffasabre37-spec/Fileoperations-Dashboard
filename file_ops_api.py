from flask import Flask, render_template, request, redirect, session, send_file, send_from_directory
from werkzeug.utils import secure_filename
import os
import io
import zipfile
import csv
import json
from PIL import Image
from pydub import AudioSegment

import config  
app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = config.UPLOAD_FOLDER
app.secret_key = config.SECRET_KEY



@app.route('/convert_media', methods=['GET', 'POST'])
def convert_media():
    if not session.get('logged_in'):
        return redirect('/login')

    if request.method == 'POST':
        file = request.files['file']
        target_format = request.form['target_format']
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        ext = ext.lower()

        output_name = f"{name}_converted.{target_format}"
        output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_name)

        try:
            if ext in ['.jpg', '.jpeg', '.png'] and target_format in ['jpg', 'png']:
                img = Image.open(file.stream)
                img = img.convert('RGB')
                img.save(output_path, format=target_format.upper())
                log_action(f"Converted image {filename} → {output_name}")

            elif ext in ['.mp3', '.wav'] and target_format in ['mp3', 'wav']:
                audio = AudioSegment.from_file(file.stream)
                audio.export(output_path, format=target_format)
                log_action(f"Converted audio {filename} → {output_name}")

            else:
                return "Unsupported format", 400

            return render_template('media_convert.html', converted_filename=output_name)

        except Exception as e:
            return f"Conversion failed: {str(e)}", 500

    return render_template('media_convert.html', converted_filename=None)

@app.route('/rename', methods=['POST'])
def rename_files():
    if not session.get('logged_in'):
        return redirect('/login')

    files = request.files.getlist('files')
    prefix = request.form.get('prefix', 'renamed_')
    replace_spaces = 'replace_spaces' in request.form
    lowercase = 'lowercase' in request.form
    smart_prefix = 'smart_prefix' in request.form

    renamed_files = []

    for i, file in enumerate(files):
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)

        if replace_spaces:
            name = name.replace(' ', '_')
        if lowercase:
            name = name.lower()

        if smart_prefix:
            if name.startswith('IMG') or name.startswith('VID'):
                prefix = 'media_'
            elif name.startswith('doc') or name.startswith('file'):
                prefix = 'doc_'
            else:
                prefix = 'renamed_'

        new_name = f"{prefix}{i+1}{ext}"
        save_path = os.path.join(app.config['UPLOAD_FOLDER'], new_name)
        file.save(save_path)
        renamed_files.append(new_name)

    log_action(f"Renamed {len(renamed_files)} file(s): {', '.join(renamed_files)}")
    return render_template('dashboard.html', renamed_files=renamed_files)

@app.route('/compress', methods=['GET'])
def compress_page():
    if not session.get('logged_in'):
        return redirect('/login')
    return render_template('compress.html')

@app.route('/compress_files', methods=['POST'])
def compress_files():
    if not session.get('logged_in'):
        return redirect('/login')

    files = request.files.getlist('files')
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w') as zipf:
        for file in files:
            filename = secure_filename(file.filename)
            zipf.writestr(filename, file.read())

    zip_buffer.seek(0)
    log_action(f"Compressed {len(files)} file(s) into ZIP")
    return send_file(zip_buffer, mimetype='application/zip', as_attachment=True, download_name='compressed_files.zip')

@app.route('/extract', methods=['GET'])
def extract_page():
    if not session.get('logged_in'):
        return redirect('/login')
    return render_template('extract.html', extracted_files=None)

@app.route('/extract_zip', methods=['POST'])
def extract_zip():
    if not session.get('logged_in'):
        return redirect('/login')

    zip_file = request.files['zipfile']
    extracted_files = []

    try:
        with zipfile.ZipFile(zip_file) as z:
            for name in z.namelist():
                extracted_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(name))
                with open(extracted_path, 'wb') as f:
                    f.write(z.read(name))
                extracted_files.append(os.path.basename(extracted_path))

        log_action(f"Extracted {len(extracted_files)} file(s) from ZIP")
        return render_template('extract.html', extracted_files=extracted_files)

    except Exception as e:
        return f"Extraction failed: {str(e)}", 500
import csv
import json

@app.route('/convert_file', methods=['POST'])
def convert_file():
    if not session.get('logged_in'):
        return redirect('/login')

    file = request.files['file']
    filename = secure_filename(file.filename)
    name, ext = os.path.splitext(filename)
    ext = ext.lower()

    output_name = None
    output_path = None

    try:
        content = file.read().decode('utf-8')

        if ext == '.txt':
            output_name = f"{name}_converted.csv"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_name)
            lines = content.splitlines()
            with open(output_path, 'w', newline='') as f:
                writer = csv.writer(f)
                for line in lines:
                    writer.writerow(line.split())

        elif ext == '.csv':
            output_name = f"{name}_converted.txt"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_name)
            rows = content.splitlines()
            with open(output_path, 'w') as f:
                for row in rows:
                    f.write(' '.join(row.split(',')) + '\\n')

        elif ext == '.json':
            output_name = f"{name}_converted.csv"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_name)
            data = json.loads(content)
            if isinstance(data, list) and isinstance(data[0], dict):
                keys = data[0].keys()
                with open(output_path, 'w', newline='') as f:
                    writer = csv.DictWriter(f, fieldnames=keys)
                    writer.writeheader()
                    writer.writerows(data)
            else:
                return "Unsupported JSON structure", 400

        elif ext == '.csv' and request.form.get('target_format') == 'json':
            output_name = f"{name}_converted.json"
            output_path = os.path.join(app.config['UPLOAD_FOLDER'], output_name)
            reader = csv.DictReader(content.splitlines())
            data = list(reader)
            with open(output_path, 'w') as f:
                json.dump(data, f, indent=2)

        else:
            return "Unsupported file type", 400

        log_action(f"Converted {filename} → {output_name}")
        return render_template('convert.html', converted_filename=output_name)

    except Exception as e:
        return f"Conversion failed: {str(e)}", 500

@app.route('/log')
def view_log():
    if not session.get('logged_in'):
        return redirect('/login')

    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r') as f:
            logs = f.readlines()
    else:
        logs = []

    return render_template('log.html', logs=logs)

@app.route('/download_zip')
def download_zip():
    if not session.get('logged_in'):
        return redirect('/login')

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, 'w') as zipf:
        for filename in os.listdir(app.config['UPLOAD_FOLDER']):
            path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            if os.path.isfile(path):
                zipf.write(path, arcname=filename)

    zip_buffer.seek(0)
    log_action("Downloaded all files as ZIP")
    return send_file(zip_buffer, mimetype='application/zip', as_attachment=True, download_name='all_files.zip')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

