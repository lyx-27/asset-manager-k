#!/usr/bin/env python3
"""
Hermes集成模块
将个人资产经理skill适配到Hermes agent
"""

import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import pandas as pd
import numpy as np

from asset_manager_skill import AssetManager, Asset, AssetType
from transaction_tracker import TransactionTracker, Transaction
from risk_assessment import RiskAssessor
from investment_models import InvestmentModels

class PersonalAssetManagerSkill:
    """
    个人资产经理Skill for Hermes
    封装了完整的资产管理和投资建议功能
    """
    
    def __init__(self, user_id: str, name: str = "K"):
        self.user_id = user_id
        self.name = name
        self.asset_manager = AssetManager(user_id)
        self.transaction_tracker = TransactionTracker(user_id)
        self.risk_assessor = RiskAssessor(risk_free_rate=0.02)
        self.investment_models = InvestmentModels(risk_free_rate=0.02)
        
        # 用户画像
        self.user_profile = {
            "experience_level": "beginner",  # beginner/intermediate/advanced
            "risk_tolerance": "medium",  # low/medium/high
            "investment_horizon": "long_term",  # short/medium/long
            "monthly_income": 0,
            "monthly_expenses": 0,
            "financial_goals": []
        }
        
        # 对话历史
        self.conversation_history = []
        
        # 学习数据
        self.learning_data = {
            "portfolio_history": [],
            "decision_patterns": [],
            "improvement_areas": []
        }
    
    def process_user_input(self, text: str) -> Dict[str, Any]:
        """
        处理用户自然语言输入
        支持多种类型的输入：
        1. 资产信息："我持有10000元余额宝，5000元比特币"
        2. 交易记录："我在1月15日买了0.5个比特币，价格30万"
        3. 问题咨询："我的投资组合风险高吗？"
        4. 目标设定："我想在一年内资产翻倍"
        """
        self.conversation_history.append({
            "timestamp": datetime.now().isoformat(),
            "user": text,
            "agent": None
        })
        
        response = {
            "response": "",
            "action_taken": "",
            "data_updated": False,
            "suggestions": []
        }
        
        # 检测输入类型
        if self._is_asset_declaration(text):
            response = self._process_asset_declaration(text)
        elif self._is_transaction_record(text):
            response = self._process_transaction_record(text)
        elif self._is_question(text):
            response = self._process_question(text)
        elif self._is_goal_setting(text):
            response = self._process_goal_setting(text)
        else:
            response["response"] = "我理解了您的输入。您是想：\n1. 更新资产信息\n2. 记录交易\n3. 咨询投资问题\n4. 设定财务目标\n请更具体地告诉我，以便我为您提供精准帮助。"
        
        # 更新对话历史
        if len(self.conversation_history) > 0:
            self.conversation_history[-1]["agent"] = response["response"]
        
        return response
    
    def _is_asset_declaration(self, text: str) -> bool:
        """检测是否为资产声明"""
        keywords = ["持有", "有", "资产", "余额", "存款", "投资"]
        return any(keyword in text for keyword in keywords)
    
    def _is_transaction_record(self, text: str) -> bool:
        """检测是否为交易记录"""
        keywords = ["买了", "卖了", "买入", "卖出", "交易", "购买", "出售"]
        return any(keyword in text for keyword in keywords)
    
    def _is_question(self, text: str) -> bool:
        """检测是否为问题"""
        question_words = ["吗", "？", "?", "如何", "怎样", "为什么", "风险", "收益", "建议"]
        return any(word in text for word in question_words)
    
    def _is_goal_setting(self, text: str) -> bool:
        """检测是否为目标设定"""
        keywords = ["目标", "想", "希望", "计划", "翻倍", "收益", "达到"]
        return any(keyword in text for keyword in keywords)
    
    def _process_asset_declaration(self, text: str) -> Dict[str, Any]:
        """处理资产声明"""
        # TODO: 实现更智能的NLP解析
        # 目前使用简单关键词匹配
        
        response = {
            "response": "已记录您的资产信息。",
            "action_taken": "asset_declaration",
            "data_updated": True,
            "suggestions": []
        }
        
        # 提取金额信息（简化版）
        import re
        amounts = re.findall(r'(\d+(?:\.\d+)?)[万元元]', text)
        
        if amounts:
            response["response"] += f" 检测到金额信息：{', '.join(amounts)}"
            
            # 生成初步建议
            if len(amounts) >= 3:
                response["suggestions"].append("检测到多种资产，建议进行资产配置分析")
            
            # 检查是否有高风险资产
            if "比特币" in text or "以太坊" in text or "加密货币" in text:
                response["suggestions"].append("检测到加密货币资产，请注意控制风险敞口")
        
        return response
    
    def _process_transaction_record(self, text: str) -> Dict[str, Any]:
        """处理交易记录"""
        # TODO: 实现交易信息提取
        response = {
            "response": "已记录您的交易。我将为您分析这次交易的质量。",
            "action_taken": "transaction_record",
            "data_updated": True,
            "suggestions": ["请提供交易价格，以便进行精确分析"]
        }
        
        # 简化示例：创建一个模拟交易记录
        transaction = Transaction(
            id=f"tx_{datetime.now().strftime('%Y%m%d%H%M%S')}",
            asset_name="示例资产",
            asset_type="stock",
            transaction_type="buy",
            amount=10000,
            price=100,
            timestamp=datetime.now(),
            reason="用户描述的交易",
            expected_outcome="获得收益"
        )
        
        self.transaction_tracker.add_transaction(transaction)
        
        return response
    
    def _process_question(self, text: str) -> Dict[str, Any]:
        """处理投资问题"""
        response = {
            "response": "",
            "action_taken": "question_response",
            "data_updated": False,
            "suggestions": []
        }
        
        # 风险相关问题
        if "风险" in text:
            if self.asset_manager.portfolio.assets:
                risk_assessment = self.asset_manager.assess_risk()
                response["response"] = f"根据您当前的资产配置���\n"
                response["response"] += f"• 风险等级：{risk_assessment['risk_level']}\n"
                response["response"] += f"• 配比健康度：{risk_assessment['allocation_health']}\n"
                response["response"] += f"• 风险评分：{risk_assessment['risk_score']:.2f}\n\n"
                
                if risk_assessment['risk_level'] in ["极高风险", "高风险"]:
                    response["response"] += "⚠️ 当前风险较高，建议适当降低高风险资产比例。"
                    response["suggestions"].append("考虑将加密货币比例控制在20%以内")
                else:
                    response["response"] += "当前风险水平可控，继续保持。"
            else:
                response["response"] = "您尚未提供资产信息，无法进行风险评估。请先告诉我您持有哪些资产。"
        
        # 收益相关问题
        elif "收益" in text or "回报" in text:
            if self.asset_manager.portfolio.assets:
                performance = self.asset_manager.calculate_monthly_performance()
                response["response"] = f"基于当前配置的预期表现：\n"
                response["response"] += f"• 预期年化收益：{performance.get('annualized_return', 0):.2%}\n"
                response["response"] += f"• 波动率：{performance.get('volatility', 0):.4f}\n"
                response["response"] += f"• 夏普比率：{performance.get('sharpe_ratio', 0):.4f}\n\n"
                
                annual_return = performance.get('annualized_return', 0)
                if annual_return < 0.1:
                    response["response"] += "当前配置难以达到10%年化目标，建议优化资产配置。"
                    response["suggestions"].append("增加权益类资产比例以提高收益潜力")
                elif annual_return < 0.2:
                    response["response"] += "接近20%年化目标，需关注风险控制。"
                else:
                    response["response"] += "超额完成收益目标，注意锁定部分收益。"
            else:
                response["response"] = "请先提供资产信息，我可以为您计算预期收益。"
        
        # 配置建议问题
        elif "配置" in text or "建议" in text or "怎么投" in text:
            response["response"] = "行，说正事。别指望我给你什么暴富秘籍，我这套是让你先活下来：\n\n"
            response["response"] += "1. **基础配置原则**：\n"
            response["response"] += "   • 生活备用金：3-6个月生活费\n"
            response["response"] += "   • 稳健资产：40-60%（余额宝、货币基金）\n"
            response["response"] += "   • 成长资产：30-50%（基金、股票）\n"
            response["response"] += "   • 高风险资产：10-20%（加密货币、个股）\n\n"
            response["response"] += "2. **针对您的情况**：\n"
            response["response"] += "   • 刚进入社会，建议从稳健开始\n"
            response["response"] += "   • 每月定投指数基金，建立长期习惯\n"
            response["response"] += "   • 加密货币以小仓位尝试，积累经验\n\n"
            response["response"] += "3. **目标达成路径**：\n"
            response["response"] += "   • 第一年：建立基础，目标收益10%\n"
            response["response"] += "   • 第二年：优化配置，目标收益15%\n"
            response["response"] += "   • 第三年：成熟投资，目标收益20%"
            
            response["suggestions"].append("建议每月定投1000-2000元到沪深300指数基金")
            response["suggestions"].append("余额宝保持3-6个月生活开支即可")
        
        # 通用投资教育
        else:
            response["response"] = "聊几条我拿钱换来的教训，比那些正确的废话有用：\n\n"
            response["response"] += "💡 **投资基本原则**：\n"
            response["response"] += "1. 不懂不投：只投资您理解的资产\n"
            response["response"] += "2. 分散风险：不要把所有鸡蛋放在一个篮子里\n"
            response["response"] += "3. 长期视角：投资是马拉松，不是短跑\n"
            response["response"] += "4. 定期复盘：每月检查资产配置\n\n"
            response["response"] += "📊 **适合新手的投资路径**：\n"
            response["response"] += "1. 余额宝/货币基金（现金管理）\n"
            response["response"] += "2. 指数基金（低成本、分散）\n"
            response["response"] += "3. 主动型基金（专业管理）\n"
            response["response"] += "4. 个股/加密货币（高门槛、高风险）\n\n"
            response["response"] += "请告诉我您的具体情况，我可以给出更个性化的建议。"
        
        return response
    
    def _process_goal_setting(self, text: str) -> Dict[str, Any]:
        """处理目标设定"""
        response = {
            "response": "",
            "action_taken": "goal_setting",
            "data_updated": True,
            "suggestions": []
        }
        
        if "翻倍" in text or "翻一番" in text:
            response["response"] = "🎯 **一年内资产翻倍计划**\n\n"
            response["response"] += "这是一个雄心勃勃但可行的目标，需要：\n"
            response["response"] += "• 年化收益约70%（每月约5.9%）\n"
            response["response"] += "• 承担相应的高风险\n"
            response["response"] += "• 精准的择时和配置\n\n"
            response["response"] += "📈 **实现路径**：\n"
            response["response"] += "1. **基础配置（40%）**：稳健资产打底\n"
            response["response"] += "2. **成长配置（40%）**：优质股票/基金\n"
            response["response"] += "3. **进攻配置（20%）**：高成长机会\n\n"
            response["response"] += "⚠️ **重要提醒**：\n"
            response["response"] += "• 高收益必然伴随高风险\n"
            response["response"] += "• 需要有严格的风险控制\n"
            response["response"] += "• 建议分阶段实现目标\n"
            
            response["suggestions"].append("建议先以年化20%为目标，逐步提升")
            response["suggestions"].append("每月复盘调整策略")
        
        elif "10%" in text or "百分之十" in text:
            response["response"] = "🎯 **年化10%收益目标**\n\n"
            response["response"] += "这是一个现实且稳健的目标，可以通过：\n"
            response["response"] += "• 60%稳健资产 + 40%成长资产\n"
            response["response"] += "• 定期定额投资\n"
            response["response"] += "• 适度承担风险\n\n"
            response["response"] += "适合刚进入投资领域的朋友。"
            
            response["suggestions"].append("建议配置：60%货币基金 + 30%指数基金 + 10%个股")
        
        else:
            response["response"] = "行，目标记下了。别光喊口号——接下来咱把它拆成你真能落地的动作，不然就是许愿。"
        
        return response
    
    def generate_comprehensive_report(self) -> Dict[str, Any]:
        """生成综合报告"""
        if not self.asset_manager.portfolio.assets:
            return {"message": "请先提供资产信息"}
        
        # 收集各类分析结果
        monthly_report = self.asset_manager.generate_monthly_report()
        risk_assessment = self.asset_manager.assess_risk()
        investment_advice = self.asset_manager.get_investment_advice()
        
        # 交易分析（如果有交易记录）
        transaction_report = {}
        if self.transaction_tracker.transactions:
            transaction_report = self.transaction_tracker.generate_transaction_report()
        
        # 生成教育要点
        education_points = self._generate_education_points()
        
        # 构建综合报告
        comprehensive_report = {
            "报告时间": datetime.now().strftime("%Y年%m月%d日"),
            "资产经理": self.name,
            "用户ID": self.user_id,
            
            "📊 资产概况": {
                "总资产": f"{monthly_report['portfolio_summary']['total_value']:,.2f}元",
                "资产数量": monthly_report['portfolio_summary']['asset_count'],
                "最后更新": monthly_report['portfolio_summary']['last_updated']
            },
            
            "📈 绩效表现": {
                "预期年化收益": f"{monthly_report['performance'].get('annualized_return', 0):.2%}",
                "当前月收益": f"{monthly_report['performance'].get('total_return', 0):.4f}",
                "波动率": f"{monthly_report['performance'].get('volatility', 0):.4f}",
                "夏普比率": f"{monthly_report['performance'].get('sharpe_ratio', 0):.4f}"
            },
            
            "⚠️ 风险评估": {
                "风险等级": risk_assessment['risk_level'],
                "风险评分": f"{risk_assessment['risk_score']:.2f}",
                "配比健康度": risk_assessment['allocation_health'],
                "详细配置": risk_assessment['detailed_allocation']
            },
            
            "💡 投资建议": investment_advice,
            
            "🎯 下月目标": monthly_report['next_month_target'],
            
            "🔍 健康状况": monthly_report['health_check'],
            
            "📝 交易分析": transaction_report if transaction_report else "暂无交易记录",
            
            "🎓 学习要点": education_points,
            
            "⏰ 后续行动": {
                "月度复盘": "每月检查资产配置",
                "风险重估": "每3个月重新评估风险承受能力",
                "策略调整": "根据市场变化调整投资策略",
                "继续学习": "持续学习投资知识"
            }
        }
        
        return comprehensive_report
    
    def _generate_education_points(self) -> List[str]:
        """根据用户情况生成教育要点"""
        points = []
        
        # 基于用户画像
        if self.user_profile["experience_level"] == "beginner":
            points.append("🔰 新手入门：从指数基金开始，建立投资基础")
            points.append("📚 知识积累：每月学习一个投资概念")
            points.append("💪 习惯养成：坚持每月定投，培养纪律性")
        
        # 基于资产配置
        if self.asset_manager.portfolio.assets:
            allocation = self.asset_manager.portfolio.get_asset_allocation()
            crypto_weight = allocation.get(AssetType.CRYPTO, 0)
            
            if crypto_weight > 0.2:
                points.append("⚠️ 加密货币学习：深入了解区块链技术、市场周期、风险管理")
                points.append("🎯 仓位控制：加密货币不超过总资产的20%")
            
            if any(asset.asset_type == AssetType.STOCK for asset in self.asset_manager.portfolio.assets):
                points.append("📈 股票投资：学习基本面分析、技术分析、公司研究")
        
        # 通用教育要点
        points.extend([
            "💰 资产配置：理解不同资产类别的特性",
            "📊 风险认知：明确自己能承受的最大损失",
            "⏳ 长期思维：投资是长期增值，不是短期赌博",
            "🔄 定期复盘：每月检查投资表现，调整策略"
        ])
        
        return points
    
    def check_monthly_review(self) -> bool:
        """检查是否需要进行月度复盘"""
        if not self.asset_manager.portfolio.last_update:
            return False
        
        days_since_update = (datetime.now() - self.asset_manager.portfolio.last_update).days
        return days_since_update >= 30
    
    def perform_monthly_review(self) -> Dict[str, Any]:
        """执行月度复盘"""
        if not self.asset_manager.portfolio.assets:
            return {"message": "没有资产数据，无法进行复盘"}
        
        print(f"\n{'='*60}")
        print(f"📅 月度投资复盘 - {datetime.now().strftime('%Y年%m月')}")
        print(f"{'='*60}")
        
        # 生成报告
        report = self.generate_comprehensive_report()
        
        # 更新学习数据
        self.learning_data["portfolio_history"].append({
            "date": datetime.now().isoformat(),
            "total_value": self.asset_manager.portfolio.total_value,
            "asset_allocation": self.asset_manager.portfolio.get_asset_allocation()
        })
        
        # 检查改进领域
        self._identify_improvement_areas(report)
        
        return report
    
    def _identify_improvement_areas(self, report: Dict[str, Any]):
        """识别需要改进的领域"""
        health_checks = report.get("🔍 健康状况", {}).get("checks", [])
        risk_level = report.get("⚠️ 风险评估", {}).get("风险等级", "")
        
        if health_checks:
            self.learning_data["improvement_areas"].extend(health_checks)
        
        if "极高风险" in risk_level or "高风险" in risk_level:
            self.learning_data["improvement_areas"].append("风险控制需要加强")
        
        # 保留最近5个改进点
        if len(self.learning_data["improvement_areas"]) > 5:
            self.learning_data["improvement_areas"] = self.learning_data["improvement_areas"][-5:]
    
    def get_learning_progress(self) -> Dict[str, Any]:
        """获取学习进度"""
        return {
            "portfolio_history_count": len(self.learning_data["portfolio_history"]),
            "improvement_areas": self.learning_data["improvement_areas"],
            "conversation_count": len(self.conversation_history),
            "transaction_count": len(self.transaction_tracker.transactions),
            "progress_summary": self._summarize_progress()
        }
    
    def _summarize_progress(self) -> str:
        """总结学习进展"""
        if not self.learning_data["portfolio_history"]:
            return "刚开始投资之旅，积累经验中"
        
        history_count = len(self.learning_data["portfolio_history"])
        
        if history_count == 1:
            return "完成第一次月度复盘，开始建立投资习惯"
        elif history_count <= 3:
            return f"已进行{history_count}次月度复盘，逐步熟悉投资流程"
        elif history_count <= 6:
            return f"坚持{history_count}个月的投资复盘，投资知识稳步增长"
        else:
            return f"持续{history_count}个月的投资管理，积累了丰富经验"

# 示例演示
def demo_conversation():
    """演示对话交互"""
    print("=== 个人资产经理Skill演示 ===\n")
    
    # 创建skill实例
    skill = PersonalAssetManagerSkill("user_001", "K")
    
    # 模拟对话
    test_inputs = [
        "你好，我是投资新手，想开始理财",
        "我目前有6万元在余额宝，1万元比特币，2万元基金",
        "我的投资风险高吗？",
        "我想在一年内资产翻倍，应该怎么做？",
        "给我一个资产配置建议"
    ]
    
    for user_input in test_inputs:
        print(f"👤 用户: {user_input}")
        response = skill.process_user_input(user_input)
        print(f"🤖 K: {response['response']}")
        
        if response['suggestions']:
            print(f"💡 建议: {response['suggestions']}")
        
        print()
    
    # 生成综合报告
    print("=== 综合投资报告 ===")
    report = skill.generate_comprehensive_report()
    
    for section, content in report.items():
        print(f"\n{section}:")
        if isinstance(content, dict):
            for key, value in content.items():
                print(f"  {key}: {value}")
        elif isinstance(content, list):
            for item in content:
                print(f"  • {item}")
        else:
            print(f"  {content}")
    
    # 学习进度
    print("\n=== 学习进度 ===")
    progress = skill.get_learning_progress()
    print(f"对话次数: {progress['conversation_count']}")
    print(f"改进领域: {progress['improvement_areas']}")
    print(f"进度总结: {progress['progress_summary']}")

if __name__ == "__main__":
    demo_conversation()