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


def build_quest(chosen_tasks, sequential=False, devided=False, sequential_list=None, devided_list=None):
    lines = ["\n--- DnD Quest Generator ---\n"]
    lines.append("Tasks:")
    sequential_added = False
    devided_added = False
    for i, t in enumerate(chosen_tasks, 1):
        lines.append(f"  {i}. [{t['type'].title()}] {t['tags']} ({t['id']}): {t['description']}")
        if sequential and sequential_list and t['type'] in sequential_list and not sequential_added:
            lines.append("    multiple steps")
            sequential_added = True
        elif devided and devided_list and t['type'] in devided_list and not devided_added:
            lines.append("    multiple targets")
            devided_added = True

    return "\n".join(lines)


def generate_quest(arc_ending=False, sequential=False, devided=False):
    data = load_data(TASK_FILE)
    tcm = load_data(TCM_FILE)
    all_tasks = flatten_entries(data, "tasks")

    # Choose first task randomly
    first_task = pick_random_task(all_tasks)
    chosen_tasks = [first_task]

    for i in range(2):  # for second and third tasks
        current_type = chosen_tasks[-1]["type"]
        possible_types = get_possible_next_types(tcm, current_type)
        if not possible_types:
            # If no possible next types, pick any
            next_type = random.choice(list(tcm["tasks_connectivity"].keys()))
        else:
            # For the third task (i == 1), filter by endings
            if i == 1:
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

    quest = build_quest(chosen_tasks, sequential, devided, tcm.get("sequential"), tcm.get("devided"))
    return quest


def main():
    quest = generate_quest(sequential=True, devided=True)
    print(quest)


if __name__ == "__main__":
    main()
