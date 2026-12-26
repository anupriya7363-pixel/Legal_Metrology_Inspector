import json
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline


def make_model():
    return make_pipeline(
        TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), lowercase=True),
        LogisticRegression(max_iter=1000),
    )


if __name__ == "__main__":
    data = json.load(open("backend/eval/complaints.json", encoding="utf-8"))
    X = [d["text"] for d in data]
    y = [d["label"] for d in data]
    labels = sorted(set(y))
    print("Total:", len(X), Counter(y))

    # 1) Single stratified split (15 test items, noisy)
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=42
    )
    model = make_model().fit(X_tr, y_tr)
    pred = model.predict(X_te)
    print("\nHold-out split (test = %d)" % len(X_te))
    print("Accuracy:", round(accuracy_score(y_te, pred), 3))
    print("Macro F1:", round(f1_score(y_te, pred, average="macro"), 3))
    print("Labels:", labels)
    print(confusion_matrix(y_te, pred, labels=labels))

    # 2) 5-fold stratified CV on all data (more reliable at this size)
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    acc = cross_val_score(make_model(), X, y, cv=cv, scoring="accuracy")
    f1 = cross_val_score(make_model(), X, y, cv=cv, scoring="f1_macro")
    print("\n5-fold CV accuracy: %.3f +/- %.3f" % (acc.mean(), acc.std()))
    print("5-fold CV macro F1: %.3f +/- %.3f" % (f1.mean(), f1.std()))