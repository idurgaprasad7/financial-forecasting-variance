"""Run the full pipeline: load -> forecast -> variance SQL, commentary and reports."""
import runpy
for step in ["src/01_load.py", "src/02_forecast.py", "src/03_build_reports.py"]:
    print(f"\n### {step}")
    runpy.run_path(step, run_name="__main__")
