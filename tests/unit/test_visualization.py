"""File-backed checks for portable graph evidence, lineage and display budgets."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

from reddit_sna.visualization import export_bundle, read_bundle, build_view
from reddit_sna.visualization.bundle import export_cohort, json_bytes, sha, validate_cohort, safe_path
from reddit_sna.visualization.frames import prepare_cohort
from reddit_sna.visualization.catalog import read_catalog, verified_catalog_path


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)


def seal(path, **metadata):
    data={'status':'complete',**metadata,'artifact_hashes':{
        p.relative_to(path).as_posix():sha(p) for p in path.rglob('*') if p.is_file() and p.name!='complete.json'}}
    (path/'complete.json').write_bytes(json_bytes(data))


def source(root):
    """Two explicit graphs: one four-person group splits into two pairs."""
    bindings={}
    for month in ['2016-01','2016-02']:
        stage=root/'stages'/('month-'+month)/'attempt-001';stage.mkdir(parents=True)
        rows=[{'month':month,'user_id':u,'community_id':('c0' if month=='2016-01' or u in ['alice','bob'] else 'c1'),'reference_id':'partition-'+month} for u in ['alice','bob','carol','dave']]
        write_csv(stage/f'memberships/{month}/membership-seed0.csv',list(rows[0]),rows)
        edges=[('alice','bob'),('carol','dave')]+([('bob','carol')] if month=='2016-01' else [])
        write_csv(stage/f'snapshots/{month}/R.csv',['month','source_user_id','target_user_id','weight'],[dict(month=month,source_user_id=a,target_user_id=b,weight=1) for a,b in edges])
        (stage/'snapshots.json').write_bytes(json_bytes(dict(graph_protocol='reply-r-v3-order1',graph_reference='graph-'+month,declared_corpora=['test-context'],months=[dict(month=month,reply_endpoints=4,undirected_edges=len(edges),graph_id='graph-id-'+month,isolates=1,observed_users=5)])))
        (stage/'detection.json').write_bytes(json_bytes(dict(canonical_seed=0,gamma=1.0,graph_reference='graph-'+month,months=[dict(month=month,runs=[dict(seed=0,reference_id='partition-'+month)])])))
        seal(stage,month=month);bindings[month]=sha(stage/'complete.json')
    samples=root/'stages/evaluation-samples/attempt-001';samples.mkdir(parents=True)
    key=dict(reference_id='study-ref',feature_month='2016-01',community_id='c0',label_month='2016-02',label_reference_id='target-ref')
    write_csv(samples/'labels.csv',list(key)+['label','eligible','reason'],[{**key,'label':'split','eligible':1,'reason':'accepted_split'}])
    write_csv(samples/'tracking.csv',list(key)+['target_community_id','match_score'],[{**key,'target_community_id':c,'match_score':0.5} for c in ['c0','c1']])
    fields=['feature_month','label_month','source_community_id','target_community_id','shared_members','inclusion_forward','inclusion_backward','accepted']
    write_csv(samples/'inclusion_pairs.csv',fields,[dict(feature_month='2016-01',label_month='2016-02',source_community_id='c0',target_community_id=c,shared_members=2,inclusion_forward=.5,inclusion_backward=1,accepted=1) for c in ['c0','c1']])
    seal(samples,reference_id='study-ref',label_reference_id='target-ref',context_corpora=['test-context'],input_month_manifests=bindings)
    return root


class VisualizationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.study=source(self.root/'study')
        self.c=export_cohort(self.study,'fixture','Synthetic test fixture',['2016-01','2016-02'])
        self.c['dataset_kind']='synthetic'

    def select(self, **updates):
        return dict(bundle_id='bundle',cohort_id='fixture',month='2016-01',community_id='c0',**updates)

    def test_sealed_source_export_roundtrip_is_portable_and_has_no_reverse_identity(self):
        before={str(p):sha(p) for p in self.study.rglob('*') if p.is_file()}
        out=self.root/'delivery.zip';meta=export_bundle([self.c],out)
        moved=self.root/'other'/'delivery.zip';moved.parent.mkdir();out.rename(moved)
        loaded=read_bundle(moved)
        self.assertEqual(loaded['cohorts']['fixture'],self.c)
        self.assertEqual(sha(moved),meta['archive_sha256'])
        self.assertEqual(before,{str(p):sha(p) for p in self.study.rglob('*') if p.is_file()})
        payload=json.dumps(loaded)
        for name in ['alice','bob','carol','dave',str(self.study)]:self.assertNotIn(name,payload)
        self.assertEqual(self.c['snapshots'][0]['counts'],dict(nodes=4,edges=3,communities=1,isolates=1,observed_users=5))

    def test_lineage_preserves_split_and_full_counts_without_prediction(self):
        v=build_view('bundle',self.c,self.select());first,last=v['frames']
        self.assertEqual(last['focus_groups'],['c0','c1'])
        self.assertEqual(first['communities'][0]['label'],'split')
        self.assertEqual(first['communities'][0]['sample_key'],dict(reference_id='study-ref',feature_month='2016-01',community_id='c0',label_month='2016-02',label_reference_id='target-ref'))
        self.assertEqual(len(first['communities'][0]['successors']),2)
        self.assertEqual(first['communities'][0]['comparison']['retained_members'],4)
        self.assertEqual(first['communities'][0]['comparison']['retained_internal_edges'],2)
        self.assertTrue(all(c['forecast'] is None for f in v['frames'] for c in f['communities']))
        self.assertTrue(all(c['status']=='loaded_range_boundary' for c in last['communities']))
        self.assertEqual({n['id']:n['position'] for n in first['nodes']},{n['id']:n['position'] for n in last['nodes']})

    def test_many_predecessors_are_followed_backwards(self):
        c=copy.deepcopy(self.c);c['links'].append(dict(feature_month='2016-01',community_id='c0',label_month='2016-02',target_community_id='c0',match_score=.2))
        # Received duplicate links must fail instead of implying extra predecessors.
        with self.assertRaises(ValueError):validate_cohort(c)
        c=copy.deepcopy(self.c)
        c['snapshots'][0]['nodes']=[list(r) for r in self.c['snapshots'][1]['nodes']]
        c['snapshots'][0]['communities']={'c0':2,'c1':2};c['snapshots'][0]['counts']['communities']=2
        c['snapshots'][1]['nodes']=[list(r) for r in self.c['snapshots'][0]['nodes']]
        c['snapshots'][1]['communities']={'c0':4};c['snapshots'][1]['counts']['communities']=1
        base=c['labels'][0];c['labels']=[{**base,'community_id':cid,'label':'merge'} for cid in ['c0','c1']]
        c['links']=[dict(feature_month='2016-01',community_id=cid,label_month='2016-02',target_community_id='c0',match_score=.5) for cid in ['c0','c1']]
        c['inclusion_pairs']=[dict(feature_month='2016-01',community_id=cid,label_month='2016-02',target_community_id='c0',shared_members=2,inclusion_forward=1,inclusion_backward=.5,accepted=1) for cid in ['c0','c1']]
        validate_cohort(c)
        v=build_view('bundle',c,dict(bundle_id='bundle',cohort_id='fixture',month='2016-02',community_id='c0'))
        self.assertEqual(v['frames'][0]['focus_groups'],['c0','c1'])

    def test_display_reduction_is_deterministic_and_never_changes_labels(self):
        original=copy.deepcopy(self.c)
        a=build_view('bundle',self.c,self.select(),max_nodes=2,max_edges=1)
        c=copy.deepcopy(self.c)
        for f in c['snapshots']:f['nodes'].reverse();f['edges'].reverse()
        b=build_view('bundle',c,self.select(),max_nodes=2,max_edges=1)
        self.assertEqual(a,b);self.assertEqual(self.c,original)
        for f in a['frames']:
            self.assertLessEqual(len(f['nodes']),2);self.assertLessEqual(len(f['links']),1)
            self.assertEqual(f['scope_counts']['nodes'],4);self.assertTrue(f['sampled'])
        for value in [0,501,True]:
            with self.assertRaises(ValueError):build_view('bundle',self.c,max_nodes=value)
        with self.assertRaises(ValueError):build_view('bundle',self.c,max_edges=2001)

    def test_selection_request_nonce_does_not_change_the_cached_view(self):
        first={**self.select(),'request_id':'request-one'}
        second={**self.select(),'request_id':'request-two'}
        self.assertEqual(build_view('bundle',self.c,first),build_view('bundle',self.c,second),
                         'Equivalent community selections must share a cacheable payload')

    def test_prepared_index_matches_fresh_views_and_does_not_mutate_source(self):
        original=copy.deepcopy(self.c)
        prepared=prepare_cohort(self.c)
        for selection in [None,self.select()]:
            self.assertEqual(build_view('bundle',self.c,selection),build_view('bundle',self.c,selection,prepared=prepared))
        self.assertEqual(self.c,original)
        other=copy.deepcopy(self.c);other['id']='other'
        with self.assertRaisesRegex(ValueError,'Prepared index'):
            build_view('bundle',other,prepared=prepared)

    def test_catalog_relative_replay_and_negative_controls(self):
        target=self.root/'period.zip';export_bundle([self.c],target)
        entry=dict(id='fixture-2016',cohort_id='fixture',title='Fixture',period='2016',months=self.c['months'],archive='period.zip',sha256=sha(target),bytes=target.stat().st_size)
        path=self.root/'catalog.json'
        def write(entries):path.write_bytes(json_bytes(dict(schema_version=1,entries=entries)))
        write([entry]);self.assertEqual(read_catalog(path),[entry]);self.assertEqual(verified_catalog_path(path,entry),target)
        for entries in [[entry,entry],[{**entry,'archive':'../outside.zip'}],[{**entry,'sha256':'x'*64}],[{**entry,'months':['2016-01','2016-03']}]]:
            write(entries)
            with self.assertRaises(ValueError):read_catalog(path)
        with self.assertRaises(ValueError):verified_catalog_path(path,{**entry,'sha256':'0'*64})

    def test_stale_and_cross_scope_selection_is_rejected(self):
        for field,value in [('bundle_id','other'),('cohort_id','other'),('month','2016-03'),('community_id','absent')]:
            s=self.select();s[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):build_view('bundle',self.c,s)
        d=export_cohort(self.study,'other','Other',['2016-01','2016-02'])
        self.assertNotEqual(self.c['snapshots'][0]['nodes'][0][0],d['snapshots'][0]['nodes'][0][0])

    def test_undirected_retention_does_not_depend_on_endpoint_orientation(self):
        c=copy.deepcopy(self.c)
        c['snapshots'][1]['edges']=[[b,a,w] for a,b,w in c['snapshots'][1]['edges']]
        validate_cohort(c)
        v=build_view('bundle',c,self.select())
        self.assertEqual(v['frames'][0]['communities'][0]['comparison']['retained_internal_edges'],2)

    def test_no_successor_unresolved_and_censored_are_not_invented_dissolution(self):
        for reason,status in [('weak_overlap_unresolved','unresolved'),('next_snapshot_censored','censored')]:
            c=copy.deepcopy(self.c);c['links']=[];c['inclusion_pairs']=[];c['labels'][0].update(label=None,reason=reason,status=status)
            validate_cohort(c);v=build_view('bundle',c,self.select())
            self.assertEqual(v['frames'][0]['communities'][0]['status'],status)
            self.assertEqual(v['frames'][1]['focus_groups'],[])
            self.assertEqual(v['frames'][1]['scope_counts']['nodes'],0)

    def test_empty_graph_keeps_observed_isolates_and_no_fake_community(self):
        c=copy.deepcopy(self.c);c['labels']=[];c['links']=[];c['inclusion_pairs']=[]
        for f in c['snapshots']:f.update(nodes=[],edges=[],communities={},counts=dict(nodes=0,edges=0,communities=0,isolates=5,observed_users=5))
        validate_cohort(c);v=build_view('bundle',c)
        self.assertEqual(v['frames'][0]['nodes'],[]);self.assertEqual(v['frames'][0]['counts']['isolates'],5)

    def test_unmatched_original_members_remain_inspectable_without_inventing_a_successor(self):
        c=copy.deepcopy(self.c);c['links']=[];c['inclusion_pairs']=[]
        c['labels'][0].update(label=None,reason='weak_overlap_unresolved',status='unresolved')
        validate_cohort(c);view=build_view('bundle',c,self.select())
        last=view['frames'][1]
        self.assertEqual(last['focus_groups'],[])
        self.assertEqual(last['nodes'],[])
        context=last.get('member_context')
        self.assertIsNotNone(context,'Original members still observed need separate inspectable context')
        self.assertEqual(len(context['nodes']),4)
        self.assertEqual(len(context['links']),2)
        self.assertEqual(context['anchor_members'],4)
        self.assertEqual(context['observed_members'],4)
        self.assertEqual(view['frames'][0]['communities'][0]['status'],'unresolved')

    def test_member_context_zero_and_budget_keep_tracker_evidence_unchanged(self):
        c=copy.deepcopy(self.c);c['links']=[];c['inclusion_pairs']=[]
        c['labels'][0].update(label=None,reason='weak_overlap_unresolved',status='unresolved')
        before=copy.deepcopy(c)
        view=build_view('bundle',c,self.select(),max_nodes=2,max_edges=1)
        context=view['frames'][1]['member_context']
        self.assertLessEqual(len(context['nodes']),2);self.assertLessEqual(len(context['links']),1)
        self.assertEqual(context['observed_members'],4);self.assertTrue(context['sampled'])
        self.assertEqual(c,before)
        last=c['snapshots'][1]
        last.update(nodes=[],edges=[],communities={},counts=dict(nodes=0,edges=0,communities=0,isolates=0,observed_users=0))
        validate_cohort(c)
        empty=build_view('bundle',c,self.select())['frames'][1]['member_context']
        self.assertEqual(empty['nodes'],[]);self.assertEqual(empty['observed_members'],0)
        self.assertEqual(empty['anchor_members'],4)

    def test_hash_sample_spreads_over_all_axes_instead_of_a_narrow_wedge(self):
        from reddit_sna.visualization.frames import _rank,_position
        # Hash-ranked samples must not also be ordered by the layout's azimuth.
        chosen=sorted((f'user-{i}' for i in range(5000)),key=_rank)[:100]
        points=[_position(uid,34) for uid in chosen]
        spans=[max(p[i] for p in points)-min(p[i] for p in points) for i in range(3)]
        self.assertTrue(all(span>40 for span in spans),f'Sampled graph is geometrically collapsed: {spans}')

    def test_received_graph_and_reference_negative_controls(self):
        mutations=[lambda c:c['snapshots'][0]['nodes'].append(c['snapshots'][0]['nodes'][0]),
            lambda c:c['snapshots'][0]['edges'][0].__setitem__(2,-1),
            lambda c:c['snapshots'][0]['edges'][0].__setitem__(2,float('nan')),
            lambda c:c['snapshots'][0]['edges'][0].__setitem__(0,'u-'+'f'*20),
            lambda c:c['labels'][0].__setitem__('reference_id','other'),
            lambda c:c['months'].__setitem__(1,'2016-03'),
            lambda c:c['inclusion_pairs'][0].__setitem__('accepted',0),
            lambda c:c['inclusion_pairs'][0].__setitem__('shared_members',99),
            lambda c:c['predictions'].append({'y_pred':'grow'}),
            lambda c:c['snapshots'][0]['counts'].__setitem__('isolates',-1)]
        for change in mutations:
            c=copy.deepcopy(self.c);change(c)
            with self.subTest(change=change),self.assertRaises(ValueError):validate_cohort(c)

    def test_source_tampering_fails_and_does_not_publish_output(self):
        stage=self.study/'stages/month-2016-01/attempt-001'
        p=stage/'snapshots/2016-01/R.csv';p.write_text(p.read_text()+'garbage\n')
        with self.assertRaisesRegex(ValueError,'hash'):export_cohort(self.study,'fixture','Fixture',['2016-01','2016-02'])
        self.assertFalse((self.root/'out.zip').exists())

    def test_source_duplicate_membership_rejected_even_after_resealing(self):
        stage=self.study/'stages/month-2016-01/attempt-001';p=stage/'memberships/2016-01/membership-seed0.csv'
        with p.open('a') as f:f.write('2016-01,alice,c0,partition-2016-01\n')
        seal(stage,month='2016-01')
        samples=self.study/'stages/evaluation-samples/attempt-001';meta=json.loads((samples/'complete.json').read_text());meta.pop('artifact_hashes');meta.pop('status');meta['input_month_manifests']['2016-01']=sha(stage/'complete.json');seal(samples,**meta)
        with self.assertRaisesRegex(ValueError,'membership'):export_cohort(self.study,'fixture','Fixture',['2016-01','2016-02'])

    def test_overwrite_and_nonportable_paths_are_rejected(self):
        out=self.root/'bundle.zip';export_bundle([self.c],out);before=sha(out)
        with self.assertRaises(FileExistsError):export_bundle([self.c],out)
        self.assertEqual(before,sha(out))
        for name in ['../outside','/absolute','C:/path','a\\b','a//b','CON','file.','./x']:
            with self.subTest(name=name),self.assertRaises(ValueError):safe_path(self.root,name)
        bad=self.root/'bad.zip'
        with zipfile.ZipFile(bad,'w') as z:z.writestr('../outside','data')
        with self.assertRaises(ValueError):read_bundle(bad)

    def test_archive_hash_inventory_and_catalog_are_checked(self):
        out=self.root/'bundle.zip';export_bundle([self.c],out)
        with zipfile.ZipFile(out) as z:files={n:z.read(n) for n in z.namelist()}
        files['cohorts/fixture.json']+=b' '
        bad=self.root/'tampered.zip'
        with zipfile.ZipFile(bad,'w') as z:
            for n,b in files.items():z.writestr(n,b)
        with self.assertRaisesRegex(ValueError,'hash'):read_bundle(bad)
        with zipfile.ZipFile(bad,'w') as z:z.writestr('manifest.json','{}');z.writestr('MANIFEST.JSON','{}')
        with self.assertRaisesRegex(ValueError,'Duplicate'):read_bundle(bad)

    def test_optional_ui_is_not_required_for_research_imports(self):
        command='import sys; from reddit_sna.visualization import build_view, read_bundle; assert "streamlit" not in sys.modules; import reddit_sna.cli'
        p=subprocess.run([sys.executable,'-c',command],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)


if __name__=='__main__':unittest.main()
