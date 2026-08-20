#!/usr/bin/env python3
"""
风险评估与量化分析模块
包含传统金融指标和加密货币特殊处理
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime, timedelta
import scipy.stats as stats

@dataclass
class RiskMetrics:
    """风险指标集合"""
    volatility: float  # 波动率
    sharpe_ratio: float  # 夏普比率
    sortino_ratio: float  # 索提诺比率
    max_drawdown: float  # 最大回撤
    var_95: float  # 95%置信度的风险价值
    cvar_95: float  # 95%置信度的条件风险价值
    beta: Optional[float] = None  # Beta系数（相对于基准）
    alpha: Optional[float] = None  # Alpha收益
    
    def to_dict(self):
        return {
            "波动率": f"{self.volatility:.4f}",
            "夏普比率": f"{self.sharpe_ratio:.4f}",
            "索提诺比率": f"{self.sortino_ratio:.4f}",
            "最大回撤": f"{self.max_drawdown:.4f}",
            "风险价值(95%)": f"{self.var_95:.4f}",
            "条件风险价值(95%)": f"{self.cvar_95:.4f}",
            "Beta系数": f"{self.beta:.4f}" if self.beta else "N/A",
            "Alpha收益": f"{self.alpha:.4f}" if self.alpha else "N/A"
        }

class RiskAssessor:
    """风险评估器"""
    
    def __init__(self, risk_free_rate: float = 0.02):
        self.risk_free_rate = risk_free_rate  # 无风险利率（年化）
        
    def calculate_portfolio_risk(self, returns: List[float], weights: List[float] = None) -> RiskMetrics:
        """
        计算投资组合风险指标
        
        Args:
            returns: 收益率序列（日度或月度）
            weights: 各资产权重（如果为None，假设为单一资产）
        
        Returns:
            RiskMetrics对象
        """
        if not returns:
            raise ValueError("收益率序列不能为空")
        
        returns_array = np.array(returns)
        
        # 基础统计
        mean_return = np.mean(returns_array)
        volatility = np.std(returns_array)
        
        # 年化处理（假设日度数据，252个交易日）
        annual_factor = np.sqrt(252)  # 对于日度数据
        annual_mean = mean_return * 252
        annual_vol = volatility * np.sqrt(252)
        
        # 夏普比率
        sharpe_ratio = (annual_mean - self.risk_free_rate) / annual_vol if annual_vol > 0 else 0
        
        # 索提诺比率（只考虑下行风险）
        downside_returns = returns_array[returns_array < 0]
        downside_deviation = np.std(downside_returns) if len(downside_returns) > 0 else 0
        sortino_ratio = (annual_mean - self.risk_free_rate) / (downside_deviation * np.sqrt(252)) if downside_deviation > 0 else 0
        
        # 最大回撤
        cumulative_returns = np.cumprod(1 + returns_array)
        running_max = np.maximum.accumulate(cumulative_returns)
        drawdowns = (cumulative_returns - running_max) / running_max
        max_drawdown = np.min(drawdowns)
        
        # 风险价值（VaR） - 历史模拟法
        var_95 = np.percentile(returns_array, 5)  # 95%置信度，取5%分位数
        
        # 条件风险价值（CVaR）
        cvar_95 = returns_array[returns_array <= var_95].mean() if np.any(returns_array <= var_95) else var_95
        
        return RiskMetrics(
            volatility=volatility,
            sharpe_ratio=sharpe_ratio,
            sortino_ratio=sortino_ratio,
            max_drawdown=max_drawdown,
            var_95=var_95,
            cvar_95=cvar_95
        )
    
    def assess_crypto_risk(self, crypto_returns: List[float], 
                          market_returns: List[float] = None) -> Dict[str, any]:
        """
        加密货币特殊风险评估
        
        Args:
            crypto_returns: 加密货币收益率序列
            market_returns: 市场基准收益率（可选）
        
        Returns:
            加密货币特有风险评估结果
        """
        if not crypto_returns:
            raise ValueError("加密货币收益率序列不能为空")
        
        crypto_returns_array = np.array(crypto_returns)
        
        # 基础风险指标
        base_metrics = self.calculate_portfolio_risk(crypto_returns)
        
        # 加密货币特有指标
        # 1. 极端波动性
        extreme_volatility = self._calculate_extreme_volatility(crypto_returns_array)
        
        # 2. 肥尾分布检验
        tail_risk = self._assess_tail_risk(crypto_returns_array)
        
        # 3. 与市场的相关性（如果有市场数据）
        correlation_with_market = None
        if market_returns is not None and len(market_returns) == len(crypto_returns):
            correlation_with_market = np.corrcoef(crypto_returns_array, np.array(market_returns))[0, 1]
        
        # 4. 杠杆效应（下跌时波动性增加）
        leverage_effect = self._measure_leverage_effect(crypto_returns_array)
        
        return {
            "基础风险指标": base_metrics.to_dict(),
            "加密货币特有风险": {
                "极端波动指数": f"{extreme_volatility:.4f}",
                "肥尾风险等级": tail_risk,
                "与市场相关性": f"{correlation_with_market:.4f}" if correlation_with_market else "N/A",
                "杠杆效应强度": f"{leverage_effect:.4f}",
                "风险等级": self._crypto_risk_classification(base_metrics, extreme_volatility)
            },
            "建议": self._generate_crypto_recommendations(base_metrics, extreme_volatility, tail_risk)
        }
    
    def _calculate_extreme_volatility(self, returns: np.ndarray) -> float:
        """计算极端波动性指数"""
        # 计算收益率超过3个标准差的频率
        std_dev = np.std(returns)
        extreme_count = np.sum(np.abs(returns) > 3 * std_dev)
        extreme_ratio = extreme_count / len(returns)
        
        # 调整因子：加密货币通常有更高极端波动
        return extreme_ratio * 10  # 放大以便观察
    
    def _assess_tail_risk(self, returns: np.ndarray) -> str:
        """评估肥尾风险"""
        # 计算峰度（Kurtosis）
        kurtosis = stats.kurtosis(returns, fisher=False)  # Fisher=False 得到峰度，正态分布为3
        
        if kurtosis > 5:
            return "极高肥尾风险"
        elif kurtosis > 4:
            return "高肥尾风险"
        elif kurtosis > 3.5:
            return "中等肥尾风险"
        else:
            return "接近正态分布"
    
    def _measure_leverage_effect(self, returns: np.ndarray) -> float:
        """测量杠杆效应（下跌时波动性增加）"""
        # 分离正负收益率
        negative_returns = returns[returns < 0]
        positive_returns = returns[returns > 0]
        
        if len(negative_returns) == 0 or len(positive_returns) == 0:
            return 0.0
        
        # 计算正负收益率的波动性比值
        vol_negative = np.std(negative_returns)
        vol_positive = np.std(positive_returns)
        
        # 杠杆效应指数：负收益波动性 / 正收益波动性
        leverage_ratio = vol_negative / vol_positive if vol_positive > 0 else 1.0
        
        return leverage_ratio
    
    def _crypto_risk_classification(self, metrics: RiskMetrics, extreme_vol: float) -> str:
        """加密货币风险等级分类"""
        score = 0
        
        # 波动率评分
        if metrics.volatility > 0.05:
            score += 3
        elif metrics.volatility > 0.03:
            score += 2
        elif metrics.volatility > 0.02:
            score += 1
        
        # 极端波动评分
        if extreme_vol > 0.3:
            score += 3
        elif extreme_vol > 0.2:
            score += 2
        elif extreme_vol > 0.1:
            score += 1
        
        # 最大回撤评分
        if metrics.max_drawdown < -0.4:
            score += 3
        elif metrics.max_drawdown < -0.3:
            score += 2
        elif metrics.max_drawdown < -0.2:
            score += 1
        
        if score >= 7:
            return "极高风险（仅适合高风险承受者）"
        elif score >= 5:
            return "高风险（需谨慎配置）"
        elif score >= 3:
            return "中高风险（适度配置）"
        else:
            return "中等风险"
    
    def _generate_crypto_recommendations(self, metrics: RiskMetrics, 
                                       extreme_vol: float, tail_risk: str) -> List[str]:
        """生成加密货币投资建议"""
        recommendations = []
        
        # 基于波动率的建议
        if metrics.volatility > 0.05:
            recommendations.append("波动率极高，建议仓位控制在总资产的10%以内")
        elif metrics.volatility > 0.03:
            recommendations.append("波动率较高，建议仓位控制在总资产的20%以内")
        
        # 基于极端波动的建议
        if extreme_vol > 0.3:
            recommendations.append("极端波动频繁，建议设置严格止损")
        elif extreme_vol > 0.2:
            recommendations.append("存在极端波动风险，建议分批建仓")
        
        # 基于肥尾风险的建议
        if "高肥尾" in tail_risk or "极高肥尾" in tail_risk:
            recommendations.append("肥尾风险显著，建议避免使用高杠杆")
        
        # 基于最大回撤的建议
        if metrics.max_drawdown < -0.4:
            recommendations.append("历史最大回撤超过40%，需有充分风险准备")
        
        if not recommendations:
            recommendations.append("风险相对可控，可适度配置")
        
        return recommendations
    
    def calculate_allocation_health(self, allocation: Dict[str, float]) -> Dict[str, any]:
        """
        计算资产配置健康度
        
        Args:
            allocation: 资产类别 -> 权重 的字典
        
        Returns:
            配置健康度评估结果
        """
        # 定义健康配置范围
        healthy_ranges = {
            "crypto": (0.0, 0.2),      # 加密货币: 0-20%
            "stock": (0.2, 0.5),       # 股票: 20-50%
            "fund": (0.1, 0.4),        # 基金: 10-40%
            "money_market": (0.1, 0.4), # 货币基金: 10-40%
            "cash": (0.05, 0.2),       # 现金: 5-20%
            "debt": (0.0, 0.3)         # 负债: 0-30%
        }
        
        health_score = 100
        issues = []
        warnings = []
        
        for asset_class, weight in allocation.items():
            if asset_class in healthy_ranges:
                min_weight, max_weight = healthy_ranges[asset_class]
                
                if weight < min_weight:
                    health_score -= 10
                    warnings.append(f"{asset_class}配置不足（当前{weight:.1%}，建议至少{min_weight:.1%}）")
                elif weight > max_weight:
                    health_score -= 20
                    issues.append(f"{asset_class}配置过高（当前{weight:.1%}，建议不超过{max_weight:.1%}）")
        
        # 总体评估
        if health_score >= 90:
            health_status = "优秀"
            overall_comment = "资产配置均衡，风险分散良好"
        elif health_score >= 70:
            health_status = "良好"
            overall_comment = "配置基本合理，有少量优化空间"
        elif health_score >= 50:
            health_status = "一般"
            overall_comment = "存在配置不平衡，建议调整"
        else:
            health_status = "较差"
            overall_comment = "配置失衡，风险集中"
        
        return {
            "健康度分数": health_score,
            "健康状态": health_status,
            "总体评价": overall_comment,
            "需关注问题": issues,
            "优化建议": warnings,
            "推荐调整": self._suggest_allocation_adjustments(allocation, healthy_ranges)
        }
    
    def _suggest_allocation_adjustments(self, allocation: Dict[str, float], 
                                      healthy_ranges: Dict[str, Tuple[float, float]]) -> Dict[str, str]:
        """建议具体调整方案"""
        adjustments = {}
        
        for asset_class, weight in allocation.items():
            if asset_class in healthy_ranges:
                min_weight, max_weight = healthy_ranges[asset_class]
                
                if weight < min_weight:
                    adjustments[asset_class] = f"增加至{min_weight:.1%}-{max_weight:.1%}"
                elif weight > max_weight:
                    adjustments[asset_class] = f"减少至{min_weight:.1%}-{max_weight:.1%}"
                else:
                    adjustments[asset_class] = "保持当前比例"
        
        return adjustments

# 示例使用
def demo():
    """演示风险评估功能"""
    assessor = RiskAssessor(risk_free_rate=0.02)
    
    # 示例1: 生成模拟收益率数据
    np.random.seed(42)
    days = 252  # 一年交易日
    
    # 传统资产收益率（较低波动）
    traditional_returns = np.random.normal(0.0005, 0.015, days)
    
    # 加密货币收益率（较高波动，肥尾）
    crypto_returns = np.random.standard_t(df=3, size=days) * 0.03 + 0.001
    
    print("=== 传统资产风险评估 ===")
    trad_metrics = assessor.calculate_portfolio_risk(traditional_returns)
    print("风险指标:")
    for key, value in trad_metrics.to_dict().items():
        print(f"  {key}: {value}")
    
    print("\n=== 加密货币特殊风险评估 ===")
    crypto_risk = assessor.assess_crypto_risk(crypto_returns, traditional_returns)
    
    print("基础风险指标:")
    for key, value in crypto_risk["基础风险指标"].items():
        print(f"  {key}: {value}")
    
    print("\n加密货币特有风险:")
    for key, value in crypto_risk["加密货币特有风险"].items():
        print(f"  {key}: {value}")
    
    print("\n投资建议:")
    for advice in crypto_risk["建议"]:
        print(f"  • {advice}")
    
    print("\n=== 资产配置健康度评估 ===")
    sample_allocation = {
        "crypto": 0.25,      # 25%加密货币
        "stock": 0.35,       # 35%股票
        "fund": 0.15,        # 15%基金
        "money_market": 0.2, # 20%货币基金
        "cash": 0.05         # 5%现金
    }
    
    allocation_health = assessor.calculate_allocation_health(sample_allocation)
    
    print(f"健康度分数: {allocation_health['健康度分数']}")
    print(f"健康状态: {allocation_health['健康状态']}")
    print(f"总体评价: {allocation_health['总体评价']}")
    
    if allocation_health["需关注问题"]:
        print("\n需关注问题:")
        for issue in allocation_health["需关注问题"]:
            print(f"  ⚠️ {issue}")
    
    if allocation_health["优化建议"]:
        print("\n优化建议:")
        for suggestion in allocation_health["优化建议"]:
            print(f"  💡 {suggestion}")
    
    print("\n推荐调整方案:")
    for asset, adjustment in allocation_health["推荐调整"].items():
        print(f"  {asset}: {adjustment}")

if __name__ == "__main__":
    demo()