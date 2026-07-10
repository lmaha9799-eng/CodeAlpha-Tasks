"""
detector.py
-----------
Wraps YOLOv8 (ultralytics) so the rest of the project doesn't need to know
anything about the underlying detection library.
"""

from ultralytics import YOLO


class Detector:
    def __init__(self, model_path="yolov8n.pt", conf=0.4, class_filter=None):
        """
        model_path   : path or name of YOLOv8 weights (auto-downloads if not found locally)
        conf         : confidence threshold for keeping a detection
        class_filter : list of COCO class IDs to keep (None = keep all classes)
        """
        print(f"[Detector] Loading model: {model_path}")
        self.model = YOLO(model_path)
        self.conf = conf
        self.class_filter = class_filter
        self.class_names = self.model.names  # {id: name} mapping from COCO

    def detect(self, frame):
        """
        Run detection on a single frame.

        Returns a list of detections in the format Deep SORT expects:
            [ ([x, y, w, h], confidence, class_id), ... ]
        where (x, y) is the top-left corner of the box.
        """
        results = self.model(frame, conf=self.conf, classes=self.class_filter, verbose=False)[0]

        detections = []
        for box in results.boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            confidence = float(box.conf[0])
            cls_id = int(box.cls[0])
            w, h = x2 - x1, y2 - y1
            detections.append(([x1, y1, w, h], confidence, cls_id))

        return detections

    def get_class_name(self, cls_id):
        return self.class_names.get(cls_id, "object")