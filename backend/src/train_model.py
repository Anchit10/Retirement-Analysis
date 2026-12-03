"""
Train and evaluate ML models for retirement contribution attrition prediction.
"""
import logging
from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    precision_recall_fscore_support
)
import joblib

BACKEND_DIR = Path(__file__).resolve().parents[1]
LOG_DIR = BACKEND_DIR / 'logs'
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_DIR / 'train_model.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Paths
FEATURES_PATH = BACKEND_DIR / 'data' / 'processed' / 'features.csv'
REPORTS_DIR = BACKEND_DIR / 'reports'
MODEL_PATH = REPORTS_DIR / 'model.joblib'
METRICS_PATH = REPORTS_DIR / 'metrics.csv'
PREDICTIONS_PATH = REPORTS_DIR / 'predictions.csv'


def load_and_prepare_data():
    """
    Load features and prepare for training.

    Returns:
        tuple: X_train, X_test, y_train, y_test, feature_names, participant_ids
    """
    logger.info(f"Loading features from {FEATURES_PATH}")
    df = pd.read_sql_query("SELECT * FROM features", conn) if False else pd.read_csv(FEATURES_PATH)

    logger.info(f"Loaded {len(df)} records with label distribution:")
    logger.info(df['stopped_or_reduced_contributing'].value_counts().to_dict())

    # Store participant IDs for later
    participant_ids = df['participant_id'].copy()

    # Separate features and target
    X = df.drop(['participant_id', 'stopped_or_reduced_contributing'], axis=1)
    y = df['stopped_or_reduced_contributing']

    # Encode categorical features
    categorical_cols = ['salary_band', 'plan_type', 'risk_profile']
    label_encoders = {}

    for col in categorical_cols:
        le = LabelEncoder()
        X[col] = le.fit_transform(X[col])
        label_encoders[col] = le
        logger.info(f"Encoded {col}: {list(le.classes_)}")

    feature_names = X.columns.tolist()

    # Stratified train/test split
    X_train, X_test, y_train, y_test, ids_train, ids_test = train_test_split(
        X, y, participant_ids,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    logger.info(f"Train set: {len(X_train)} samples")
    logger.info(f"Test set: {len(X_test)} samples")
    logger.info(f"Train label distribution: {y_train.value_counts().to_dict()}")
    logger.info(f"Test label distribution: {y_test.value_counts().to_dict()}")

    return X_train, X_test, y_train, y_test, feature_names, ids_test


def train_logistic_regression(X_train, y_train):
    """
    Train Logistic Regression baseline model.

    Args:
        X_train: Training features
        y_train: Training labels

    Returns:
        Trained model
    """
    logger.info("Training Logistic Regression (baseline)")

    model = LogisticRegression(
        class_weight='balanced',
        random_state=42,
        max_iter=1000
    )

    model.fit(X_train, y_train)
    logger.info("Logistic Regression training complete")

    return model


def train_random_forest(X_train, y_train):
    """
    Train Random Forest model.

    Args:
        X_train: Training features
        y_train: Training labels

    Returns:
        Trained model
    """
    logger.info("Training Random Forest")

    model = RandomForestClassifier(
        n_estimators=100,
        class_weight='balanced',
        random_state=42,
        max_depth=10,
        min_samples_split=10,
        n_jobs=-1
    )

    model.fit(X_train, y_train)
    logger.info("Random Forest training complete")

    return model


def evaluate_model(model, X_test, y_test, model_name):
    """
    Evaluate model and return metrics.

    Args:
        model: Trained model
        X_test: Test features
        y_test: Test labels
        model_name: Name of the model

    Returns:
        dict: Evaluation metrics
    """
    logger.info(f"Evaluating {model_name}")

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    # Calculate metrics
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average='binary', zero_division=0
    )
    roc_auc = roc_auc_score(y_test, y_proba)

    metrics = {
        'model': model_name,
        'precision': round(precision, 4),
        'recall': round(recall, 4),
        'f1_score': round(f1, 4),
        'roc_auc': round(roc_auc, 4)
    }

    logger.info(f"{model_name} metrics: {metrics}")

    return metrics, y_pred, y_proba


def plot_confusion_matrix(y_test, y_pred_lr, y_pred_rf):
    """
    Plot confusion matrices for both models.

    Args:
        y_test: True labels
        y_pred_lr: Logistic Regression predictions
        y_pred_rf: Random Forest predictions
    """
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))

    models = [
        ('Logistic Regression', y_pred_lr),
        ('Random Forest', y_pred_rf)
    ]

    for ax, (name, y_pred) in zip(axes, models):
        cm = confusion_matrix(y_test, y_pred)

        im = ax.imshow(cm, cmap='Blues')
        ax.set_title(f'{name}\nConfusion Matrix')
        ax.set_xlabel('Predicted')
        ax.set_ylabel('Actual')

        # Add text annotations
        for i in range(2):
            for j in range(2):
                text = ax.text(j, i, cm[i, j],
                             ha="center", va="center", color="black")

        # Add colorbar
        plt.colorbar(im, ax=ax)

        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(['Not at risk', 'At risk'])
        ax.set_yticklabels(['Not at risk', 'At risk'])

    plt.tight_layout()
    plt.savefig(REPORTS_DIR / 'confusion_matrix.png', dpi=150, bbox_inches='tight')
    logger.info(f"Saved confusion matrix to {REPORTS_DIR / 'confusion_matrix.png'}")
    plt.close()


def plot_feature_importance(model, feature_names):
    """
    Plot feature importance for Random Forest model.

    Args:
        model: Trained Random Forest model
        feature_names: List of feature names
    """
    if not hasattr(model, 'feature_importances_'):
        logger.warning("Model does not have feature_importances_ attribute")
        return

    importance_df = pd.DataFrame({
        'feature': feature_names,
        'importance': model.feature_importances_
    }).sort_values('importance', ascending=False)

    plt.figure(figsize=(10, 6))
    plt.barh(range(len(importance_df)), importance_df['importance'])
    plt.yticks(range(len(importance_df)), importance_df['feature'])
    plt.xlabel('Importance')
    plt.title('Random Forest Feature Importance')
    plt.gca().invert_yaxis()
    plt.tight_layout()
    plt.savefig(REPORTS_DIR / 'feature_importance.png', dpi=150, bbox_inches='tight')
    logger.info(f"Saved feature importance to {REPORTS_DIR / 'feature_importance.png'}")
    plt.close()

    return importance_df


def generate_predictions(model, X_test, participant_ids):
    """
    Generate risk predictions for test set.

    Args:
        model: Trained model
        X_test: Test features
        participant_ids: Participant IDs for test set

    Returns:
        pd.DataFrame: Predictions with risk scores and bands
    """
    y_proba = model.predict_proba(X_test)[:, 1]

    # Create risk bands
    risk_bands = pd.cut(
        y_proba,
        bins=[0, 0.33, 0.67, 1.0],
        labels=['Low', 'Medium', 'High']
    )

    predictions_df = pd.DataFrame({
        'participant_id': participant_ids,
        'risk_score': y_proba.round(4),
        'risk_band': risk_bands
    })

    return predictions_df


def main():
    """
    Main training pipeline.
    """
    logger.info("=" * 80)
    logger.info("Starting model training pipeline")
    logger.info("=" * 80)

    # Create reports directory
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # Load and prepare data
    X_train, X_test, y_train, y_test, feature_names, ids_test = load_and_prepare_data()

    # Train models
    lr_model = train_logistic_regression(X_train, y_train)
    rf_model = train_random_forest(X_train, y_train)

    # Evaluate models
    lr_metrics, y_pred_lr, y_proba_lr = evaluate_model(lr_model, X_test, y_test, 'Logistic Regression')
    rf_metrics, y_pred_rf, y_proba_rf = evaluate_model(rf_model, X_test, y_test, 'Random Forest')

    # Save metrics
    metrics_df = pd.DataFrame([lr_metrics, rf_metrics])
    metrics_df.to_csv(METRICS_PATH, index=False)
    logger.info(f"Saved metrics to {METRICS_PATH}")

    # Print metrics table
    print("\nModel Performance Metrics:")
    print(metrics_df.to_string(index=False))

    # Plot confusion matrices
    plot_confusion_matrix(y_test, y_pred_lr, y_pred_rf)

    # Select best model based on F1 score
    if rf_metrics['f1_score'] >= lr_metrics['f1_score']:
        best_model = rf_model
        best_model_name = 'Random Forest'
        best_proba = y_proba_rf
    else:
        best_model = lr_model
        best_model_name = 'Logistic Regression'
        best_proba = y_proba_lr

    logger.info(f"Best model: {best_model_name}")

    # Save best model
    joblib.dump(best_model, MODEL_PATH)
    logger.info(f"Saved best model to {MODEL_PATH}")

    # Plot feature importance (if Random Forest is best)
    if best_model_name == 'Random Forest':
        importance_df = plot_feature_importance(best_model, feature_names)
        print("\nTop 5 Features:")
        print(importance_df.head(5).to_string(index=False))
    else:
        # For Logistic Regression, show coefficient magnitudes
        coef_df = pd.DataFrame({
            'feature': feature_names,
            'importance': np.abs(best_model.coef_[0])
        }).sort_values('importance', ascending=False)
        print("\nTop 5 Features (by coefficient magnitude):")
        print(coef_df.head(5).to_string(index=False))

    # Generate and save predictions
    predictions_df = generate_predictions(best_model, X_test, ids_test)
    predictions_df.to_csv(PREDICTIONS_PATH, index=False)
    logger.info(f"Saved predictions to {PREDICTIONS_PATH}")

    logger.info("Training pipeline complete")


if __name__ == '__main__':
    main()
