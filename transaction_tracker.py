#!/usr/bin/env python3
"""
交易追踪与事件记录模块
记录交易事件，判断决策正确性，收集相关新闻
"""

import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
import requests

@dataclass
class Transaction:
    """交易记录"""
    id: str
    asset_name: str
    asset_type: str
    transaction_type: str  # buy/sell
    amount: float
    price: float
    timestamp: datetime
    reason: str  # 交易原因
    expected_outcome: Optional[str] = None  # 预期结果
    
    def to_dict(self):
        return {
            "id": self.id,
            "asset_name": self.asset_name,
            "asset_type": self.asset_type,
            "transaction_type": self.transaction_type,
            "amount": self.amount,
            "price": self.price,
            "timestamp": self.timestamp.isoformat(),
            "reason": self.reason,
            "expected_outcome": self.expected_outcome
        }

@dataclass
class MarketEvent:
    """市场事件"""
    id: str
    event_type: str  # earnings, news, regulation, market_move
    asset_name: str
    event_date: datetime
    description: str
    impact_level: str  # high/medium/low
    source: str
    relevance_score: float = 0.0  # 与用户投资的相关性评分

class TransactionTracker:
    """交易追踪器"""
    
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.transactions: List[Transaction] = []
        self.market_events: List[MarketEvent] = []
        self.decision_judgments: Dict[str, str] = {}  # transaction_id -> judgment
        
    def add_transaction(self, transaction: Transaction):
        """添加交易记录"""
        self.transactions.append(transaction)
        print(f"记录交易: {transaction.asset_name} {transaction.transaction_type} {transaction.amount}")
        
        # 自动收集相关新闻事件
        self.collect_related_news(transaction)
        
    def collect_related_news(self, transaction: Transaction):
        """
        收集与交易相关的新闻事件
        覆盖从本笔交易开始到下一笔交易结束的整个期间
        """
        print(f"收集 {transaction.asset_name} 相关新闻事件...")
        
        # 设置时间范围
        start_date = transaction.timestamp
        end_date = start_date + timedelta(days=30)  # 默认1个月，或到下一笔交易
        
        # 查找同一资产的下一笔交易
        next_transaction = self.find_next_transaction(transaction.asset_name, start_date)
        if next_transaction:
            end_date = next_transaction.timestamp
        
        # TODO: 实现新闻API调用
        # 示例：收集金融新闻
        news_events = self._fetch_financial_news(
            asset_name=transaction.asset_name,
            start_date=start_date,
            end_date=end_date
        )
        
        for news in news_events:
            self.market_events.append(news)
            print(f"  → 记录市场事件: {news.description[:50]}...")
    
    def find_next_transaction(self, asset_name: str, after_date: datetime) -> Optional[Transaction]:
        """查找同一资产的下一次交易"""
        for transaction in sorted(self.transactions, key=lambda x: x.timestamp):
            if transaction.asset_name == asset_name and transaction.timestamp > after_date:
                return transaction
        return None
    
    def evaluate_decision(self, transaction_id: str, current_price: float) -> Dict[str, Any]:
        """评估交易决策的正确性"""
        transaction = next((t for t in self.transactions if t.id == transaction_id), None)
        if not transaction:
            return {"error": "交易记录不存在"}
        
        # 计算盈亏
        price_change = current_price - transaction.price
        percent_change = price_change / transaction.price if transaction.price > 0 else 0
        
        # 获取相关事件
        related_events = self.get_related_events(transaction)
        
        # 判断决策质量
        judgment = self._make_judgment(transaction, percent_change, related_events)
        
        result = {
            "transaction_id": transaction_id,
            "asset_name": transaction.asset_name,
            "transaction_type": transaction.transaction_type,
            "entry_price": transaction.price,
            "current_price": current_price,
            "price_change": price_change,
            "percent_change": percent_change,
            "judgment": judgment,
            "related_events": [e.description for e in related_events[:3]],  # 显示前3个相关事件
            "timing_analysis": self._analyze_timing(transaction, related_events)
        }
        
        self.decision_judgments[transaction_id] = judgment
        return result
    
    def _make_judgment(self, transaction: Transaction, percent_change: float, 
                      related_events: List[MarketEvent]) -> str:
        """基于事件和价格变动做出判断"""
        
        # 分析事件对价格的影响
        positive_events = sum(1 for e in related_events if e.impact_level in ["high", "medium"])
        negative_events = sum(1 for e in related_events if "risk" in e.description.lower() or "drop" in e.description.lower())
        
        if transaction.transaction_type == "buy":
            if percent_change > 0.05:  # 上涨5%以上
                if positive_events > negative_events:
                    return "优秀决策：买入时机合适，有积极事件支撑"
                else:
                    return "良好决策：价格上涨但缺乏事件支撑"
            elif percent_change < -0.05:  # 下跌5%以上
                if negative_events > 0:
                    return "风险决策：买入后遇负面事件导致下跌"
                else:
                    return "不佳决策：买入后下跌但无明显负面事件"
            else:
                return "中性决策：价格波动不大"
        
        elif transaction.transaction_type == "sell":
            if percent_change < 0:  # 卖出后价格下跌
                if negative_events > 0:
                    return "优秀决策：及时卖出规避风险"
                else:
                    return "良好决策：卖出时机合适"
            else:  # 卖出后价格上涨
                if positive_events > 0:
                    return "错失机会：卖出后有利好事件"
                else:
                    return "中性决策：卖出后价格上涨但无明确利好"
        
        return "待评估"
    
    def _analyze_timing(self, transaction: Transaction, related_events: List[MarketEvent]) -> Dict[str, Any]:
        """分析交易时机"""
        timing_score = 50  # 基础分50分
        
        # 检查交易前后的事件分布
        before_events = [e for e in related_events if e.event_date < transaction.timestamp]
        after_events = [e for e in related_events if e.event_date > transaction.timestamp]
        
        # 买在利空前？卖在利好前？
        if transaction.transaction_type == "buy":
            # 买入后有利好事件加分
            positive_after = sum(1 for e in after_events if e.impact_level == "high")
            if positive_after > 0:
                timing_score += 20
            
            # 买入前有利空事件减分
            negative_before = sum(1 for e in before_events if "risk" in e.description.lower())
            if negative_before > 0:
                timing_score -= 15
        
        elif transaction.transaction_type == "sell":
            # 卖出后有利空事件加分
            negative_after = sum(1 for e in after_events if "risk" in e.description.lower())
            if negative_after > 0:
                timing_score += 20
            
            # 卖出前有利好事件减分
            positive_before = sum(1 for e in before_events if e.impact_level == "high")
            if positive_before > 0:
                timing_score -= 15
        
        return {
            "timing_score": min(100, max(0, timing_score)),
            "events_before": len(before_events),
            "events_after": len(after_events),
            "recommendation": self._get_timing_recommendation(timing_score)
        }
    
    def _get_timing_recommendation(self, score: float) -> str:
        if score >= 70:
            return "时机把握优秀"
        elif score >= 50:
            return "时机把握良好"
        elif score >= 30:
            return "时机把握一般"
        else:
            return "时机把握有待提高"
    
    def get_related_events(self, transaction: Transaction) -> List[MarketEvent]:
        """获取与交易相关的事件"""
        # 时间窗口：交易前后各15天
        start_date = transaction.timestamp - timedelta(days=15)
        end_date = transaction.timestamp + timedelta(days=15)
        
        related = []
        for event in self.market_events:
            if (event.asset_name == transaction.asset_name and 
                start_date <= event.event_date <= end_date):
                # 计算相关性评分
                time_diff = abs((event.event_date - transaction.timestamp).days)
                event.relevance_score = 1.0 / (1 + time_diff)
                related.append(event)
        
        # 按相关性排序
        return sorted(related, key=lambda x: x.relevance_score, reverse=True)
    
    def _fetch_financial_news(self, asset_name: str, start_date: datetime, 
                             end_date: datetime) -> List[MarketEvent]:
        """模拟获取金融新闻（实际需要API）"""
        # TODO: 集成真实新闻API
        
        # 模拟数据
        news_templates = [
            ("{asset}发布季度财报，业绩超预期", "earnings", "high"),
            ("{asset}获得重要合作伙伴", "news", "medium"),
            ("监管机构对{asset}行业发布新规", "regulation", "high"),
            ("{asset}价格突破关键阻力位", "market_move", "medium"),
            ("分析师上调{asset}目标价", "news", "low"),
            ("{asset}面临技术性调整风险", "risk", "medium")
        ]
        
        events = []
        for i, (template, event_type, impact) in enumerate(news_templates):
            event_date = start_date + timedelta(days=i*5)  # 每5天一个事件
            if start_date <= event_date <= end_date:
                events.append(MarketEvent(
                    id=f"event_{i}",
                    event_type=event_type,
                    asset_name=asset_name,
                    event_date=event_date,
                    description=template.format(asset=asset_name),
                    impact_level=impact,
                    source="模拟数据"
                ))
        
        return events
    
    def generate_transaction_report(self) -> Dict[str, Any]:
        """生成交易报告"""
        if not self.transactions:
            return {"message": "暂无交易记录"}
        
        total_transactions = len(self.transactions)
        buy_count = sum(1 for t in self.transactions if t.transaction_type == "buy")
        sell_count = total_transactions - buy_count
        
        # 评估最近5笔交易
        recent_transactions = sorted(self.transactions, key=lambda x: x.timestamp, reverse=True)[:5]
        recent_judgments = []
        
        for transaction in recent_transactions:
            if transaction.id in self.decision_judgments:
                recent_judgments.append({
                    "asset": transaction.asset_name,
                    "type": transaction.transaction_type,
                    "judgment": self.decision_judgments[transaction.id]
                })
        
        return {
            "summary": {
                "total_transactions": total_transactions,
                "buy_count": buy_count,
                "sell_count": sell_count,
                "asset_coverage": len(set(t.asset_name for t in self.transactions)),
                "market_events_recorded": len(self.market_events)
            },
            "recent_judgments": recent_judgments,
            "learning_points": self._extract_learning_points(),
            "timing_analysis": self._overall_timing_analysis()
        }
    
    def _extract_learning_points(self) -> List[str]:
        """提取学习要点"""
        points = []
        
        # 分析决策模式
        good_decisions = [j for j in self.decision_judgments.values() 
                         if "优秀" in j or "良好" in j]
        poor_decisions = [j for j in self.decision_judgments.values() 
                         if "不佳" in j or "错失" in j]
        
        if len(good_decisions) > len(poor_decisions) * 2:
            points.append("交易决策整体表现良好")
        elif poor_decisions:
            points.append("部分交易决策有待改进")
        
        # 检查是否跟随事件交易
        event_based_transactions = sum(1 for t in self.transactions 
                                      if any(e in t.reason.lower() for e in ["news", "event", "财报"]))
        if event_based_transactions > len(self.transactions) * 0.5:
            points.append("较多交易基于市场事件，建议加强基本面分析")
        
        if not points:
            points.append("继续积累交易经验，建立自己的投资逻辑")
        
        return points
    
    def _overall_timing_analysis(self) -> Dict[str, Any]:
        """总体时机分析"""
        if not self.transactions:
            return {"message": "无交易数据"}
        
        # 计算平均持仓时间（简化版）
        buy_transactions = [t for t in self.transactions if t.transaction_type == "buy"]
        
        holding_periods = []
        for buy in buy_transactions:
            # 查找对应的卖出（简化逻辑）
            sells = [t for t in self.transactions 
                    if t.asset_name == buy.asset_name and 
                    t.transaction_type == "sell" and 
                    t.timestamp > buy.timestamp]
            
            if sells:
                sell = min(sells, key=lambda x: x.timestamp)
                holding_days = (sell.timestamp - buy.timestamp).days
                holding_periods.append(holding_days)
        
        avg_holding = sum(holding_periods) / len(holding_periods) if holding_periods else 0
        
        return {
            "avg_holding_days": avg_holding,
            "recommended_holding": "短期（<30天）" if avg_holding < 30 else "中长期（30-180天）",
            "suggestion": "根据资产类型调整持仓周期：加密货币宜短线，基金宜长线"
        }

# 示例使用
def demo():
    """演示交易追踪功能"""
    tracker = TransactionTracker("user_001")
    
    # 示例交易
    transaction1 = Transaction(
        id="tx001",
        asset_name="比特币",
        asset_type="crypto",
        transaction_type="buy",
        amount=0.5,  # 0.5个比特币
        price=300000,  # 30万人民币
        timestamp=datetime(2024, 1, 15),
        reason="技术分析显示突破关键阻力位",
        expected_outcome="短期目标35万"
    )
    
    transaction2 = Transaction(
        id="tx002", 
        asset_name="沪深300基金",
        asset_type="fund",
        transaction_type="buy",
        amount=10000,
        price=1.0,
        timestamp=datetime(2024, 2, 1),
        reason="市场估值偏低，长期投资",
        expected_outcome="年化收益10%"
    )
    
    tracker.add_transaction(transaction1)
    tracker.add_transaction(transaction2)
    
    # 评估决策
    print("评估比特币交易决策:")
    evaluation = tracker.evaluate_decision("tx001", 320000)  # 当前价格32万
    print(json.dumps(evaluation, indent=2, ensure_ascii=False))
    
    print("\n评估基金交易决策:")
    evaluation = tracker.evaluate_decision("tx002", 1.05)  # 当前净值1.05
    print(json.dumps(evaluation, indent=2, ensure_ascii=False))
    
    print("\n生成交易报告:")
    report = tracker.generate_transaction_report()
    print(json.dumps(report, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    demo()