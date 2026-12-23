import io
import unittest
from contextlib import redirect_stdout

from airplane import Asset
from Hour import Hour


class HourTest(unittest.TestCase):
    def test_add_and_subtract(self):
        self.assertEqual(str(Hour(1, 45) + Hour(0, 30)), "02:15")
        self.assertEqual(str(Hour(2, 15) - Hour(0, 30)), "01:45")
        self.assertEqual(str(Hour(0, 30) - Hour(1, 0)), "-00:30")

    def test_from_string(self):
        self.assertEqual(Hour.from_string("120:05"), Hour(120, 5))
        for text in ("10:75", "10", "abc"):
            with self.assertRaises(ValueError):
                Hour.from_string(text)


class AssetTest(unittest.TestCase):
    def setUp(self):
        Asset.fixed_assets = Asset.fixed_assets.iloc[0:0]
        self.asset = Asset()
        for serial_no in ("9n-a", "101"):
            self.create(serial_no=serial_no)

    def run_quietly(self, method, *args, **kwargs):
        output = io.StringIO()
        with redirect_stdout(output):
            method(*args, **kwargs)
        return output.getvalue()

    def create(self, **changes):
        fields = {"serial_no": "1", "name": "Engine", "asset_type": "Assembly", "hour": Hour(120, 0), "cycle": 250, "days": 90}
        return self.run_quietly(self.asset.create, **{**fields, **changes})

    def row(self, serial_no):
        table = Asset.fixed_assets
        return table[table["serial_no"] == serial_no].iloc[0]

    def test_update_changes_only_the_given_fields(self):
        self.run_quietly(self.asset.update, serial_no=101, hour="121:30", cycle=251, asset_type="Component")
        row = self.row("101")
        self.assertEqual((row["hour"], row["cycle"], row["asset_type"]), (Hour(121, 30), 251, "Component"))
        self.assertEqual((row["name"], row["days"]), ("Engine", 90))
        self.assertEqual(self.row("9n-a")["cycle"], 250)

    def test_update_mistakes(self):
        for fields, message in (
            ({"name": "x"}, "not defined"),
            ({"serial_no": "none", "name": "x"}, "No asset"),
            ({"serial_no": "101", "colour": "red"}, "Unknown field"),
            ({"serial_no": "101", "hour": "10:75"}, "should look like"),
            ({"serial_no": "101", "cycle": "many"}, "integer"),
        ):
            self.assertIn(message, self.run_quietly(self.asset.update, **fields))

    def test_create_mistakes(self):
        self.assertIn("already exists", self.create(serial_no="101"))
        self.assertIn("asset_type", self.create(asset_type="Car"))
        self.assertIn("asset_type", self.create(asset_type=5))
        self.assertEqual(len(Asset.fixed_assets), 2)

    def test_delete(self):
        self.run_quietly(self.asset._delete, "9n-a")
        self.assertEqual(list(Asset.fixed_assets["serial_no"]), ["101"])
        self.assertIn("valid Serial no", self.run_quietly(self.asset._delete, "9n-a"))


if __name__ == "__main__":
    unittest.main()
