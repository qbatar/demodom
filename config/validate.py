"""Validation boundary for saved house configurations."""
import argparse
import json
import math
from copy import deepcopy
from pathlib import Path

from jsonschema import Draft202012Validator

from .options import schema,check_design,effective_model
from .carino import check_geometry, ridge_z

ROOT = Path(__file__).parent


def unique_object(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"Powtórzony klucz: {key}")
        data[key] = value
    return data


def finite(token):
    number = float(token)
    if not math.isfinite(number):
        raise ValueError(f"Niedozwolona liczba: {token}")
    return number


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                      parse_float=finite, parse_constant=finite)


MODEL = load(ROOT / "carino.model.json")
NEWHOUSE = load(ROOT / "newhouse.model.json")
MODELS = {m["modelId"]:m for m in (MODEL, NEWHOUSE)}
OPTIONS = {k:Draft202012Validator(schema(m)) for k,m in MODELS.items()}
SCHEMA = Draft202012Validator(load(ROOT / "config.schema.json"))


def defaults(model=MODEL):
    return {"schemaVersion": 1, **{k: model[k] for k in ("modelId", "modelVersion", "unit")},
            **deepcopy(model["defaults"])}


def check_ids(actual, expected, group):
    if actual.keys() != expected.keys():
        raise ValueError(f"{group}: niezgodne identyfikatory {sorted(actual.keys() ^ expected.keys())}")


def validate(config):
    json.dumps(config, allow_nan=False)
    error = next(SCHEMA.iter_errors(config), None)
    if error:
        raise ValueError(f"{error.json_path}: {error.message}")
    model = MODELS.get(config["modelId"])
    if model is None:
        raise ValueError("modelId: nieznany projekt")
    for field in ("modelId", "modelVersion", "unit"):
        if config[field] != model[field]:
            raise ValueError(f"{field}: wymagane {model[field]}")
    for name, value in config["dimensions"].items():
        low, high = model["limits"][name]
        if not low <= value <= high:
            raise ValueError(f"{name}: poza zakresem {low}–{high} m")
    if config['schemaVersion']==2:
        error=next(OPTIONS[model['modelId']].iter_errors(config['options']),None)
        if error:raise ValueError(f"{error.json_path}: {error.message}")
        check_design(model,config)
        model=effective_model(model,config)
    else:
        baseline = model["defaults"]["openings"]
        check_ids(config["openings"], baseline, "openings")
        for name, opening in config["openings"].items():
            for field, value in opening.items():
                if field != "offset" and value != baseline[name][field]:
                    raise ValueError(f"{name}.{field}: dozwolony tylko przesuw poziomy")
    check_ids(config["finishes"], model["materials"], "finishes")
    for zone, finish in config["finishes"].items():
        if finish["material"] not in model["materials"][zone]:
            raise ValueError(f"{zone}: niedozwolony materiał {finish['material']}")
    check_geometry(model, config)


def read(path):
    config = load(path)
    validate(config)
    return config


def save(path, config):
    validate(config)
    Path(path).write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sprawdź konfigurację domu")
    parser.add_argument("file", nargs="?", type=Path, default=ROOT / "carino.example.json")
    args = parser.parse_args()
    try:
        data = read(args.file)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    model = effective_model(MODELS[data["modelId"]],data)
    z = ridge_z(model, data["dimensions"])
    print(f"OK · {data['modelId']} · kalenica {z:.3f} m od podłogi, "
          f"{z - model['geometry']['groundZ']:.3f} m od terenu")
