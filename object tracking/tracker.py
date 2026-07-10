"""
tracker.py
----------
Wraps Deep SORT (deep-sort-realtime) so the rest of the project doesn't need
to know anything about the underlying tracking library.
"""

from deep_sort_realtime.deepsort_tracker import DeepSort


class Tracker:
    def __init__(self, max_age=30, n_init=3, nms_max_overlap=1.0):
        """
        max_age          : frames to keep a lost track alive before deleting it
        n_init            : consecutive detections needed before a track is "confirmed"
        nms_max_overlap   : non-max suppression overlap threshold used internally
        """
        self.tracker = DeepSort(max_age=max_age, n_init=n_init, nms_max_overlap=nms_max_overlap)

    def update(self, detections, frame):
        """
        detections : list from Detector.detect() -> [ ([x,y,w,h], conf, class_id), ... ]
        frame      : current video frame (needed for Deep SORT's appearance embeddings)

        Returns a list of confirmed tracks, each with:
            track_id : persistent integer ID
            bbox     : (left, top, right, bottom)
            class_id : COCO class id of the detection that fed this track
        """
        raw_tracks = self.tracker.update_tracks(detections, frame=frame)

        confirmed = []
        for track in raw_tracks:
            if not track.is_confirmed():
                continue

            l, t, r, b = map(int, track.to_ltrb())
            cls_id = track.get_det_class() if hasattr(track, "get_det_class") else None

            confirmed.append({
                "track_id": track.track_id,
                "bbox": (l, t, r, b),
                "class_id": cls_id,
            })

        return confirmed