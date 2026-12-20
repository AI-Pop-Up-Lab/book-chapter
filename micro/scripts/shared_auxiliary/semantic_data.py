"""Read the same run and preserve the link between a CSV row and its vector."""

import numpy as np
import pandas as pd


def read_csv(path):
    # A transcript can contain the literal words "NA" or "None".
    return pd.read_csv(path, keep_default_na=False)


def analysis_paths(micro, run_id, limit):
    output = micro / "output_data"
    simulations = output / "simulations"
    if run_id is None:
        run_id = max(p.name for p in simulations.glob("*Z") if p.is_dir())
    run = simulations / run_id
    status = read_csv(run / "run_status.csv")
    if status.empty or not status.status.isin(["complete", "missing"]).all():
        raise ValueError("Finish notebook 04 before running the analysis.")
    if status.duplicated(["model", "transcript_file"]).any():
        raise ValueError("Duplicate model and respondent in run_status.csv.")
    counts = status.groupby("model").size()
    if counts.nunique() != 1 or (limit is not None and counts.iloc[0] != limit):
        raise ValueError("Check the run size and the selected human preview.")
    suffix = "" if limit is None else f"_first_{limit}"
    return run, (output, suffix)


def load_vectors(folder, kind, suffix=""):
    metadata = read_csv(folder / f"{kind}_exchanges_metadata{suffix}.csv")
    vectors = np.load(folder / f"{kind}_exchanges_embeddings{suffix}.npy")
    if vectors.ndim != 2 or not np.array_equal(metadata.embedding_row, np.arange(len(vectors))):
        raise ValueError("The embedding rows do not match the metadata.")
    if not np.isfinite(vectors).all() or not vectors.any(axis=1).all():
        raise ValueError("Missing or zero embedding.")
    return metadata, vectors.astype(float)
