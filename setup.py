#!/usr/bin/env python3
"""
个人资产经理Skill安装脚本
用于将skill集成到Hermes系统中
"""

import os
import sys
import json
import shutil
from pathlib import Path

def setup_skill():
    """设置skill"""
    print("=== 个人资产经理Skill设置 ===")
    
    # 获取当前目录
    current_dir = Path(__file__).parent
    print(f"当前目录: {current_dir}")
    
    # 检查Hermes目录结构
    print("\n1. 检查Hermes集成...")
    
    # 可能的Hermes目录位置（根据实际环境调整）
    possible_hermes_dirs = [
        current_dir.parent / "hermes",
        Path.home() / "hermes",
        Path.home() / ".hermes",
        Path.home() / "Documents" / "hermes",
        current_dir / "hermes_integration"
    ]
    
    hermes_dir = None
    for dir_path in possible_hermes_dirs:
        if dir_path.exists():
            hermes_dir = dir_path
            print(f"找到Hermes目录: {hermes_dir}")
            break
    
    if not hermes_dir:
        print("未找到Hermes目录，将创建本地集成版本")
        hermes_dir = current_dir / "hermes_integration"
        hermes_dir.mkdir(exist_ok=True)
    
    # 创建skill目录结构
    skill_dir = hermes_dir / "skills" / "personal_asset_manager"
    skill_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"\n2. 创建skill目录: {skill_dir}")
    
    # 复制核心文件
    core_files = [
        "asset_manager_skill.py",
        "transaction_tracker.py",
        "risk_assessment.py",
        "investment_models.py",
        "hermes_integration.py"
    ]
    
    for file_name in core_files:
        source = current_dir / file_name
        destination = skill_dir / file_name
        
        if source.exists():
            shutil.copy2(source, destination)
            print(f"复制: {file_name}")
        else:
            print(f"警告: 找不到文件 {file_name}")
    
    # 创建skill配置文件
    skill_config = {
        "skill_name": "personal_asset_manager",
        "display_name": "个人资产经理 · K",
        "version": "1.2.0",
        "description": "K —— 帮年轻群体梳理资产、评估风险、做配置，以年化10-20%为努力目标（非收益承诺）",
        "author": "K",
        
        "target_users": ["刚进入社会的年轻群体", "投资新手", "希望优化资产配置的个人"],
        
        "features": [
            "自然语言资产信息收集",
            "月度资产梳理和配比分析",
            "传统+加密货币风险评估",
            "投资决策质量评估",
            "个性化投资建议",
            "异常波动监控提醒",
            "自我进化学习能力",
            "反回声筒复盘：先证伪再认同、只认可溯源数据、连续认同预警、论点漂移检测（专治确认偏误）",
            "K 的买方实盘经验（见过牛熊、敢直说、反哄人）"
        ],
        
        "integration_type": "hermes_skill",
        "entry_point": "hermes_integration.PersonalAssetManagerSkill",
        
        "data_requirements": {
            "input": "自然语言对话",
            "output": "JSON报告、文本建议、图表",
            "storage": "本地JSON文件",
            "privacy": "所有数据本地存储，不上传云端"
        },
        
        "performance_targets": {
            "min_annual_return": 0.10,
            "target_annual_return": 0.20,
            "monthly_review_interval": 30,
            "risk_assessment_interval": 90
        },
        
        "dependencies": [
            "pandas>=2.0.0",
            "numpy>=1.24.0",
            "yfinance>=0.2.28",
            "requests>=2.31.0",
            "scipy>=1.10.0"
        ],
        
        "installation": {
            "pip_install": "pip install pandas numpy yfinance requests scipy",
            "manual_setup": "将本目录复制到Hermes的skills目录下",
            "activation": "在Hermes中启用personal_asset_manager skill"
        },
        
        "usage_examples": [
            "用户: '我持有6万元余额宝，1万元比特币'",
            "技能: '已记录资产，当前配置：60%稳健资产，10%高风险资产'",
            "用户: '我的投资风险高吗？'",
            "技能: '风险评估：中等风险，加密货币占比10%，建议控制比例'",
            "用户: '我想一年资产翻倍'",
            "技能: '提供详细计划：月度收益目标6%，配置优化建议'"
        ],
        
        "contact": {
            "maintainer": "K",
            "support": "通过Hermes系统反馈"
        }
    }
    
    config_path = skill_dir / "skill_config.json"
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(skill_config, f, indent=2, ensure_ascii=False)
    
    print(f"创建配置文件: skill_config.json")
    
    # 创建使用说明
    readme_content = f"""# 个人资产经理 Skill

## 简介
这是一个为Hermes设计的个人资产经理skill，帮助刚进入社会的年轻群体管理资产、评估风险、实现年化10-20%的收益目标。

## 核心功能
- **智能对话**: 通过自然语言交互收集资产信息
- **风险评估**: 传统金融指标+加密货币特殊处理
- **决策评估**: 记录交易事件，判断决策正确性
- **投资建议**: 基于风险调整的资产配置策略
- **自我进化**: 根据历史数据和市场表现调整策略
- **月度复盘**: 定期检查资产配置和投资表现

## 快速开始

### 1. 安装依赖
```bash
pip install pandas numpy yfinance requests scipy
```

### 2. 集成到Hermes
将本skill目录复制到Hermes的skills目录中。

### 3. 启用skill
在Hermes系统中启用"personal_asset_manager" skill。

### 4. 开始使用
```python
from hermes_integration import PersonalAssetManagerSkill

# 创建skill实例
skill = PersonalAssetManagerSkill("your_user_id", "K")

# 处理用户输入
response = skill.process_user_input("我持有6万元余额宝，1万元比特币")
print(response["response"])

# 生成月度报告
report = skill.generate_comprehensive_report()
```

## 对话示例

**用户**: 我目前有6万元在余额宝，1万元比特币，2万元基金

**K**: 记下了，总共 9 万。稳健仓（余额宝）66.7%、基金 22.2%、比特币 11.1%——比特币这比例还算克制，没瞎搞。不过我得问一句：这 9 万里有没有明年要用的钱？有的话咱得重新算。

**用户**: 我的投资风险高吗？

**K**: 中等风险，风险分 2.8，配比基本健康。真要挑刺，就是比特币盯着别超 10%——它一天的波动能顶你余额宝一年，别让它偷偷变大。

## 文件结构
```
personal_asset_manager/
├── asset_manager_skill.py      # 资产管理核心模块
├── transaction_tracker.py      # 交易追踪模块
├── risk_assessment.py         # 风险评估模块
├── investment_models.py       # 投资模型模块
├── hermes_integration.py      # Hermes集成入口
├── skill_config.json          # Skill配置文件
└── README.md                  # 使用说明
```

## 技术特点
- **自然语言处理**: 支持中文对话输入
- **量化分析**: 传统金融指标 + 加密货币特殊处理
- **机器学习**: 简单的强化学习模型优化配置
- **自我进化**: 记录历史决策，持续优化建议
- **教育导向**: 针对新手提供投资教育指导

## 目标用户
- 刚进入社会、缺乏资产经验的年轻群体
- 可接受较高风险但注重配比均衡的投资者
- 希望在专业指导下实现资产增值的个人
- 需要定期复盘和调整投资策略的投资者

## 风险提示
投资有风险，本skill提供的建议仅供参考。实际投资决策应结合个人财务状况和风险承受能力。

## 支持与反馈
通过Hermes系统提交反馈，我们将持续改进skill功能。
"""
    
    readme_path = skill_dir / "README.md"
    with open(readme_path, 'w', encoding='utf-8') as f:
        f.write(readme_content)
    
    print(f"创建使用说明: README.md")
    
    # 创建示例脚本
    example_script = '''#!/usr/bin/env python3
"""
个人资产经理Skill使用示例
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from hermes_integration import PersonalAssetManagerSkill

def main():
    """主函数"""
    print("=== 个人资产经理Skill演示 ===\\n")

    skill = PersonalAssetManagerSkill("demo_user_001", "K")

    print("🤖 K: 在。我是 K，你的资产经理——前买方 PM，见过牛熊、爆过仓、还活着。")
    print("       我不哄你，专门盯着你的钱包挑刺。")
    print("       手里有啥仓、最近有没有让你睡不着的，说来听听。\\n")

    conversations = [
        ("用户", "你好，我是投资新手，刚工作一年，想开始理财"),
        ("K", skill.process_user_input("你好，我是投资新手，刚工作一年，想开始理财")),
        ("用户", "我目前有6万元在支付宝余额宝里，1万元比特币，2万元沪深300基金"),
        ("K", skill.process_user_input("我目前有6万元在支付宝余额宝里，1万元比特币，2万元沪深300基金")),
        ("用户", "这样的配置风险高吗？"),
        ("K", skill.process_user_input("这样的配置风险高吗？")),
        ("用户", "我想在一年内资产翻倍，应该怎么做？"),
        ("K", skill.process_user_input("我想在一年内资产翻倍，应该怎么做？")),
        ("用户", "给我一个具体的资产配置建议"),
        ("K", skill.process_user_input("给我一个具体的资产配置建议")),
    ]

    for role, content in conversations:
        if role == "用户":
            print(f"👤 {role}: {content}")
        else:
            response = content["response"]
            print(f"🤖 {role}: {response}")
            if content.get("suggestions"):
                print(f"💡 建议: {content[\'suggestions\']}")
        print()

    print("=" * 60)
    print("📊 生成月度投资报告")
    print("=" * 60)

    report = skill.generate_comprehensive_report()

    for section, content in report.items():
        if section == "报告时间":
            print(f"📅 {section}: {content}")
        elif section == "资产经理":
            print(f"👨\\u200d💼 {section}: {content}")
        elif section in ("📊 资产概况", "📈 绩效表现", "💡 投资建议"):
            print(f"\\n{section}:")
            for key, value in content.items():
                print(f"  {key}: {value}")
        elif section == "⚠️ 风险评估":
            print(f"\\n{section}:")
            for key, value in content.items():
                if key == "详细配置":
                    print(f"  {key}:")
                    for asset, weight in value.items():
                        print(f"    {asset}: {weight}")
                else:
                    print(f"  {key}: {value}")
        elif section == "🎓 学习要点":
            print(f"\\n{section}:")
            for point in content:
                print(f"  • {point}")

    print("\\n✅ 演示完成！您可以将此skill集成到Hermes中使用。")

if __name__ == "__main__":
    main()
'''

    example_path = skill_dir / "example_usage.py"
    with open(example_path, 'w', encoding='utf-8') as f:
        f.write(example_script)
    
    print(f"创建示例脚本: example_usage.py")
    
    # 创建依赖文件
    requirements_content = """# 个人资产经理Skill依赖
pandas>=2.0.0
numpy>=1.24.0
yfinance>=0.2.28
requests>=2.31.0
scipy>=1.10.0
python-dateutil>=2.8.2
"""
    
    requirements_path = skill_dir / "requirements.txt"
    with open(requirements_path, 'w', encoding='utf-8') as f:
        f.write(requirements_content)
    
    print(f"创建依赖文件: requirements.txt")
    
    print(f"\\n3. Skill设置完成！")
    print(f"Skill目录: {skill_dir}")
    print(f"\\n安装依赖:")
    print(f"pip install pandas numpy yfinance requests scipy")
    print(f"\\n运行示例:")
    print(f"cd {skill_dir}")
    print(f"python example_usage.py")
    print(f"\\n集成到Hermes:")
    print(f"1. 确保Hermes的skills目录包含本skill")
    print(f"2. 在Hermes配置中启用personal_asset_manager")
    print(f"3. 通过对话接口使用本skill")

def check_dependencies():
    """检查依赖包"""
    print("\\n检查Python依赖...")
    
    required_packages = [
        ("pandas", "pd"),
        ("numpy", "np"),
        ("yfinance", "yf"),
        ("requests", "requests"),
        ("scipy", "scipy")
    ]
    
    missing_packages = []
    
    for package, import_name in required_packages:
        try:
            __import__(import_name if import_name != package else package)
            print(f"✓ {package} 已安装")
        except ImportError:
            print(f"✗ {package} 未安装")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\\n缺少以下依赖包:")
        for package in missing_packages:
            print(f"  {package}")
        print(f"\\n安装命令:")
        print(f"pip install {' '.join(missing_packages)}")
    else:
        print("\\n所有依赖包都已安装！")

if __name__ == "__main__":
    setup_skill()
    check_dependencies()