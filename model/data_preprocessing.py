import pandas as pd
import numpy as np
from scipy.stats import mstats


def load_data(file_path, encoding="gbk"):
    """
    加载CSV数据

    Args:
        file_path: CSV文件路径
        encoding: 文件编码格式

    Returns:
        DataFrame: 加载的数据
    """
    return pd.read_csv(file_path, encoding=encoding)


def extract_features(df):
    """
    提取特征列（D列到AA列，索引3-26）

    Args:
        df: 原始数据DataFrame

    Returns:
        DataFrame: 特征数据
    """
    features = df.iloc[:, 3:27].copy()

    # 确保所有特征列都是数值类型
    for col in features.columns:
        features[col] = pd.to_numeric(features[col], errors="coerce")

    return features


def extract_target(df, threshold=None, top10_percent=True):
    """
    提取目标变量（AC列，索引28"后一年涨幅"）

    Args:
        df: 原始数据DataFrame
        threshold: 分类阈值
        top10_percent: 是否使用TOP 10%作为阈值

    Returns:
        Series: 标签数据（1=正样本，0=负样本）
    """
    target_col = df.iloc[:, 28]  # AC列

    if top10_percent:
        threshold = target_col.quantile(0.9)

    labels = (target_col >= threshold).astype(int)
    return labels, threshold


def winsorize_features(df, lower_percentile=1, upper_percentile=99):
    """
    使用Winsorize方法处理异常值

    Args:
        df: 特征DataFrame
        lower_percentile: 下分位数
        upper_percentile: 上分位数

    Returns:
        DataFrame: 处理后的特征
    """
    df_processed = df.copy()

    for col in df_processed.columns:
        if pd.api.types.is_numeric_dtype(df_processed[col]):
            lower_limit = np.percentile(df_processed[col].dropna(), lower_percentile)
            upper_limit = np.percentile(df_processed[col].dropna(), upper_percentile)
            df_processed[col] = df_processed[col].clip(
                lower=lower_limit, upper=upper_limit
            )

    return df_processed


def remove_missing_values(X, y=None, stock_info=None):
    """
    删除包含缺失值的行

    Args:
        X: 特征DataFrame
        y: 标签Series（可选）
        stock_info: 股票信息DataFrame（可选）

    Returns:
        处理后的数据
    """
    valid_indices = X.notna().all(axis=1)

    X_clean = X[valid_indices].reset_index(drop=True)

    if y is not None:
        y_clean = y[valid_indices].reset_index(drop=True)
    else:
        y_clean = None

    if stock_info is not None:
        stock_info_clean = stock_info[valid_indices].reset_index(drop=True)
    else:
        stock_info_clean = None

    return X_clean, y_clean, stock_info_clean


def preprocess_training_data(file_path):
    """
    预处理训练数据的完整流程

    Args:
        file_path: 训练数据文件路径

    Returns:
        tuple: (X_train, y_train, threshold, stock_info)
    """
    print("1. 加载数据...")
    df = load_data(file_path)
    print(f"   原始数据: {df.shape}")

    print("2. 提取特征列（D列到AA列）...")
    X = extract_features(df)
    print(f"   特征维度: {X.shape}")

    print("3. 提取目标变量（AC列-后一年涨幅）...")
    y, threshold = extract_target(df, top10_percent=True)
    print(
        f"   标签分布: 正样本{y.sum()}个 ({y.mean() * 100:.1f}%), 负样本{(1 - y).sum()}个 ({(1 - y).mean() * 100:.1f}%)"
    )
    print(f"   TOP 10%阈值: {threshold:.4f}")

    print("4. Winsorize处理异常值...")
    X = winsorize_features(X)

    print("5. 删除缺失值...")
    stock_info = df.iloc[:, :3].copy()  # 保留股票代码、名称、行业
    X, y, stock_info = remove_missing_values(X, y, stock_info)
    print(f"   清洗后数据: {X.shape}")
    print(
        f"   标签分布: 正样本{y.sum()}个 ({y.mean() * 100:.1f}%), 负样本{(1 - y).sum()}个 ({(1 - y).mean() * 100:.1f}%)"
    )

    return X, y, threshold, stock_info


def preprocess_test_data(file_path, train_threshold=None):
    """
    预处理测试数据

    Args:
        file_path: 测试数据文件路径
        train_threshold: 训练数据阈值（用于生成真实标签，可选）

    Returns:
        tuple: (X_test, y_test, stock_info)
    """
    print("1. 加载测试数据...")
    df = load_data(file_path)
    print(f"   原始数据: {df.shape}")

    print("2. 提取特征列（D列到AA列）...")
    X = extract_features(df)
    print(f"   特征维度: {X.shape}")

    y = None
    if train_threshold is not None:
        print(f"3. 使用训练集阈值生成测试标签: {train_threshold:.4f}")
        y, _ = extract_target(df, threshold=train_threshold, top10_percent=False)
        if y is not None:
            print(
                f"   标签分布: 正样本{y.sum()}个 ({y.mean() * 100:.1f}%), 负样本{(1 - y).sum()}个 ({(1 - y).mean() * 100:.1f}%)"
            )

    print("4. Winsorize处理异常值...")
    X = winsorize_features(X)

    print("5. 删除缺失值...")

    stock_info = df.iloc[:, :3].copy()
    X, y, stock_info = remove_missing_values(X, y, stock_info)
    print(f"   清洗后数据: {X.shape}")

    return X, y, stock_info
