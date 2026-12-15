"""replies.py: suggested reply for a ticket, from the customer's latest order.

Plain templates, no LLM: replies about orders must be exactly right (IDs, AWBs, dates),
templates are free and instant, and the agent edits the text before sending anyway.
Promises stay inside the KB policies (ship 1-2 days, deliver 3-7 days, 48 h damage
window with photo, refunds in 5-7 business days).
"""
import re
from datetime import datetime, timedelta

from db import order_flags


def _date(iso):
    return datetime.fromisoformat(iso).strftime("%d %b") if iso else "?"


def suggest_reply(ticket, order, as_of):
    """Returns {"text": ..., "why": ...}; "why" tells the agent which rule picked the template."""
    msg = (ticket.get("message") or "").lower()
    if order is None:
        return {"why": "No order found for this phone number",
                "text": "Hi! Thanks for reaching out. We couldn't find an order linked to this number. "
                        "Could you share your order ID (it starts with DB) or the phone number used at checkout? "
                        "We'll check it right away."}

    first = (order["customer_name"] or "there").split()[0]
    oid, courier, awb = order["order_id"], order["courier"], order["awb"]
    codes = {f["code"] for f in order_flags(order, as_of)}
    status = order["status"]

    if status == "packed":
        if "slow_pack" in codes:
            return {"why": "Packed, but not shipped for more than 3 days",
                    "text": f"Hi {first}, we're sorry: your order {oid} is packed but has taken longer than usual to "
                            f"ship. We've escalated it to our warehouse team and it will be handed to the courier "
                            f"within 24 hours. We'll send you the tracking details as soon as it ships."}
        return {"why": "Packed, within normal time",
                "text": f"Hi {first}, your order {oid} ({order['items']}) is packed and will be handed to the "
                        f"courier within 1–2 business days. You'll get the tracking details by SMS/WhatsApp once it ships."}

    if status == "shipped":
        shipped = order["shipped_at"] or order["created_at"]
        if "stuck" in codes:
            return {"why": "Shipped more than 7 days ago, still not delivered",
                    "text": f"Hi {first}, we're really sorry for the delay. Your order {oid} shipped on {_date(shipped)} "
                            f"with {courier} (AWB {awb}) and should have reached you by now. We've raised an "
                            f"escalation with {courier} and will update you within 24 hours."}
        eta = _date((datetime.fromisoformat(shipped) + timedelta(days=7)).isoformat())
        return {"why": "Shipped, within normal delivery time",
                "text": f"Hi {first}, your order {oid} shipped on {_date(shipped)} with {courier}. "
                        f"You can track it on the {courier} website with AWB {awb}. "
                        f"Delivery to {order['pincode']} usually takes 3–7 business days, so it should reach you by {eta}."}

    if status == "delivered":
        if re.search(r"leak|damag|broken|wrong item", msg):
            return {"why": "Delivered; customer reports damage",
                    "text": f"Hi {first}, sorry about that! Please share a photo of the item and we'll send a free "
                            f"replacement or a full refund for order {oid}. (Damage reports need to reach us within "
                            f"48 hours of delivery.)"}
        return {"why": "Delivered per courier, customer says not received",
                "text": f"Hi {first}, {courier} shows order {oid} as delivered on {_date(order['delivered_at'])} "
                        f"(AWB {awb}). Could you check with family, neighbours or your building security? "
                        f"If you still can't find it, reply here and we'll raise a 'not received' complaint "
                        f"with {courier} right away."}

    if status == "returned":
        return {"why": "Returned to us by the courier",
                "text": f"Hi {first}, we're sorry: {courier} couldn't deliver order {oid} and it was returned to us. "
                        f"We'll refund ₹{order['total']} to your original payment method; it reaches you in 5–7 "
                        f"business days. If you'd still like the coffee, reply here and we'll help you re-order."}

    return {"why": f"Unknown status '{status}'", "text": f"Hi {first}, we're checking on order {oid} and will update you shortly."}
