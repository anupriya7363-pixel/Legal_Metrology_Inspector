import json

from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

from classify import make_model

data = json.load(open("backend/eval/complaints.json", encoding="utf-8"))
X = [d["text"] for d in data]
y = [d["label"] for d in data]

# 1) Hold-out split: galat predictions
X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.25, stratify=y, random_state=42)
pred = make_model().fit(X_tr, y_tr).predict(X_te)
print("HOLD-OUT ERRORS:")
for text, true, p in zip(X_te, y_te, pred):
    if true != p:
        print(f"  true={true} pred={p}\n    {text}")

# 2) 5-fold CV: sab 60 items ki out-of-fold predictions, jo galat hain
cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
cv_pred = cross_val_predict(make_model(), X, y, cv=cv)
wrong = [(t, a, p) for t, a, p in zip(X, y, cv_pred) if a != p]
print(f"\nCV ERRORS: {len(wrong)} of {len(X)}")
for text, true, p in wrong:
    print(f"  true={true} pred={p}\n    {text}")