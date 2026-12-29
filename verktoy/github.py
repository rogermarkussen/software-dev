import json
import time

from verktoy.skall import Stopp, Utfall, git, kjor

ACTIONS = 15368
JOBB = "port"
PAUSER = (2, 4, 8, 16, 0)
RODE = {"failure", "timed_out"}


class GitHub:
    def __init__(self):
        svar = kjor("gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner")
        self.repo = svar.stdout.strip()

    def api(self, sti, *argumenter, krev=True, inn=None):
        ekstra = ["--input", "-"] if inn is not None else []
        kropp = json.dumps(inn) if inn is not None else None
        svar = kjor(
            "gh", "api", f"repos/{self.repo}{sti}", *argumenter, *ekstra, inn=kropp, krev=krev
        )
        return json.loads(svar.stdout or "null") if not svar.returncode else None

    def dommer(self, sha):
        svar = self.api(f"/commits/{sha}/status?per_page=100")
        kontroller = [s for s in svar["statuses"] if s["context"].startswith("kontroll/")]
        return {s["context"].split("/", 1)[1]: s["state"] == "success" for s in kontroller}

    def dom(self, sha, modell, godkjent, tekst):
        status = {
            "state": "success" if godkjent else "failure",
            "context": f"kontroll/{modell}",
            "description": tekst.splitlines()[0][:140],
        }
        self.api(f"/commits/{sha}/comments", inn={"body": tekst})
        self.api(f"/statuses/{sha}", inn=status)

    def utfall(self, sha):
        sti = f"/commits/{sha}/check-runs?check_name={JOBB}&app_id={ACTIONS}&filter=all"
        svar = self.api(sti, krev=False) or {"check_runs": []}
        ender = {kjoring["conclusion"] for kjoring in svar["check_runs"]}
        if ender & RODE:
            return Utfall.ROD
        return Utfall.GRONN if "success" in ender else Utfall.UAVKLART

    def vent(self, shaer, sekunder):
        frist = time.monotonic() + sekunder
        while True:
            svar = {sha: self.utfall(sha) for sha in shaer}
            if Utfall.UAVKLART not in svar.values() or time.monotonic() > frist:
                return svar
            time.sleep(4)

    def flytt_main(self, sha, pauser=PAUSER):
        nokkel = git("config", "--get", "ko.nokkel", krev=False)
        if not nokkel:
            raise Stopp("Køen mangler nøkkelen til main. Kjør just las.")
        ssh = (
            f"ssh -F none -i '{nokkel}' -o IdentitiesOnly=yes -o IdentityAgent=none"
            f" -o UserKnownHostsFile='{nokkel}.known_hosts' -o StrictHostKeyChecking=yes"
        )
        kommando = ("git", "push", f"git@github.com:{self.repo}.git", f"{sha}:refs/heads/main")
        for pause in pauser:
            svar = kjor(*kommando, krev=False, miljo={"GIT_SSH_COMMAND": ssh})
            if not svar.returncode:
                return
            time.sleep(pause)
        raise Stopp(f"GitHub avviste landingen av {sha[:7]}:\n{svar.stderr}")

    def si_fra(self, sha, grunn, provd=None):
        status = {"state": "failure", "context": "ko", "description": grunn[:140]}
        if provd:
            status["target_url"] = f"https://github.com/{self.repo}/commit/{provd}/checks"
        self.api(f"/statuses/{sha}", inn=status)
