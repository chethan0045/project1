import whisper
from transformers import pipeline
import os
from moviepy.editor import VideoFileClip

def extract_audio_from_video(video_path, audio_path="temp_audio.wav"):
    """Extracts audio from the video and saves as a WAV file."""
    video = VideoFileClip(video_path)
    video.audio.write_audiofile(audio_path)
    return audio_path

def transcribe_audio(audio_path):
    """Transcribes audio using Whisper."""
    model = whisper.load_model("base")  # or "small", "medium", "large"
    result = model.transcribe(audio_path)
    return result["text"]

def summarize_text(transcript):
    """Summarizes text using BART summarization pipeline."""
    summarizer = pipeline("summarization", model="facebook/bart-large-cnn")
    summary_chunks = []

    max_chunk_size = 1024
    for i in range(0, len(transcript), max_chunk_size):
        chunk = transcript[i:i + max_chunk_size]
        summary = summarizer(chunk, max_length=150, min_length=30, do_sample=False)
        summary_chunks.append(summary[0]['summary_text'])

    return " ".join(summary_chunks)

def transcribe_and_summarize(video_path):
    print("🔊 Extracting audio...")
    audio_path = extract_audio_from_video(video_path)

    print("📝 Transcribing using Whisper...")
    transcript = transcribe_audio(audio_path)

    print("📚 Summarizing using BART...")
    summary = summarize_text(transcript)

    # Clean up temporary audio file
    if os.path.exists(audio_path):
        os.remove(audio_path)

    return transcript, summary

# Example usage
if __name__ == "__main__":
    video_path = "your_video.mp4"  # Replace with your video file path
    transcript, summary = transcribe_and_summarize(video_path)

    print("\n--- Transcript ---\n", transcript)
    print("\n--- Summary ---\n", summary)
