"""
main.py
-------
Orchestrates the pipeline:
    OpenCV (video I/O) -> Detector (YOLOv8) -> Tracker (Deep SORT) -> ui.py (HUD) -> OpenCV (display/save)

Usage:
    python main.py --source 0                          # webcam
    python main.py --source video.mp4                  # video file
    python main.py --source video.mp4 --save out.mp4    # save annotated output
    python main.py --source 0 --model yolov8s.pt --conf 0.5
    python main.py --source 0 --classes 0,2             # only person(0) + car(2)

Press 'q' to quit the display window.
"""

import argparse
import time
from collections import defaultdict

import cv2

from detector import Detector
from tracker import Tracker
import ui


def parse_args():
    parser = argparse.ArgumentParser(description="Real-time object detection and tracking")
    parser.add_argument("--source", type=str, default="0",
                         help="Webcam index (e.g. 0) or path to a video file")
    parser.add_argument("--model", type=str, default="yolov8n.pt",
                         help="YOLOv8 weights: yolov8n.pt (fastest) / yolov8s.pt / yolov8m.pt (more accurate)")
    parser.add_argument("--conf", type=float, default=0.4,
                         help="Confidence threshold for detections")
    parser.add_argument("--classes", type=str, default=None,
                         help="Comma-separated COCO class IDs to detect, e.g. '0,2,3' (0=person, 2=car). "
                              "Leave empty to detect all classes.")
    parser.add_argument("--save", type=str, default=None,
                         help="Path to save the annotated output video, e.g. output.mp4")
    parser.add_argument("--no-display", action="store_true",
                         help="Run without opening a display window (useful on headless servers)")
    return parser.parse_args()


def get_video_source(source_str):
    """Webcam index strings ('0', '1') become ints; anything else is treated as a file path."""
    return int(source_str) if source_str.isdigit() else source_str


def main():
    args = parse_args()
    class_filter = [int(c) for c in args.classes.split(",")] if args.classes else None

    detector = Detector(model_path=args.model, conf=args.conf, class_filter=class_filter)
    tracker = Tracker(max_age=30, n_init=3, nms_max_overlap=1.0)

    source = get_video_source(args.source)
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video source: {args.source}")

    frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_in = cap.get(cv2.CAP_PROP_FPS) or 30

    writer = None
    if args.save:
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(args.save, fourcc, fps_in, (frame_w, frame_h))
        print(f"[INFO] Saving annotated output to: {args.save}")

    prev_time = time.time()
    print("[INFO] Starting stream. Press 'q' to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("[INFO] End of stream or cannot read frame.")
            break

        detections = detector.detect(frame)
        tracks = tracker.update(detections, frame)

        class_counts = defaultdict(int)
        for track in tracks:
            label = detector.get_class_name(track["class_id"]) if track["class_id"] is not None else "object"
            class_counts[label] += 1
            ui.draw_track(frame, track["bbox"], label, track["track_id"])

        # FPS
        curr_time = time.time()
        fps = 1.0 / max(curr_time - prev_time, 1e-6)
        prev_time = curr_time

        frame = ui.draw_dashboard(frame, fps, class_counts, (frame_w, frame_h))

        if writer is not None:
            writer.write(frame)

        if not args.no_display:
            cv2.imshow("Object Detection and Tracking", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                print("[INFO] Quit signal received.")
                break

    cap.release()
    if writer is not None:
        writer.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()