"""Optional UI-host regression checks, run with the project's UI environment."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests.unit.test_visualization import source
from reddit_sna.visualization import export_bundle
from reddit_sna.visualization.bundle import export_cohort, json_bytes


@unittest.skipUnless(importlib.util.find_spec('streamlit'), 'Install the ui extra')
class VisualizationHostTests(unittest.TestCase):
    def test_dataset_switch_keeps_period_selection_inside_its_dataset(self):
        # Equal visible year labels must not reuse the previous dataset's ID.
        from streamlit.testing.v1 import AppTest
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            c=export_cohort(source(root/'source'),'first','First',['2016-01','2016-02'])
            c['dataset_kind']='synthetic'
            entries=[]
            for cid,title in [('first','First'),('second','Second')]:
                cohort=copy.deepcopy(c);cohort.update(id=cid,title=title)
                meta=export_bundle([cohort],root/f'{cid}.zip')
                entries.append(dict(id=cid+'-2016',cohort_id=cid,title=title,period='2016',
                    months=c['months'],archive=cid+'.zip',sha256=meta['archive_sha256'],bytes=meta['archive_bytes']))
            catalog=root/'catalog.json';catalog.write_bytes(json_bytes(dict(schema_version=1,entries=entries)))
            app_path=Path(__file__).resolve().parents[2]/'apps/community_explorer.py'
            with patch('sys.argv',[str(app_path),'--catalog',str(catalog)]):
                app=AppTest.from_file(str(app_path)).run(timeout=20)
                self.assertFalse(list(app.exception))
                app.selectbox[0].set_value('second').run(timeout=20)
                self.assertFalse(list(app.exception))
                self.assertEqual(app.selectbox[1].value,'second-2016')
                app.selectbox[0].set_value('first').run(timeout=20)
                self.assertFalse(list(app.exception))
                self.assertEqual(app.selectbox[1].value,'first-2016')


if __name__=='__main__':unittest.main()
