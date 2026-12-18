"""
WattWise AI - one-step environment setup.

Run it with any Python 3.10 - 3.13:

    python setup_env.py            create .venv, install requirements, prepare .env
    python setup_env.py --check    only show what it detected and what it would do
    python setup_env.py --run      set up (if needed) and start the app
    python setup_env.py --recreate delete .venv and build it again

It checks the computer first:

* Normal computers (Windows/Mac/Linux on Intel, AMD or Apple chips):
  a plain virtual environment and "pip install -r requirements.txt".
* Windows on an ARM processor with ARM64 Python: some packages (for example
  pyarrow, which Streamlit needs) have no ready-made ARM64 build, so pip tries
  to compile them and fails or takes very long. Here the script uses a
  64-bit (x64) Python instead, which Windows runs without any problem.
  If none is installed it offers to install one with winget.

requirements.txt is not changed by this script.
"""

import os
import platform
import re
import shutil
import subprocess
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_DIR = os.path.join(PROJECT_DIR, ".venv")
REQUIREMENTS = os.path.join(PROJECT_DIR, "requirements.txt")
ENV_FILE = os.path.join(PROJECT_DIR, ".env")

MIN_PYTHON = (3, 10)
MAX_PYTHON = (3, 13)
WINGET_ID = "Python.Python.3.12"
PYTHON_DOWNLOAD = "https://www.python.org/downloads/windows/"


# ---------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------

def detect_system():
    """What this Python and this computer are."""

    machine = platform.machine().upper()

    return {
        "os": platform.system(),
        "machine": machine,
        "python": sys.version_info[:2],
        "python_path": sys.executable,
        "native_arm_windows": (
            platform.system() == "Windows"
            and machine in ("ARM64", "AARCH64")
        ),
    }


def probe_python(path):
    """(machine, (major, minor)) of a Python executable, or None if it fails."""

    code = (
        "import platform, sys; "
        "print(platform.machine().upper(), "
        "sys.version_info[0], sys.version_info[1])"
    )

    try:
        result = subprocess.run(
            [path, "-c", code],
            capture_output=True, text=True, timeout=30
        )
        machine, major, minor = result.stdout.split()
        return machine, (int(major), int(minor))

    except Exception:
        return None


def is_x64_python(probe):
    """True for a 64-bit Intel/AMD Python of a supported version."""

    if probe is None:
        return False

    machine, version = probe

    return (
        machine in ("AMD64", "X86_64")
        and MIN_PYTHON <= version <= MAX_PYTHON
    )


def parse_launcher_paths(text):
    """Executable paths from the output of 'py -0p'."""

    paths = []

    for line in text.splitlines():
        match = re.search(r"([A-Za-z]:\\.*?python[w]?\.exe)", line, re.I)
        if match:
            paths.append(match.group(1).strip())

    return paths


def candidate_pythons():
    """Places where another Python may be installed on Windows."""

    found = []

    try:
        launcher = subprocess.run(
            ["py", "-0p"], capture_output=True, text=True, timeout=30
        )
        found += parse_launcher_paths(launcher.stdout + launcher.stderr)
    except Exception:
        pass

    roots = [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "Python"),
        os.environ.get("ProgramFiles", ""),
    ]

    for root in roots:
        if root and os.path.isdir(root):
            for name in sorted(os.listdir(root)):
                if name.lower().startswith("python3"):
                    found.append(os.path.join(root, name, "python.exe"))

    unique = []

    for path in found:
        if path not in unique and os.path.isfile(path):
            unique.append(path)

    return unique


def find_x64_python(candidates=None, probe=probe_python):
    """First installed Python that is a supported 64-bit Intel/AMD build."""

    for path in (candidates if candidates is not None else candidate_pythons()):
        if is_x64_python(probe(path)):
            return path

    return None


def choose_plan(system, x64_finder=find_x64_python):
    """
    Decide which Python builds the environment.

    Returns (base_python_or_None, explanation).
    """

    if not system["native_arm_windows"]:
        if not (MIN_PYTHON <= system["python"] <= MAX_PYTHON):
            return None, (
                "Python %d.%d is outside the supported range %d.%d - %d.%d."
                % (system["python"] + MIN_PYTHON + MAX_PYTHON)
            )

        return system["python_path"], (
            "Standard setup: %s %s, Python %d.%d."
            % ((system["os"], system["machine"]) + system["python"])
        )

    x64 = x64_finder()

    if x64:
        return x64, (
            "Windows on ARM with ARM64 Python detected. Some packages have no "
            "ARM64 build, so the 64-bit Python at\n  %s\nwill be used instead." % x64
        )

    return None, (
        "Windows on ARM with ARM64 Python detected, and no 64-bit (x64) "
        "Python was found."
    )


# ---------------------------------------------------------------------------
# Actions
# ---------------------------------------------------------------------------

def ask(question):
    try:
        return input(question + " [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def install_x64_python():
    """Offer to install 64-bit Python 3.12 with winget. Returns True if run."""

    if not shutil.which("winget"):
        return False

    print("\nwinget can install the 64-bit Python 3.12 for your user only.")

    if not ask("Install it now?"):
        return False

    command = [
        "winget", "install", "-e", "--id", WINGET_ID,
        "--architecture", "x64", "--scope", "user",
        "--accept-package-agreements", "--accept-source-agreements",
    ]

    print("Running:", " ".join(command))

    return subprocess.run(command).returncode == 0


def venv_python():
    if os.name == "nt":
        return os.path.join(VENV_DIR, "Scripts", "python.exe")
    return os.path.join(VENV_DIR, "bin", "python")


def run(command, **kwargs):
    print("\n> " + " ".join(command))
    return subprocess.run(command, **kwargs).returncode == 0


def prepare_env_file():
    """Create .env with an empty key if it does not exist; never overwrite."""

    if not os.path.exists(ENV_FILE):
        with open(ENV_FILE, "w", encoding="utf-8") as handle:
            handle.write("GEMINI_API_KEY=\n")
        print("\nCreated .env - open it and paste your key after GEMINI_API_KEY=")
        return

    with open(ENV_FILE, encoding="utf-8") as handle:
        content = handle.read()

    if not re.search(r"^GEMINI_API_KEY=\S+", content, re.M):
        print("\n.env exists but GEMINI_API_KEY has no value yet. "
              "Paste your key after GEMINI_API_KEY=")
    else:
        print("\n.env found with a GEMINI_API_KEY value.")


def main(argv):
    system = detect_system()

    print("Computer : %s, processor %s" % (system["os"], system["machine"]))
    print("Python   : %d.%d at %s" % (system["python"] + (system["python_path"],)))

    base, message = choose_plan(system)
    print("\n" + message)

    if base is None and system["native_arm_windows"] and "--check" not in argv:
        if install_x64_python():
            base = find_x64_python()
            if base:
                print("\nFound the new 64-bit Python: " + base)

    if base is None:
        print("\nNo suitable Python available.")
        if system["native_arm_windows"]:
            print("Install 64-bit Python 3.12 (the 'Windows installer (64-bit)')")
            print("from " + PYTHON_DOWNLOAD + " then run this script again.")
        return 1

    if "--check" in argv:
        print("\nCheck only - nothing was changed.")
        print("Would build .venv with: " + base)
        return 0

    if "--recreate" in argv and os.path.isdir(VENV_DIR):
        print("\nRemoving the old .venv ...")
        shutil.rmtree(VENV_DIR)

    # An existing .venv built with the wrong kind of Python must not be reused
    if os.path.isfile(venv_python()):
        existing = probe_python(venv_python())

        if system["native_arm_windows"] and not is_x64_python(existing):
            print("\n.venv was built with ARM64 Python and cannot install the")
            print("requirements. Run again with:  python setup_env.py --recreate")
            return 1

    if not os.path.isfile(venv_python()):
        if not run([base, "-m", "venv", VENV_DIR]):
            print("\nCould not create .venv")
            return 1

    python = venv_python()

    if not run([python, "-m", "pip", "install", "--upgrade", "pip"]):
        return 1

    if not run([python, "-m", "pip", "install", "-r", REQUIREMENTS]):
        print("\nInstall failed. Read the error above; if it mentions building")
        print("a wheel, send it to your team lead with the lines printed at the top.")
        return 1

    prepare_env_file()

    activate = (
        r".venv\Scripts\Activate.ps1" if os.name == "nt"
        else "source .venv/bin/activate"
    )

    print("\nSetup finished.")
    print("Start the app any time with:")
    print("    " + activate)
    print("    streamlit run app.py")

    if "--run" in argv:
        return subprocess.run(
            [python, "-m", "streamlit", "run", os.path.join(PROJECT_DIR, "app.py")]
        ).returncode

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
