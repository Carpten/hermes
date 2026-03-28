import xgboost as xgb
import pandas as pd
import numpy as np
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    precision_recall_curve,
    auc,
)
import joblib
import os


def calculate_class_weights(y):
    """
    计算类别权重，用于处理样本不平衡

    Args:
        y: 标签数据

    Returns:
        dict: 类别权重字典
    """
    scale_pos_weight = (len(y) - y.sum()) / y.sum()
    return {"scale_pos_weight": scale_pos_weight}


def train_xgboost_model(X_train, y_train, **params):
    """
    训练XGBoost模型

    Args:
        X_train: 训练特征
        y_train: 训练标签
        params: XGBoost参数

    Returns:
        trained_model: 训练好的模型
    """
    # 计算类别权重
    class_weights = calculate_class_weights(y_train)
    params.update(class_weights)

    print(f"\n训练参数:")
    for key, value in params.items():
        print(f"   {key}: {value}")

    # 创建DMatrix
    dtrain = xgb.DMatrix(X_train, label=y_train)

    # 训练模型
    print("\n开始训练XGBoost模型...")
    model = xgb.train(
        params, dtrain, num_boost_round=params.get("num_boost_round", 100)
    )

    return model


def get_default_xgboost_params():
    """
    获取默认的XGBoost参数

    Returns:
        dict: XGBoost参数
    """
    return {
        "objective": "binary:logistic",
        "eval_metric": "logloss",
        "max_depth": 6,
        "eta": 0.1,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "min_child_weight": 1,
        "gamma": 0.1,
        "num_boost_round": 200,
    }


def save_model(model, save_path):
    """
    保存训练好的模型

    Args:
        model: 训练好的模型
        save_path: 保存路径
    """
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    model.save_model(save_path)
    print(f"\n模型已保存到: {save_path}")


def load_model(load_path):
    """
    加载训练好的模型

    Args:
        load_path: 模型路径

    Returns:
        model: 加载的模型
    """
    model = xgb.Booster()
    model.load_model(load_path)
    return model


def predict_with_model(model, X):
    """
    使用模型进行预测

    Args:
        model: 训练好的模型
        X: 特征数据

    Returns:
        tuple: (y_pred_proba, y_pred)
    """
    dtest = xgb.DMatrix(X)
    y_pred_proba = model.predict(dtest)
    y_pred = (y_pred_proba >= 0.5).astype(int)
    return y_pred_proba, y_pred


def cross_validate_model(X, y, params, cv=5):
    """
    交叉验证模型性能

    Args:
        X: 特征数据
        y: 标签数据
        params: XGBoost参数
        cv: 交叉验证折数

    Returns:
        float: 平均ROC-AUC分数
    """
    # 计算类别权重
    class_weights = calculate_class_weights(y)
    params.update(class_weights)

    # 使用scikit-learn的XGBoost包装器进行交叉验证
    xgb_sklearn = xgb.XGBClassifier(
        max_depth=params["max_depth"],
        learning_rate=params["eta"],
        n_estimators=params["num_boost_round"],
        subsample=params["subsample"],
        colsample_bytree=params["colsample_bytree"],
        min_child_weight=params["min_child_weight"],
        gamma=params["gamma"],
        scale_pos_weight=params["scale_pos_weight"],
        use_label_encoder=False,
        eval_metric="logloss",
    )

    skf = StratifiedKFold(n_splits=cv, shuffle=True, random_state=42)
    scores = cross_val_score(xgb_sklearn, X, y, cv=skf, scoring="roc_auc")

    print(f"\n{cv}折交叉验证ROC-AUC分数:")
    for i, score in enumerate(scores, 1):
        print(f"   Fold {i}: {score:.4f}")
    print(f"   平均: {scores.mean():.4f} (+/- {scores.std() * 2:.4f})")

    return scores.mean()


def get_feature_importance(model, feature_names):
    """
    获取特征重要性

    Args:
        model: 训练好的模型
        feature_names: 特征名称列表

    Returns:
        DataFrame: 特征重要性排序
    """
    importance = model.get_score(importance_type="gain")

    feature_importance = []
    for idx, name in enumerate(feature_names):
        score = importance.get(f"f{idx}", 0)
        feature_importance.append({"feature": name, "importance": score})

    df_importance = pd.DataFrame(feature_importance)
    df_importance = df_importance.sort_values("importance", ascending=False)
    df_importance["percentage"] = (
        df_importance["importance"] / df_importance["importance"].sum() * 100
    )

    return df_importance
