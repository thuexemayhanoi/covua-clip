"""Export the scoring request of finished episodes for a judge of the session (API account at its limit; owner, 27/12/2026).

    . work/season03/env.sh; python3 -m season03.session_judge WCL088 WCL093

Prints one folder per episode (work/phien/<key>). Give each folder to one fresh agent with PROMPT below, unchanged; it writes
answer.json there. Then reopen the qa stage if it was recorded with null scores and run, with CLAUDE_QUA_PHIEN=1:
    python3 -m season01.run --ep WCL088
One judging per film: a film that fails is not judged again unless its picture or script changed."""
import json
import os
import sys

PROMPT = """You are an independent judge answering one self-contained request. The folder is {folder}

1. Read system.md there: it is your full instruction for the judging. Read user.md: the request. It names images as [image: path]; open EVERY one of them with the Read tool, in order, before scoring. Read schema.json: the exact JSON shape of your answer.
2. Judge strictly as system.md says, from the images and the text of user.md only. Do not open any other file of the repository, and do not use anything else you may know about this project (earlier results, targets, pass marks): your scores must be your own. Nobody needs a particular result; an unjustified high score and an unjustified low score are equally wrong. Decimals such as 7.5 are fine.
3. Write your answer as pure JSON (no code fence) to answer.json in that same folder, matching schema.json exactly (all required keys, no extra keys). Check it parses with python3 and the jsonschema package. Write nothing else anywhere.

Reply only with "done" and the scores as one line of JSON."""


def main() -> None:
    os.environ["CLAUDE_QUA_PHIEN"] = "1"
    from quality_control import qa_v3 as Q
    from season01 import run as S
    for ep in sys.argv[1:]:
        v3 = Q.WORK / "episodes" / ep / "v3"
        r = Q.judge(S.master_path(ep), ep, json.loads((v3 / "timeline.json").read_text()), json.loads((v3 / "battle.json").read_text()))
        print(ep, r.get("skipped") or "already answered")


if __name__ == "__main__":
    main()
