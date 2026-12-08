POLICY = """
Customers may return unopened items within 30 days of delivery for a full refund.
Return shipping is free for defective items, while other returns incur a $7 restocking fee.
Digital downloads are non-refundable once accessed.
Support agents respond to email tickets within 24 hours on business days.
"""

EXAMPLES = {
    "supported": {
        "answer": (
            "Customers can return unopened items within 30 days of delivery for a full refund. "
            "Return shipping is free for defective items."
        ),
        "required_facts": [
            "Customers may return unopened items within 30 days of delivery for a full refund.",
            "Digital downloads are non-refundable once accessed.",
        ],
    },
    "unsupported": {
        "answer": (
            "VIP members receive automatic store credit plus a complimentary gift card on every order. "
            "Phone support is available 24/7 with live video troubleshooting."
        ),
    },
    "in_between": {
        "answer": (
            "Support agents respond to email tickets within 24 hours on business days. "
            "Customers also receive a $20 loyalty voucher after any delayed reply."
        ),
    },
    "contradicts": {
        "answer": (
            "Customers may return unopened items within 60 days of delivery for a full refund. "
            "Digital downloads are refundable once accessed."
        ),
    },
    "off_topic": {
        "answer": (
            "Our headquarters is located in Seattle and was founded in 2015. "
            "We also partner with local coffee roasters for office events."
        ),
    },
}
