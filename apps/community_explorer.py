"""Run with: streamlit run apps/community_explorer.py -- --bundle PATH.zip."""
import argparse
from pathlib import Path
import zipfile
from time import perf_counter

import streamlit as st

from reddit_sna.visualization import read_bundle, build_view
from reddit_sna.visualization.bundle import sha
from reddit_sna.visualization.component import render_explorer
from reddit_sna.visualization.frames import prepare_cohort
from reddit_sna.visualization.catalog import read_catalog
from reddit_sna.visualization.bundle import safe_path
from reddit_sna.visualization.runtime import ViewStore,read_header

st.set_page_config(page_title="Community Atlas",page_icon=None,layout="wide",initial_sidebar_state="collapsed")


@st.cache_resource(show_spinner=False,max_entries=2)
def load(path, expected_hash, size, modified):
    # File metadata invalidates the cache; full hashes are checked only on load.
    if sha(path) != expected_hash:
        raise ValueError('Bundle changed while loading')
    data=read_bundle(path)
    return data,{cid:prepare_cohort(c) for cid,c in data['cohorts'].items()}


@st.cache_data(show_spinner=False)
def fingerprint(path,size,modified):
    return sha(path)


@st.cache_data(show_spinner=False,max_entries=24)
def header(path,digest,size,modified):
    return read_header(path,digest)


@st.cache_data(show_spinner=False,max_entries=24)
def view(path,digest,size,modified,cohort_id,selection,_manifest):
    # Crucially, the heavy loader is invoked only after both view caches miss.
    return ViewStore(Path(path).parent/'.view-cache').get(path,digest,_manifest,cohort_id,selection,load)


def main():
    started=perf_counter()
    parser=argparse.ArgumentParser()
    parser.add_argument("--bundle",type=Path)
    parser.add_argument("--catalog",type=Path,default=Path("artifacts/explorer/catalog-v2/catalog.json"))
    args=parser.parse_args()
    # The fixed host toolbar otherwise covers the top half of both selectors.
    st.markdown("<style>.stApp{background:#f1f5f9}.block-container{padding:0.5rem 1rem 0.25rem!important;max-width:100%!important}header[data-testid=stHeader]{display:none}</style>",unsafe_allow_html=True)
    if args.bundle is None and not args.catalog.is_file():
        args.bundle=Path('artifacts/explorer/community-explorer-verified.zip')
    if args.bundle is not None and not args.bundle.is_file():
        st.title('Community Atlas')
        st.info('Choose a verified explorer data package.')
        st.code('streamlit run apps/community_explorer.py -- --catalog PATH_TO_CATALOG')
        return
    try:
        left,right=st.columns([2,3],vertical_alignment='bottom')
        with left:st.markdown('**Community Atlas**')
        if args.bundle is None:
            entries=read_catalog(args.catalog)
            choices={e['cohort_id']:e['title'] for e in entries}
            with right:
                dataset,period=st.columns([2,1])
                with dataset:cohort=st.selectbox('Dataset',list(choices),format_func=lambda c:choices[c],label_visibility='collapsed')
                periods=[e for e in entries if e['cohort_id']==cohort]
                with period:period_id=st.selectbox('Period',[e['id'] for e in periods],format_func=lambda i:next(e['period'] for e in periods if e['id']==i),index=min(1,len(periods)-1),key='period_'+cohort,label_visibility='collapsed')
            entry=next(e for e in periods if e['id']==period_id)
            path=safe_path(args.catalog.resolve().parent,entry['archive'])
            digest=entry['sha256']
        else:
            path=args.bundle.resolve();stat=path.stat()
            digest=fingerprint(str(path),stat.st_size,stat.st_mtime_ns)
            cohort=None
        stat=path.stat()
        manifest=header(str(path),digest,stat.st_size,stat.st_mtime_ns)
        catalog={row['id']:row for row in manifest['cohorts']}
        if cohort is None:
            with right:cohort=st.selectbox('Dataset',sorted(catalog),format_func=lambda c:catalog[c]['title'],label_visibility='collapsed')
        scope=manifest['bundle_id']+':'+cohort
        component_key='community_atlas'
        component_state=st.session_state.get(component_key)
        request=getattr(component_state,'selection',None)
        if request and request.get('bundle_id')==manifest['bundle_id'] and request.get('cohort_id')==cohort:
            if request.get('request_id')!=st.session_state.get('handled_'+scope):
                proposed={k:request[k] for k in ('bundle_id','cohort_id','month','community_id')} if request.get('community_id') else None
                st.session_state['focus_'+scope]=proposed
                st.session_state['handled_'+scope]=request['request_id']
        selection=st.session_state.get('focus_'+scope)
        with st.spinner('Preparing view…'):
            payload=view(str(path),digest,stat.st_size,stat.st_mtime_ns,cohort,selection,manifest)
        payload['response_request_id']=st.session_state.get('handled_'+scope)
        payload['server_prepare_ms']=round((perf_counter()-started)*1000,1)
        render_explorer(payload,key=component_key)
    except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile) as error:
        st.error("The explorer could not load a verified dataset. No graph or result has been substituted.")
        st.code(str(error))
        st.caption("Verify the archive checksum, use a fresh export and retry. The research pipeline is unchanged.")


main()
