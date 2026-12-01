# A minimal agent loop with a fake "LLM" so it runs anywhere (swap in a real model later).
def fake_llm(goal, observations):
    if not observations:
        return {"tool": "calculator", "input": "17 * 23"}
    return {"final": f"{goal}: {observations[-1]}"}


TOOLS = {"calculator": lambda expr: eval(expr, {"__builtins__": {}})}


def run(goal):
    obs = []
    for step in range(5):
        action = fake_llm(goal, obs)
        if "final" in action:
            return action["final"], step
        obs.append(TOOLS[action["tool"]](action["input"]))
    return None, step


print(run("17 times 23"))
