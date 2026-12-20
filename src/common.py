"""Data and evaluation. Only the prediction and execution stages need regression data."""
import csv
import hashlib
import io
from pathlib import Path
import urllib.request
import zipfile

import numpy as np
from scipy.stats import t


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def write(path, rows):
    rows = list(rows)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def sha(x):
    return hashlib.sha256(x).hexdigest()


UCI = {
    "yacht": ("243/yacht+hydrodynamics", "yacht_hydrodynamics.data",
              "aa52b68f88c4bb552187a53ef4c5753fa178f6a36035a3771c5bc04e078487ac"),
    "airfoil": ("291/airfoil+self+noise", "airfoil_self_noise.dat",
                "5c7767ba53ad827d3f48ba1eb9434117f4892df8f10bc4c99e118a9e8a7ae07c"),
}


def data(name):
    if name in UCI:
        uri, member, digest = UCI[name]
        fp = Path("data/raw", name + ".zip")
        if not fp.exists():
            fp.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen("https://archive.ics.uci.edu/static/public/" + uri + ".zip") as u:
                body = u.read()
            if sha(body) != digest:
                raise ValueError(f"Unexpected archive for {name}")
            fp.write_bytes(body)
        assert sha(fp.read_bytes()) == digest
        with zipfile.ZipFile(fp) as z:
            raw = z.read(member)
        if name == "airfoil":
            assert sha(raw) == "74c75fd71783f1e6b71f8a622b993dc592897a97cd689c5090a07147a1b097b3"
        rows = np.loadtxt(io.BytesIO(raw))
        assert rows.shape == ((308, 7) if name == "yacht" else (1503, 6))
        return rows, {name: digest, member: sha(raw)}
    if name == "diabetes":
        from importlib.resources import files
        from sklearn.datasets import load_diabetes
        d = files("sklearn.datasets.data")
        names = ["diabetes_data_raw.csv.gz","diabetes_target.csv.gz"]
        hashes = {k:sha((d/k).read_bytes()) for k in names}
        x,y = load_diabetes(scaled=False,return_X_y=True)
        rows = np.column_stack((x,y))
        assert rows.shape == (442,11)
        hashes["diabetes_table_le_f64"] = sha(rows.astype("<f8").tobytes())
        return rows, hashes
    raise ValueError(name)


def objective(z, ridge=.05):
    x, y = z[:, :-1], z[:, -1]
    return (x.T @ x / len(z) + ridge * np.eye(x.shape[1]),
            x.T @ y / len(z), .5 * (y @ y) / len(z))


def regression(name):
    rows, hashes = data(name)
    if name == "airfoil":
        rows = rows[np.random.Generator(np.random.PCG64(291)).permutation(len(rows))]
        train = rows[:1202]
    else:
        train = rows
    assert np.isfinite(rows).all() and train.std(0).min() > 0
    z = (rows - train.mean(0)) / train.std(0)
    obj = objective(z[:len(train)])
    M, b, _ = obj
    assert np.linalg.eigvalsh(M)[0] > 0
    return M, np.linalg.solve(M, b), obj, (objective(z[1202:], 0) if name == 'airfoil' else None), hashes


def risk(w, obj, g, export=True):
    M, b, constant = obj
    value = .5 * ((w @ M) * w).sum(-1) - w @ b + constant
    if export:
        f = (w / g) % 1
        value += .5 * (g*g*f*(1-f)) @ M.diagonal()
    return value


def ci(z, family=1, numerical=0., rms=False):
    """Paired source t interval for a mean or square root of a mean."""
    m = np.mean(z)
    rad = t.isf(.025 / family, len(z)-1) * np.std(z, ddof=1) / np.sqrt(len(z)) + numerical
    v = np.array([m, m-rad, m+rad])
    return np.sqrt(np.maximum(0, v)) if rms else v


def put(row, name, vals):
    row.update(zip((name, name+"_lo", name+"_hi"), vals))
