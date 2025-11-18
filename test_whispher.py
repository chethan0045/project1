import whisper

model = whisper.load_model("base")  # or "small", "medium"
result = model.transcribe("static/uploads/videoplayback (1).mp4")

print("=== TRANSCRIPTION OUTPUT ===")
print(result["text"])
