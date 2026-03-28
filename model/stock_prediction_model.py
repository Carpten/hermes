import os
import sys
import pandas as pd
from data_preprocessing import preprocess_training_data, preprocess_test_data
from model_trainer import (
    train_xgboost_model,
    get_default_xgboost_params,
    save_model,
    load_model,
    predict_with_model,
    cross_validate_model,
    get_feature_importance,
)
from model_evaluator import ModelEvaluator, save_predictions_with_predictions


def main():
    print("=" * 60)
    print("股票预测模型训练与评估")
    print("=" * 60)

    # 路径配置
    base_dir = r"D:\aiprojects\hermes\model"
    train_file = os.path.join(base_dir, "financial_data_2022.csv")
    test_file = os.path.join(base_dir, "financial_data_2023.csv")
    model_save_path = os.path.join(base_dir, "stock_prediction_model.json")
    report_path = os.path.join(base_dir, "evaluation_report.md")
    prediction_output = os.path.join(
        base_dir, "financial_data_2023_with_prediction.csv"
    )

    # 1. 预处理训练数据
    print("\n## 步骤1: 预处理训练数据")
    print("-" * 60)
    X_train, y_train, threshold, stock_info_train = preprocess_training_data(train_file)

    # 2. 交叉验证
    print("\n## 步骤2: 交叉验证")
    print("-" * 60)
    params = get_default_xgboost_params()
    cv_score = cross_validate_model(X_train, y_train, params, cv=5)

    # 3. 训练模型
    print("\n## 步骤3: 训练XGBoost模型")
    print("-" * 60)
    model = train_xgboost_model(X_train, y_train, **params)

    # 4. 保存模型
    print("\n## 步骤4: 保存模型")
    print("-" * 60)
    save_model(model, model_save_path)

    # 5. 特征重要性分析
    print("\n## 步骤5: 特征重要性分析")
    print("-" * 60)
    feature_names = X_train.columns.tolist()
    feature_importance = get_feature_importance(model, feature_names)
    print("\nTop 10 重要特征:")
    print(feature_importance.head(10).to_string(index=False))

    # 6. 预处理测试数据
    print("\n## 步骤6: 预处理测试数据（2023年）")
    print("-" * 60)
    X_test, y_test, stock_info_test = preprocess_test_data(
        test_file, train_threshold=threshold
    )

    # 7. 在测试集上预测
    print("\n## 步骤7: 在测试集上预测")
    print("-" * 60)
    y_pred_proba, y_pred = predict_with_model(model, X_test)

    # 8. 评估模型
    print("\n## 步骤8: 评估模型性能")
    print("-" * 60)
    if y_test is not None:
        evaluator = ModelEvaluator()
        metrics = evaluator.evaluate(y_test, y_pred, y_pred_proba)
        evaluator.print_metrics()

        # 生成并保存评估报告
        report_content = evaluator.generate_markdown_report(report_path)
        print("\n" + report_content)
    else:
        print("警告: 测试集没有真实标签，无法评估模型性能")

    # 9. 保存预测结果
    print("\n## 步骤9: 保存预测结果")
    print("-" * 60)

    # 加载原始2023数据以保留所有列
    df_test_raw = pd.read_csv(test_file, encoding="gbk")

    # 创建包含预测结果的DataFrame
    result_df = pd.read_csv(test_file, encoding="gbk")

    # 确保预测结果与原始数据对齐
    valid_indices = X_test.index

    # 添加预测列
    result_df["预测概率"] = 0.0
    result_df["预测标签"] = 0

    # 只为有效索引设置预测值
    for i, idx in enumerate(valid_indices):
        result_df.loc[idx, "预测概率"] = y_pred_proba[i]
        result_df.loc[idx, "预测标签"] = int(y_pred[i])

    # 保存结果
    result_df.to_csv(prediction_output, index=False, encoding="utf-8-sig")
    print(f"\n预测结果已保存到: {prediction_output}")

    # 统计预测结果
    print("\n预测结果统计:")
    print(f"  总样本数: {len(y_pred)}")
    print(f"  预测为正样本: {y_pred.sum()} ({y_pred.mean() * 100:.1f}%)")
    print(f"  预测为负样本: {(1 - y_pred).sum()} ({(1 - y_pred).mean() * 100:.1f}%)")

    # 如果有真实标签，显示预测准确率
    if y_test is not None:
        print(f"\n预测准确率: {metrics['accuracy']:.2%}")

    print("\n" + "=" * 60)
    print("训练与评估完成！")
    print("=" * 60)


if __name__ == "__main__":
    main()
