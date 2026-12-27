"""Reproduce the AHP + TOPSIS supplier-selection case study with Python/SQLite."""
from __future__ import annotations

import csv
import json
import math
import sqlite3
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "outputs"
# Saaty's random consistency index (RI) for dimensions 1–10.
RI = {1:0.0, 2:0.0, 3:0.58, 4:0.90, 5:1.12, 6:1.24, 7:1.32, 8:1.41, 9:1.45, 10:1.49}

def read_csv(path):
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))

def load_decision_matrix(data=DATA):
    suppliers = read_csv(data/"suppliers.csv")
    lpi = read_csv(data/"lpi_2023.csv")
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.executescript("""
        CREATE TABLE suppliers(supplier TEXT PRIMARY KEY, country_code TEXT NOT NULL,
            landed_cost_eur REAL CHECK(landed_cost_eur>0),
            lead_time_days REAL CHECK(lead_time_days>0),
            otif_pct REAL CHECK(otif_pct BETWEEN 0 AND 100),
            recovery_days REAL CHECK(recovery_days>0));
        CREATE TABLE lpi_2023(country_code TEXT PRIMARY KEY, country TEXT NOT NULL,
            lpi_score REAL CHECK(lpi_score BETWEEN 1 AND 5),
            lpi_year INTEGER CHECK(lpi_year=2023));
        """)
        db.executemany("INSERT INTO suppliers VALUES(?,?,?,?,?,?)",
                       [(r["supplier"],r["country_code"],float(r["landed_cost_eur"]),
                         float(r["lead_time_days"]),float(r["otif_pct"]),float(r["recovery_days"]))
                         for r in suppliers])
        db.executemany("INSERT INTO lpi_2023 VALUES(?,?,?,?)",
                       [(r["country_code"],r["country"],float(r["lpi_score"]),int(r["lpi_year"]))
                         for r in lpi])
        result = [dict(row) for row in db.execute((ROOT/"sql"/"decision_matrix.sql").read_text())]
    if len(result) != len(suppliers):
        raise ValueError("Missing or duplicate LPI row for a supplier.")
    return result

def pairwise_matrix(criteria, judgments):
    n = len(criteria)
    positions = {c:i for i,c in enumerate(criteria)}
    matrix = [[1.0 if i==j else 0.0 for j in range(n)] for i in range(n)]
    seen = set()
    for row in judgments:
        i,j = positions[row["criterion_a"]],positions[row["criterion_b"]]
        value = float(Fraction(row["importance_a_over_b"]))
        if i==j or not (1/9 <= value <= 9) or frozenset((i,j)) in seen:
            raise ValueError("Invalid or duplicate pairwise comparison.")
        seen.add(frozenset((i,j)))
        matrix[i][j],matrix[j][i] = value,1/value
    if len(seen)!=n*(n-1)//2:
        raise ValueError("Each criterion pair must have exactly one judgment.")
    return matrix

def ahp(matrix):
    """Principal eigenvector via power iteration, and Saaty consistency ratio."""
    n = len(matrix)
    if n not in RI or any(len(row)!=n for row in matrix):
        raise ValueError("Matrix must be square with supported size.")
    for i,row in enumerate(matrix):
        if not math.isclose(row[i],1,abs_tol=1e-10):
            raise ValueError("Diagonal values must be 1.")
        for j,value in enumerate(row):
            if value<=0 or not math.isclose(value*matrix[j][i],1,rel_tol=1e-9):
                raise ValueError("Matrix must be positive and reciprocal.")
    w = [1/n]*n
    for _ in range(1000):
        v = [sum(a*b for a,b in zip(row,w)) for row in matrix]
        scale = sum(v)
        next_w = [x/scale for x in v]
        if max(abs(a-b) for a,b in zip(next_w,w)) < 1e-12:
            w = next_w
            break
        w = next_w
    else:
        raise RuntimeError("Eigenvector iteration did not converge.")
    lam = sum(sum(a*b for a,b in zip(row,w))/wi for row,wi in zip(matrix,w))/n
    ci = max(0,(lam-n)/(n-1)) if n>1 else 0
    cr = ci/RI[n] if RI[n] else 0
    return w,lam,ci,cr

def topsis(rows,criteria,directions,weights):
    """Vector normalization, cost/benefit ideal points, relative closeness."""
    if len(criteria)!=len(weights) or len(criteria)!=len(directions):
        raise ValueError("Criteria, directions and weights must align.")
    if len(rows)<2 or any(w<0 or not math.isfinite(w) for w in weights) or not math.isclose(sum(weights),1,abs_tol=1e-8):
        raise ValueError("Weights must be nonnegative and sum to 1.")
    if any(d not in ("cost","benefit") for d in directions):
        raise ValueError("Directions must be cost or benefit.")
    matrix = [[float(r[c]) for c in criteria] for r in rows]
    if any(not math.isfinite(x) or x<0 for row in matrix for x in row):
        raise ValueError("Missing, negative or nonfinite criterion value.")
    norms = [math.sqrt(sum(row[j]**2 for row in matrix)) for j in range(len(criteria))]
    if any(n==0 for n in norms): raise ValueError("Zero-norm criterion.")
    weighted = [[v/n*w for v,n,w in zip(row,norms,weights)] for row in matrix]
    cols = list(zip(*weighted))
    best = [min(col) if d=="cost" else max(col) for col,d in zip(cols,directions)]
    worst = [max(col) if d=="cost" else min(col) for col,d in zip(cols,directions)]
    results = []
    for original,row in zip(rows,weighted):
        dplus = math.dist(row,best)
        dminus = math.dist(row,worst)
        closeness = dminus/(dplus+dminus) if dplus+dminus else 0.5
        results.append({"supplier":original["supplier"],"country":original["country"],
                        "d_plus":dplus,"d_minus":dminus,"score":closeness})
    results.sort(key=lambda r:(-r["score"],r["supplier"]))
    previous=None
    rank=0
    for index,row in enumerate(results,1):
        if previous is None or not math.isclose(row["score"],previous,abs_tol=1e-12):
            rank=index
        row["rank"]=rank
        previous=row["score"]
    return results

def write_csv(path,rows):
    rows=list(rows)
    with path.open("w",newline="",encoding="utf-8") as file:
        writer=csv.DictWriter(file,fieldnames=rows[0].keys(),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

def run(data=DATA,output=OUT):
    output.mkdir(parents=True,exist_ok=True)
    records = load_decision_matrix(data)
    criteria_rows = read_csv(data/"criteria.csv")
    criteria = [r["criterion"] for r in criteria_rows]
    directions = [r["direction"] for r in criteria_rows]
    by_scenario = defaultdict(list)
    for row in read_csv(data/"pairwise.csv"):
        by_scenario[row["scenario"]].append(row)
    weights_out=[]; consistency=[]; rankings=[]; weights_by_scenario={}
    for scenario,judgments in by_scenario.items():
        matrix=pairwise_matrix(criteria,judgments)
        weights,lam,ci,cr=ahp(matrix)
        if cr>0.10:
            raise ValueError(f"{scenario}: CR {cr:.3f} exceeds 0.10; review judgments.")
        weights_by_scenario[scenario]=weights
        consistency.append({"scenario":scenario,"lambda_max":lam,"ci":ci,"cr":cr})
        weights_out.extend({"scenario":scenario,"criterion":c,"weight":w}
                           for c,w in zip(criteria,weights))
        rankings.extend({"scenario":scenario,**row}
                        for row in topsis(records,criteria,directions,weights))
    # One-way sensitivity: vary cost weight; scale the remaining balanced weights proportionally.
    baseline=weights_by_scenario["Balanced"]
    sensitivity=[]
    for pct in range(0,81,5):
        cost=pct/100
        remaining=[(1-cost)*w/(1-baseline[0]) for w in baseline[1:]]
        sensitivity.extend({"cost_weight_pct":pct,**row}
                           for row in topsis(records,criteria,directions,[cost,*remaining]))
    write_csv(output/"decision_matrix.csv",records)
    write_csv(output/"weights.csv",weights_out)
    write_csv(output/"consistency.csv",consistency)
    write_csv(output/"rankings.csv",rankings)
    write_csv(output/"cost_sensitivity.csv",sensitivity)
    payload={"criteria":criteria_rows,"matrix":records,"weights":weights_out,
             "consistency":consistency,"rankings":rankings,"sensitivity":sensitivity}
    (output/"dashboard.json").write_text(json.dumps(payload,indent=2)+"\n",encoding="utf-8")
    return payload

if __name__=="__main__":
    result=run()
    for r in result["consistency"]:
        print(f'{r["scenario"]}: CR = {r["cr"]:.4f}')
    for r in result["rankings"]:
        if r["rank"]==1: print(f'{r["scenario"]}: Supplier {r["supplier"]} ({r["country"]}), score {r["score"]:.4f}')
