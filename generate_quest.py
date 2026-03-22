import json
import random

TASK_FILE = "tasks.json"
TCM_FILE = "tcm.json"


def load_data(filename):
    with open(filename, "r", encoding="utf-8") as f:
        return json.load(f)


def flatten_entries(data, key):
    entries = []
    for category, items in data.get(key, {}).items():
        for item in items:
            entries.append({"type": category, **item})
    return entries


def pick_random_task(entries):
    return random.choice(entries)


def get_possible_next_types(tcm, current_type):
    return tcm.get("tasks_connectivity", {}).get(current_type, [])


def filter_tasks_by_tag(tasks, tag):
    return [t for t in tasks if tag in t.get("tags", [])]


def build_quest(chosen_tasks, sequential=False, devided=False, sequential_list=None, devided_list=None, alternatives=None, event=None, optionals=None):
    lines = ["\n--- DnD Quest Generator ---\n"]
    if event:
        lines.append(f"Event: {event['description']}")
        lines.append("")
    lines.append("Tasks:")
    sequential_added = False
    devided_added = False
    for i, t in enumerate(chosen_tasks, 1):
        sufix = ""
        if i < len(chosen_tasks)-1:
            if sequential and sequential_list and t['type'] in sequential_list and not sequential_added:
                sufix = " (multiple steps)"
                sequential_added = True
            elif devided and devided_list and t['type'] in devided_list and not devided_added:
                sufix = " (multiple targets)"
                devided_added = True
        lines.append(f"  {i} {t['description']}{sufix}")

        if t.get("personal_hook"):
            lines.append(f"    Personal hook: {t['personal_hook']['description']}")

        if alternatives and i in alternatives:
            alt = alternatives[i]
            lines.append(f"    Alternative: {alt['description']}")

        if optionals and i-1 in optionals:
            opt = optionals[i-1]
            lines.append(f"    Optional: {opt['description']}")

    return "\n".join(lines)


def generate_quest( tasks_number=3, arc_ending=False, sequential=False, devided=False, alternative_task=False, event=False, optional_task=False, personal_hook=False):
    data = load_data(TASK_FILE)
    tcm = load_data(TCM_FILE)
    all_tasks = flatten_entries(data, "tasks")
    all_events = flatten_entries(data, "events") if "events" in data else []

    chosen_event = None
    if event and all_events:
        chosen_event = pick_random_task(all_events)

    # Optionally filter by tag from event
    if random.choice([True, False]) and chosen_event:  # 50% chance
        prev_tags = chosen_event.get("tags", [])
        if prev_tags:
            tag = random.choice(prev_tags)
            type_tasks = filter_tasks_by_tag(all_tasks, tag)
        else:
            type_tasks = all_tasks
    else:
        all_tasks = all_tasks

    # Choose first task randomly
    first_task = pick_random_task(all_tasks)
    chosen_tasks = [first_task]

    for i in range(tasks_number - 1):  # for second and subsequent tasks
        current_type = chosen_tasks[-1]["type"]
        possible_types = get_possible_next_types(tcm, current_type)
        if not possible_types:
            # If no possible next types, pick any
            next_type = random.choice(list(tcm["tasks_connectivity"].keys()))
        else:
            # For the third task (i == 1), filter by endings
            if i == tasks_number - 2:  # if this is the last task to choose
                if arc_ending:
                    ending_types = tcm.get("arc_endings", [])
                else:
                    ending_types = tcm.get("quest_endings", [])
                possible_types = [t for t in possible_types if t in ending_types]
                if not possible_types:
                    # Fallback to original possible_types if none match endings
                    possible_types = get_possible_next_types(tcm, current_type)
            next_type = random.choice(possible_types)

        # Filter tasks by next_type
        type_tasks = [t for t in all_tasks if t["type"] == next_type]

        # Optionally filter by tag from previous task
        if random.choice([True, False]):  # 50% chance
            prev_tags = chosen_tasks[-1].get("tags", [])
            if prev_tags:
                tag = random.choice(prev_tags)
                type_tasks = filter_tasks_by_tag(type_tasks, tag)

        if type_tasks:
            next_task = pick_random_task(type_tasks)
        else:
            # If no tasks match, pick any of the type
            type_tasks = [t for t in all_tasks if t["type"] == next_type]
            next_task = pick_random_task(type_tasks) if type_tasks else pick_random_task(all_tasks)

        chosen_tasks.append(next_task)

    alternatives = {}
    if alternative_task:
        # Pick 1 or 2 tasks to find alternatives for (positions 1 and 2)
        num_alt = random.choice([1, 2])
        positions = [1, 2]
        random.shuffle(positions)
        for pos in positions[:num_alt]:
            if pos < len(chosen_tasks):
                prev_type = chosen_tasks[pos-1]["type"]
                next_type = chosen_tasks[pos+1]["type"] if pos+1 < len(chosen_tasks) else None
                current_type = chosen_tasks[pos]["type"]
                
                # Find alternative types
                possible_alt_types = [t for t in get_possible_next_types(tcm, prev_type) 
                                    if t != current_type and (next_type is None or next_type in get_possible_next_types(tcm, t))]
                if possible_alt_types:
                    alt_type = random.choice(possible_alt_types)
                    alt_tasks = [t for t in all_tasks if t["type"] == alt_type]
                    if alt_tasks:
                        alternatives[pos] = random.choice(alt_tasks)

    # Assign a personal hook to one of the chosen tasks (if requested)
    if personal_hook and data.get("personal_hooks"):
        hook = pick_random_task(data["personal_hooks"])
        if chosen_tasks:
            target_index = random.randrange(len(chosen_tasks))
            chosen_tasks[target_index]["personal_hook"] = hook

    optionals = {}
    if optional_task:
        # Add optional task to 1st or 2nd task
        pos = random.choice([0, 1])
        optionals[pos] = pick_random_task(all_tasks)

    quest = build_quest(chosen_tasks, sequential, devided, tcm.get("sequential"), tcm.get("devided"), alternatives, chosen_event, optionals)
    return quest


def main():
    quest = generate_quest(tasks_number=3,
                           sequential=True,
                           devided=True,
                           alternative_task=False,
                           event=True,
                           optional_task=True,
                           personal_hook=False)
    print(quest)


if __name__ == "__main__":
    main()
