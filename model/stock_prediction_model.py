import sqlite3
import pandas as pd
import numpy as np
import os
from typing import List, Dict
import logging
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, classification_report

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

DB_PATH = r"D:\aiprojects\hermes\tushare\stock_data.db"


def get_db_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    """获取数据库连接"""
    try:
        conn = sqlite3.connect(db_path)
        logger.info(f"成功连接数据库: {db_path}")
        return conn
    except Exception as e:
        logger.error(f"数据库连接失败: {e}")
        raise


def load_financial_indicators(
    years: List[str],
    db_path: str = DB_PATH
) -> pd.DataFrame:
    """
    从数据库加载指定年份的财务指标数据

    Args:
        years: 年份列表，如 ['20211231', '20221231']
        db_path: 数据库路径

    Returns:
        财务指标DataFrame
    """
    conn = get_db_connection(db_path)
    try:
        placeholders = ','.join(['?' for _ in years])
        query = f"""
            SELECT ts_code, end_date,
                   roe, netprofit_margin, grossprofit_margin,
                   debt_to_assets, current_ratio, assets_turn,
                   ar_turn, or_yoy, netprofit_yoy, assets_yoy
            FROM fina_indicator
            WHERE end_date IN ({placeholders})
        """
        df = pd.read_sql(query, conn, params=years)
        logger.info(f"加载财务指标数据: {len(df)} 条记录")
        return df
    except Exception as e:
        logger.error(f"加载财务指标失败: {e}")
        raise
    finally:
        conn.close()


def load_daily_basic(
    trade_date: str,
    db_path: str = DB_PATH
) -> pd.DataFrame:
    """
    从数据库加载指定日期的市场指标数据

    Args:
        trade_date: 交易日期，如 '2023-04-28'
        db_path: 数据库路径

    Returns:
        每日指标DataFrame
    """
    conn = get_db_connection(db_path)
    try:
        query = """
            SELECT ts_code, trade_date, pe_ttm, pb, total_mv
            FROM daily_basic
            WHERE trade_date = ?
        """
        df = pd.read_sql(query, conn, params=[trade_date])
        logger.info(f"加载每日指标数据 ({trade_date}): {len(df)} 条记录")
        return df
    except Exception as e:
        logger.error(f"加载每日指标失败: {e}")
        raise
    finally:
        conn.close()


def load_price_changes(
    years: List[str],
    db_path: str = DB_PATH
) -> pd.DataFrame:
    """
    从数据库加载指定年份的股价涨幅数据

    Args:
        years: 年份列表，如 ['20221231', '20231231']
        db_path: 数据库路径

    Returns:
        股价涨幅DataFrame
    """
    conn = get_db_connection(db_path)
    try:
        placeholders = ','.join(['?' for _ in years])
        query = f"""
            SELECT ts_code, end_date, price_change_pct
            FROM price_change
            WHERE end_date IN ({placeholders})
            AND price_change_pct IS NOT NULL
        """
        df = pd.read_sql(query, conn, params=years)
        logger.info(f"加载股价涨幅数据: {len(df)} 条记录")
        return df
    except Exception as e:
        logger.error(f"加载股价涨幅失败: {e}")
        raise
    finally:
        conn.close()


def load_stock_basic(db_path: str = DB_PATH) -> pd.DataFrame:
    """
    从数据库加载股票基础信息

    Args:
        db_path: 数据库路径

    Returns:
        股票基础DataFrame
    """
    conn = get_db_connection(db_path)
    try:
        query = """
            SELECT ts_code
            FROM stock_basic
        """
        df = pd.read_sql(query, conn)
        logger.info(f"加载股票基础信息: {len(df)} 条记录")
        return df
    except Exception as e:
        logger.error(f"加载股票基础信息失败: {e}")
        raise
    finally:
        conn.close()


def build_feature_dataframe(
    financial_df: pd.DataFrame,
    market_df: pd.DataFrame,
    target_years: List[str],
    stock_basic_df: pd.DataFrame = None
) -> pd.DataFrame:
    """
    构建特征DataFrame

    Args:
        financial_df: 财务指标数据（多年度）
        market_df: 市场指标数据（单日期）
        target_years: 目标年度，如 ['20211231', '20221231']
        stock_basic_df: 股票基础信息，用于过滤上市股票

    Returns:
        特征DataFrame，每个股票一行，包含23个特征（10个财务指标×2年 + 3个市场指标）
    """
    financial_filtered = financial_df[financial_df['end_date'].isin(target_years)].copy()

    pivot_cols = [
        'roe', 'netprofit_margin', 'grossprofit_margin',
        'debt_to_assets', 'current_ratio', 'assets_turn',
        'ar_turn', 'or_yoy', 'netprofit_yoy', 'assets_yoy'
    ]

    financial_pivot = financial_filtered.pivot_table(
        index='ts_code',
        columns='end_date',
        values=pivot_cols
    )

    # Rename columns to use position instead of year for consistency across train/val
    # Create a mapping from year to position
    year_to_pos = {year: idx for idx, year in enumerate(target_years)}
    financial_pivot.columns = [f"{col}_y{year_to_pos[year]}" for col, year in financial_pivot.columns]

    market_selected = market_df[['ts_code', 'pe_ttm', 'pb', 'total_mv']].copy()
    market_selected = market_selected[market_selected['total_mv'] > 0].copy()
    market_selected['total_mv'] = np.log(market_selected['total_mv'])

    features_df = financial_pivot.reset_index().merge(
        market_selected,
        on='ts_code',
        how='inner'
    )

    if stock_basic_df is not None:
        valid_stocks = stock_basic_df['ts_code'].tolist()
        features_df = features_df[features_df['ts_code'].isin(valid_stocks)]
        logger.info(f"过滤后保留上市股票: {len(features_df)} 个样本")

    logger.info(f"构建特征数据: {len(features_df)} 个样本, {features_df.shape[1]-1} 个特征")
    return features_df


def create_labels(
    price_change_df: pd.DataFrame,
    target_year: str
) -> pd.DataFrame:
    """
    创建标签（前20%=1, 后20%=-1, 中间=0）

    Args:
        price_change_df: 股价涨幅数据
        target_year: 目标年度，如 '20221231'

    Returns:
        包含ts_code和label的DataFrame
    """
    filtered = price_change_df[price_change_df['end_date'] == target_year].copy()

    if len(filtered) == 0:
        logger.warning(f"No price change data for year {target_year}")
        return pd.DataFrame(columns=['ts_code', 'label'])

    q20 = filtered['price_change_pct'].quantile(0.2)
    q80 = filtered['price_change_pct'].quantile(0.8)

    logger.info(f"标签分位数: 20%={q20:.2f}%, 80%={q80:.2f}%")

    filtered['label'] = np.where(
        filtered['price_change_pct'] > q80, 1,
        np.where(filtered['price_change_pct'] < q20, -1, 0)
    )

    label1_count = len(filtered[filtered['label']==1])
    label_neg1_count = len(filtered[filtered['label']==-1])
    label0_count = len(filtered[filtered['label']==0])
    logger.info(f"标签分布: 标签1={label1_count}, 标签-1={label_neg1_count}, 标签0={label0_count}")

    return filtered[['ts_code', 'label']]


def remove_missing_samples(
    features_df: pd.DataFrame,
    labels_df: pd.DataFrame
) -> tuple:
    """
    删除包含缺失值的样本

    Args:
        features_df: 特征DataFrame
        labels_df: 标签DataFrame

    Returns:
        (清洗后的特征, 清洗后的标签, ts_codes, 缺失比例)
    """
    original_count = len(features_df)

    if original_count == 0:
        return features_df, pd.Series(dtype=int), pd.Series(dtype=str), 0.0

    pre_merge_count = len(features_df)
    merged = features_df.merge(labels_df, on='ts_code', how='inner')

    if len(merged) < pre_merge_count:
        logger.warning(f"Merge dropped {pre_merge_count - len(merged)} samples due to missing labels")

    cleaned = merged.dropna()

    ts_codes = cleaned['ts_code'].reset_index(drop=True)
    labels = cleaned['label'].reset_index(drop=True)
    features = cleaned.drop(['ts_code', 'label'], axis=1).reset_index(drop=True)

    cleaned_count = len(features)
    missing_ratio = (original_count - cleaned_count) / original_count * 100

    logger.info(f"缺失值处理: 原始={original_count}, 清洗后={cleaned_count}, "
                f"缺失比例={missing_ratio:.2f}%")

    return features, labels, ts_codes, missing_ratio


def save_samples(
    features: pd.DataFrame,
    labels: pd.Series,
    ts_codes: pd.Series,
    output_dir: str,
    prefix: str = 'train'
):
    """
    保存正负样本到CSV

    Args:
        features: 特征DataFrame
        labels: 标签Series
        ts_codes: 股票代码Series
        output_dir: 输出目录
        prefix: 文件名前缀（train或val）
    """
    os.makedirs(output_dir, exist_ok=True)

    ts_codes_df = ts_codes.to_frame('ts_code')
    labels_df = labels.to_frame('label')
    df = pd.concat([ts_codes_df, features, labels_df], axis=1)

    positive = df[df['label'] == 1]
    positive.to_csv(os.path.join(output_dir, f'{prefix}_positive.csv'), index=False)
    logger.info(f"保存{prefix}正样本: {len(positive)} 条")

    negative = df[df['label'] == -1]
    negative.to_csv(os.path.join(output_dir, f'{prefix}_negative.csv'), index=False)
    logger.info(f"保存{prefix}负样本: {len(negative)} 条")


def train_model(
    X_train: pd.DataFrame,
    y_train: pd.Series
) -> RandomForestClassifier:
    """
    训练随机森林模型

    Args:
        X_train: 训练特征
        y_train: 训练标签

    Returns:
        训练好的模型
    """
    model = RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        n_jobs=-1
    )

    logger.info("开始训练随机森林模型...")
    model.fit(X_train, y_train)

    return model


def evaluate_model(
    model: RandomForestClassifier,
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_val: pd.DataFrame,
    y_val: pd.Series
) -> Dict:
    """
    评估模型性能

    Args:
        model: 训练好的模型
        X_train: 训练特征
        y_train: 训练标签
        X_val: 验证特征
        y_val: 验证标签

    Returns:
        评估指标字典
    """
    # 训练集预测
    y_train_pred = model.predict(X_train)
    train_acc = accuracy_score(y_train, y_train_pred)

    # 验证集预测
    y_val_pred = model.predict(X_val)

    metrics = {
        'train_accuracy': train_acc,
        'val_accuracy': accuracy_score(y_val, y_val_pred),
        'confusion_matrix': confusion_matrix(y_val, y_val_pred),
        'classification_report': classification_report(y_val, y_val_pred, output_dict=True),
        'train_samples': len(X_train),
        'val_samples': len(X_val),
        'train_label_counts': y_train.value_counts().to_dict(),
        'val_label_counts': y_val.value_counts().to_dict()
    }

    logger.info(f"训练集准确率: {train_acc:.4f}")
    logger.info(f"验证集准确率: {metrics['val_accuracy']:.4f}")

    return metrics


def generate_report(
    metrics: Dict,
    feature_importance: np.ndarray,
    feature_names: List[str],
    missing_ratio_train: float,
    missing_ratio_val: float,
    output_path: str
):
    """
    生成Markdown评估报告

    Args:
        metrics: 评估指标
        feature_importance: 特征重要性
        feature_names: 特征名称
        missing_ratio_train: 训练集缺失比例
        missing_ratio_val: 验证集缺失比例
        output_path: 输出路径
    """
    # 特征重要性排序
    importance_df = pd.DataFrame({
        'feature': feature_names,
        'importance': feature_importance
    }).sort_values('importance', ascending=False)

    report = f"""# 股票预测模型训练报告

## 数据统计
- 训练样本数：{metrics['train_samples']}
- 验证样本数：{metrics['val_samples']}
- 训练集正样本（标签=1）：{metrics['train_label_counts'].get(1, 0)}
- 训练集负样本（标签=-1）：{metrics['train_label_counts'].get(-1, 0)}
- 训练集中性样本（标签=0）：{metrics['train_label_counts'].get(0, 0)}
- 验证集正样本（标签=1）：{metrics['val_label_counts'].get(1, 0)}
- 验证集负样本（标签=-1）：{metrics['val_label_counts'].get(-1, 0)}
- 验证集中性样本（标签=0）：{metrics['val_label_counts'].get(0, 0)}
- 缺失数据比例：训练集{missing_ratio_train:.2f}%，验证集{missing_ratio_val:.2f}%

## 模型性能
- 训练准确率: {metrics['train_accuracy']:.4f}
- 验证准确率: {metrics['val_accuracy']:.4f}

## 混淆矩阵（验证集）
| 真实\\预测 | -1 | 0 | 1 |
|------------|----|---|---|
| -1         | {metrics['confusion_matrix'][0,0]} | {metrics['confusion_matrix'][0,1]} | {metrics['confusion_matrix'][0,2]} |
| 0          | {metrics['confusion_matrix'][1,0]} | {metrics['confusion_matrix'][1,1]} | {metrics['confusion_matrix'][1,2]} |
| 1          | {metrics['confusion_matrix'][2,0]} | {metrics['confusion_matrix'][2,1]} | {metrics['confusion_matrix'][2,2]} |

## 特征重要性Top10
"""

    for i, row in enumerate(importance_df.head(10).itertuples(index=False), 1):
        report += f"{i}. {row.feature}: {row.importance:.4f}\n"

    report += "\n## 分类报告（验证集）\n"
    report += "| 类别 | Precision | Recall | F1-score | Support |\n"
    report += "|------|-----------|--------|----------|--------|\n"

    for label in sorted([k for k in metrics['classification_report'].keys() if k not in ['macro avg', 'weighted avg', 'accuracy']]):
        cr = metrics['classification_report'][label]
        report += f"| {label} | {cr['precision']:.4f} | {cr['recall']:.4f} | {cr['f1-score']:.4f} | {int(cr['support'])} |\n"

    if 'macro avg' in metrics['classification_report']:
        report += f"| avg | {metrics['classification_report']['macro avg']['precision']:.4f} | "
        report += f"{metrics['classification_report']['macro avg']['recall']:.4f} | "
        report += f"{metrics['classification_report']['macro avg']['f1-score']:.4f} |\n"

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)

    logger.info(f"报告已保存: {output_path}")
