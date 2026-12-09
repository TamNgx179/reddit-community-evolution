"""Real archive/cache regressions for responsive verified view reuse."""
import copy
import gzip
import tempfile
from pathlib import Path
import unittest

from tests.unit.test_visualization import source
from reddit_sna.visualization import export_bundle
from reddit_sna.visualization.bundle import export_cohort,sha
from reddit_sna.visualization.runtime import ViewStore,read_header,uncached_loader


class VisualizationRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        cohort=export_cohort(source(self.root/'source'),'fixture','Fixture',['2016-01','2016-02'])
        self.archive=self.root/'period.zip';export_bundle([cohort],self.archive)
        self.digest=sha(self.archive);self.manifest=read_header(self.archive,self.digest)
        self.cache=self.root/'cache';self.calls=0

    def loader(self,*args):
        self.calls+=1
        return uncached_loader(*args)

    def get(self,selection=None,directory=None,limit=48):
        return ViewStore(directory or self.cache,limit).get(self.archive,self.digest,self.manifest,'fixture',selection,self.loader)

    def select(self):
        return dict(bundle_id=self.manifest['bundle_id'],cohort_id='fixture',month='2016-01',community_id='c0')

    def test_checked_views_survive_new_store_without_reloading_full_graphs(self):
        first=self.get();self.assertEqual(self.calls,1)
        self.assertEqual(self.get(),first);self.assertEqual(self.calls,1)
        selected=self.get(self.select());self.assertEqual(self.calls,2)
        self.assertEqual(self.get({**self.select(),'request_id':'new'}),selected)
        self.assertEqual(self.calls,2)

    def test_corrupt_cache_rebuilds_from_checked_source_and_source_hash_still_required(self):
        first=self.get();cache=next(self.cache.glob('*.gz'));cache.write_bytes(b'broken')
        self.assertEqual(self.get(),first);self.assertEqual(self.calls,2)
        with self.assertRaises(ValueError):read_header(self.archive,'0'*64)
        with self.assertRaises(ValueError):self.get({**self.select(),'bundle_id':'other'})
        with self.assertRaises(ValueError):self.get({**self.select(),'community_id':'unknown'})

    def test_pruning_keeps_only_owned_budget_and_preserves_unrelated_files(self):
        self.get(limit=2);unrelated=self.cache/'notes.json.gz';unrelated.write_bytes(b'user file')
        self.get(self.select(),limit=2)
        self.get({**self.select(),'month':'2016-02'},limit=2)
        self.assertEqual(len(list(self.cache.glob('*.json.gz'))),3)
        self.assertEqual(unrelated.read_bytes(),b'user file')
        for value in [0,-1,True]:
            with self.assertRaises(ValueError):ViewStore(self.cache,value)

    def test_unavailable_cache_does_not_hide_valid_source_view(self):
        expected=self.get();blocked=self.root/'file';blocked.write_text('keep')
        self.assertEqual(self.get(directory=blocked/'cache'),expected)
        self.assertEqual(blocked.read_text(),'keep')


if __name__=='__main__':unittest.main()
