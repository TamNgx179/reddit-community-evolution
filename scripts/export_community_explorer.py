"""Export verified monthly graph evidence without refitting models or labels."""
import argparse
import json
from pathlib import Path
import tomllib

from reddit_sna.visualization.bundle import export_bundle, export_cohort, safe_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root",type=Path,required=True)
    parser.add_argument("--config",type=Path,default=Path("configs/community_explorer.toml"))
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output exists. Choose a new destination.")
    config = tomllib.loads(args.config.read_text(encoding="utf-8"))
    cohorts = [export_cohort(safe_path(args.artifact_root,item["source"]),item["id"],item["title"],config["months"])
               for item in config["cohorts"]]
    print(json.dumps(export_bundle(cohorts,args.output),indent=2))


if __name__ == "__main__":
    main()
