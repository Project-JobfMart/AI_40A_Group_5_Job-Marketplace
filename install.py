
import argparse
import pathlib
import re
import shutil
import sys

HERE = pathlib.Path(__file__).parent
MARK = "# JOB-APPLICATION-FEATURE"
SNIPPET = (f"    {MARK} (User Story #14)\n"
           "    from app.applications_feature import init_app as init_applications\n"
           "    init_applications(app, init_db)\n\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    root = pathlib.Path(args.project).resolve()
    init = root / "app" / "__init__.py"
    if not init.exists():
        sys.exit(f"Not a project root (missing {init}).")

    files = [p for p in HERE.rglob("*") if p.is_file() and p.relative_to(HERE).parts[0] in ("app", "tests", "sql")]
    clashes = [p for p in files if (root / p.relative_to(HERE)).exists()
               and (root / p.relative_to(HERE)).read_bytes() != p.read_bytes()]
    if clashes and not args.force:
        print("These files already exist and differ (re-run with --force to overwrite):")
        for p in clashes:
            print("  ", p.relative_to(HERE))
        sys.exit(1)
    for p in files:
        dest = root / p.relative_to(HERE)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dest)
    print(f"Copied {len(files)} files.")

    text = init.read_text(encoding="utf-8")
    if MARK in text:
        print("app/__init__.py already patched.")
    else:
        matches = list(re.finditer(r"^    return app\s*$", text, re.M))
        if not matches:
            sys.exit("Could not find `return app` in create_app(); add the 3 lines from README step 3 by hand.")
        pos = matches[-1].start()
        init.write_text(text[:pos] + SNIPPET + text[pos:], encoding="utf-8")
        print("Patched app/__init__.py (registers the blueprint and creates the table).")

    print("""
Two manual one-line edits remain:
  1) templates/job_detail.html  ->  where the Apply button should appear add:
         {% include "applications/_apply_widget.html" %}
  2) templates/base.html (navigation, job seeker links)  ->  add:
         <a href="{{ url_for('application.my_applications') }}">My Applications</a>
Then restart the app. Run the tests:  pytest tests/applications
""")


if __name__ == "__main__":
    main()
