#!/usr/bin/env python3
"""
个人资产经理 Skill for Hermes
核心模块：资产分析、风险评估、投资建议
"""

import json
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass, field
import yfinance as yf
import requests
from enum import Enum

class AssetType(Enum):
    """资产类型枚举"""
    STOCK = "stock"           # 股票
    FUND = "fund"             # 基金  
    CRYPTO = "crypto"         # 加密货币
    MONEY_MARKET = "money_market"  # 余额宝/货币基金
    CASH = "cash"             # 现金
    DEPOSIT = "deposit"       # 银行存款
    DEBT = "debt"             # 负债

class RiskLevel(Enum):
    """风险等级"""
    VERY_LOW = 1      # 极低风险（如余额宝）
    LOW = 2           # 低风险
    MEDIUM = 3        # 中等风险
    HIGH = 4          # 高风险
    VERY_HIGH = 5     # 极高风险（如加密货币）

@dataclass
class Asset:
    """资产类"""
    name: str
    asset_type: AssetType
    amount: float          # 当前金额
    purchase_price: Optional[float] = None  # 买入价格
    purchase_date: Optional[datetime] = None  # 买入日期
    current_price: Optional[float] = None  # 当前价格（如果可获取）
    weight: float = 0.0   # 资产配比权重
    
    def calculate_return(self) -> float:
        """计算收益率（如果知道买入价和当前价）"""
        if self.purchase_price and self.current_price and self.purchase_price > 0:
            return (self.current_price - self.purchase_price) / self.purchase_price
        return 0.0

@dataclass
class Portfolio:
    """投资组合"""
    user_id: str
    assets: List[Asset] = field(default_factory=list)
    total_value: float = 0.0
    last_update: datetime = field(default_factory=datetime.now)
    risk_profile: Dict[str, float] = field(default_factory=dict)  # 风险指标
    
    def update_total_value(self):
        """更新总资产价值"""
        self.total_value = sum(asset.amount for asset in self.assets)
        
    def calculate_weights(self):
        """计算各资产权重"""
        if self.total_value == 0:
            self.update_total_value()
        
        for asset in self.assets:
            if self.total_value > 0:
                asset.weight = asset.amount / self.total_value
    
    def get_asset_allocation(self) -> Dict[AssetType, float]:
        """获取资产类别分配"""
        allocation = {asset_type: 0.0 for asset_type in AssetType}
        
        for asset in self.assets:
            allocation[asset.asset_type] += asset.weight
        
        return allocation

class AssetManager:
    """个人资产经理核心类"""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.portfolio = Portfolio(user_id)
        self.transaction_history = []
        self.risk_questionnaire_results = {}
        self.market_data_cache = {}
        
    def add_asset_from_nlp(self, text: str) -> bool:
        """
        从自然语言输入添加资产
        示例输入："我持有10000元余额宝，5000元比特币，30000元沪深300基金"
        """
        # TODO: 实现NLP解析
        # 这里先返回一个简单实现
        print(f"从NLP解析资产: {text}")
        return True
    
    def calculate_monthly_performance(self) -> Dict[str, float]:
        """计算月度绩效指标"""
        if not self.portfolio.assets:
            return {}
            
        # 计算总收益
        total_return = sum(
            asset.amount * asset.calculate_return() 
            for asset in self.portfolio.assets
        ) / self.portfolio.total_value if self.portfolio.total_value > 0 else 0
        
        # 计算波动率（简化版）
        returns = [asset.calculate_return() for asset in self.portfolio.assets]
        volatility = np.std(returns) if returns else 0
        
        # 计算夏普比率（简化版，假设无风险利率为2%）
        risk_free_rate = 0.02
        sharpe_ratio = (total_return - risk_free_rate) / volatility if volatility > 0 else 0
        
        return {
            "total_return": total_return,
            "annualized_return": (1 + total_return) ** 12 - 1,
            "volatility": volatility,
            "sharpe_ratio": sharpe_ratio,
            "portfolio_value": self.portfolio.total_value
        }
    
    def assess_risk(self) -> Dict[str, any]:
        """风险评估"""
        allocation = self.portfolio.get_asset_allocation()
        
        # 风险评分（基于资产类型权重）
        risk_score = 0
        risk_weights = {
            AssetType.CRYPTO: 5.0,
            AssetType.STOCK: 3.0,
            AssetType.FUND: 2.5,
            AssetType.MONEY_MARKET: 1.0,
            AssetType.CASH: 1.0,
            AssetType.DEPOSIT: 1.0,
        }
        
        for asset_type, weight in allocation.items():
            risk_score += weight * risk_weights.get(asset_type, 1.0)
        
        # 风险等级判定
        if risk_score < 1.5:
            risk_level = "极低风险"
        elif risk_score < 2.5:
            risk_level = "低风险"
        elif risk_score < 3.5:
            risk_level = "中等风险"
        elif risk_score < 4.5:
            risk_level = "高风险"
        else:
            risk_level = "极高风险"
        
        # 配比健康度评估
        crypto_weight = allocation.get(AssetType.CRYPTO, 0)
        stock_weight = allocation.get(AssetType.STOCK, 0)
        
        allocation_health = "健康"
        if crypto_weight > 0.3:
            allocation_health = "风险过高（加密货币占比过大）"
        elif crypto_weight > 0.2:
            allocation_health = "需警惕（加密货币占比较高）"
        elif (crypto_weight + stock_weight) > 0.7:
            allocation_health = "偏激进（权益类资产占比高）"
        
        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "allocation_health": allocation_health,
            "detailed_allocation": {k.value: v for k, v in allocation.items()}
        }
    
    def get_investment_advice(self) -> Dict[str, str]:
        """获取投资建议"""
        risk_assessment = self.assess_risk()
        performance = self.calculate_monthly_performance()
        
        advice = {}
        
        # 基于风险等级的建议
        if risk_assessment["risk_level"] in ["极高风险", "高风险"]:
            advice["risk_adjustment"] = "建议降低高风险资产（加密货币、个股）占比至20%以下"
            advice["suggestion"] = "增加稳健资产（货币基金、债券基金）配置"
        elif risk_assessment["risk_level"] == "中等风险":
            advice["risk_adjustment"] = "当前风险水平适中，可维持现有配置"
            advice["suggestion"] = "关注资产再平衡，避免单一资产类别过度集中"
        else:
            advice["risk_adjustment"] = "风险水平较低，可适度增加权益类资产配置"
            advice["suggestion"] = "建议逐步增加股票/基金配置至30%-40%"
        
        # 基于收益目标的建议
        annual_return = performance.get("annualized_return", 0)
        if annual_return < 0.1:
            advice["return_target"] = "当前配置难以达到10%年化目标"
            advice["action"] = "建议提高权益类资产占比，或考虑更高收益产品"
        elif annual_return < 0.2:
            advice["return_target"] = "接近20%年化目标，需优化配置"
            advice["action"] = "关注高成长性资产，控制回撤风险"
        else:
            advice["return_target"] = "超额完成收益目标，注意风险控制"
            advice["action"] = "可锁定部分收益，分散投资"
        
        return advice
    
    def check_abnormal_volatility(self) -> Optional[Dict[str, any]]:
        """检查异常波动"""
        # TODO: 实现异常波动检测
        # 需要历史价格数据
        return None
    
    def generate_monthly_report(self) -> Dict[str, any]:
        """生成月度报告"""
        return {
            "portfolio_summary": {
                "total_value": self.portfolio.total_value,
                "asset_count": len(self.portfolio.assets),
                "last_updated": self.portfolio.last_update.isoformat()
            },
            "performance": self.calculate_monthly_performance(),
            "risk_assessment": self.assess_risk(),
            "investment_advice": self.get_investment_advice(),
            "next_month_target": self._calculate_next_month_target(),
            "health_check": self._check_portfolio_health()
        }
    
    def _calculate_next_month_target(self) -> Dict[str, float]:
        """计算下月目标"""
        # 基于年化20%目标计算月度目标
        monthly_target = 1.2 ** (1/12) - 1  # 约1.53%
        
        return {
            "monthly_return_target": monthly_target,
            "required_increase": self.portfolio.total_value * monthly_target,
            "suggested_adjustments": {
                "crypto_max": 0.2,  # 加密货币不超过20%
                "equity_min": 0.3,  # 权益类资产至少30%
                "stable_assets": 0.5  # 稳健资产保持50%
            }
        }
    
    def _check_portfolio_health(self) -> Dict[str, str]:
        """检查投资组合健康状况"""
        allocation = self.portfolio.get_asset_allocation()
        
        checks = []
        
        # 检查1: 加密货币占比
        crypto_weight = allocation.get(AssetType.CRYPTO, 0)
        if crypto_weight > 0.3:
            checks.append("⚠️ 加密货币占比过高（>30%），风险集中")
        elif crypto_weight > 0.2:
            checks.append("⚠️ 加密货币占比较高（>20%），注意波动风险")
        
        # 检查2: 稳健资产占比
        stable_assets = sum([
            allocation.get(AssetType.MONEY_MARKET, 0),
            allocation.get(AssetType.CASH, 0),
            allocation.get(AssetType.DEPOSIT, 0)
        ])
        if stable_assets < 0.3:
            checks.append("⚠️ 稳健资产不足（<30%），流动性风险")
        
        # 检查3: 单一资产过度集中
        max_asset_weight = max(allocation.values())
        if max_asset_weight > 0.4:
            checks.append("⚠️ 单一资产类别过度集中（>40%），分散不足")
        
        return {
            "checks": checks,
            "overall_health": "良好" if not checks else "需要关注"
        }

class MarketDataCollector:
    """市场数据收集器"""
    
    @staticmethod
    def get_stock_price(symbol: str) -> Optional[float]:
        """获取股票价格"""
        try:
            stock = yf.Ticker(symbol)
            data = stock.history(period="1d")
            if not data.empty:
                return float(data['Close'].iloc[-1])
        except:
            return None
    
    @staticmethod
    def get_crypto_price(symbol: str) -> Optional[float]:
        """获取加密货币价格"""
        try:
            # 使用CoinGecko API
            url = f"https://api.coingecko.com/api/v3/simple/price?ids={symbol.lower()}&vs_currencies=cny"
            response = requests.get(url)
            data = response.json()
            return data.get(symbol.lower(), {}).get("cny")
        except:
            return None
    
    @staticmethod
    def get_fund_nav(code: str) -> Optional[float]:
        """获取基金净值"""
        # TODO: 实现基金净值获取
        return None

# 示例使用
def main():
    """示例运行"""
    manager = AssetManager("user_001")
    
    # 示例资产
    manager.portfolio.assets = [
        Asset("余额宝", AssetType.MONEY_MARKET, 60000, weight=0.6),
        Asset("比特币", AssetType.CRYPTO, 10000, weight=0.1),
        Asset("沪深300基金", AssetType.FUND, 20000, weight=0.2),
        Asset("现金", AssetType.CASH, 10000, weight=0.1)
    ]
    
    manager.portfolio.update_total_value()
    manager.portfolio.calculate_weights()
    
    print("=== 资产经理月度报告 ===")
    report = manager.generate_monthly_report()
    
    print(f"总资产: {report['portfolio_summary']['total_value']:,.2f}元")
    print(f"资产数量: {report['portfolio_summary']['asset_count']}")
    
    print(f"\n📊 绩效表现:")
    for key, value in report['performance'].items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
    
    print(f"\n⚠️ 风险评估:")
    print(f"  风险等级: {report['risk_assessment']['risk_level']}")
    print(f"  配比健康度: {report['risk_assessment']['allocation_health']}")
    
    print(f"\n💡 投资建议:")
    for key, value in report['investment_advice'].items():
        print(f"  {key}: {value}")
    
    print(f"\n🎯 下月目标:")
    for key, value in report['next_month_target'].items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        elif isinstance(value, dict):
            print(f"  {key}:")
            for k, v in value.items():
                print(f"    {k}: {v}")

if __name__ == "__main__":
    main()