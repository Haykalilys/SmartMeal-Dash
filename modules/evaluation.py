import numpy as np
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report, confusion_matrix

def evaluate_classification(y_true, y_pred, average="weighted"):
    acc = accuracy_score(y_true, y_pred)
    prec = precision_score(y_true, y_pred, average=average, zero_division=0)
    rec = recall_score(y_true, y_pred, average=average, zero_division=0)
    f1 = f1_score(y_true, y_pred, average=average, zero_division=0)
    report = classification_report(y_true, y_pred, zero_division=0)
    cm = confusion_matrix(y_true, y_pred)
    return {
        "accuracy": acc,
        "precision": prec,
        "recall": rec,
        "f1_score": f1,
        "report": report,
        "confusion_matrix": cm,
    }

if __name__ == "__main__":
    y_true = [1, 0, 1, 1, 0, 1]
    y_pred = [1, 0, 0, 1, 0, 1]

    hasil = evaluate_classification(y_true, y_pred, average="binary")

    print("Accuracy:", round(hasil["accuracy"], 4))
    print("Precision:", round(hasil["precision"], 4))
    print("Recall:", round(hasil["recall"], 4))
    print("F1 Score:", round(hasil["f1_score"], 4))
    print("\nClassification Report:\n")
    print(hasil["report"])
    print("Confusion Matrix:\n", hasil["confusion_matrix"])