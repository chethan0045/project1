import streamlit as st
import asyncio
import sys
import os
import whisper
from pytube import YouTube
from moviepy.editor import VideoFileClip
from summarize_text import summarize_text
from language_config import LANGUAGE_MAP
import requests
from pytube.exceptions import VideoUnavailable

# Fix event loop policy for Windows + Python 3.8+
if sys.platform.startswith('win') and sys.version_info >= (3, 8):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Streamlit page setup
st.set_page_config(
    page_title="Video Summarizer and Editor",
    page_icon="logo.png",
)

# Title and logo
col1, col2 = st.columns([1, 10])
with col1:
    st.image("logo.png", width=50)
with col2:
    st.title(" Video Summarizer and Editor")

# Sidebar navigation
page = st.sidebar.radio("Choose a feature:", ["Summarize Video", "Dub Video", "Edit Video","Youtube video downloader"])

# === Helper Functions ===
import yt_dlp

def download_youtube_video(url, output_path="downloaded_video.mp4"):
    ydl_opts = {
        'outtmpl': output_path,
        'format': 'bestvideo+bestaudio/best',
        'merge_output_format': 'mp4',
        'quiet': True
    }
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get('title', 'Unknown Title')
            author = info.get('uploader', 'Unknown Channel')
            return title, author
    except Exception as e:
        raise Exception(f"Download failed: {e}")


def extract_audio(video_path, audio_path="audio.wav"):
    clip = VideoFileClip(video_path)
    clip.audio.write_audiofile(audio_path)
    return audio_path

def transcribe_audio(audio_path):
    model = whisper.load_model("base")
    result = model.transcribe(audio_path)
    return result['text']

# === Summarize Video from YouTube URL ===
if page == "Summarize Video":
    st.header("📝 Summarize YouTube Video ")
    url = st.text_input("Enter YouTube Video URL:")

    if st.button("Summarize"):
        if not url:
            st.warning("Please enter a valid YouTube URL.")
        else:
            try:
                with st.spinner("📥 Downloading YouTube video..."):
                    title, channel = download_youtube_video(url)

                with st.spinner("🔊 Extracting audio..."):
                    audio_path = extract_audio("downloaded_video.mp4")

                with st.spinner("🗣️ Transcribing with Whisper..."):
                    transcript = transcribe_audio(audio_path)

                with st.spinner("📚 Summarizing with BART..."):
                    summary = summarize_text(transcript)

                st.video("downloaded_video.mp4")
                st.markdown(f"**Title:** {title}")
                st.markdown(f"**Channel:** {channel}")

                st.markdown("### 🗒️ Transcript")
                st.write(transcript)

                st.markdown("### 📌 Summary")
                st.write(summary)

            except Exception as e:
                st.error(f"❌ An error occurred: {e}")

            finally:
                # Cleanup downloaded files
                if os.path.exists("downloaded_video.mp4"):
                    os.remove("downloaded_video.mp4")
                if os.path.exists("audio.wav"):
                    os.remove("audio.wav")

# === Dub Video Page ===
elif page == "Dub Video":
    st.header("🎙️ Video Dubbing")
    uploaded_video = st.file_uploader("Upload a video file:", type=["mp4", "avi", "mov"])
    target_language = st.selectbox("Select Target Language", list(LANGUAGE_MAP.keys()))

    if uploaded_video is not None:
        with open("uploaded_video.mp4", "wb") as f:
            f.write(uploaded_video.read())

        if st.button("Dub Video"):
            try:
                with st.spinner("🎧 Dubbing in progress..."):
                    files = {'video': open("uploaded_video.mp4", 'rb')}
                    data = {'language': target_language}
                    response = requests.post("http://localhost:5000/dub_process", files=files, data=data)

                if response.status_code == 200:
                    video_url = response.json()['video_url']
                    st.success("✅ Video dubbed successfully!")
                    st.video(video_url)
                else:
                    st.error(f"❌ Error: {response.json().get('error', 'Unable to dub video')}")

            except Exception as e:
                st.error(f"❌ An error occurred: {e}")

# === Edit Video Page ===
elif page == "Edit Video":
    st.header("✂️ Video Editing (Summary Creator)")
    uploaded_video = st.file_uploader("Upload a video file:", type=["mp4", "avi", "mov"])

    if uploaded_video is not None:
        # Save the uploaded video file temporarily
        with open("uploaded_video.mp4", "wb") as f:
            f.write(uploaded_video.read())

        if st.button("Edit Video"):
            try:
                with st.spinner("✂️ Editing and summarizing video..."):
                    # Prepare video file for the request
                    with open("uploaded_video.mp4", "rb") as video_file:
                        files = {'video': video_file}
                        response = requests.post("http://localhost:5000/edit_process", files=files)

                # Check the backend response
                if response.status_code == 200:
                    video_url = response.json()['video_url']
                    st.success("✅ Video edited (summarized) successfully!")
                    st.video(video_url)
                else:
                    error_message = response.json().get('error', 'Unable to edit video')
                    st.error(f"❌ Error: {error_message}")

            except requests.exceptions.RequestException as e:
                st.error(f"❌ An error occurred with the backend request: {e}")
            except Exception as e:
                st.error(f"❌ An unexpected error occurred: {e}")
            finally:
                # Safely remove the uploaded video file
                import time
                time.sleep(1)  # Give time for file release
                if os.path.exists("uploaded_video.mp4"):
                    try:
                        os.remove("uploaded_video.mp4")
                    except PermissionError:
                        st.warning("⚠️ Could not delete temporary file. Please close any process using it.")

elif page == "Youtube video downloader":
    import streamlit as st
    import os
    import yt_dlp
    import glob
    import shutil

    def download_youtube_video(url, output_path="downloaded_video.mp4"):
        temp_dir = "temp_ytdl"
        os.makedirs(temp_dir, exist_ok=True)

        ydl_opts = {
            'outtmpl': os.path.join(temp_dir, '%(title)s.%(ext)s'),
            'format': 'bestvideo+bestaudio/best',
            'merge_output_format': 'mp4',
            'quiet': True
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get('title', 'Unknown Title')
                author = info.get('uploader', 'Unknown Channel')

            # Find the downloaded .mp4 file
            downloaded_files = glob.glob(os.path.join(temp_dir, '*.mp4'))
            if downloaded_files:
                shutil.move(downloaded_files[0], output_path)

            # Clean up temp directory
            shutil.rmtree(temp_dir)

            return title, author
        except Exception as e:
            raise Exception(f"Download failed: {e}")

    # Streamlit UI
    st.header("📥 YouTube Video Downloader")

    url = st.text_input("Enter YouTube Video URL:")

    if st.button("Download"):
        if not url:
            st.warning("⚠️ Please enter a valid YouTube URL.")
        else:
            try:
                with st.spinner("📥 Downloading YouTube video..."):
                    title, channel = download_youtube_video(url)
                st.success(f"✅ Downloaded: **{title}** by *{channel}*")
                st.video("downloaded_video.mp4")
            except Exception as e:
                st.error(f"❌ An error occurred: {e}")
