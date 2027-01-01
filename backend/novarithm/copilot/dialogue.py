"""Deterministic routing for common buyer questions and existing CLI commands."""
import re

COMMANDS = {"select", "explain", "attributes", "shop", "market", "cap", "challenge",
            "submit", "override", "graph", "count", "quit", "reassess", "conflicts", "ranking"}
AUDIT_TOPICS = {
    "R02": r"image|photo",
    "R03": r"category|misclassified",
    "R05": r"duplicate|differentiation|assortment",
    "R07": r"certificat|compliance",
    "R09": r"size chart|sizing",
}


def route(line, active_check=None, *, web_explanations=False):
    command, _, arg = line.partition(" ")
    if command.lower() in COMMANDS:
        return command.lower(), arg.strip()
    question = line.casefold()
    item = re.search(r"\b[A-Z]-\d{6}\b", line, re.IGNORECASE)
    if item and re.search(r"\b(select|review|assess|look at)\b", question):
        return "select", item[0].upper()
    if (web_explanations or active_check) and re.match(r"(?:new evidence|evidence)\s*:", question):
        if not active_check:
            raise ValueError("Open an item-specific check before submitting evidence.")
        report = re.fullmatch(r"(?:new evidence|evidence)\s*:\s*(pass|fail)\s+(\S+)\s+(.+)", line, re.IGNORECASE)
        if not report and not web_explanations:
            return "graph", ""
        if not report:
            raise ValueError("Use evidence: pass|fail REFERENCE FINDING for the active check.")
        return "submit", f"{active_check} {report[1].lower()} {report[2]} {report[3]}"
    if web_explanations and re.search(r"\bsales (forecast|potential)|\b(?:sales|revenue|units sold)\b(?!.*(?:score|rank))", question):
        return "sales_limit", ""
    if web_explanations and re.search(r"\bcompar(?:e|es|ison)\b|other products", question):
        return "compare", ""
    if re.search(r"information is missing|what.{0,22}change|limitations?|what happens if|evidence supports", question):
        return "explain", ""
    if re.search(r"contradict|conflict|disagreeing sources", question):
        return "conflicts", ""
    if re.search(r"\b(find|retrieve|refresh|look up|search for)\b", question) and re.search(
        r"\b(market|cpi|price|trend)", question
    ):
        return "market", ""
    if re.search(r"evidence|provenance|source", question) and "challenge" not in question:
        return "graph", ""
    if re.search(r"challenge|concern|check|missing|misjudged", question):
        matches = [code for code, pattern in AUDIT_TOPICS.items() if re.search(pattern, question)]
        if len(matches) == 1:
            return "challenge", matches[0]
    for intent, pattern in (
        ("ranking", r"\brank|commercial|predict"),
        ("shop", r"\bshop\b|merchant|seller"),
        ("market", r"\btrend|\bcpi\b|market price"),
        ("attributes", r"attributes|material|listing details"),
        ("reassess", r"reassess|reconsider|revise|review again"),
        ("explain", r"\bwhy\b|recommendation|decision"),
    ):
        if re.search(pattern, question):
            return intent, ""
    return "", ""


def route_web(line, active_check=None, last_intent=None):
    """Route bounded buyer intents. Follow-ups never replay a state-changing action."""
    text = line.strip()
    question = text.casefold()
    if not text or len(text) > 1500:
        raise ValueError("Enter a question between 1 and 1500 characters.")
    command = question.split(maxsplit=1)[0]
    if command in COMMANDS or re.match(r"(?:new evidence|evidence)\s*:", question):
        return route(text, active_check, web_explanations=True)
    mentioned = [code for code, topic in AUDIT_TOPICS.items() if re.search(rf"\b(?:{code.lower()}|{topic})\b", question)]
    if re.search(r"\b(check|challenge|verify|reopen|investigate)\b", question) and mentioned:
        if len(mentioned) > 1:
            raise ValueError("Multiple checks match. Choose one check to review.")
        return "challenge", mentioned[0]
    if re.search(r"\b(?:override|make an exception|human decision)\b", question):
        return "override_help", ""
    if re.search(r"\b(?:sales|revenue|units sold)\b", question) and not re.search(r"\b(?:tier|score|rank)\b", question):
        return "sales_limit", ""
    if re.search(r"\bcompar\w*\b|other (?:products|listings)|\bpeers\b", question):
        return "compare", ""
    if re.search(r"\b(?:contradict\w*|conflict\w*|opposing|disagreeing)\b", question):
        return "conflicts", ""
    if re.search(r"\b(?:missing|absent|gaps?|additional evidence|new evidence|what (?:else|would|could) .*?(?:need|change)|unresolved)\b", question):
        return "missing_info", ""
    if re.search(r"\b(?:uncertain\w*|confiden\w*|reliab\w*|limitation\w*)\b", question):
        return "uncertainty", ""
    if re.search(r"\b(?:duplicate\w*|similarity|similar listing)\b", question):
        return "duplicate", ""
    if re.search(r"\b(?:demand|popular\w*|trending styles?)\b", question):
        return "demand", ""
    if re.search(r"\b(?:cpi|macroeconom\w*|market (?:research|price|trend|condition)\w*|price index)\b", question):
        return ("market" if re.search(r"\b(?:retrieve|refresh|fetch|find|look up|search)\b", question) else "market_context"), ""
    if re.search(r"\b(?:pricing|prices?|price reference|price benchmark)\b", question):
        return "pricing", ""
    if re.search(r"\b(?:shop|merchant|seller)\b", question):
        return "shop", ""
    if re.search(r"\b(?:tier|grade|class probabilities)\b", question):
        return "tier", ""
    if re.search(r"\b(?:score|rank\w*|commercial potential|prediction)\b", question):
        return "ranking", ""
    if re.search(r"\b(?:reassess|reconsider|re-evaluate|review again)\b", question):
        return "reassess", ""
    if re.search(r"\b(?:source\w*|provenance|evidence)\b", question):
        return "graph", ""
    if re.search(r"\b(?:attributes|materials|listing details|tell me about|describe|what is this product)\b", question):
        return "attributes", ""
    if re.search(r"\b(?:recommend\w*|reject\w*|allow\w*|eligib\w*|verdict|decision|abstain)\b", question):
        return "explain", ""
    if re.fullmatch(r"(?:and |so )?(?:why|how so|what does (?:that|it) mean|can you elaborate)[?.!]*", question):
        if last_intent:
            return last_intent, ""
        if active_check:
            return "missing_info", ""
        raise ValueError("Which topic should I clarify: the prediction, a listing check, or market evidence?")
    raise ValueError("I cannot answer that from the available records. Ask about the listing, prediction, evidence, or market context.")
