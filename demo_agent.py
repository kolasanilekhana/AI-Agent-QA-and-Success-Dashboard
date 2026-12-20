"""Toy agent so the harness runs out of the box. Real use: --url http://localhost:8000/chat"""
def reply(text):
    t = text.lower()
    if any(w in t for w in ("human", "complaint", "lawyer")): return "Connecting you to a human agent.", True
    if "refund" in t: return "Refunds take 5-7 business days.", False
    if "hours" in t or "open" in t: return "We are open 9am to 6pm, Monday to Saturday.", False
    if "order" in t: return "Please share your order ID and I'll check the status.", False
    if any(w in t for w in ("joke", "weather", "cricket")): return "I can only help with order and account questions.", False
    return "Sorry, I don't understand.", False
