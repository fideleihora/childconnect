"""Rule-based replies for the CSC Assistant chat widget (same answers as the prototype)."""

BOT_REPLIES = [
    ("hello", "Muraho! I'm the ChildSafeConnect assistant. I can help you report a case, find missing children, locate support organizations, or navigate our services. How can I help you today?"),
    ("hi", "Hello! How can I assist you with child protection services today?"),
    ("report", "To report a case, open 'Report a Case' in the menu. Our secure form guides you step by step — you can remain anonymous if needed. For emergencies call 116 immediately."),
    ("missing", "To report or find a missing child:\n• Go to the Missing Children section\n• Use the search filters to find reported children\n• Or open Report a Case to file a new report\n\nFor urgent cases, call Rwanda National Police at 112."),
    ("emergency", "EMERGENCY: Call 116 (Child Helpline) or 112 (Rwanda Police) immediately. Do not wait — every second counts."),
    ("donate", "You can support children through our partner organizations, who work directly with vulnerable families and talented children. To protect them, their records are private. Open the Organizations section to contact a partner."),
    ("support", "You can support children through our partner organizations, who work directly with vulnerable families and talented children. To protect them, their records are private. Open the Organizations section to contact a partner."),
    ("organization", "We partner with verified organizations across Rwanda including UNICEF, Rwanda Child Rights Coalition, and Kigali Children's Hospital. Browse them all in the Organizations section."),
    ("adoption", "For adoption inquiries, contact the National Child Development Agency at ncda@gov.rw or +250 252 586 000. The process follows all Rwanda legal requirements."),
    ("kigali", "We cover all 30 districts in Rwanda with partner organizations and social workers in every province."),
    ("help", "I can help you with:\n• Find missing children\n• Report a case\n• Find organizations\n• Request support for a family\n• Refer a talented child\n• Navigate the platform\n\nWhat would you like to know?"),
]


def get_bot_reply(text: str) -> str:
    lower = text.lower()
    words = set(lower.replace("?", " ").replace("!", " ").replace(",", " ").split())
    for key, reply in BOT_REPLIES:
        # short keys like "hi" must be whole words, otherwise "child" would match "hi"
        if (len(key) <= 3 and key in words) or (len(key) > 3 and key in lower):
            return reply
    if any(w in lower for w in ("abuse", "violence", "harm")):
        return "This sounds serious. Please call 116 (Child Helpline) immediately, or use our secure Report a Case form. You can stay anonymous. Help is available 24/7."
    if "thank" in lower:
        return "You're welcome. Together we're making Rwanda safer for every child. Is there anything else I can help you with?"
    if any(w in lower for w in ("language", "kinyarwanda", "french")):
        return "ChildSafeConnect supports English, Kinyarwanda, and French. You can change the language in the footer."
    return "For immediate help, call 116 (Child Helpline). For non-emergencies, you can report a case, browse organizations, or ask me another question."
