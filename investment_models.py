#!/usr/bin/env python3
"""
投资模型模块
包含长期模型和现代模型，用于资产配置优化
"""

import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
import cvxpy as cp
from scipy.optimize import minimize

@dataclass
class ModelResult:
    """模型结果"""
    optimal_weights: Dict[str, float]
    expected_return: float
    expected_risk: float
    sharpe_ratio: float
    model_name: str
    assumptions: Dict[str, any]
    
    def to_dict(self):
        return {
            "模型名称": self.model_name,
            "预期年化收益": f"{self.expected_return:.2%}",
            "预期风险（波动率）": f"{self.expected_risk:.2%}",
            "夏普比率": f"{self.sharpe_ratio:.4f}",
            "最优配置": {k: f"{v:.1%}" for k, v in self.optimal_weights.items()},
            "模型假设": self.assumptions
        }

class InvestmentModels:
    """投资模型集合"""
    
    def __init__(self, risk_free_rate: float = 0.02):
        self.risk_free_rate = risk_free_rate
    
    def markowitz_mean_variance(self, returns: pd.DataFrame, 
                               target_return: Optional[float] = None) -> ModelResult:
        """
        马科维茨均值-方差模型（长期模型）
        
        Args:
            returns: 资产收益率DataFrame，列为资产，行为时间
            target_return: 目标收益率（如果为None，则优化夏普比率）
        
        Returns:
            ModelResult对象
        """
        n_assets = returns.shape[1]
        asset_names = returns.columns.tolist()
        
        # 计算预期收益和协方差矩阵
        expected_returns = returns.mean().values
        cov_matrix = returns.cov().values
        
        # 定义变量：资产权重
        weights = cp.Variable(n_assets)
        
        # 约束条件
        constraints = [
            cp.sum(weights) == 1,  # 权重和为1
            weights >= 0           # 不允许卖空（对于普通投资者）
        ]
        
        # 如果有目标收益率约束
        if target_return is not None:
            constraints.append(expected_returns @ weights >= target_return)
        
        # 目标函数：最小化风险（方差）
        portfolio_variance = cp.quad_form(weights, cov_matrix)
        
        if target_return is None:
            # 最大化夏普比率
            portfolio_return = expected_returns @ weights
            objective = cp.Maximize((portfolio_return - self.risk_free_rate) / cp.sqrt(portfolio_variance))
        else:
            # 最小化风险
            objective = cp.Minimize(portfolio_variance)
        
        # 求解
        problem = cp.Problem(objective, constraints)
        problem.solve()
        
        if problem.status not in ["optimal", "optimal_inaccurate"]:
            raise ValueError(f"优化问题求解失败: {problem.status}")
        
        # 计算最优配置下的收益和风险
        optimal_weights = {asset_names[i]: float(weights.value[i]) for i in range(n_assets)}
        expected_return = float(expected_returns @ weights.value)
        expected_risk = float(np.sqrt(weights.value.T @ cov_matrix @ weights.value))
        sharpe_ratio = (expected_return - self.risk_free_rate) / expected_risk if expected_risk > 0 else 0
        
        return ModelResult(
            optimal_weights=optimal_weights,
            expected_return=expected_return,
            expected_risk=expected_risk,
            sharpe_ratio=sharpe_ratio,
            model_name="马科维茨均值-方差模型",
            assumptions={
                "允许卖空": False,
                "预期收益估计": "历史平均值",
                "风险度量": "方差",
                "适用性": "长期资产配置"
            }
        )
    
    def risk_parity(self, returns: pd.DataFrame) -> ModelResult:
        """
        风险平价模型（现代模型）
        让每个资产对组合风险的贡献相等
        
        Args:
            returns: 资产收益率DataFrame
        
        Returns:
            ModelResult对象
        """
        n_assets = returns.shape[1]
        asset_names = returns.columns.tolist()
        
        # 计算协方差矩阵
        cov_matrix = returns.cov().values
        
        # 定义风险贡献函数
        def risk_contribution(weights):
            portfolio_risk = np.sqrt(weights.T @ cov_matrix @ weights)
            marginal_risk = cov_matrix @ weights / portfolio_risk
            risk_contributions = weights * marginal_risk
            return risk_contributions
        
        # 目标：风险贡献的方差最小化
        def objective(weights):
            rc = risk_contribution(weights)
            target_rc = np.ones(n_assets) / n_assets  # 平均风险贡献
            return np.sum((rc - target_rc) ** 2)
        
        # 约束条件
        constraints = [
            {'type': 'eq', 'fun': lambda w: np.sum(w) - 1},  # 权重和为1
            {'type': 'ineq', 'fun': lambda w: w}             # 非负权重
        ]
        
        # 初始权重：等权重
        initial_weights = np.ones(n_assets) / n_assets
        
        # 优化
        result = minimize(
            objective,
            initial_weights,
            constraints=constraints,
            bounds=[(0, 1) for _ in range(n_assets)]
        )
        
        if not result.success:
            raise ValueError(f"风险平价优化失败: {result.message}")
        
        optimal_weights = result.x
        optimal_weights_dict = {asset_names[i]: float(optimal_weights[i]) for i in range(n_assets)}
        
        # 计算预期收益和风险
        expected_returns = returns.mean().values
        expected_return = float(expected_returns @ optimal_weights)
        expected_risk = float(np.sqrt(optimal_weights.T @ cov_matrix @ optimal_weights))
        sharpe_ratio = (expected_return - self.risk_free_rate) / expected_risk if expected_risk > 0 else 0
        
        # 计算实际风险贡献
        final_rc = risk_contribution(optimal_weights)
        rc_std = np.std(final_rc)  # 风险贡献的标准差
        
        return ModelResult(
            optimal_weights=optimal_weights_dict,
            expected_return=expected_return,
            expected_risk=expected_risk,
            sharpe_ratio=sharpe_ratio,
            model_name="风险平价模型",
            assumptions={
                "允许卖空": False,
                "风险贡献均衡": True,
                "风险贡献标准差": f"{rc_std:.6f}",
                "适用性": "稳健配置，适合风险厌恶型投资者"
            }
        )
    
    def black_litterman(self, returns: pd.DataFrame, 
                       views: Dict[str, Tuple[float, str]], 
                       tau: float = 0.025) -> ModelResult:
        """
        Black-Litterman模型（结合市场均衡和个人观点）
        
        Args:
            returns: 资产收益率DataFrame
            views: 观点字典 {资产名: (预期超额收益, 置信度)}
                置信度：'low', 'medium', 'high'
            tau: 不确定性参数
        
        Returns:
            ModelResult对象
        """
        n_assets = returns.shape[1]
        asset_names = returns.columns.tolist()
        
        # 1. 计算市场均衡权重（使用风险平价作为基准）
        market_model = self.risk_parity(returns)
        market_weights = np.array([market_model.optimal_weights.get(name, 0) for name in asset_names])
        
        # 2. 计算协方差矩阵
        cov_matrix = returns.cov().values
        
        # 3. 隐含均衡收益率
        risk_aversion = 3.0  # 风险厌恶系数
        implied_returns = risk_aversion * cov_matrix @ market_weights
        
        # 4. 构建观点矩阵
        view_assets = list(views.keys())
        view_indices = [asset_names.index(asset) for asset in view_assets if asset in asset_names]
        
        if not view_indices:
            # 没有有效观点，返回市场均衡
            return market_model
        
        # 观点矩阵 P：每行代表一个观点
        P = np.zeros((len(view_indices), n_assets))
        for i, idx in enumerate(view_indices):
            P[i, idx] = 1
        
        # 观点向量 Q
        Q = np.array([views[asset][0] for asset in view_assets if asset in asset_names])
        
        # 观点置信度矩阵 Omega
        confidence_map = {'low': 0.1, 'medium': 0.05, 'high': 0.01}
        confidences = np.array([confidence_map.get(views[asset][1], 0.05) 
                               for asset in view_assets if asset in asset_names])
        Omega = np.diag(confidences)
        
        # 5. Black-Litterman公式
        # 后验收益率 = 隐含收益率 + tau * Σ * P' * (tau * P * Σ * P' + Omega)^{-1} * (Q - P * 隐含收益率)
        term1 = tau * cov_matrix @ P.T
        term2 = np.linalg.inv(tau * P @ cov_matrix @ P.T + Omega)
        term3 = Q - P @ implied_returns
        
        posterior_returns = implied_returns + term1 @ term2 @ term3
        
        # 6. 后验协方差矩阵
        M = np.linalg.inv(np.linalg.inv(tau * cov_matrix) + P.T @ np.linalg.inv(Omega) @ P)
        posterior_cov = cov_matrix + M
        
        # 7. 使用后验参数进行均值-方差优化
        # 重新包装数据
        posterior_df = pd.DataFrame(
            np.random.multivariate_normal(posterior_returns, posterior_cov, size=1000),
            columns=asset_names
        )
        
        # 使用马科维茨模型优化
        return self.markowitz_mean_variance(posterior_df)
    
    def reinforcement_portfolio(self, returns: pd.DataFrame, 
                              learning_rate: float = 0.01,
                              episodes: int = 1000) -> ModelResult:
        """
        强化学习投资组合模型（现代自适应模型）
        使用简单的策略梯度方法
        
        Args:
            returns: 资产收益率DataFrame
            learning_rate: 学习率
            episodes: 训练轮数
        
        Returns:
            ModelResult对象
        """
        n_assets = returns.shape[1]
        asset_names = returns.columns.tolist()
        
        # 转换为numpy数组
        returns_array = returns.values
        
        # 初始化权重（softmax参数）
        theta = np.random.randn(n_assets)
        
        def softmax(x):
            exp_x = np.exp(x - np.max(x))
            return exp_x / exp_x.sum()
        
        # 策略梯度训练
        for episode in range(episodes):
            # 计算当前权重
            weights = softmax(theta)
            
            # 模拟一个时期的表现
            period_return = returns_array[np.random.randint(len(returns_array))]
            portfolio_return = weights @ period_return
            
            # 计算梯度（简单版本：追求高收益）
            gradient = period_return * portfolio_return
            
            # 更新参数
            theta += learning_rate * gradient
            
            # 确保参数不会过大
            theta = np.clip(theta, -10, 10)
        
        # 最终权重
        optimal_weights = softmax(theta)
        optimal_weights_dict = {asset_names[i]: float(optimal_weights[i]) for i in range(n_assets)}
        
        # 计算预期收益和风险
        expected_returns = returns.mean().values
        expected_return = float(expected_returns @ optimal_weights)
        expected_risk = float(np.sqrt(optimal_weights.T @ returns.cov().values @ optimal_weights))
        sharpe_ratio = (expected_return - self.risk_free_rate) / expected_risk if expected_risk > 0 else 0
        
        return ModelResult(
            optimal_weights=optimal_weights_dict,
            expected_return=expected_return,
            expected_risk=expected_risk,
            sharpe_ratio=sharpe_ratio,
            model_name="强化学习投资组合模型",
            assumptions={
                "允许卖空": False,
                "学习算法": "策略梯度",
                "训练轮数": episodes,
                "学习率": learning_rate,
                "适用性": "自适应市场变化，适合动态调整"
            }
        )
    
    def crypto_adjusted_model(self, returns: pd.DataFrame, 
                             crypto_assets: List[str]) -> ModelResult:
        """
        加密货币调整模型
        对加密货币资产进行特殊处理
        
        Args:
            returns: 资产收益率DataFrame
            crypto_assets: 加密货币资产名称列表
        
        Returns:
            ModelResult对象
        """
        # 分离加密货币和传统资产
        trad_assets = [col for col in returns.columns if col not in crypto_assets]
        
        if not trad_assets:
            # 只有加密货币，使用风险平价但限制单个加密货币权重
            model_result = self.risk_parity(returns)
            
            # 对加密货币权重进行限制（不超过20%）
            adjusted_weights = {}
            for asset, weight in model_result.optimal_weights.items():
                if asset in crypto_assets:
                    adjusted_weights[asset] = min(weight, 0.2)
                else:
                    adjusted_weights[asset] = weight
            
            # 重新归一化
            total_weight = sum(adjusted_weights.values())
            adjusted_weights = {k: v/total_weight for k, v in adjusted_weights.items()}
            
            # 重新计算收益风险
            weights_array = np.array([adjusted_weights.get(col, 0) for col in returns.columns])
            expected_returns = returns.mean().values
            expected_return = float(expected_returns @ weights_array)
            expected_risk = float(np.sqrt(weights_array.T @ returns.cov().values @ weights_array))
            sharpe_ratio = (expected_return - self.risk_free_rate) / expected_risk if expected_risk > 0 else 0
            
            return ModelResult(
                optimal_weights=adjusted_weights,
                expected_return=expected_return,
                expected_risk=expected_risk,
                sharpe_ratio=sharpe_ratio,
                model_name="加密货币限制模型",
                assumptions={
                    "加密货币最大权重": "20%",
                    "调整原因": "控制极端风险",
                    "适用性": "含有加密货币的投资组合"
                }
            )
        else:
            # 分层配置：先配置传统资产，再分配加密货币额度
            trad_returns = returns[trad_assets]
            
            # 传统资产使用风险平价
            trad_result = self.risk_parity(trad_returns)
            
            # 为加密货币分配固定比例（如20%）
            crypto_allocation = 0.2
            trad_allocation = 1 - crypto_allocation
            
            # 调整传统资产权重
            adjusted_weights = {}
            for asset, weight in trad_result.optimal_weights.items():
                adjusted_weights[asset] = weight * trad_allocation
            
            # 加密货币等权重分配
            crypto_weight = crypto_allocation / len(crypto_assets)
            for crypto in crypto_assets:
                adjusted_weights[crypto] = crypto_weight
            
            # 计算整体收益风险
            weights_array = np.array([adjusted_weights.get(col, 0) for col in returns.columns])
            expected_returns = returns.mean().values
            expected_return = float(expected_returns @ weights_array)
            expected_risk = float(np.sqrt(weights_array.T @ returns.cov().values @ weights_array))
            sharpe_ratio = (expected_return - self.risk_free_rate) / expected_risk if expected_risk > 0 else 0
            
            return ModelResult(
                optimal_weights=adjusted_weights,
                expected_return=expected_return,
                expected_risk=expected_risk,
                sharpe_ratio=sharpe_ratio,
                model_name="加密货币分层模型",
                assumptions={
                    "加密货币总占比": f"{crypto_allocation:.0%}",
                    "传统资产配置模型": "风险平价",
                    "加密货币分配": "等权重",
                    "适用性": "混合型投资组合"
                }
            )

# 示例使用
def demo():
    """演示投资模型功能"""
    # 生成示例数据
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', periods=252, freq='B')  # 一年交易日
    n_assets = 5
    
    # 创建不同特性的资产
    asset_names = ['股票A', '股票B', '沪深300基金', '比特币', '以太坊']
    
    # 收益率数据
    returns_data = pd.DataFrame({
        '股票A': np.random.normal(0.0008, 0.02, 252),
        '股票B': np.random.normal(0.0006, 0.018, 252),
        '沪深300基金': np.random.normal(0.0004, 0.015, 252),
        '比特币': np.random.standard_t(df=3, size=252) * 0.03,
        '以太坊': np.random.standard_t(df=3, size=252) * 0.035
    }, index=dates)
    
    models = InvestmentModels(risk_free_rate=0.02)
    
    print("=== 马科维茨均值-方差模型（长期模型）===")
    markowitz_result = models.markowitz_mean_variance(returns_data)
    result_dict = markowitz_result.to_dict()
    print(f"模型名称: {result_dict['模型名称']}")
    print(f"预期年化收益: {result_dict['预期年化收益']}")
    print(f"预期风险: {result_dict['预期风险（波动率）']}")
    print(f"夏普比率: {result_dict['夏普比率']}")
    print("最优配置:")
    for asset, weight in result_dict['最优配置'].items():
        print(f"  {asset}: {weight}")
    
    print("\n=== 风险平价模型（现代模型）===")
    rp_result = models.risk_parity(returns_data)
    rp_dict = rp_result.to_dict()
    print(f"模型名称: {rp_dict['模型名称']}")
    print(f"预期年化收益: {rp_dict['预期年化收益']}")
    print(f"预期风险: {rp_dict['预期风险（波动率）']}")
    print("最优配置:")
    for asset, weight in rp_dict['最优配置'].items():
        print(f"  {asset}: {weight}")
    
    print("\n=== Black-Litterman模型（结合观点）===")
    # 定义个人观点
    views = {
        '比特币': (0.0015, 'medium'),  # 比特币预期日收益0.15%，中等置信度
        '沪深300基金': (0.0002, 'low')  # 基金预期日收益0.02%，低置信度
    }
    
    try:
        bl_result = models.black_litterman(returns_data, views)
        bl_dict = bl_result.to_dict()
        print(f"模型名称: {bl_dict['模型名称']}")
        print(f"预期年化收益: {bl_dict['预期年化收益']}")
        print(f"预期风险: {bl_dict['预期风险（波动率）']}")
        print("最优配置:")
        for asset, weight in bl_dict['最优配置'].items():
            print(f"  {asset}: {weight}")
    except Exception as e:
        print(f"Black-Litterman模型求解失败: {e}")
    
    print("\n=== 强化学习模型（自适应）===")
    rl_result = models.reinforcement_portfolio(returns_data, episodes=500)
    rl_dict = rl_result.to_dict()
    print(f"模型名称: {rl_dict['模型名称']}")
    print(f"预期年化收益: {rl_dict['预期年化收益']}")
    print(f"预期风险: {rl_dict['预期风险（波动率）']}")
    print("最优配置:")
    for asset, weight in rl_dict['最优配置'].items():
        print(f"  {asset}: {weight}")
    
    print("\n=== 加密货币调整模型 ===")
    crypto_assets = ['比特币', '以太坊']
    crypto_result = models.crypto_adjusted_model(returns_data, crypto_assets)
    crypto_dict = crypto_result.to_dict()
    print(f"模型名称: {crypto_dict['模型名称']}")
    print(f"预期年化收益: {crypto_dict['预期年化收益']}")
    print(f"预期风险: {crypto_dict['预期风险（波动率）']}")
    print("最优配置:")
    for asset, weight in crypto_dict['最优配置'].items():
        print(f"  {asset}: {weight}")
    
    print("\n=== 模型比较 ===")
    print(f"{'模型':<25} {'预期收益':<12} {'风险':<12} {'夏普比率':<12}")
    print("-" * 65)
    
    all_results = [
        ("马科维茨", markowitz_result),
        ("风险平价", rp_result),
        ("强化学习", rl_result),
        ("加密货币调整", crypto_result)
    ]
    
    for name, result in all_results:
        print(f"{name:<25} {result.expected_return:>11.2%} "
              f"{result.expected_risk:>11.2%} {result.sharpe_ratio:>11.4f}")

if __name__ == "__main__":
    demo()