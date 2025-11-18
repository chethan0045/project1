import os
import cv2
import numpy as np
from moviepy.video.io.VideoFileClip import VideoFileClip
from moviepy.video.compositing.concatenate import concatenate_videoclips
import warnings

# Suppress warnings
warnings.filterwarnings("ignore", category=ResourceWarning)

# Create output folder for screenshots
os.makedirs("scene_screenshots", exist_ok=True)

# Detect scene changes and extract screenshots with timestamps
def segment_and_screenshot(video_path, screenshot_folder="scene_screenshots"):
    cap = cv2.VideoCapture(video_path)
    scenes = []
    frame_rate = cap.get(cv2.CAP_PROP_FPS)
    prev_frame = None
    frame_number = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        if prev_frame is not None:
            diff = cv2.absdiff(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY),
                               cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY))
            mean_diff = np.mean(diff)
            if mean_diff > 30:  # Scene change threshold
                timestamp = frame_number / frame_rate
                scenes.append(timestamp)

                # Save screenshot
                screenshot_path = os.path.join(screenshot_folder, f"scene_{int(timestamp)}s.jpg")
                cv2.imwrite(screenshot_path, frame)

        prev_frame = frame
        frame_number += 1

    cap.release()

    # Remove near-duplicate scenes
    unique_scenes = []
    min_gap = 2  # Minimum seconds between scenes
    for scene in scenes:
        if not unique_scenes or scene - unique_scenes[-1] > min_gap:
            unique_scenes.append(scene)

    print("\n🕒 Important Scenes Detected:")
    for ts in unique_scenes:
        print(f" - Scene at {ts:.2f} seconds (screenshot saved)")

    return unique_scenes

# Create Summary Video from the Selected Scenes
def create_summary_video(video_path, selected_scenes, output_file):
    clips = []
    video = VideoFileClip(video_path)

    try:
        # Process scenes to ensure no overlap or invalid durations
        unique_scenes = []
        for start in selected_scenes:
            end = start + 5  # 5-second clips
            if not unique_scenes or start >= unique_scenes[-1][1]:
                unique_scenes.append((start, min(end, video.duration)))

        # Create subclips for unique scenes
        for start, end in unique_scenes:
            clips.append(video.subclip(start, end))

        # Concatenate clips and export the summary video
        final_clip = concatenate_videoclips(clips, method="compose")
        final_clip.write_videofile(output_file, codec="libx264", verbose=False)
    finally:
        # Ensure the video object is closed
        video.close()

# Main Function
def main():
    video_path = "videoplayback (3).mp4"  # Replace with your video file path
    output_summary = "summary_video.mp4"

    print("🔍 Detecting important scenes and saving screenshots...")
    scenes = segment_and_screenshot(video_path)

    if scenes:
        print(f"\n✅ Done. Total scenes saved: {len(scenes)}")

        print("🎬 Creating summary video...")
        create_summary_video(video_path, scenes, output_summary)
        print(f"✅ Summary video created successfully: {output_summary}")
    else:
        print("❌ No scenes detected.")

if __name__ == "__main__":
    main()
