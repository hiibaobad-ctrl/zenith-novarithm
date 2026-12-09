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


def route(line, active_check=None):
    command, _, arg = line.partition(" ")
    if command.lower() in COMMANDS:
        return command.lower(), arg.strip()
    question = line.casefold()
    item = re.search(r"\b[A-Z]-\d{6}\b", line, re.IGNORECASE)
    if item and re.search(r"\b(select|review|assess|look at)\b", question):
        return "select", item[0].upper()
    if active_check:
        report = re.fullmatch(r"(?:new evidence|evidence)\s*:\s*(pass|fail)\s+(.+)", line, re.IGNORECASE)
        if report:
            return "submit", f"{active_check} {report[1].lower()} {report[2]}"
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
