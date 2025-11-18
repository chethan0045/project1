import os
import tempfile
import re
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_audioclips
from moviepy.video.fx.speedx import speedx
from gtts import gTTS
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
from faster_whisper import WhisperModel
import torch
from language_config import LANGUAGE_MAP

# Set device and model loading
device = "cuda" if torch.cuda.is_available() else "cpu"
compute_type = "float16" if device == "cuda" else "int8"
whisper_model = WhisperModel("base", device=device, compute_type=compute_type)

# Load NLLB model and tokenizer
model_path = os.path.join(os.path.dirname(__file__), "nllb_local_model")
tokenizer = AutoTokenizer.from_pretrained(model_path)
model = AutoModelForSeq2SeqLM.from_pretrained(model_path).to(device)

# Translate text
def translate_text(text, target_lang_code, max_tokens=512):
    if not text.strip():
        return ""
    try:
        tokenizer.src_lang = "eng_Latn"
        inputs = tokenizer(text, return_tensors="pt", padding=True, truncation=True, max_length=max_tokens).to(device)
        forced_bos_token_id = tokenizer.convert_tokens_to_ids(target_lang_code)
        outputs = model.generate(
            **inputs,
            forced_bos_token_id=forced_bos_token_id,
            max_length=max_tokens,
            num_beams=4,
            early_stopping=True
        )
        return tokenizer.batch_decode(outputs, skip_special_tokens=True)[0]
    except Exception as e:
        print(f"[ERROR] Translation failed: {e}")
        return ""

# Split text into TTS-friendly chunks
def split_text_for_tts(text, max_chars=200):
    sentences = re.split(r'(?<=[.?!]) +', text)
    chunks, current = [], ""
    for sentence in sentences:
        if len(current) + len(sentence) <= max_chars:
            current += sentence + " "
        else:
            chunks.append(current.strip())
            current = sentence + " "
    if current:
        chunks.append(current.strip())
    return chunks

# Generate TTS audio
def generate_audio(text, lang_code):
    chunks = split_text_for_tts(text)
    if not chunks:
        raise ValueError("No content to synthesize.")
    paths = []
    for i, chunk in enumerate(chunks):
        try:
            print(f"[INFO] Synthesizing chunk {i+1}/{len(chunks)}")
            tts = gTTS(chunk, lang=lang_code)
            path = os.path.join(tempfile.gettempdir(), f"tts_chunk_{i}.mp3")
            tts.save(path)
            paths.append(path)
        except Exception as e:
            print(f"[ERROR] TTS failed on chunk {i}: {e}")
    return paths

# Combine audio clips
def combine_audio_clips(audio_paths):
    try:
        clips = [AudioFileClip(p) for p in audio_paths]
        combined = concatenate_audioclips(clips)
        return combined, clips
    except Exception as e:
        print(f"[ERROR] Combining audio clips failed: {e}")
        return None, []

# Main dubbing function
def dub_video(video_path, output_path, target_language):
    try:
        lang_config = LANGUAGE_MAP.get(target_language)
        if not lang_config:
            raise ValueError(f"Unsupported language: {target_language}")

        print("[INFO] Transcribing original video...")
        segments, _ = whisper_model.transcribe(video_path)
        original_text = " ".join([seg.text for seg in segments])
        print(f"[INFO] Transcription complete. Sample: {original_text[:300]}")

        print(f"[INFO] Translating to {target_language}...")
        translated_text = translate_text(original_text, lang_config["nllb"])
        if not translated_text.strip():
            raise ValueError("Translated text is empty.")
        print(f"[INFO] Translation complete. Sample: {translated_text[:300]}")

        print("[INFO] Generating TTS...")
        audio_paths = generate_audio(translated_text, lang_config["gtts"])

        print("[INFO] Concatenating audio...")
        final_audio, audio_clips = combine_audio_clips(audio_paths)
        if not final_audio:
            raise Exception("Failed to create final audio.")

        video = VideoFileClip(video_path)

        # Increase voice speed slightly (e.g., 1.1x faster)
        final_audio = final_audio.fx(speedx, 1).set_duration(video.duration)

        final_video = video.set_audio(final_audio)

        print("[INFO] Writing final video...")
        final_video.write_videofile(output_path, codec="libx264", audio_codec="aac", verbose=False)

        # Cleanup
        video.close()
        final_audio.close()
        for clip in audio_clips:
            clip.close()
        for path in audio_paths:
            os.remove(path)

        print("[SUCCESS] Dubbed video saved at:", output_path)
        return output_path
    except Exception as e:
        print(f"[ERROR] Failed to dub video: {e}")
        return None
