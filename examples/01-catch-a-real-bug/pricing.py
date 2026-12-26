def apply_vip_discount(total: int) -> int:
    """Apply a 10% discount when order total reaches 100."""
    if total >= 100:
        return total - total // 10
    return total
