"""Choose the simulator type and runtime together, excluding multi-display devices."""
import json
import re
import sys


def target(inventory):
    choices = []
    for runtime in inventory["runtimes"]:
        if not runtime.get("isAvailable") or not runtime["name"].startswith("iOS "):
            continue
        version = tuple(int(v) for v in re.findall(r"\d+", runtime["version"]))
        for device in runtime.get("supportedDeviceTypes", inventory["devicetypes"]):
            name = device["name"]
            if not re.match(r"^iPhone [0-9]", name):
                continue
            priority = {"iPhone 16 Pro Max": 2, "iPhone 17": 1}.get(name, 0)
            choices.append((priority, version, device["identifier"], runtime["identifier"]))
    if not choices:
        raise ValueError("No compatible single-display iPhone simulator runtime")
    return max(choices)[2:]


if __name__ == "__main__":
    with open(sys.argv[1]) as file:
        print(*target(json.load(file)))
