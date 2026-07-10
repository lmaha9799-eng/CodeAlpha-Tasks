"""
ui.py
-----
All visual presentation logic lives here: bounding box style, label badges,
and the translucent stats dashboard. Keeping this separate means you can
restyle the whole look without touching detection/tracking logic.
"""

import cv2

# Fixed, readable palette (BGR) - colors are assigned per class, not per track id,
# so a "person" box is always the same color frame to frame.
PALETTE = [
    (66, 135, 245),   # blue
    (52, 199, 89),    # green
    (255, 149, 0),    # orange
    (255, 59, 48),    # red
    (175, 82, 222),   # purple
    (255, 214, 10),   # yellow
    (90, 200, 250),   # light blue
    (255, 45, 85),    # pink
]


def color_for_class(class_id):
    if class_id is None:
        return (200, 200, 200)
    return PALETTE[class_id % len(PALETTE)]


def draw_corner_box(frame, bbox, color, thickness=2, corner_len=14):
    """Draws bracket-style corners instead of a full rectangle - cleaner, less visual clutter
    when many objects are on screen at once."""
    l, t, r, b = bbox
    cv2.line(frame, (l, t), (l + corner_len, t), color, thickness)
    cv2.line(frame, (l, t), (l, t + corner_len), color, thickness)
    cv2.line(frame, (r, t), (r - corner_len, t), color, thickness)
    cv2.line(frame, (r, t), (r, t + corner_len), color, thickness)
    cv2.line(frame, (l, b), (l + corner_len, b), color, thickness)
    cv2.line(frame, (l, b), (l, b - corner_len), color, thickness)
    cv2.line(frame, (r, b), (r - corner_len, b), color, thickness)
    cv2.line(frame, (r, b), (r, b - corner_len), color, thickness)
    # faint full outline so the box edges are still visible
    overlay = frame.copy()
    cv2.rectangle(overlay, (l, t), (r, b), color, 1)
    cv2.addWeighted(overlay, 0.35, frame, 0.65, 0, frame)


def draw_label_badge(frame, bbox, text, color):
    """Pill-style label badge above the box."""
    l, t, _, _ = bbox
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.55, 2)
    pad = 6
    y_top = max(t - th - 2 * pad, 0)
    cv2.rectangle(frame, (l, y_top), (l + tw + 2 * pad, y_top + th + 2 * pad), color, -1)
    cv2.putText(frame, text, (l + pad, y_top + th + pad - 2),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2, cv2.LINE_AA)


def draw_track(frame, bbox, label, track_id):
    color = color_for_class(hash(label) % len(PALETTE))
    draw_corner_box(frame, bbox, color)
    draw_label_badge(frame, bbox, f"{label} #{track_id}", color)


def draw_dashboard(frame, fps, class_counts, frame_size):
    """Translucent stats panel, top-left: FPS, total tracked objects, per-class breakdown."""
    w, h = frame_size
    panel_w = 230
    line_h = 24
    total_objects = sum(class_counts.values())
    n_lines = 2 + len(class_counts)
    panel_h = 20 + n_lines * line_h

    overlay = frame.copy()
    cv2.rectangle(overlay, (10, 10), (10 + panel_w, 10 + panel_h), (20, 20, 20), -1)
    cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)

    x, y = 22, 34
    cv2.putText(frame, f"FPS: {fps:.1f}", (x, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 120), 2, cv2.LINE_AA)
    y += line_h
    cv2.putText(frame, f"Objects tracked: {total_objects}", (x, y),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    y += line_h

    for label, count in sorted(class_counts.items(), key=lambda kv: -kv[1]):
        color = color_for_class(hash(label) % len(PALETTE))
        cv2.circle(frame, (x + 4, y - 5), 5, color, -1)
        cv2.putText(frame, f"{label}: {count}", (x + 16, y),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (230, 230, 230), 1, cv2.LINE_AA)
        y += line_h

    return frame