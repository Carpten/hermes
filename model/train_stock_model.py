import sys
import os
import pandas as pd
sys.path.insert(0, r'D:\aiprojects\hermes\model')

from stock_prediction_model import (
    load_financial_indicators, load_daily_basic, load_price_changes,
    load_stock_basic, build_feature_dataframe, create_labels,
    remove_missing_samples, save_samples, train_model,
    evaluate_model, generate_report, logger
)

def main():
    logger.info("=" * 50)
    logger.info("股票预测模型训练开始")
    logger.info("=" * 50)

    # 1. 加载数据
    logger.info("步骤1: 加载数据")
    stock_basic = load_stock_basic()

    # 训练集数据
    financial_train = load_financial_indicators(['20211231', '20221231'])
    market_train = load_daily_basic('20230428')
    price_change_train = load_price_changes(['20221231'])

    # 验证集数据
    financial_val = load_financial_indicators(['20221231', '20231231'])
    market_val = load_daily_basic('20240430')
    price_change_val = load_price_changes(['20231231'])

    # 2. 构建特征和标签
    logger.info("步骤2: 构建特征和标签")
    features_train = build_feature_dataframe(
        financial_train, market_train, ['20211231', '20221231'], stock_basic
    )
    labels_train = create_labels(price_change_train, '20221231')

    features_val = build_feature_dataframe(
        financial_val, market_val, ['20221231', '20231231'], stock_basic
    )
    labels_val = create_labels(price_change_val, '20231231')

    # 3. 数据清洗
    logger.info("步骤3: 数据清洗")
    X_train, y_train, ts_codes_train, missing_ratio_train = remove_missing_samples(features_train, labels_train)
    X_val, y_val, ts_codes_val, missing_ratio_val = remove_missing_samples(features_val, labels_val)

    # 4. 保存样本
    logger.info("步骤4: 保存样本")
    output_dir = r'D:\aiprojects\hermes\model\data'

    # 保存训练集样本
    save_samples(X_train, y_train, ts_codes_train, output_dir, 'train')

    # 保存验证集样本
    save_samples(X_val, y_val, ts_codes_val, output_dir, 'val')

    # 5. 训练模型
    logger.info("步骤5: 训练模型")
    model = train_model(X_train, y_train)

    # 6. 评估模型
    logger.info("步骤6: 评估模型")
    metrics = evaluate_model(model, X_train, y_train, X_val, y_val)

    # 7. 生成报告
    logger.info("步骤7: 生成报告")
    generate_report(
        metrics,
        model.feature_importances_,
        X_train.columns.tolist(),
        missing_ratio_train,
        missing_ratio_val,
        os.path.join(output_dir, 'model_report.md')
    )

    logger.info("=" * 50)
    logger.info("训练完成!")
    logger.info("=" * 50)

if __name__ == "__main__":
    main()
