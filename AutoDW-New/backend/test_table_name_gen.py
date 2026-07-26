#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试表名LLM生成功能
"""
import os
import sys

# 添加 app 目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.processors.field_processor import FieldProcessor


def test_table_name_generation():
    """测试表名生成功能"""
    print("=" * 80)
    print("表名LLM生成测试")
    print("=" * 80)
    
    # 创建 FieldProcessor 实例（使用测试配置）
    processor = FieldProcessor(
        api_key="test",
        api_url="http://localhost:8000/v1",
        model="test",
        word_roots=[
            {"chinese_name": "入库", "full_root": "inbound", "abbr_root": "inbo"},
            {"chinese_name": "记录", "full_root": "record", "abbr_root": "rec"},
            {"chinese_name": "订单", "full_root": "order", "abbr_root": "orde"},
            {"chinese_name": "支付", "full_root": "payment", "abbr_root": "pay"},
            {"chinese_name": "商品", "full_root": "product", "abbr_root": "prod"},
            {"chinese_name": "库存", "full_root": "inventory", "abbr_root": "inv"},
        ],
        root_match_priority="full"
    )
    
    # 测试表名转换（fallback模式，不调用LLM）
    print("\n[Fallback模式 - 不调用LLM]")
    print("-" * 80)
    
    test_cases = ['入库记录表', '订单支付表', '商品库存表']
    for chinese_name in test_cases:
        english_name = processor.translate_table_name(chinese_name)
        print(f"  '{chinese_name}' -> '{english_name}'")
    
    # 测试不同数据库类型的表名示例
    print("\n[数据库类型表名格式示例]")
    print("-" * 80)
    print(f"  MySQL: dwd_fin_order")
    print(f"  PostgreSQL: dwd.fin_order")
    print(f"  Oracle: DWD.FIN_ORDER")
    
    print("\n" + "=" * 80)
    print("测试完成!")
    print("=" * 80)


if __name__ == "__main__":
    test_table_name_generation()
