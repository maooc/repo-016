import time
import random
import string
from datetime import datetime


def generate_order_no(prefix: str = "") -> str:
    """生成唯一订单号: 前缀 + 时间戳 + 随机数"""
    timestamp = int(time.time() * 1000)
    random_chars = ''.join(random.choices(string.digits, k=4))
    if prefix:
        return f"{prefix}{timestamp}{random_chars}"
    return f"ORD{timestamp}{random_chars}"


def generate_member_no() -> str:
    """生成会员卡号: M + 时间戳 + 随机数"""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    random_chars = ''.join(random.choices(string.digits, k=4))
    return f"M{timestamp}{random_chars}"


def generate_recharge_order_no() -> str:
    """生成充值订单号"""
    return generate_order_no("RC")


def generate_consume_order_no() -> str:
    """生成消费订单号"""
    return generate_order_no("CS")
