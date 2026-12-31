"""
AirType Enhanced — Calibration System
Hand-eye calibration for accurate cursor mapping.
"""

import time
import cv2
import numpy as np
import json
import os
from typing import List, Tuple, Optional, Dict
from dataclasses import dataclass, asdict
import enhanced_config as cfg


@dataclass
class CalibrationPoint:
    """A single calibration point mapping."""
    screen_x: int
    screen_y: int
    norm_x: float
    norm_y: float
    timestamp: float
    samples: int = 1


@dataclass
class CalibrationData:
    """Complete calibration data."""
    points: List[CalibrationPoint]
    created: float
    camera_matrix: Optional[List[List[float]]] = None
    dist_coeffs: Optional[List[float]] = None
    homography: Optional[List[List[float]]] = None
    polynomial_coeffs: Optional[Dict] = None
    screen_width: int = 1920
    screen_height: int = 1080
    camera_width: int = 640
    camera_height: int = 480


class CalibrationSystem:
    """Manages hand-eye calibration for accurate cursor control."""

    def __init__(self, screen_w: int, screen_h: int, cam_w: int, cam_h: int):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.cam_w = cam_w
        self.cam_h = cam_h

        self.calibration_file = "airtype_calibration.json"
        self.data: Optional[CalibrationData] = None
        self.is_calibrating = False
        self.current_point_index = 0
        self.calibration_points: List[CalibrationPoint] = []
        self.sample_buffer: List[Tuple[float, float]] = []
        self.samples_per_point = cfg.CALIBRATION_SAMPLES_PER_POINT

        # Calibration pattern (3x3 grid by default)
        self.grid_size = (3, 3)  # cols, rows
        self.margin = 50  # pixels from screen edge

        self._load_calibration()

    def _generate_calibration_targets(self) -> List[Tuple[int, int]]:
        """Generate calibration target positions on screen."""
        targets = []
        cols, rows = self.grid_size

        for row in range(rows):
            for col in range(cols):
                # Calculate position with margin
                x = self.margin + col * (self.screen_w - 2 * self.margin) / (cols - 1) if cols > 1 else self.screen_w // 2
                y = self.margin + row * (self.screen_h - 2 * self.margin) / (rows - 1) if rows > 1 else self.screen_h // 2
                targets.append((int(x), int(y)))

        return targets

    def start_calibration(self, grid_size: Tuple[int, int] = (3, 3), margin: int = 50):
        """Start a new calibration session."""
        self.grid_size = grid_size
        self.margin = margin
        self.is_calibrating = True
        self.current_point_index = 0
        self.calibration_points = []
        self.sample_buffer = []
        self.targets = self._generate_calibration_targets()
        print(f"[Calibration] Started with {len(self.targets)} points")

    def add_sample(self, norm_x: float, norm_y: float) -> bool:
        """Add a hand position sample for the current calibration point."""
        if not self.is_calibrating or self.current_point_index >= len(self.targets):
            return False

        self.sample_buffer.append((norm_x, norm_y))

        if len(self.sample_buffer) >= self.samples_per_point:
            # Average the samples
            avg_x = sum(s[0] for s in self.sample_buffer) / len(self.sample_buffer)
            avg_y = sum(s[1] for s in self.sample_buffer) / len(self.sample_buffer)

            target = self.targets[self.current_point_index]
            point = CalibrationPoint(
                screen_x=target[0],
                screen_y=target[1],
                norm_x=avg_x,
                norm_y=avg_y,
                timestamp=time.time(),
                samples=len(self.sample_buffer)
            )
            self.calibration_points.append(point)
            self.sample_buffer = []
            self.current_point_index += 1

            print(f"[Calibration] Point {self.current_point_index}/{len(self.targets)} captured")

            if self.current_point_index >= len(self.targets):
                return self.finish_calibration()

        return True

    def finish_calibration(self) -> bool:
        """Finish calibration and compute mapping."""
        if len(self.calibration_points) < 4:
            print("[Calibration] Failed - need at least 4 points")
            self.is_calibrating = False
            return False

        self.data = self._compute_calibration()
        self._save_calibration()
        self.is_calibrating = False
        print(f"[Calibration] Complete with {len(self.calibration_points)} points")
        return True

    def _compute_calibration(self) -> CalibrationData:
        """Compute calibration mapping from collected points."""
        # Prepare point arrays
        src_points = np.array([[p.norm_x * self.cam_w, p.norm_y * self.cam_h]
                               for p in self.calibration_points], dtype=np.float32)
        dst_points = np.array([[p.screen_x, p.screen_y]
                               for p in self.calibration_points], dtype=np.float32)

        # Compute homography (perspective transform)
        homography, _ = cv2.findHomography(src_points, dst_points, cv2.RANSAC, 5.0)

        # Also compute polynomial mapping for better accuracy
        poly_coeffs = self._fit_polynomial(src_points, dst_points)

        return CalibrationData(
            points=self.calibration_points,
            created=time.time(),
            homography=homography.tolist() if homography is not None else None,
            polynomial_coeffs=poly_coeffs,
            screen_width=self.screen_w,
            screen_height=self.screen_h,
            camera_width=self.cam_w,
            camera_height=self.cam_h
        )

    def _fit_polynomial(self, src: np.ndarray, dst: np.ndarray, degree: int = 2) -> Dict:
        """Fit polynomial mapping from camera to screen coordinates."""
        # For each dimension, fit polynomial
        coeffs = {}

        for dim, name in [(0, 'x'), (1, 'y')]:
            # Build design matrix for polynomial
            X = src[:, 0]
            Y = src[:, 1]
            Z = dst[:, dim]

            # Polynomial features: 1, x, y, x^2, xy, y^2, x^3, x^2y, xy^2, y^3...
            if degree == 2:
                A = np.column_stack([
                    np.ones(len(X)), X, Y, X**2, X*Y, Y**2
                ])
            elif degree == 3:
                A = np.column_stack([
                    np.ones(len(X)), X, Y, X**2, X*Y, Y**2,
                    X**3, X**2*Y, X*Y**2, Y**3
                ])
            else:
                A = np.column_stack([np.ones(len(X)), X, Y])

            # Solve least squares
            try:
                coeff, _, _, _ = np.linalg.lstsq(A, Z, rcond=None)
                coeffs[name] = coeff.tolist()
            except:
                coeffs[name] = [0.0] * A.shape[1]

        coeffs['degree'] = degree
        return coeffs

    def map_coordinates(self, norm_x: float, norm_y: float) -> Tuple[int, int]:
        """Map normalized camera coordinates to screen coordinates."""
        if self.data is None or self.data.homography is None:
            # Simple linear mapping as fallback
            x = int(norm_x * self.screen_w)
            y = int(norm_y * self.screen_h)
            return self._clamp_to_screen(x, y)

        # Use homography
        cam_x = norm_x * self.cam_w
        cam_y = norm_y * self.cam_h

        point = np.array([[[cam_x, cam_y]]], dtype=np.float32)
        homography = np.array(self.data.homography, dtype=np.float32)

        try:
            transformed = cv2.perspectiveTransform(point, homography)
            x = int(transformed[0, 0, 0])
            y = int(transformed[0, 0, 1])
            return self._clamp_to_screen(x, y)
        except:
            return self._clamp_to_screen(int(norm_x * self.screen_w), int(norm_y * self.screen_h))

    def map_coordinates_polynomial(self, norm_x: float, norm_y: float) -> Tuple[int, int]:
        """Map using polynomial calibration."""
        if self.data is None or self.data.polynomial_coeffs is None:
            return self.map_coordinates(norm_x, norm_y)

        coeffs = self.data.polynomial_coeffs
        degree = coeffs.get('degree', 2)
        cx = coeffs.get('x', [])
        cy = coeffs.get('y', [])

        X = norm_x * self.cam_w
        Y = norm_y * self.cam_h

        if degree == 2:
            features = [1, X, Y, X**2, X*Y, Y**2]
        elif degree == 3:
            features = [1, X, Y, X**2, X*Y, Y**2, X**3, X**2*Y, X*Y**2, Y**3]
        else:
            features = [1, X, Y]

        x = sum(c * f for c, f in zip(cx, features))
        y = sum(c * f for c, f in zip(cy, features))

        return self._clamp_to_screen(int(x), int(y))

    def _clamp_to_screen(self, x: int, y: int) -> Tuple[int, int]:
        """Clamp coordinates to screen bounds."""
        x = max(0, min(self.screen_w - 1, x))
        y = max(0, min(self.screen_h - 1, y))
        return (x, y)

    def get_current_target(self) -> Optional[Tuple[int, int]]:
        """Get the current calibration target position."""
        if not self.is_calibrating or self.current_point_index >= len(self.targets):
            return None
        return self.targets[self.current_point_index]

    def get_progress(self) -> float:
        """Get calibration progress (0-1)."""
        if not self.targets:
            return 0.0
        return self.current_point_index / len(self.targets)

    def draw_calibration_ui(self, frame: np.ndarray) -> np.ndarray:
        """Draw calibration UI on frame."""
        if not self.is_calibrating:
            return frame

        target = self.get_current_target()
        if target is None:
            return frame

        h, w = frame.shape[:2]

        # Draw target on screen (would need screen overlay - draw on frame for now)
        # Map screen target to frame coordinates (approximate)
        tx = int(target[0] * w / self.screen_w)
        ty = int(target[1] * h / self.screen_h)

        # Draw crosshair target
        size = 30
        color = (0, 255, 100)
        thickness = 3

        cv2.line(frame, (tx - size, ty), (tx + size, ty), color, thickness)
        cv2.line(frame, (tx, ty - size), (tx, ty + size), color, thickness)
        cv2.circle(frame, (tx, ty), size // 2, color, thickness)
        cv2.circle(frame, (tx, ty), 5, color, -1)

        # Progress indicator
        progress = self.get_progress()
        bar_w = 300
        bar_h = 20
        bx = (w - bar_w) // 2
        by = h - 60

        cv2.rectangle(frame, (bx, by), (bx + bar_w, by + bar_h), (50, 50, 50), -1)
        cv2.rectangle(frame, (bx, by), (bx + int(bar_w * progress), by + bar_h), color, -1)
        cv2.rectangle(frame, (bx, by), (bx + bar_w, by + bar_h), (100, 100, 100), 2)

        # Text
        font = cv2.FONT_HERSHEY_SIMPLEX
        text = f"Calibration: {self.current_point_index}/{len(self.targets)} - Look at the target"
        text_size = cv2.getTextSize(text, font, 0.6, 1)[0]
        cv2.putText(frame, text, ((w - text_size[0]) // 2, by - 10), font, 0.6, (255, 255, 255), 1)

        # Sample progress for current point
        if self.sample_buffer:
            sample_progress = len(self.sample_buffer) / self.samples_per_point
            s_text = f"Sampling... {len(self.sample_buffer)}/{self.samples_per_point}"
            s_size = cv2.getTextSize(s_text, font, 0.5, 1)[0]
            cv2.putText(frame, s_text, ((w - s_size[0]) // 2, by + bar_h + 25), font, 0.5, (200, 200, 200), 1)

        return frame

    def cancel_calibration(self):
        """Cancel current calibration."""
        self.is_calibrating = False
        self.calibration_points = []
        self.sample_buffer = []
        self.current_point_index = 0
        print("[Calibration] Cancelled")

    def _save_calibration(self):
        """Save calibration to file."""
        if self.data is None:
            return

        try:
            data_dict = asdict(self.data)
            # Convert numpy arrays to lists
            with open(self.calibration_file, 'w') as f:
                json.dump(data_dict, f, indent=2)
            print(f"[Calibration] Saved to {self.calibration_file}")
        except Exception as e:
            print(f"[Calibration] Save failed: {e}")

    def _load_calibration(self):
        """Load calibration from file."""
        if not os.path.exists(self.calibration_file):
            return

        try:
            with open(self.calibration_file, 'r') as f:
                data_dict = json.load(f)

            self.data = CalibrationData(**data_dict)
            print(f"[Calibration] Loaded from {self.calibration_file} ({len(self.data.points)} points)")
        except Exception as e:
            print(f"[Calibration] Load failed: {e}")

    def has_calibration(self) -> bool:
        """Check if valid calibration exists."""
        return self.data is not None and self.data.homography is not None

    def get_calibration_info(self) -> Dict:
        """Get calibration information."""
        if not self.data:
            return {"calibrated": False}

        # Calculate average error
        errors = []
        for point in self.data.points:
            mapped = self.map_coordinates(point.norm_x, point.norm_y)
            error = np.hypot(mapped[0] - point.screen_x, mapped[1] - point.screen_y)
            errors.append(error)

        return {
            "calibrated": True,
            "points": len(self.data.points),
            "created": self.data.created,
            "avg_error_px": np.mean(errors) if errors else 0,
            "max_error_px": np.max(errors) if errors else 0,
            "screen_size": (self.data.screen_width, self.data.screen_height),
            "camera_size": (self.data.camera_width, self.data.camera_height),
        }

    def reset_calibration(self):
        """Reset/clear calibration."""
        self.data = None
        if os.path.exists(self.calibration_file):
            os.remove(self.calibration_file)
        print("[Calibration] Reset")


class AutoCalibration:
    """Automatic calibration using natural hand movements."""

    def __init__(self, calibration_system: CalibrationSystem):
        self.cal = calibration_system
        self.samples: List[Tuple[float, float, int, int]] = []  # norm_x, norm_y, screen_x, screen_y
        self.min_samples = 20
        self.max_samples = 100
        self.enabled = False

    def start(self):
        """Start auto-calibration."""
        self.enabled = True
        self.samples = []
        print("[AutoCal] Started - move your hand naturally across the screen")

    def stop(self) -> bool:
        """Stop auto-calibration and compute if enough samples."""
        self.enabled = False
        if len(self.samples) >= self.min_samples:
            return self._compute_from_samples()
        print(f"[AutoCal] Stopped - only {len(self.samples)} samples (need {self.min_samples})")
        return False

    def add_sample(self, norm_x: float, norm_y: float, screen_x: int, screen_y: int):
        """Add a sample from known cursor position."""
        if not self.enabled:
            return

        self.samples.append((norm_x, norm_y, screen_x, screen_y))

        # Limit sample count
        if len(self.samples) > self.max_samples:
            self.samples.pop(0)

    def _compute_from_samples(self) -> bool:
        """Compute calibration from collected samples."""
        if len(self.samples) < 4:
            return False

        src = np.array([(s[0] * self.cal.cam_w, s[1] * self.cal.cam_h) for s in self.samples], dtype=np.float32)
        dst = np.array([(s[2], s[3]) for s in self.samples], dtype=np.float32)

        homography, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)

        if homography is not None:
            # Create calibration points from inliers
            if mask is not None:
                inliers = mask.ravel() == 1
                points = []
                for i, (sx, sy, dx, dy) in enumerate(self.samples):
                    if inliers[i]:
                        points.append(CalibrationPoint(
                            screen_x=dx, screen_y=dy,
                            norm_x=sx, norm_y=sy,
                            timestamp=time.time()
                        ))
            else:
                points = [CalibrationPoint(screen_x=s[2], screen_y=s[3],
                                           norm_x=s[0], norm_y=s[1], timestamp=time.time())
                          for s in self.samples]

            self.cal.data = CalibrationData(
                points=points,
                created=time.time(),
                homography=homography.tolist(),
                screen_width=self.cal.screen_w,
                screen_height=self.cal.screen_h,
                camera_width=self.cal.cam_w,
                camera_height=self.cal.cam_h
            )
            self.cal._save_calibration()
            print(f"[AutoCal] Calibration computed from {len(points)} inlier samples")
            return True

        return False


# Global instance for easy access
_calibration_system: Optional[CalibrationSystem] = None


def get_calibration_system(screen_w: int, screen_h: int, cam_w: int, cam_h: int) -> CalibrationSystem:
    """Get or create the global calibration system."""
    global _calibration_system
    if _calibration_system is None:
        _calibration_system = CalibrationSystem(screen_w, screen_h, cam_w, cam_h)
    return _calibration_system