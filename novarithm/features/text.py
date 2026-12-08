import numpy as np
import pandas as pd

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD


def extract_text(df):
    return (
        df["attr_vals"]
        .fillna("")
        .astype(str)
        .str.strip()
        .tolist()
    )


def build_text_features(train, test, dimensions=48):

    train_text = extract_text(train)
    test_text = extract_text(test)

    vectorizer = TfidfVectorizer(
        analyzer="char",
        ngram_range=(1, 3),
        min_df=3,
        max_features=30000,
        sublinear_tf=True,
        dtype=np.float32
    )

    train_sparse = vectorizer.fit_transform(train_text)
    test_sparse = vectorizer.transform(test_text)

    n_components = min(
        dimensions,
        train_sparse.shape[1] - 1
    )

    if n_components < 1:
        raise ValueError("Insufficient text vocabulary")

    svd = TruncatedSVD(
        n_components=n_components,
        n_iter=7,
        random_state=42
    )

    train_dense = svd.fit_transform(train_sparse)
    test_dense = svd.transform(test_sparse)

    columns = [
        f"text_svd_{i:03d}"
        for i in range(n_components)
    ]

    train_features = pd.DataFrame(
        train_dense,
        columns=columns,
        index=train.index
    )

    test_features = pd.DataFrame(
        test_dense,
        columns=columns,
        index=test.index
    )

    for frame, texts in [
        (train_features, train_text),
        (test_features, test_text)
    ]:
        frame["text_available"] = [
            int(bool(t)) for t in texts
        ]

        frame["text_length"] = [
            len(t) for t in texts
        ]

    diagnostics = {
        "vocabulary_size": len(vectorizer.vocabulary_),
        "dimensions": n_components,
        "explained_variance": float(
            svd.explained_variance_ratio_.sum()
        )
    }

    return (
        train_features,
        test_features,
        train_sparse,
        test_sparse,
        diagnostics
    )
