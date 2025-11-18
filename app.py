import os
import traceback
from flask import Flask, render_template, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename

from main_edit import segment_and_screenshot, create_summary_video  # Import your functions
from dub import dub_video

app = Flask(__name__)

# Configuration
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['OUTPUT_FOLDER'] = 'static/outputs'
app.config['ALLOWED_EXTENSIONS'] = {'mp4', 'avi', 'mov'}

# Ensure required folders exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['OUTPUT_FOLDER'], exist_ok=True)

# Utility to validate file extensions
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# ---------------------- Home Page ----------------------
@app.route('/')
def index():
    return render_template('index.html')


# ---------------------- Video Editing ----------------------
@app.route('/edit_process', methods=['POST'])
def edit_process():
    if 'video' not in request.files:
        return jsonify({"error": "No video uploaded"}), 400

    video_file = request.files['video']

    if video_file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    if video_file and allowed_file(video_file.filename):
        filename = secure_filename(video_file.filename)
        input_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
        output_filename = f"summary_{filename}"
        output_path = os.path.join(app.config["OUTPUT_FOLDER"], output_filename)

        try:
            video_file.save(input_path)

            # 1. Detect important scenes and save screenshots
            scenes = segment_and_screenshot(input_path)

            if scenes:
                print(f"Detected {len(scenes)} important scenes.")

                # 2. Create summary video using the detected scenes
                create_summary_video(input_path, scenes, output_path)

                video_url = f"http://localhost:5000/static/outputs/{output_filename}"
                return jsonify({"video_url": video_url})
            else:
                return jsonify({"error": "No scenes detected for summarization."}), 400

        except Exception as e:
            traceback.print_exc()
            return jsonify({"error": f"Processing failed: {str(e)}"}), 500
    else:
        return jsonify({"error": "Invalid file type"}), 400


# ---------------------- Voice Dubbing ----------------------
@app.route('/dub')
def dub():
    return render_template('dub.html')


@app.route('/dub_process', methods=['POST'])
def dub_process():
    if 'video' not in request.files:
        return jsonify({"error": "Please upload a video file."}), 400

    video = request.files['video']
    if video.filename == '':
        return jsonify({"error": "No file selected."}), 400

    target_language = request.form.get('language')
    if not target_language:
        return jsonify({"error": "Please select a target language."}), 400

    if video and allowed_file(video.filename):
        filename = secure_filename(video.filename)
        upload_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        video.save(upload_path)

        print(f"[DUB] Uploaded: {filename}")

        try:
            dubbed_filename = "dubbed_" + filename
            dubbed_path = os.path.join(app.config['OUTPUT_FOLDER'], dubbed_filename)

            result = dub_video(upload_path, dubbed_path, target_language)  # ✅ Fix applied here

            if result:
                video_url = f"http://localhost:5000/static/outputs/{dubbed_filename}"
                return jsonify({"video_url": video_url})
            else:
                return jsonify({"error": "Dub process failed."}), 500
        except Exception as e:
            traceback.print_exc()
            return jsonify({"error": f"Server error: {str(e)}"}), 500
    else:
        return jsonify({"error": "Invalid file type. Please upload a valid video."}), 400


# ---------------------- Serve Static Files ----------------------
@app.route('/static/outputs/<filename>')
def serve_output_video(filename):
    return send_from_directory(app.config["OUTPUT_FOLDER"], filename)


# ---------------------- Start Server ----------------------
if __name__ == '__main__':
    app.run(debug=True)
