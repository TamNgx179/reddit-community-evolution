"""Export declared real cohorts in bounded, independently verified periods."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from reddit_sna.visualization.bundle import export_cohort, export_bundle, json_bytes
from reddit_sna.contracts import next_month

SOURCES = [('college','College admissions','college-admissions-001'),
           ('hockey','Hockey','hockey-community-001'),
           ('ideological','Political discussion','ideological-001')]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--artifact-root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    if (args.output/'catalog.json').exists():
        p.error('Catalog already exists. Choose a new destination.')
    entries=[]
    for cid,title,source in SOURCES:
        for year in range(2015,2019):
            months=[];m=f'{year}-01';last=f'{year}-12' if year<2018 else '2018-09'
            while m<=last:months.append(m);m=next_month(m)
            cohort=export_cohort(args.artifact_root/'prospective'/source,cid,title,months)
            def save(part,period):
                name=f'{cid}-{period}.zip';target=args.output/name
                if target.exists():
                    from reddit_sna.visualization import read_bundle
                    from reddit_sna.visualization.bundle import sha
                    existing=read_bundle(target)
                    if json_bytes(existing['cohorts'][cid])!=json_bytes(part):raise ValueError('Existing period differs from verified source')
                    result=dict(archive_sha256=sha(target),archive_bytes=target.stat().st_size)
                else:result=export_bundle([part],target)
                entries.append(dict(id=f'{cid}-{period}',cohort_id=cid,title=title,period=period,
                    months=part['months'],archive=name,sha256=result['archive_sha256'],bytes=result['archive_bytes']))
                print(f'{cid} {period}: {result["archive_bytes"]} bytes',flush=True)
            try:save(cohort,str(year))
            except ValueError as error:
                if 'budget' not in str(error) and 'oversized' not in str(error):raise
                for start,stop,label in [(0,6,'H1'),(6,len(months),'H2')]:
                    if stop-start<2:continue
                    part=export_cohort(args.artifact_root/'prospective'/source,cid,title,months[start:stop])
                    save(part,f'{year}-{label}')
    data=dict(schema_version=1,created_utc=datetime.now(timezone.utc).isoformat(),entries=entries)
    (args.output/'catalog.json').write_bytes(json_bytes(data))
    print(f'COMPLETE: {len(entries)} periods',flush=True)


if __name__=='__main__':main()
