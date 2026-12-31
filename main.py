"""A bounded tool loop with a deterministic demo planner and a local model option."""
import argparse
import json
from urllib.request import Request, urlopen

TICKETS = {"BT-42": {"component": "Bluetooth", "version": "4.2"}}
RELEASES = {"Bluetooth": {"fixed_in": "4.3"}}
SKILLS = {
    "triage": ("ticket",),
    "investigate": ("ticket", "release"),
}


def demo(context):
    """Scripted policy for repeatable offline runs."""
    facts = context["facts"]
    if "ticket" not in facts:
        return {"action": "ticket", "key": context["id"]}
    if "release" in context["allowed"] and "release" not in facts:
        return {"action": "release", "key": facts["ticket"]["component"]}
    return {"action": "finish"}


def local_model(model):
    """Ask a local Ollama model to choose one action at a time."""
    def plan(context):
        instruction = (
            'Choose one allowed missing lookup, then finish. Return JSON only. '
            'Use {"action":"ticket","key":"<id>"} first. For release use '
            '{"action":"release","key":"<component from ticket>"}. '
            'Once all allowed facts are present return {"action":"finish"}.\n'
        )
        body = {"model": model, "stream": False, "format": "json",
                "prompt": instruction + json.dumps(context)}
        request = Request("http://127.0.0.1:11434/api/generate",
                          data=json.dumps(body).encode(),
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=30) as response:
            return json.loads(json.load(response)["response"])
    return plan


def run(ticket_id, skill, planner=demo, budget=4):
    allowed = SKILLS[skill]
    facts, trace = {}, []

    def result(status):
        return {"status": status, "facts": facts, "trace": trace}

    for _ in range(budget):
        context = {"id": ticket_id, "allowed": allowed, "facts": facts}
        try:
            proposal = planner(json.loads(json.dumps(context)))
        except (OSError, ValueError, KeyError, TypeError):
            return result("planner_error")
        if not isinstance(proposal, dict):
            return result("invalid_proposal")
        action = proposal.get("action")
        if proposal == {"action": "finish"}:
            return result("complete" if set(facts) == set(allowed) else "incomplete")
        if action not in allowed:
            return result("denied")
        if set(proposal) != {"action", "key"} or not isinstance(proposal["key"], str):
            return result("invalid_proposal")
        if action in facts:
            return result("repeated_action")
        if action == "ticket":
            expected, source = ticket_id, TICKETS
        else:
            if "ticket" not in facts:
                return result("missing_dependency")
            expected, source = facts["ticket"]["component"], RELEASES
        if proposal["key"] != expected:
            return result("wrong_key")
        trace.append(proposal)
        if expected not in source:
            return result("no_evidence")
        facts[action] = source[expected].copy()
    return result("budget_exhausted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skill", choices=SKILLS, default="investigate")
    parser.add_argument("--ticket", default="BT-42")
    parser.add_argument("--budget", type=int, default=4)
    parser.add_argument("--ollama", metavar="MODEL", help="opt into a local model")
    args = parser.parse_args()
    if args.budget < 1:
        parser.error("budget must be positive")
    policy = local_model(args.ollama) if args.ollama else demo
    print(json.dumps(run(args.ticket, args.skill, policy, args.budget), indent=2))
