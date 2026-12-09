"""Prime small derived views so dataset/year switching avoids full graph loads."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
from time import perf_counter

from reddit_sna.visualization.catalog import read_catalog
from reddit_sna.visualization.bundle import safe_path
from reddit_sna.visualization.runtime import ViewStore,read_header,uncached_loader


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalog',type=Path,default=Path('artifacts/explorer/catalog-v2/catalog.json'))
    parser.add_argument('--communities',type=int,default=2)
    args=parser.parse_args();store=ViewStore(args.catalog.resolve().parent/'.view-cache')
    loader=lru_cache(maxsize=1)(uncached_loader)
    for entry in read_catalog(args.catalog):
        start=perf_counter();path=safe_path(args.catalog.resolve().parent,entry['archive'])
        manifest=read_header(path,entry['sha256'])
        overview=store.get(path,entry['sha256'],manifest,entry['cohort_id'],None,loader)
        for community in overview['frames'][0]['communities'][:max(0,args.communities)]:
            selection=dict(bundle_id=manifest['bundle_id'],cohort_id=entry['cohort_id'],
                month=entry['months'][0],community_id=community['id'])
            store.get(path,entry['sha256'],manifest,entry['cohort_id'],selection,loader)
        print(json.dumps(dict(period=entry['id'],elapsed_s=round(perf_counter()-start,3))),flush=True)


if __name__=='__main__':main()
