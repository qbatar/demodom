import itertools
import subprocess
import tempfile
import unittest
from pathlib import Path

from .carino import from_web, opening_center, ridge_z, to_web, walls
from .validate import MODEL, ROOT, SCHEMA, defaults, read, save, validate


class Contract(unittest.TestCase):
    def test_schema_and_defaults(self):
        SCHEMA.check_schema(SCHEMA.schema)
        c = defaults()
        validate(c)
        self.assertAlmostEqual(ridge_z(MODEL, c["dimensions"]), 7.52)
        self.assertAlmostEqual(ridge_z(MODEL, c["dimensions"]) - MODEL["geometry"]["groundZ"], 8.01)
        self.assertEqual(len(c["openings"]), 8)
        self.assertFalse(any(o["wall"] == "left" for o in c["openings"].values()))
        self.assertEqual(set(MODEL["materials"]), set(c["finishes"]))

    def test_corner_and_axes(self):
        c = defaults()
        d = c["dimensions"]
        expected = {"utility": (1.96, 0, 1.88), "entrance": (4.8, 1.28, 1.05),
                    "kitchen": (6.90, 4.21, 1.58), "terrace": (4.97, 9.55, 1.165),
                    "loft": (3.45, 0, 4.06), "balcony-left": (4.45, 9.55, 4.06)}
        for key, target in expected.items():
            pos = opening_center(MODEL, d, c["openings"][key])
            for a, b in zip(pos, target):
                self.assertAlmostEqual(a, b)
            self.assertEqual(from_web(to_web(pos)), pos)
        self.assertEqual(to_web((1.96, 4, 1.88)), (1.96, 1.88, -4))
        self.assertEqual(walls(MODEL, d)["left"], ((0, 9.55), (0, 0)))

    def test_all_extremes(self):
        for c in (defaults(), read(ROOT / "carino.example.json")):
            for values in itertools.product(*MODEL["limits"].values()):
                d = dict(zip(MODEL["limits"], values))
                validate({**c, "dimensions": d})
                self.assertAlmostEqual(ridge_z(MODEL, d), d["wallHeight"] + d["width"]/2)

    def test_example_and_js_roundtrip(self):
        base = defaults()
        c = read(ROOT / "carino.example.json")
        self.assertAlmostEqual(c["openings"]["utility"]["offset"] - base["openings"]["utility"]["offset"], .50)
        self.assertAlmostEqual(c["openings"]["entrance"]["offset"] - base["openings"]["entrance"]["offset"], -.20)
        self.assertEqual({k for k in c["finishes"] if c["finishes"][k] != base["finishes"][k]}, {"facade", "roof"})
        self.assertTrue(all(c["dimensions"][k] != v for k,v in base["dimensions"].items()))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"house.json"
            for variant in (base, c):
                save(path, variant)
                self.assertEqual(read(path), variant)
                js = "process.stdout.write(JSON.stringify(JSON.parse(require('fs').readFileSync(0,'utf8'))))"
                path.write_bytes(subprocess.check_output(["node", "-e", js], input=path.read_bytes()))
                self.assertEqual(read(path), variant)

    def test_invalid_changes(self):
        for path, value in [
            ("unit", "cm"), ("schemaVersion", 2), ("modelId", "other"), ("modelVersion", 1),
            ("dimensions.width", 690), ("dimensions.depth", 9), ("dimensions.wallHeight", 4.28),
            ("dimensions.width", float("nan")), ("openings.utility.width", 1.2),
            ("openings.entrance.sill", .2), ("openings.entrance.wall", "front"),
            ("openings.kitchen.kind", "door"), ("openings.loft.offset", 1.3),
            ("openings.terrace.offset", 4), ("openings.entrance.offset", 1.4),
            ("openings.dining.offset", 2.31), ("openings.utility.offset", .84),
            ("finishes.facade.material", "glass-clear"), ("finishes.roof.color", "#123"),
            ("finishes.roof.extra", 123), ("extra", True)]:
            with self.subTest(path=path, value=value), self.assertRaises(ValueError):
                c = defaults()
                target = c
                *parents, field = path.split(".")
                for name in parents:
                    target = target[name]
                target[field] = value
                validate(c)

    def test_oversized_integer(self):
        c = defaults()
        c["openings"]["utility"]["offset"] = 10**400
        with self.assertRaisesRegex(ValueError, "poza ścianą"):
            validate(c)

    def test_minimum_separation(self):
        c = defaults()
        c["openings"]["dining"]["offset"] = 3.96
        validate(c)
        c["openings"]["dining"]["offset"] -= .001
        with self.assertRaisesRegex(ValueError, "kolizja"):
            validate(c)

    def test_stable_ids(self):
        for group in ("openings", "finishes"):
            c = defaults()
            key = next(iter(c[group]))
            c[group]["unknown"] = c[group].pop(key)
            with self.assertRaisesRegex(ValueError, "identyfikatory"):
                validate(c)

    def test_corrupt_json_and_protection_of_previous_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"house.json"
            for raw in ['{"unit":"m","unit":"m"}', '{"x":NaN}', '{"x":1e9999}']:
                path.write_text(raw)
                with self.assertRaisesRegex(ValueError, "Powtórzony|Niedozwolona"):
                    read(path)
            save(path, defaults())
            with self.assertRaises(ValueError):
                save(path, {})
            self.assertEqual(read(path), defaults())
