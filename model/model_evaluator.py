import pandas as pd
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    roc_auc_score,
    roc_curve,
    precision_recall_curve,
    auc,
    classification_report,
)


class ModelEvaluator:
    def __init__(self):
        self.metrics = {}

    def evaluate(self, y_true, y_pred, y_pred_proba):
        """
        综合评估模型性能

        Args:
            y_true: 真实标签
            y_pred: 预测标签
            y_pred_proba: 预测概率

        Returns:
            dict: 评估指标
        """
        metrics = {}

        # 基本指标
        metrics["accuracy"] = accuracy_score(y_true, y_pred)
        metrics["precision"] = precision_score(y_true, y_pred)
        metrics["recall"] = recall_score(y_true, y_pred)
        metrics["f1"] = f1_score(y_true, y_pred)

        # 混淆矩阵
        cm = confusion_matrix(y_true, y_pred)
        metrics["confusion_matrix"] = cm
        metrics["tn"], metrics["fp"], metrics["fn"], metrics["tp"] = cm.ravel()

        # ROC-AUC
        metrics["roc_auc"] = roc_auc_score(y_true, y_pred_proba)

        # PR-AUC
        precision, recall, _ = precision_recall_curve(y_true, y_pred_proba)
        metrics["pr_auc"] = auc(recall, precision)

        self.metrics = metrics
        return metrics

    def print_metrics(self):
        """打印评估指标"""
        print("\n" + "=" * 60)
        print("模型评估报告")
        print("=" * 60)

        print(f"\n基本指标:")
        print(f"  准确率 (Accuracy):    {self.metrics['accuracy']:.4f}")
        print(f"  精确率 (Precision):   {self.metrics['precision']:.4f}")
        print(f"  召回率 (Recall):      {self.metrics['recall']:.4f}")
        print(f"  F1分数 (F1-Score):    {self.metrics['f1']:.4f}")

        print(f"\nAUC指标:")
        print(f"  ROC-AUC:            {self.metrics['roc_auc']:.4f}")
        print(f"  PR-AUC:             {self.metrics['pr_auc']:.4f}")

        print(f"\n混淆矩阵:")
        cm = self.metrics["confusion_matrix"]
        print(f"  真负例 (TN): {cm[0, 0]:5d}   假正例 (FP): {cm[0, 1]:5d}")
        print(f"  假负例 (FN): {cm[1, 0]:5d}   真正例 (TP): {cm[1, 1]:5d}")

        print("\n" + "=" * 60)

    def generate_markdown_report(self, output_path=None):
        """
        生成Markdown格式评估报告

        Args:
            output_path: 输出文件路径（可选）

        Returns:
            str: Markdown报告内容
        """
        md = []
        md.append("# 股票预测模型评估报告\n")
        md.append(f"**评估时间**: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        md.append("---\n")

        # 基本指标
        md.append("## 1. 基本指标\n")
        md.append("| 指标 | 值 | 说明 |\n")
        md.append("|------|-----|------|\n")
        md.append(
            f"| 准确率 (Accuracy) | {self.metrics['accuracy']:.4f} | 预测正确的样本比例 |\n"
        )
        md.append(
            f"| 精确率 (Precision) | {self.metrics['precision']:.4f} | 预测为正样本中实际为正的比例 |\n"
        )
        md.append(
            f"| 召回率 (Recall) | {self.metrics['recall']:.4f} | 实际为正样本中被正确预测的比例 |\n"
        )
        md.append(
            f"| F1分数 (F1-Score) | {self.metrics['f1']:.4f} | 精确率和召回率的调和平均 |\n"
        )

        # AUC指标
        md.append("\n## 2. AUC指标\n")
        md.append("| 指标 | 值 | 说明 |\n")
        md.append("|------|-----|------|\n")
        md.append(
            f"| ROC-AUC | {self.metrics['roc_auc']:.4f} | ROC曲线下面积，越接近1越好 |\n"
        )
        md.append(
            f"| PR-AUC | {self.metrics['pr_auc']:.4f} | PR曲线下面积，适合不平衡数据 |\n"
        )

        # 混淆矩阵
        md.append("\n## 3. 混淆矩阵\n")
        cm = self.metrics["confusion_matrix"]
        total = cm.sum()
        md.append("```\n")
        md.append(f"              预测负例    预测正例\n")
        md.append(f"实际负例      {cm[0, 0]:5d}       {cm[0, 1]:5d}\n")
        md.append(f"实际正例      {cm[1, 0]:5d}       {cm[1, 1]:5d}\n")
        md.append("```\n")

        # 预测分布
        md.append("\n## 4. 预测分布\n")
        md.append(f"- 总样本数: {total}\n")
        md.append(
            f"- 预测为正样本: {self.metrics['tp'] + self.metrics['fp']} ({(self.metrics['tp'] + self.metrics['fp']) / total * 100:.1f}%)\n"
        )
        md.append(
            f"- 预测为负样本: {self.metrics['tn'] + self.metrics['fn']} ({(self.metrics['tn'] + self.metrics['fn']) / total * 100:.1f}%)\n"
        )

        # 模型性能总结
        md.append("\n## 5. 模型性能总结\n")

        # 评估模型性能等级
        performance_level = self.evaluate_performance_level()
        md.append(f"### 整体性能评级: {performance_level}\n")

        md.append("\n**关键洞察:**\n")
        insights = self.generate_insights()
        for insight in insights:
            md.append(f"- {insight}\n")

        # 改进建议
        md.append("\n**改进建议:**\n")
        suggestions = self.generate_suggestions()
        for suggestion in suggestions:
            md.append(f"- {suggestion}\n")

        # 保存报告
        if output_path:
            report_content = "".join(md)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report_content)
            print(f"\n评估报告已保存到: {output_path}")

        return "".join(md)

    def evaluate_performance_level(self):
        """评估模型性能等级"""
        roc_auc = self.metrics["roc_auc"]
        f1 = self.metrics["f1"]

        if roc_auc >= 0.85 and f1 >= 0.80:
            return "优秀 (5星)"
        elif roc_auc >= 0.75 and f1 >= 0.70:
            return "良好 (4星)"
        elif roc_auc >= 0.65 and f1 >= 0.60:
            return "中等 (3星)"
        elif roc_auc >= 0.55 and f1 >= 0.50:
            return "较差 (2星)"
        else:
            return "差 (1星)"

    def generate_insights(self):
        """生成关键洞察"""
        insights = []

        precision = self.metrics["precision"]
        recall = self.metrics["recall"]
        f1 = self.metrics["f1"]

        if precision > recall:
            insights.append(
                f"模型精确率({precision:.2%})高于召回率({recall:.2%})，预测为正样本的股票更可能是真正的优质股票"
            )
        elif recall > precision:
            insights.append(
                f"模型召回率({recall:.2%})高于精确率({precision:.2%})，能识别出更多优质股票，但预测结果需谨慎验证"
            )
        else:
            insights.append(f"模型精确率和召回率较为平衡({precision:.2%})")

        if f1 >= 0.70:
            insights.append(f"F1分数({f1:.2%})较高，模型整体表现良好")
        elif f1 >= 0.60:
            insights.append(f"F1分数({f1:.2%})中等，模型表现尚可，有改进空间")
        else:
            insights.append(f"F1分数({f1:.2%})较低，模型表现需要改进")

        return insights

    def generate_suggestions(self):
        """生成改进建议"""
        suggestions = []

        precision = self.metrics["precision"]
        recall = self.metrics["recall"]

        if precision < 0.70:
            suggestions.append("提高精确率：考虑增加决策阈值（从0.5提高到更高值）")

        if recall < 0.70:
            suggestions.append("提高召回率：考虑使用SMOTE等过采样技术增加正样本")

        if precision < 0.70 and recall < 0.70:
            suggestions.append(
                "同时提高精确率和召回率：尝试调整模型超参数，增加训练数据量"
            )

        suggestions.append("特征工程：尝试添加更多财务比率指标或市场指标")
        suggestions.append("模型调优：使用网格搜索或贝叶斯优化寻找最佳超参数")
        suggestions.append("时间验证：考虑使用滚动窗口验证方法，更符合实际应用场景")

        return suggestions


def save_predictions_with_predictions(df, stock_info, y_pred_proba, output_path):
    """
    保存预测结果到CSV文件

    Args:
        df: 原始数据
        stock_info: 股票信息
        y_pred_proba: 预测概率
        output_path: 输出文件路径
    """
    result = stock_info.copy()
    result["预测概率"] = y_pred_proba
    result["预测标签"] = (y_pred_proba >= 0.5).astype(1)

    # 如果原始数据有AC列，保留它
    if df.shape[1] > 28:
        result["真实后一年涨幅"] = df.iloc[:, 28].values[stock_info.index]

    result.to_csv(output_path, index=False, encoding="utf-8-sig")
    print(f"\n预测结果已保存到: {output_path}")
