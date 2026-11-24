"""Read-only webcam preview for box and lid alignment. Outputs image-space error."""

import argparse
import math

import cv2
import numpy as np

from packing_logic import AlignmentCalibration, AlignmentGate


def track_sticker(hsv, position, color, min_area):
    """Find the closest matching sticker near its last known position."""
    x, y = np.rint(position).astype(int)
    height, width = hsv.shape[:2]
    x0, x1 = max(0, x - 45), min(width, x + 46)
    y0, y1 = max(0, y - 45), min(height, y + 46)
    region = hsv[y0:y1, x0:x1]
    hue, saturation, value = color
    image_hue = region[:, :, 0].astype(np.int16)
    distance = np.abs(image_hue - hue)
    mask = (np.minimum(distance, 180 - distance) <= 10)
    mask &= (region[:, :, 1] >= max(22, saturation // 2))
    mask &= (region[:, :, 2] >= max(30, value // 2))
    mask = cv2.morphologyEx(mask.astype(np.uint8), cv2.MORPH_OPEN,
                            np.ones((3, 3), dtype=np.uint8))
    _, _, stats, centers = cv2.connectedComponentsWithStats(mask)
    points = centers[1:][stats[1:, cv2.CC_STAT_AREA] >= min_area]
    if len(points) == 0:
        return None
    points += [x0, y0]
    distances = np.linalg.norm(points - position, axis=1)
    closest = int(np.argmin(distances))
    return points[closest] if distances[closest] <= 35 else None


def relative_pose(box, lid):
    """Report lid center in the box image axes and the angle between the pairs."""
    axis = box[1] - box[0]
    axis /= np.linalg.norm(axis)
    down = np.array([-axis[1], axis[0]])
    delta = lid.mean(axis=0) - box.mean(axis=0)
    lid_axis = lid[1] - lid[0]
    angle = math.degrees(math.atan2(down @ lid_axis, axis @ lid_axis))
    return np.array([axis @ delta, down @ delta, angle])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--min-area", type=int, default=30)
    parser.add_argument("--calibration", type=float, nargs=9,
                        metavar="VALUE",
                        help="XX XY YX YY YAW_GAIN TOL_MM TOL_DEG MAX_MM MAX_DEG")
    args = parser.parse_args()
    if args.min_area < 1:
        parser.error("--min-area must be positive")
    calibration = None
    if args.calibration is not None:
        try:
            calibration = AlignmentCalibration(tuple(args.calibration[:4]), *args.calibration[4:])
        except ValueError as exc:
            parser.error(str(exc))
    gate = AlignmentGate(calibration)

    cap = cv2.VideoCapture(args.camera)
    window = "Packing alignment | ABKO / D435 RGB"
    markers = []
    labels = ("BOX LEFT", "BOX RIGHT", "LID LEFT", "LID RIGHT")
    reference = None
    hsv = None

    def sample(event, x, y, _flags, _userdata):
        if event != cv2.EVENT_LBUTTONDOWN or hsv is None or len(markers) == 4:
            return
        if not (0 <= y < hsv.shape[0] and 0 <= x < hsv.shape[1]):
            return
        color = tuple(map(int, hsv[y, x]))
        if color[1] >= 22 and color[2] >= 30:
            markers.append((np.array([x, y], dtype=float), color))

    try:
        if not cap.isOpened():
            raise SystemExit("Camera unavailable. Close other camera apps or try --camera 1.")
        cv2.namedWindow(window, cv2.WINDOW_AUTOSIZE)
        cv2.setMouseCallback(window, sample)
        while True:
            ok, frame = cap.read()
            if not ok:
                raise SystemExit("No camera frame. Check the cable or camera index.")
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            points = [track_sticker(hsv, center, color, args.min_area)
                      for center, color in markers]
            for index, point in enumerate(points):
                if point is None:
                    continue
                duplicates = sum(other is not None and np.linalg.norm(other - point) < 8
                                 for other in points)
                if duplicates == 1:
                    markers[index] = point, markers[index][1]
            tracked = [point for point in points if point is not None]
            distinct = all(np.linalg.norm(point - other) >= 8
                           for i, point in enumerate(tracked) for other in tracked[i + 1:])
            pairs = [np.array(points[i:i + 2]) if all(p is not None for p in points[i:i + 2])
                     and len(points[i:i + 2]) == 2 and distinct else None for i in (0, 2)]
            for pair, color in zip(pairs, ((255, 220, 0), (255, 0, 220))):
                if pair is not None:
                    a, b = map(tuple, np.rint(pair).astype(int))
                    cv2.line(frame, a, b, color, 2)
                    for point in (a, b):
                        cv2.circle(frame, point, 7, color, 2)

            pose = error = None
            if len(markers) < 4:
                status = f"Click {labels[len(markers)]} sticker ({len(markers) + 1}/4)"
            elif any(pair is None for pair in pairs):
                status = "Sticker lost or overlapping. Move it back or press C."
            else:
                pose = relative_pose(*pairs)
                if reference is None:
                    status = "Align the lid correctly, then press R"
                else:
                    dx, dy, angle = pose - reference
                    angle = (angle + 180) % 360 - 180
                    error = dx, dy, angle
                    status = f"dX {dx:+.1f}px  dY {dy:+.1f}px  angle {angle:+.1f} deg"

            decision = gate.observe(error)
            gate_status = decision.state
            if decision.correction is not None:
                x_mm, y_mm, yaw_deg = decision.correction
                gate_status += f"  X {x_mm:+.2f}mm Y {y_mm:+.2f}mm yaw {yaw_deg:+.2f}deg"
            for y, line in ((24, status), (47, gate_status),
                            (70, "R: reference   C: reset colors   Q: quit")):
                cv2.putText(frame, line, (8, y), cv2.FONT_HERSHEY_SIMPLEX,
                            0.55, (0, 0, 0), 4, cv2.LINE_AA)
                cv2.putText(frame, line, (8, y), cv2.FONT_HERSHEY_SIMPLEX,
                            0.55, (255, 255, 255), 1, cv2.LINE_AA)
            cv2.imshow(window, frame)
            key = chr(cv2.waitKey(1) & 0xFF).lower()
            if key in ("\x1b", "q") or cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                break
            if key == "r" and pose is not None:
                reference = pose
                gate.observe(None)
            elif key == "c":
                markers.clear()
                reference = None
                gate.observe(None)
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
