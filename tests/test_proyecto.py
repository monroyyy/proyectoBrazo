import glob
import json
import os
import unittest
from unittest.mock import MagicMock, patch

from arm import RoboticArm
from vision import BGR_COLORS, COLOR_RANGES, get_color_ranges, get_matrix_pos

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOVIMIENTOS_DIR = os.path.join(ROOT_DIR, "movimientos")


class TestMovimientosJSON(unittest.TestCase):
    def test_all_json_files_valid_5dof_sequences(self):
        files = sorted(glob.glob(os.path.join(MOVIMIENTOS_DIR, "*.json")))
        self.assertGreaterEqual(len(files), 15)
        for path in files:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertIsInstance(data, list, path)
            self.assertGreater(len(data), 0, path)
            for step in data:
                self.assertEqual(len(step), 2, path)
                pose, duration = step
                self.assertEqual(len(pose), 5, path)
                for angle in pose:
                    self.assertTrue(0 <= angle <= 180, f"{path}: {angle}")
                self.assertGreater(duration, 0, path)

    def test_expected_mainapp_sequences_exist(self):
        expected = [
            "regresoHome.json",
            "recogerMas.json",
            "cuboRojo.json",
            "cuboVerde.json",
            "cuboAzul.json",
            "cuboOtros.json",
        ] + [f"tomar{r}{c}.json" for r in (1, 2, 3) for c in (1, 2, 3)]
        for name in expected:
            self.assertTrue(
                os.path.isfile(os.path.join(MOVIMIENTOS_DIR, name)),
                f"Falta archivo esperado: {name}",
            )


class TestRoboticArm(unittest.TestCase):
    def test_connect_sends_home_pose_without_mutating_home(self):
        mock_ser = MagicMock()
        mock_ser.is_open = True
        arm = RoboticArm()

        with patch("arm.serial.Serial", return_value=mock_ser), patch("arm.time.sleep"):
            ok, msg = arm.connect("COM99")

        self.assertTrue(ok)
        self.assertIn("COM99", msg)
        written = [call.args[0].decode("utf-8") for call in mock_ser.write.call_args_list]
        self.assertEqual(
            written,
            ["0,90\n", "1,0\n", "2,0\n", "3,135\n", "4,45\n"],
        )

        # Mover un servo no debe mutar home_pose
        arm.set_servo_angle(0, 120)
        self.assertEqual(arm.home_pose, [90, 0, 0, 135, 45])
        self.assertEqual(arm.current_pose[0], 120)

    def test_angle_limits_are_enforced(self):
        mock_ser = MagicMock()
        mock_ser.is_open = True
        arm = RoboticArm()
        arm.ser = mock_ser

        arm.set_servo_angle(0, 5)  # min para servo 0 es 20
        arm.set_servo_angle(1, 200)  # max para servo 1 es 120
        written = [call.args[0].decode("utf-8") for call in mock_ser.write.call_args_list]
        self.assertEqual(written, ["0,20\n", "1,120\n"])

    def test_run_json_file_executes_regreso_home(self):
        mock_ser = MagicMock()
        mock_ser.is_open = True
        arm = RoboticArm()
        arm.ser = mock_ser

        with patch("arm.time.sleep"):
            ok = arm.run_json_file(MOVIMIENTOS_DIR, "regresoHome.json")

        self.assertTrue(ok)
        self.assertGreater(mock_ser.write.call_count, 0)


class TestVision(unittest.TestCase):
    def test_color_dictionaries_match_keys(self):
        self.assertEqual(set(COLOR_RANGES.keys()), set(BGR_COLORS.keys()))

    def test_get_color_ranges_and_aliases(self):
        lo, hi = get_color_ranges("rojo")
        lo_en, hi_en = get_color_ranges("red")
        self.assertIsNotNone(lo)
        self.assertEqual(lo.tolist(), lo_en.tolist())
        self.assertEqual(hi.tolist(), hi_en.tolist())
        self.assertEqual(get_color_ranges("desconocido"), (None, None))

    def test_get_matrix_pos_all_nine_cells(self):
        w, h = 600, 600
        for r in range(3):
            for c in range(3):
                x = c * 200 + 50
                y = r * 200 + 50
                self.assertEqual(get_matrix_pos(x, y, 40, 40, w, h), (r + 1, c + 1))


if __name__ == "__main__":
    unittest.main()
