import numpy as np
import pandas as pd

from lightgbm import LGBMClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer

from novarithm.features.structured import (
    build_features, CATEGORICAL
)

from novarithm.features.bayesian import (
    build_bayesian_features
)

TIERS = ["S", "A", "B", "C", "D"]

PARAMS = dict(
    objective="multiclass",
    num_class=5,
    n_estimators=300,
    learning_rate=0.04,
    num_leaves=31,
    max_depth=6,
    min_child_samples=50,
    reg_alpha=0.5,
    reg_lambda=2.0,
    random_state=42,
    n_jobs=1,
    deterministic=True,
    force_col_wise=True,
    verbosity=-1
)


def entropy(p):

    return -np.sum(
        p * np.log(np.clip(p, 1e-12, 1)),
        axis=1
    ) / np.log(5)


def js_divergence(p, q):

    m = 0.5 * (p + q)

    def kl(a, b):
        return np.sum(
            a * (
                np.log(np.clip(a, 1e-12, 1))
                - np.log(np.clip(b, 1e-12, 1))
            ),
            axis=1
        )

    return 0.5 * kl(p, m) + 0.5 * kl(q, m)


def fit_experts(train, target):

    train = train.reset_index(drop=True)
    target = target.reset_index(drop=True)

    mapping = {
        t: i for i, t in enumerate(TIERS)
    }

    y = train["tier"].map(mapping).to_numpy()

    assert set(y) == set(range(5))

    x, xv = build_features(train, target)

    # Expert 1: Structured prediction

    structured = LGBMClassifier(**PARAMS)

    structured.fit(
        x, y,
        categorical_feature=CATEGORICAL
    )

    p_s = structured.predict_proba(xv)

    # Expert 2: Independent text prediction

    text_train = (
        train["attr_vals"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    text_target = (
        target["attr_vals"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    available_train = text_train.ne("").to_numpy()
    available = text_target.ne("").to_numpy()

    vectorizer = TfidfVectorizer(
        analyzer="char",
        ngram_range=(1, 3),
        min_df=3,
        max_features=30000,
        sublinear_tf=True,
        dtype=np.float32
    )

    st = vectorizer.fit_transform(
        text_train[available_train]
    )

    sv = vectorizer.transform(text_target)

    text_model = LogisticRegression(
        C=1.0,
        max_iter=500,
        random_state=42
    )

    text_model.fit(
        st,
        y[available_train]
    )

    p_t = text_model.predict_proba(sv)

    # Neutral placeholder when text cannot contribute.
    p_t[~available] = p_s[~available]

    # Expert 3: Bayesian-augmented structured model

    bt = build_bayesian_features(
        train, train
    )

    bv = build_bayesian_features(
        train, target
    )

    xb = pd.concat([x, bt], axis=1)
    xbv = pd.concat([xv, bv], axis=1)

    bayesian = LGBMClassifier(**PARAMS)

    bayesian.fit(
        xb, y,
        categorical_feature=CATEGORICAL
    )

    p_b = bayesian.predict_proba(xbv)

    for model in [
        structured, text_model, bayesian
    ]:
        assert list(model.classes_) == list(range(5))

    probabilities = np.stack(
        [p_s, p_t, p_b],
        axis=1
    )

    assert probabilities.shape == (
        len(target), 3, 5
    )

    assert np.isfinite(probabilities).all()

    assert np.allclose(
        probabilities.sum(axis=2),
        1.0
    )

    # Reliability indicators

    reliability = pd.DataFrame({

        "text_available": available.astype(float),

        "text_length": text_target.str.len(),

        "price_available": target["has_price_ref"],

        "merchant_support": np.log1p(
            bv["bayes_merchant_n"]
        ),

        "category_support": np.log1p(
            bv["bayes_category_n"]
        ),

        "structured_entropy": entropy(p_s),

        "text_entropy": entropy(p_t),

        "bayesian_entropy": entropy(p_b),

        "structured_text_js": js_divergence(
            p_s, p_t
        ),

        "structured_bayes_js": js_divergence(
            p_s, p_b
        ),

        "text_bayes_js": js_divergence(
            p_t, p_b
        )
    })

    assert np.isfinite(
        reliability.to_numpy(dtype=float)
    ).all()

    return probabilities, reliability
